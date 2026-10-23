#!/usr/bin/env python3
"""AGENTS.md section 4: score-conditioned VAE over PAIRED antibody variable domains.

ARCHITECTURE (chosen here, not adopted wholesale from any published model -- 4.1):
  - One sequence per training example: [VH] <SEP> [VL], padded to a fixed length.
    The pair is therefore encoded JOINTLY into ONE latent point (4.2), and the model
    sees the VH/VL relationship directly.
  - Encoder: token+positional embedding -> Transformer encoder (pre-LN) -> masked mean
    pool -> (mu, logvar). A CONDITIONING-SCORE TOKEN built from the scalar SLS is
    prepended to the encoder input, so the latent space itself is score-aware (4.3.3).
  - Decoder: NON-AUTOREGRESSIVE. z (plus the same score embedding) is broadcast over
    all positions, added to positional embeddings, and passed through a Transformer
    stack to per-position logits over the amino-acid vocabulary (PAD included, so
    length is learned rather than imposed).
    Rejected alternatives, and why:
      * autoregressive decoder -- strong teacher-forced decoders routinely ignore z
        (posterior collapse), which would make the interpolation path meaningless;
      * two separate latents for VH and VL -- forbidden by 4.2;
      * a pretrained protein LM -- 3.8 says no pretrained weights exist for this task
        and this run trains from scratch.
  - KL term uses FREE BITS (per-dimension floor) so the latent keeps information about
    both chains; this is the documented mitigation for a collapsing light chain (C.3a).

ENCODING IS DETERMINISTIC AT INFERENCE: the latent point of a sequence is mu, not a
sample (4.2). Seeds are recorded in configs/.
"""
import os, json, math, time, argparse, random, csv, signal, sys
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

AAS = "ACDEFGHIKLMNPQRSTVWY"
PAD, SEP = 0, 1
STOI = {a: i + 2 for i, a in enumerate(AAS)}
ITOS = {v: k for k, v in STOI.items()}
VOCAB = len(AAS) + 2
VH_MAX, VL_MAX = 145, 130
SEQ_LEN = VH_MAX + 1 + VL_MAX          # 276


def encode_pair(vh, vl):
    ids = [PAD] * SEQ_LEN
    for i, c in enumerate(vh[:VH_MAX]):
        ids[i] = STOI.get(c, PAD)
    ids[VH_MAX] = SEP
    for i, c in enumerate(vl[:VL_MAX]):
        ids[VH_MAX + 1 + i] = STOI.get(c, PAD)
    return ids


def decode_ids(ids):
    """ids -> (vh, vl, status, reason). PAD terminates a chain."""
    vh_ids = ids[:VH_MAX]
    vl_ids = ids[VH_MAX + 1:]
    sep_ok = ids[VH_MAX] == SEP

    def run(xs):
        out, stopped, internal_pad = [], False, False
        for t in xs:
            if t in (PAD, SEP):
                stopped = True
                continue
            if stopped:
                internal_pad = True
            out.append(ITOS.get(int(t), "X"))
        return "".join(out), internal_pad

    vh, gap_h = run(vh_ids)
    vl, gap_l = run(vl_ids)
    reasons = []
    if not sep_ok:
        reasons.append("separator position did not decode to <SEP>")
    if gap_h or gap_l:
        reasons.append("non-terminal PAD inside a chain (fragmented decode)")
    if not (90 <= len(vh) <= VH_MAX):
        reasons.append("VH length %d outside 90-%d" % (len(vh), VH_MAX))
    if not (85 <= len(vl) <= VL_MAX):
        reasons.append("VL length %d outside 85-%d" % (len(vl), VL_MAX))
    if any(c not in AAS for c in vh + vl):
        reasons.append("non-amino-acid character")
    return vh, vl, ("valid" if not reasons else "invalid"), "; ".join(reasons)


class PosEnc(nn.Module):
    def __init__(self, d, n):
        super().__init__()
        self.emb = nn.Embedding(n, d)
    def forward(self, x):
        p = torch.arange(x.size(1), device=x.device)
        return x + self.emb(p)[None]


