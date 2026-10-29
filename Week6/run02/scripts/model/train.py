#!/usr/bin/env python3
"""AGENTS.md 4.4 - train the conditional VAE. Checkpointed and resumable (6.3).

Shutdown margin (6.3): a self-imposed deadline inside the training loop. Before each
epoch the script checks whether elapsed + estimated epoch duration would exceed
(walltime - SHUTDOWN_MARGIN_S); if so it checkpoints and exits cleanly with code 0,
leaving the job to be resumed by the next submission. A SIGUSR1 trap is also
installed for --signal=B:USR1@300.
"""
import os, sys, json, time, math, signal, argparse, random, hashlib
import torch, torch.nn as nn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvae

p = argparse.ArgumentParser()
p.add_argument("--corpus", required=True)
p.add_argument("--outdir", required=True)
p.add_argument("--epochs", type=int, default=120)
p.add_argument("--batch", type=int, default=256)
p.add_argument("--lr", type=float, default=3e-4)
p.add_argument("--latent", type=int, default=64)
p.add_argument("--d_model", type=int, default=256)
p.add_argument("--nlayers", type=int, default=4)
p.add_argument("--nhead", type=int, default=8)
p.add_argument("--dff", type=int, default=1024)
p.add_argument("--dropout", type=float, default=0.1)
p.add_argument("--beta_max", type=float, default=0.3)
p.add_argument("--beta_warmup_epochs", type=int, default=30)
p.add_argument("--free_bits", type=float, default=0.05)
p.add_argument("--w_vh", type=float, default=2.0)
p.add_argument("--w_vl", type=float, default=1.0)
p.add_argument("--seed", type=int, default=20251023)
p.add_argument("--walltime_s", type=float, default=7200)
p.add_argument("--shutdown_margin_s", type=float, default=420)
p.add_argument("--tag", default="run")
a = p.parse_args()

T0 = time.time()
os.makedirs(a.outdir, exist_ok=True)
CKPT = os.path.join(a.outdir, f"ckpt_{a.tag}.pt")
HIST = os.path.join(a.outdir, f"history_{a.tag}.jsonl")

torch.manual_seed(a.seed); random.seed(a.seed)
dev = "cuda" if torch.cuda.is_available() else "cpu"
print(f"device={dev} torch={torch.__version__} "
      f"gpu={torch.cuda.get_device_name(0) if dev=='cuda' else '-'}", flush=True)

_stop = {"flag": False}
def _usr1(sig, frm):
    print("SIGUSR1 received -> will checkpoint and exit after this epoch", flush=True)
    _stop["flag"] = True
signal.signal(signal.SIGUSR1, _usr1)

# ------------------------------------------------------------------ data
tr_t, tr_s, va_t, va_s = [], [], [], []
with open(a.corpus) as f:
    hdr = f.readline().rstrip("\n").split("\t")
    ci = {k: i for i, k in enumerate(hdr)}
    for ln in f:
        r = ln.rstrip("\n").split("\t")
        tok = cvae.encode_pair(r[ci["vh"]], r[ci["vl"]])
        sc = float(r[ci["sls"]])
        (tr_t if r[ci["split"]] == "train" else va_t).append(tok)
        (tr_s if r[ci["split"]] == "train" else va_s).append(sc)
Xtr = torch.tensor(tr_t, dtype=torch.long); Str = torch.tensor(tr_s, dtype=torch.float)
Xva = torch.tensor(va_t, dtype=torch.long); Sva = torch.tensor(va_s, dtype=torch.float)
# score normalisation: fixed affine from the TRAIN split only, saved in the ckpt
S_MU, S_SD = float(Str.mean()), float(Str.std())
print(f"train={len(Xtr)} val={len(Xva)} score_mu={S_MU:.5f} score_sd={S_SD:.5f}", flush=True)
nrm = lambda s: (s - S_MU) / S_SD

model = cvae.CVAE(a.d_model, a.nhead, a.nlayers, a.dff, a.latent, a.dropout).to(dev)
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
start_ep, best = 0, float("inf")
if os.path.exists(CKPT):
    ck = torch.load(CKPT, map_location=dev)
    model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
    start_ep = ck["epoch"] + 1; best = ck.get("best", best)
    # torch.load(map_location="cuda") moves the saved RNG state onto the GPU, and
    # set_rng_state insists on a CPU ByteTensor. Measured in job 11352045:
    # "TypeError: RNG state must be a torch.ByteTensor". Force it back.
    torch.set_rng_state(ck["cpu_rng"].cpu().to(torch.uint8))
    print(f"RESUMED from {CKPT} at epoch {start_ep}; "
          f"state_hash={ck.get('state_hash')}", flush=True)

