#!/usr/bin/env python3
"""AGENTS.md 4.1-4.4 - conditional VAE over paired antibody variable domains.

ARCHITECTURE CHOICE AND WHAT WAS REJECTED (4.1 requires this to be stated)

Chosen: a transformer conditional VAE with a NON-AUTOREGRESSIVE, position-wise
decoder. The pair is encoded JOINTLY as one token stream
    [CLS] VH ... [SEP] VL ... [PAD]*
into a single latent vector z (4.2: one latent point for the pair, not two).

Rejected, with reasons:
  * Autoregressive (GPT-style) decoder. An AR decoder reconstructs a residue from the
    preceding residues under teacher forcing, so it can reach low loss while ignoring
    z entirely (posterior collapse). The symptom is exactly a latent space whose
    interpolation path decodes to a handful of memorised corpus sequences. A
    position-wise decoder that sees ONLY z forces every bit of sequence information
    through the latent bottleneck, which is what 4.1's continuity requirement needs.
  * Two separate latents (one per chain). Forbidden by 4.2.
  * A pretrained antibody language model (AbLang/ESM) as encoder. 3.8 says train from
    scratch; a frozen PLM encoder also gives a latent space shaped by the PLM's
    objective rather than a reconstruction bottleneck, which is not interpolatable in
    the sense 4.1 asks for. No pretrained weights are used anywhere in this model.
  * Discrete/VQ latent. Not continuous, so not interpolatable per 4.1.

Conditioning (4.3.3): the scalar SLS score is embedded and injected into BOTH the
encoder (as an extra input token, so the posterior itself is score-aware) and the
decoder (added to the latent projection).

Posterior-collapse countermeasures (relevant to C.3a):
  * KL warm-up (linear beta schedule),
  * free bits: per-dimension KL floor, so no latent dimension is driven to zero,
  * per-chain cross-entropy weighting, so the easier VL chain cannot dominate the
    loss and leave VH under-fitted.
"""
import math, torch, torch.nn as nn, torch.nn.functional as F

AA = "ACDEFGHIKLMNPQRSTVWY"
PAD, CLS, SEP = 0, 1, 2
STOI = {a: i + 3 for i, a in enumerate(AA)}
ITOS = {v: k for k, v in STOI.items()}
VOCAB = len(AA) + 3
VH_MAX, VL_MAX = 140, 130
SEQ_LEN = 1 + VH_MAX + 1 + VL_MAX          # [CLS] VH [SEP] VL  = 272
VH_SLICE = slice(1, 1 + VH_MAX)
VL_SLICE = slice(2 + VH_MAX, 2 + VH_MAX + VL_MAX)

def encode_pair(vh, vl):
    t = [PAD] * SEQ_LEN
    t[0] = CLS
    for i, a in enumerate(vh[:VH_MAX]): t[1 + i] = STOI[a]
    t[1 + VH_MAX] = SEP
    for i, a in enumerate(vl[:VL_MAX]): t[2 + VH_MAX + i] = STOI[a]
    return t

def decode_tokens(t):
    """tokens -> (vh, vl). Decoding stops at the first PAD inside each chain slot;
    any non-amino-acid token inside a chain is reported so decode validity can be
    judged (4.7)."""
    def rd(ids):
        s, bad, stopped = [], 0, False
        for i in ids:
            if i == PAD: stopped = True; continue
            if stopped and i != PAD: bad += 1          # residue after a gap
            if i in ITOS: s.append(ITOS[i])
            else: bad += 1
        return "".join(s), bad
    vh, bh = rd(t[VH_SLICE]); vl, bl = rd(t[VL_SLICE])
    return vh, vl, bh, bl

class PosEnc(nn.Module):
    def __init__(self, d, n):
        super().__init__()
        self.emb = nn.Embedding(n, d)
    def forward(self, x):
        return x + self.emb(torch.arange(x.size(1), device=x.device))[None]

class CVAE(nn.Module):
    def __init__(self, d_model=256, nhead=8, nlayers=4, dff=1024,
                 latent=64, dropout=0.1):
        super().__init__()
        self.latent = latent
        self.tok = nn.Embedding(VOCAB, d_model, padding_idx=PAD)
        self.pe_e = PosEnc(d_model, SEQ_LEN + 1)
        self.pe_d = PosEnc(d_model, SEQ_LEN)
        self.score_in = nn.Sequential(nn.Linear(1, d_model), nn.GELU(),
                                      nn.Linear(d_model, d_model))
        el = nn.TransformerEncoderLayer(d_model, nhead, dff, dropout,
                                        batch_first=True, norm_first=True,
                                        activation="gelu")
        self.enc = nn.TransformerEncoder(el, nlayers)
        self.to_mu = nn.Linear(d_model, latent)
        self.to_lv = nn.Linear(d_model, latent)
        self.z_in = nn.Sequential(nn.Linear(latent + d_model, d_model), nn.GELU(),
                                  nn.Linear(d_model, d_model))
        dl = nn.TransformerEncoderLayer(d_model, nhead, dff, dropout,
                                        batch_first=True, norm_first=True,
                                        activation="gelu")
        self.dec = nn.TransformerEncoder(dl, nlayers)
        self.out = nn.Linear(d_model, VOCAB)

    def encode(self, tokens, score):
        h = self.pe_e(self.tok(tokens))
        s = self.score_in(score[:, None])[:, None, :]      # score token (4.3.3)
        h = torch.cat([s, h], 1)
        h = self.enc(h)
        pooled = h[:, 0]                                    # the score/CLS slot
        return self.to_mu(pooled), self.to_lv(pooled).clamp(-8, 8)

    def decode(self, z, score):
        s = self.score_in(score[:, None])
        h = self.z_in(torch.cat([z, s], -1))[:, None, :].expand(-1, SEQ_LEN, -1)
        h = self.pe_d(h)
        return self.out(self.dec(h))

    def forward(self, tokens, score, sample=True):
        mu, lv = self.encode(tokens, score)
        z = mu + torch.randn_like(mu) * (0.5 * lv).exp() if sample else mu
        return self.decode(z, score), mu, lv, z

def loss_fn(logits, tokens, mu, lv, beta, free_bits=0.05, w_vh=2.0, w_vl=1.0):
    """Per-chain weighted CE + free-bits KL. w_vh > w_vl because VL is the easier,
    less diverse chain and otherwise dominates (C.3a)."""
    ce = F.cross_entropy(logits.transpose(1, 2), tokens, reduction="none")
    wt = torch.ones_like(ce)
    wt[:, VH_SLICE] = w_vh
    wt[:, VL_SLICE] = w_vl
    rec = (ce * wt).sum(1).mean()
    kl_d = -0.5 * (1 + lv - mu.pow(2) - lv.exp())           # [B, latent]
    kl = kl_d.clamp(min=free_bits).sum(1).mean()
    kl_raw = kl_d.sum(1).mean()
    return rec + beta * kl, rec, kl, kl_raw