class CVAE(nn.Module):
    def __init__(self, d_model=256, nhead=8, layers=4, d_z=64, ff=1024, dropout=0.1):
        super().__init__()
        self.d_z = d_z
        self.tok = nn.Embedding(VOCAB, d_model, padding_idx=PAD)
        self.pe_enc = PosEnc(d_model, SEQ_LEN + 1)
        self.pe_dec = PosEnc(d_model, SEQ_LEN)
        self.score_in = nn.Sequential(nn.Linear(1, d_model), nn.GELU(), nn.Linear(d_model, d_model))
        el = nn.TransformerEncoderLayer(d_model, nhead, ff, dropout, batch_first=True,
                                        norm_first=True, activation="gelu")
        self.enc = nn.TransformerEncoder(el, layers)
        self.to_mu = nn.Linear(d_model, d_z)
        self.to_lv = nn.Linear(d_model, d_z)
        self.z_in = nn.Linear(d_z, d_model)
        dl = nn.TransformerEncoderLayer(d_model, nhead, ff, dropout, batch_first=True,
                                        norm_first=True, activation="gelu")
        self.dec = nn.TransformerEncoder(dl, layers)
        self.out = nn.Linear(d_model, VOCAB)

    def encode(self, ids, score):
        h = self.pe_enc(torch.cat([self.score_in(score[:, None]).unsqueeze(1), self.tok(ids)], 1))
        h = self.enc(h)
        mask = torch.cat([torch.ones_like(ids[:, :1]), (ids != PAD).long()], 1).unsqueeze(-1).float()
        pooled = (h * mask).sum(1) / mask.sum(1).clamp(min=1)
        return self.to_mu(pooled), self.to_lv(pooled)

    def decode(self, z, score):
        h = self.z_in(z).unsqueeze(1).expand(-1, SEQ_LEN, -1) + \
            self.score_in(score[:, None]).unsqueeze(1)
        return self.out(self.dec(self.pe_dec(h)))

    def forward(self, ids, score, sample=True):
        mu, lv = self.encode(ids, score)
        z = mu + torch.randn_like(mu) * (0.5 * lv).exp() if sample else mu
        return self.decode(z, score), mu, lv


def _state_hash(model):
    """short, order-stable hash of the parameters: lets a resume be proven to continue
    the SAME state rather than a fresh initialisation (AGENTS.md C.9.2)"""
    import hashlib
    h = hashlib.sha256()
    for k in sorted(model.state_dict()):
        h.update(model.state_dict()[k].detach().cpu().numpy().tobytes())
    return h.hexdigest()[:12]


