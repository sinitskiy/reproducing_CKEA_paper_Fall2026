"""Conditional Kernel-Elastic Autoencoder (CKEA) for paired antibody sequences.

Built to the description in Weng et al., "Kernel-elastic autoencoder for
molecular design", PNAS Nexus 3(5):pgae168 (DOI 10.1093/pnasnexus/pgae168;
arXiv:2310.08685v2), adapted from SMILES to antibody VL/VH sequences as
PROJECT.md requires.

What is taken from the paper (each marked `source: pgae168`):

  total objective          L(lambda, delta) = L_WCEL(lambda, delta) + m-MMD(lambda)
  weighted cross entropy   L_WCEL = -1/(l+d+1) [ CE(P) + (l+d) CE(P*) ]
                           P  = softmax of decoding the latent WITHOUT noise
                           P* = softmax of decoding the latent WITH Gaussian noise
  modified MMD             m-MMD(l) = l [ 1 - (1/(Nx Ny)) sum_ij K(x_i, y_j) ]
  kernel                   K(a, b) = exp( -( (1/D) sum_d (a_d - b_d)^2 ) / (2 sigma^2) )
  latent shape             a linear layer along the sequence axis compresses M -> 10,
                           so the latent is 10 x E and D = 10 * E
  conditioning             the condition times a learned embedding vector is
                           concatenated along the sequence axis, to the encoder
                           input and again to the latent before a mixing layer
  noise                    N(0, 1), added to the latent during training
  prior samples            1000 Gaussian vectors

What PROJECT.md fixes: E = 256, D = 2560 (so the compression length is
2560 / 256 = 10, exactly the paper's layout), lambda = delta = 1.

What neither fixes, and is therefore my choice (each marked `source: chosen by me`):
layer counts beyond the paper's 6+6, head count, feed-forward width, optimizer,
learning-rate schedule, and the kernel bandwidth, which is NOT taken from the
paper: the paper's sigma^2 = 0.32 was chosen for D = 1280, and a bandwidth is a
scale constant that has to be checked against the dimensionality it acts on
before a long job (AGENTS_general.md survival rule). `calibrate_bandwidth`
below measures it against the reference distribution itself.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

import torch
import torch.nn as nn
import torch.nn.functional as F

# --- vocabulary -------------------------------------------------------------

PAD, SOS, EOS, SEP, UNK = 0, 1, 2, 3, 4
AMINO = "ACDEFGHIKLMNPQRSTVWY"          # source: the 20 standard amino acids
ITOS = ["<pad>", "<sos>", "<eos>", ">", "<unk>"] + list(AMINO)
STOI = {t: i for i, t in enumerate(ITOS)}
for _i, _a in enumerate(AMINO):
    STOI[_a] = 5 + _i
VOCAB = len(ITOS)                        # 25


def encode_pair(vl: str, vh: str, max_len: int) -> list[int]:
    """'[VL]>[VH]' as token ids, with <sos> ... <eos>, padded to max_len.

    The separator is the literal '>' token required by PROJECT.md.
    """
    body = [STOI.get(a, UNK) for a in vl] + [SEP] + [STOI.get(a, UNK) for a in vh]
    ids = [SOS] + body + [EOS]
    if len(ids) > max_len:
        raise ValueError(f"sequence of {len(ids)} tokens exceeds max_len {max_len}")
    return ids + [PAD] * (max_len - len(ids))


def decode_ids(ids) -> str:
    out = []
    for i in ids:
        i = int(i)
        if i in (PAD, SOS):
            continue
        if i == EOS:
            break
        out.append(ITOS[i] if i < len(ITOS) else "?")
    return "".join(out)


def split_decoded(text: str):
    """'VL>VH' -> (vl, vh). Returns None if the string is not a valid decode."""
    if text.count(">") != 1:
        return None
    vl, vh = text.split(">")
    if not vl or not vh:
        return None
    if any(c not in AMINO for c in vl + vh):
        return None
    return vl, vh


# --- configuration ----------------------------------------------------------

@dataclass
class CKEAConfig:
    max_len: int = 290           # source: measured from the dataset this session (set by build_dataset)
    d_model: int = 256           # source: PROJECT.md, "256-dimensional embedding vector"
    latent_tokens: int = 10      # source: pgae168 (compression layer M -> 10)
    latent_dim: int = 2560       # source: PROJECT.md, "latent space to 2560 dimensions"
    n_heads: int = 8             # source: chosen by me (256/8 = 32 per head)
    n_enc_layers: int = 6        # source: pgae168, "6 encoder layers"
    n_dec_layers: int = 6        # source: pgae168, "6 decoder layers"
    dim_ff: int = 1024           # source: chosen by me, 4 x d_model
    dropout: float = 0.1         # source: chosen by me, no external source
    lam: float = 1.0             # source: PROJECT.md, lambda = 1
    delta: float = 1.0           # source: PROJECT.md, delta = 1
    two_sigma_sq: float = 0.64   # source: pgae168 default; OVERWRITTEN by calibrate_bandwidth
    latent_rms_target: float | None = None
    # Latent scaling. None reproduces the paper exactly: the encoder's latent is
    # used at whatever scale training settles on. A float RMS-normalises every
    # latent to that per-dimension scale before the noise and before the kernel.
    # PROJECT.md authorises this lever by name -- "adjust the m-MMD weight or
    # latent scaling (report the value used)" -- and the value used is reported.
    # Why it is needed: m-MMD keeps only the cross term 1 - E[K(x,y)], which is
    # minimised by collapsing the latent onto the origin at ANY kernel width, so
    # the only force opening the latent is the unit-variance noise in the WCEL.
    # Measured in this session at lambda = delta = 1 with no scaling: the latent
    # settles near RMS 0.37 against unit noise, an SNR of 0.37, and exact
    # reconstruction plateaus near 0.58. RMS normalisation is scale-invariant, so
    # unlike a fixed multiplier the model cannot shrink its way back to 0.37.
    n_prior: int = 1000          # source: pgae168, "1000 randomly sampled Gaussian vectors"
    vocab: int = VOCAB

    def __post_init__(self):
        if self.latent_tokens * self.d_model != self.latent_dim:
            raise ValueError(
                f"latent_tokens x d_model = {self.latent_tokens * self.d_model} "
                f"!= latent_dim {self.latent_dim}; the paper's latent is "
                f"latent_tokens x d_model, so these must agree")

    def to_dict(self):
        return asdict(self)


# --- kernel and m-MMD -------------------------------------------------------

def kernel_matrix(x: torch.Tensor, y: torch.Tensor, two_sigma_sq: float) -> torch.Tensor:
    """K(a,b) = exp( -( (1/D) sum_d (a_d-b_d)^2 ) / (2 sigma^2) ).  source: pgae168 Eq. 9

    x: (Nx, D), y: (Ny, D). Returns (Nx, Ny).
    """
    d = x.shape[-1]
    sq = torch.cdist(x.float(), y.float(), p=2) ** 2 / d
    return torch.exp(-sq / two_sigma_sq)


def m_mmd(x: torch.Tensor, y: torch.Tensor, two_sigma_sq: float) -> torch.Tensor:
    """m-MMD WITHOUT the lambda factor, so it can be reported on its own.

    source: pgae168 Eq. 11, m-MMD(l) = l [ 1 - mean_ij K(x_i, y_j) ]
    """
    return 1.0 - kernel_matrix(x, y, two_sigma_sq).mean()


def calibrate_bandwidth(dim: int, device="cpu", n: int = 1000,
                        target_k: float = 0.5, seed: int = 20261221) -> dict:
    """Pick 2 sigma^2 so the kernel can resolve the reference distribution.

    AGENTS_general.md survival rule: "Any constant with a scale - a kernel
    width, a temperature, a distance cutoff - is checked against the
    dimensionality it acts on before the first long job, using the data or the
    reference distribution itself rather than a default value."

    Two independent draws from the target N(0, I_D) have E[(1/D) sum (x-y)^2] = 2
    regardless of D, so the paper's 2 sigma^2 = 0.64 gives K = exp(-2/0.64)
    = 0.044 even when the latent distribution is already perfect: m-MMD would
    sit at 0.956 and barely move, which is the dead-regulariser failure the rule
    exists for. We instead set 2 sigma^2 so that two prior draws score
    `target_k` (0.5 by default), leaving m-MMD near 0.5 at a perfect match and
    rising toward 1 as the latent distribution separates from the prior.

    Returns the chosen value together with the measurements that justify it.
    """
    g = torch.Generator(device="cpu").manual_seed(seed)
    a = torch.randn(n, dim, generator=g).to(device)
    b = torch.randn(n, dim, generator=g).to(device)
    mean_sq = (torch.cdist(a, b) ** 2 / dim).mean().item()
    two_sigma_sq = mean_sq / math.log(1.0 / target_k)

    def mmd_of(scale, shift=0.0):
        xx = (a * scale + shift)
        return m_mmd(xx, b, two_sigma_sq).item()

    return {
        "dim": dim,
        "n_samples": n,
        "seed": seed,
        "mean_normalised_sq_dist_prior_vs_prior": mean_sq,
        "target_kernel_value_at_match": target_k,
        "two_sigma_sq": two_sigma_sq,
        "sigma": math.sqrt(two_sigma_sq / 2.0),
        "paper_two_sigma_sq": 0.64,
        "m_mmd_prior_vs_prior": mmd_of(1.0),
        "m_mmd_scale_1.5_vs_prior": mmd_of(1.5),
        "m_mmd_scale_0.5_vs_prior": mmd_of(0.5),
        "m_mmd_shift_1.0_vs_prior": mmd_of(1.0, 1.0),
        "m_mmd_at_paper_width_prior_vs_prior": m_mmd(a, b, 0.64).item(),
        "m_mmd_at_paper_width_scale_1.5": m_mmd(a * 1.5, b, 0.64).item(),
    }


# --- model ------------------------------------------------------------------

class CKEA(nn.Module):
    def __init__(self, cfg: CKEAConfig):
        super().__init__()
        self.cfg = cfg
        E, M, Lt = cfg.d_model, cfg.max_len, cfg.latent_tokens

        self.tok = nn.Embedding(cfg.vocab, E, padding_idx=PAD)
        self.pos_enc = nn.Parameter(torch.zeros(1, M, E))
        self.pos_dec = nn.Parameter(torch.zeros(1, M, E))
        nn.init.normal_(self.pos_enc, std=0.02)   # source: chosen by me, standard transformer init
        nn.init.normal_(self.pos_dec, std=0.02)

        # The condition enters as its scalar value times a learned embedding
        # vector, concatenated along the sequence axis.  source: pgae168
        self.cond_vec = nn.Parameter(torch.randn(E) * 0.02)
        self.cond_bias = nn.Parameter(torch.zeros(E))

        enc_layer = nn.TransformerEncoderLayer(
            E, cfg.n_heads, cfg.dim_ff, cfg.dropout,
            activation="gelu", batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, cfg.n_enc_layers)

        # compression along the sequence axis: (M + 1 condition token) -> Lt
        self.compress = nn.Linear(M + 1, Lt)
        # mixing layer: latent tokens + condition token -> latent tokens
        self.mix = nn.Linear(Lt + 1, Lt)

        dec_layer = nn.TransformerDecoderLayer(
            E, cfg.n_heads, cfg.dim_ff, cfg.dropout,
            activation="gelu", batch_first=True, norm_first=True)
        self.decoder = nn.TransformerDecoder(dec_layer, cfg.n_dec_layers)
        self.out = nn.Linear(E, cfg.vocab)

    # -- pieces --------------------------------------------------------------

    def condition_token(self, cond: torch.Tensor) -> torch.Tensor:
        """(B,) -> (B, 1, E): the condition value times a learned vector."""
        return (cond.view(-1, 1, 1) * self.cond_vec.view(1, 1, -1)
                + self.cond_bias.view(1, 1, -1))

    def encode(self, ids: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        """(B, M) ids + (B,) condition -> latent (B, Lt, E)."""
        h = self.tok(ids) + self.pos_enc[:, : ids.shape[1]]
        h = torch.cat([h, self.condition_token(cond)], dim=1)   # (B, M+1, E)
        # No encoder padding mask: the paper's encoder attends over the whole
        # padded sequence, and the compression layer is positional.
        h = self.encoder(h)
        h = self.compress(h.transpose(1, 2)).transpose(1, 2)    # (B, Lt, E)
        if self.cfg.latent_rms_target is not None:
            flat = h.reshape(h.shape[0], -1)
            rms = flat.pow(2).mean(dim=1, keepdim=True).clamp_min(1e-8).sqrt()
            h = (flat / rms * self.cfg.latent_rms_target).view_as(h)
        return h

    def memory(self, latent: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        """Latent + condition -> decoder memory (B, Lt, E), via the mixing layer."""
        h = torch.cat([latent, self.condition_token(cond)], dim=1)  # (B, Lt+1, E)
        return self.mix(h.transpose(1, 2)).transpose(1, 2)

    def decode_logits(self, memory: torch.Tensor, tgt_in: torch.Tensor) -> torch.Tensor:
        t = tgt_in.shape[1]
        h = self.tok(tgt_in) + self.pos_dec[:, :t]
        mask = torch.triu(torch.ones(t, t, device=tgt_in.device, dtype=torch.bool), 1)
        h = self.decoder(h, memory, tgt_mask=mask,
                         tgt_key_padding_mask=(tgt_in == PAD))
        return self.out(h)

    # -- training objective --------------------------------------------------

    def loss(self, ids: torch.Tensor, cond: torch.Tensor,
             prior: torch.Tensor) -> dict:
        """Returns every term separately, so each can be reported over the run."""
        cfg = self.cfg
        lam, delta = cfg.lam, cfg.delta

        latent = self.encode(ids, cond)                       # (B, Lt, E)
        noise = torch.randn_like(latent)                      # source: pgae168, N(0,1)
        tgt_in, tgt_out = ids[:, :-1], ids[:, 1:]

        logits_clean = self.decode_logits(self.memory(latent, cond), tgt_in)
        logits_noisy = self.decode_logits(self.memory(latent + noise, cond), tgt_in)

        ce_clean = F.cross_entropy(
            logits_clean.reshape(-1, cfg.vocab), tgt_out.reshape(-1),
            ignore_index=PAD)
        ce_noisy = F.cross_entropy(
            logits_noisy.reshape(-1, cfg.vocab), tgt_out.reshape(-1),
            ignore_index=PAD)

        # source: pgae168 Eq. 4. Per-token means are used in place of the
        # paper's sums so the value does not scale with batch or length.
        wcel = (ce_clean + (lam + delta) * ce_noisy) / (lam + delta + 1.0)

        flat = latent.reshape(latent.shape[0], -1)            # (B, D)
        mmd_raw = m_mmd(flat, prior, cfg.two_sigma_sq)
        total = wcel + lam * mmd_raw

        with torch.no_grad():
            tok_ok = (logits_clean.argmax(-1) == tgt_out) | (tgt_out == PAD)
            seq_exact = tok_ok.all(dim=1).float().mean()
            lat_mean = flat.mean()
            lat_std = flat.std()

        return {
            "loss": total,
            "wcel": wcel.detach(),
            "ce_clean": ce_clean.detach(),
            "ce_noisy": ce_noisy.detach(),
            "m_mmd_raw": mmd_raw.detach(),
            "m_mmd_weighted": (lam * mmd_raw).detach(),
            "token_acc": (tok_ok.float().mean()).detach(),
            "seq_exact": seq_exact,
            "latent_mean": lat_mean.detach(),
            "latent_std": lat_std.detach(),
        }

    # -- inference -----------------------------------------------------------

    @torch.no_grad()
    def greedy_decode(self, latent: torch.Tensor, cond: torch.Tensor,
                      max_len: int | None = None) -> torch.Tensor:
        """Deterministic decode. No resampling, no filtering: an invalid decode
        is a result (PROJECT.md)."""
        max_len = max_len or self.cfg.max_len
        mem = self.memory(latent, cond)
        b = latent.shape[0]
        ids = torch.full((b, 1), SOS, dtype=torch.long, device=latent.device)
        done = torch.zeros(b, dtype=torch.bool, device=latent.device)
        for _ in range(max_len - 1):
            nxt = self.decode_logits(mem, ids)[:, -1].argmax(-1)
            nxt = torch.where(done, torch.full_like(nxt, PAD), nxt)
            ids = torch.cat([ids, nxt.unsqueeze(1)], dim=1)
            done = done | (nxt == EOS)
            if bool(done.all()):
                break
        return ids