def state_hash(m):
    h = hashlib.sha256()
    for k, v in sorted(m.state_dict().items()):
        h.update(k.encode()); h.update(v.detach().float().cpu().numpy().tobytes())
    return h.hexdigest()[:16]

def run_epoch(X, S, train, beta):
    model.train(train)
    perm = torch.randperm(len(X)) if train else torch.arange(len(X))
    tot = {"loss": 0., "rec": 0., "kl": 0., "kl_raw": 0.,
           "vh_corr": 0, "vh_n": 0, "vl_corr": 0, "vl_n": 0, "n": 0}
    for i in range(0, len(X), a.batch):
        b = perm[i:i + a.batch]
        x = X[b].to(dev, non_blocking=True); s = nrm(S[b].to(dev))
        with torch.set_grad_enabled(train):
            logits, mu, lv, _ = model(x, s, sample=train)
            loss, rec, kl, klr = cvae.loss_fn(logits, x, mu, lv, beta,
                                              a.free_bits, a.w_vh, a.w_vl)
        if train:
            opt.zero_grad(set_to_none=True); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        n = len(b); tot["n"] += n
        for k, v in (("loss", loss), ("rec", rec), ("kl", kl), ("kl_raw", klr)):
            tot[k] += float(v) * n
        with torch.no_grad():
            pred = logits.argmax(-1)
            for name, sl in (("vh", cvae.VH_SLICE), ("vl", cvae.VL_SLICE)):
                m = x[:, sl] != cvae.PAD
                tot[name + "_corr"] += int(((pred[:, sl] == x[:, sl]) & m).sum())
                tot[name + "_n"] += int(m.sum())
    r = {k: tot[k] / tot["n"] for k in ("loss", "rec", "kl", "kl_raw")}
    r["vh_id"] = 100 * tot["vh_corr"] / max(1, tot["vh_n"])
    r["vl_id"] = 100 * tot["vl_corr"] / max(1, tot["vl_n"])
    return r

ep_times = []
for ep in range(start_ep, a.epochs):
    el = time.time() - T0
    est = (sum(ep_times[-3:]) / len(ep_times[-3:])) if ep_times else 0
    if ep_times and el + est > a.walltime_s - a.shutdown_margin_s:
        print(f"DEADLINE: elapsed={el:.0f}s + est_epoch={est:.0f}s would exceed "
              f"{a.walltime_s - a.shutdown_margin_s:.0f}s -> checkpoint and exit", flush=True)
        break
    if _stop["flag"]: print("stopping on SIGUSR1", flush=True); break
    t0 = time.time()
    beta = a.beta_max * min(1.0, (ep + 1) / max(1, a.beta_warmup_epochs))
    tr = run_epoch(Xtr, Str, True, beta)
    with torch.no_grad(): va = run_epoch(Xva, Sva, False, beta)
    dt = time.time() - t0; ep_times.append(dt)
    rec = {"epoch": ep, "beta": round(beta, 4), "sec": round(dt, 1),
           "train": {k: round(v, 4) for k, v in tr.items()},
           "val": {k: round(v, 4) for k, v in va.items()}}
    open(HIST, "a").write(json.dumps(rec) + "\n")
    print(f"PROGRESS epoch={ep}/{a.epochs} beta={beta:.3f} "
          f"train_loss={tr['loss']:.3f} val_loss={va['loss']:.3f} "
          f"val_rec={va['rec']:.2f} val_kl={va['kl']:.2f} klraw={va['kl_raw']:.2f} "
          f"val_VH_id={va['vh_id']:.2f}% val_VL_id={va['vl_id']:.2f}% {dt:.1f}s", flush=True)
    best = min(best, va["loss"])
    torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "epoch": ep,
                "best": best, "args": vars(a), "cpu_rng": torch.get_rng_state(),
                "score_mu": S_MU, "score_sd": S_SD,
                "state_hash": state_hash(model)}, CKPT + ".tmp")
    os.replace(CKPT + ".tmp", CKPT)        # atomic: never a half-written ckpt

ck = torch.load(CKPT, map_location=dev)
print(f"FINAL epoch={ck['epoch']} best_val_loss={ck['best']:.4f} "
      f"state_hash={ck['state_hash']} wall={time.time()-T0:.0f}s", flush=True)
print("DONE" if ck["epoch"] >= a.epochs - 1 else "INCOMPLETE_RESUBMIT", flush=True)