def load_corpus(path):
    vh, vl, sc = [], [], []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            vh.append(r["vh_aa"]); vl.append(r["vl_aa"]); sc.append(float(r["sls"]))
    ids = np.array([encode_pair(a, b) for a, b in zip(vh, vl)], dtype=np.int64)
    return ids, np.array(sc, dtype=np.float32), vh, vl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--d_model", type=int, default=256)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--d_z", type=int, default=64)
    ap.add_argument("--beta", type=float, default=0.2)
    ap.add_argument("--free_bits", type=float, default=0.08)
    ap.add_argument("--vl_weight", type=float, default=1.0)
    ap.add_argument("--val_frac", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=20261021)
    ap.add_argument("--deadline_s", type=float, default=0)   # self-imposed shutdown margin
    ap.add_argument("--tag", default="run")
    a = ap.parse_args()

    t0 = time.time()
    os.makedirs(a.outdir, exist_ok=True)
    torch.manual_seed(a.seed); np.random.seed(a.seed); random.seed(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    ids, sc, _, _ = load_corpus(a.corpus)
    n = len(ids)
    rng = np.random.RandomState(a.seed)
    perm = rng.permutation(n)
    nval = int(n * a.val_frac)
    val_i, tr_i = perm[:nval], perm[nval:]
    ids_t = torch.from_numpy(ids); sc_t = torch.from_numpy(sc)

    model = CVAE(a.d_model, 8, a.layers, a.d_z).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    ckpt_path = os.path.join(a.outdir, "ckpt_%s.pt" % a.tag)
    start_ep, history = 0, []
    if os.path.exists(ckpt_path):
        st = torch.load(ckpt_path, map_location=dev)
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"])
        start_ep = st["epoch"] + (0 if st.get("mid_epoch") else 1)
        history = st.get("history", [])
        print("RESUMED from %s at epoch %d (mid_epoch=%s, history_len=%d, state_hash=%s)"
              % (ckpt_path, start_ep, st.get("mid_epoch"), len(history),
                 _state_hash(model)), flush=True)

    stop = {"flag": False}
    def on_sig(signum, frame):
        print("SIGNAL %d received -> checkpoint and exit after this epoch" % signum, flush=True)
        stop["flag"] = True
    signal.signal(signal.SIGUSR1, on_sig)
    signal.signal(signal.SIGTERM, on_sig)

    def save_ck(epoch, mid):
        tmp = ckpt_path + ".tmp"
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "epoch": epoch,
                    "mid_epoch": mid, "history": history, "args": vars(a)}, tmp)
        os.replace(tmp, ckpt_path)   # atomic: a SIGKILL during the write cannot corrupt it

    vh_slice = slice(0, VH_MAX)
    vl_slice = slice(VH_MAX + 1, SEQ_LEN)

    def run_epoch(index, train):
        model.train(train)
        tot = totk = totr = 0.0; nb = 0
        order = np.random.RandomState(a.seed + ep).permutation(len(index)) if train else np.arange(len(index))
        last_mid_ck = time.time()
        for s in range(0, len(index), a.batch):
            b = index[order[s:s + a.batch]]
            x = ids_t[b].to(dev); y = sc_t[b].to(dev)
            with torch.set_grad_enabled(train):
                logits, mu, lv = model(x, y, sample=train)
                ce_all = F.cross_entropy(logits.reshape(-1, VOCAB), x.reshape(-1), reduction="none").view(x.shape)
                w = torch.ones_like(ce_all, dtype=torch.float)
                w[:, vl_slice] = a.vl_weight
                rec = (ce_all * w).sum(1).mean()
                kl_d = -0.5 * (1 + lv - mu.pow(2) - lv.exp())
                kl = torch.clamp(kl_d, min=a.free_bits).sum(1).mean()
                beta = a.beta * min(1.0, (ep + 1) / 10.0)
                loss = rec + beta * kl
            if train:
                opt.zero_grad(set_to_none=True); loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
            tot += loss.item(); totr += rec.item(); totk += kl.item(); nb += 1
            if train and (time.time() - last_mid_ck > 60):
                save_ck(ep, True); last_mid_ck = time.time()
                print("PROGRESS mid-epoch checkpoint epoch=%d batch=%d/%d t=%.0fs state_hash=%s"
                      % (ep, nb, (len(index) + a.batch - 1) // a.batch, time.time() - t0,
                         _state_hash(model)), flush=True)
            if train and stop["flag"]:
                save_ck(ep, True)
                print("PROGRESS signal during epoch %d -> mid-epoch checkpoint written at batch %d"
                      % (ep, nb), flush=True)
                break
        return tot / nb, totr / nb, totk / nb

    for ep in range(start_ep, a.epochs):
        tr = run_epoch(tr_i, True)
        with torch.no_grad():
            va = run_epoch(val_i, False)
        history.append({"epoch": ep, "train_loss": tr[0], "train_rec": tr[1], "train_kl": tr[2],
                        "val_loss": va[0], "val_rec": va[1], "val_kl": va[2],
                        "elapsed_s": time.time() - t0})
        print("PROGRESS epoch=%d/%d train_loss=%.4f val_loss=%.4f rec=%.4f kl=%.4f t=%.0fs state_hash=%s"
              % (ep + 1, a.epochs, tr[0], va[0], va[1], va[2], time.time() - t0,
                 _state_hash(model)), flush=True)
        save_ck(ep, False)
        json.dump(history, open(os.path.join(a.outdir, "history_%s.json" % a.tag), "w"), indent=1)
        if stop["flag"]:
            print("CHECKPOINTED AND EXITING EARLY at epoch %d" % ep, flush=True); break
        if a.deadline_s and (time.time() - t0) + (history[-1]["elapsed_s"] / max(1, ep - start_ep + 1)) > a.deadline_s:
            print("DEADLINE MARGIN reached -> checkpoint and exit at epoch %d" % ep, flush=True); break

    # ---- 4.4 minimum evidence: held-out reconstruction, per chain ----
    model.eval()
    with torch.no_grad():
        rec_rows = []
        for s in range(0, len(val_i), 256):
            b = val_i[s:s + 256]
            x = ids_t[b].to(dev); y = sc_t[b].to(dev)
            mu, _ = model.encode(x, y)
            pred = model.decode(mu, y).argmax(-1)
            for k in range(len(b)):
                tvh, tvl, _, _ = decode_ids(x[k].tolist())
                pvh, pvl, st, rsn = decode_ids(pred[k].tolist())
                def idn(t, p):
                    if not t: return 0.0
                    m = sum(1 for i in range(min(len(t), len(p))) if t[i] == p[i])
                    return 100.0 * m / len(t)
                rec_rows.append({"vh_identity": idn(tvh, pvh), "vl_identity": idn(tvl, pvl),
                                 "status": st})
    vh_id = float(np.mean([r["vh_identity"] for r in rec_rows]))
    vl_id = float(np.mean([r["vl_identity"] for r in rec_rows]))
    valid_frac = float(np.mean([r["status"] == "valid" for r in rec_rows]))
    summary = {"tag": a.tag, "args": vars(a), "n_corpus": n, "n_train": len(tr_i), "n_val": len(val_i),
               "epochs_run": len(history), "final_train_loss": history[-1]["train_loss"],
               "final_val_loss": history[-1]["val_loss"],
               "val_reconstruction_vh_identity_pct": vh_id,
               "val_reconstruction_vl_identity_pct": vl_id,
               "val_reconstruction_valid_fraction": valid_frac,
               "wall_clock_s": time.time() - t0, "device": dev,
               "torch": torch.__version__,
               "gpu": torch.cuda.get_device_name(0) if dev == "cuda" else None,
               "precision": "fp32"}
    json.dump(summary, open(os.path.join(a.outdir, "train_summary_%s.json" % a.tag), "w"), indent=1)
    print("TRAIN SUMMARY", json.dumps(summary["val_reconstruction_vh_identity_pct"]), flush=True)
    print(json.dumps({k: summary[k] for k in ("epochs_run", "final_train_loss", "final_val_loss",
          "val_reconstruction_vh_identity_pct", "val_reconstruction_vl_identity_pct",
          "val_reconstruction_valid_fraction", "wall_clock_s")}, indent=1), flush=True)


if __name__ == "__main__":
    main()
