"""Train the CKEA on paired antibody sequences.

Reports every term of the objective separately, not only the total
(AGENTS_general.md, "Report the parts, not only the total"), and reports the
quantity the m-MMD term exists to control -- the latent distribution's mean and
SD against the N(0,1) target -- alongside it.

Resumable from disk: Slurm kills at the walltime limit with no grace period.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ckea import (CKEA, CKEAConfig, PAD, calibrate_bandwidth, decode_ids,  # noqa: E402
                  encode_pair, split_decoded)

# --- constants, each with its source ---------------------------------------
VAL_FRACTION = 0.02          # source: chosen by me, no external source
RECON_CHECK_N = 1000         # source: pgae168, "1000 validation molecules at every epoch"
LR = 3.0e-4                  # source: chosen by me; the paper does not state its optimizer
WARMUP_STEPS = 2000          # source: chosen by me, no external source
WEIGHT_DECAY = 0.01          # source: chosen by me, AdamW default-ish
GRAD_CLIP = 1.0              # source: chosen by me, no external source
BATCH = 256                  # source: pgae168, "partitioned into 256-size batches"
LOG_EVERY = 50               # source: chosen by me, no external source


def set_seed(seed: int):
    assert 0 <= seed <= 2**32 - 1, "seed outside numpy's valid range"
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def load_data(parquet: Path, max_len: int):
    import pandas as pd
    df = pd.read_parquet(parquet)
    ids = np.full((len(df), max_len), PAD, dtype=np.int64)
    for i, (vl, vh) in enumerate(zip(df.vl.values, df.vh.values)):
        ids[i] = encode_pair(vl, vh, max_len)
    cond = df["medicine_likeness_zdist"].to_numpy(dtype=np.float32)
    return ids, cond, df


def evaluate(model, ids, cond, device, n, batch=128):
    """Exact-sequence reconstruction rate by greedy decode, no noise."""
    model.eval()
    hits = 0
    total = 0
    with torch.no_grad():
        for s in range(0, min(n, len(ids)), batch):
            bi = torch.from_numpy(ids[s:s + batch]).to(device)
            bc = torch.from_numpy(cond[s:s + batch]).to(device)
            lat = model.encode(bi, bc)
            out = model.greedy_decode(lat, bc)
            for k in range(bi.shape[0]):
                total += 1
                if decode_ids(out[k]) == decode_ids(bi[k]):
                    hits += 1
    model.train()
    return hits / max(total, 1), total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=200)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--max-seconds", type=float, required=True,
                    help="stop and checkpoint before Slurm's hard kill")
    ap.add_argument("--batch", type=int, default=BATCH)
    ap.add_argument("--latent-rms", type=float, default=None,
                    help="RMS-normalise the latent to this per-dimension scale "
                         "before the noise and the kernel. Omit to reproduce the "
                         "paper exactly. PROJECT.md authorises this lever and "
                         "requires the value used to be reported.")
    a = ap.parse_args()

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ds = Path(a.dataset)
    set_seed(a.seed)
    t0 = time.time()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device != "cuda":
        print("FAIL: no CUDA device visible to this job", file=sys.stderr)
        return 1
    props = torch.cuda.get_device_properties(0)
    cc = f"{props.major}.{props.minor}"
    use_bf16 = props.major >= 8        # bf16 needs compute capability >= 8.0
    attest = {
        "gpu_present": True, "vendor": "NVIDIA",
        "name": props.name, "vram_total_MiB": props.total_memory // (1024 ** 2),
        "compute_capability": cc, "cuda_runtime": torch.version.cuda,
        "torch": torch.__version__, "bf16_supported": bool(use_bf16),
        "precision_used": "bf16" if use_bf16 else "fp32",
    }
    print("ATTESTATION " + json.dumps(attest))
    json.dump(attest, open(out / "env_attestation_train.json", "w"), indent=2)

    # ---- data
    report = json.load(open(ds / "dataset_report.json"))
    max_len = int(report["token_length"]["max"]) + 2   # +2 margin, measured from the data
    ids, cond_raw, df = load_data(ds / "antibodies.parquet", max_len)
    n = len(ids)
    rng = np.random.default_rng(a.seed)
    perm = rng.permutation(n)
    n_val = max(RECON_CHECK_N, int(VAL_FRACTION * n))
    val_idx, tr_idx = perm[:n_val], perm[n_val:]

    # condition: standardised on the TRAINING split only, transform recorded
    c_mean = float(cond_raw[tr_idx].mean())
    c_sd = float(cond_raw[tr_idx].std(ddof=1))
    cond = (cond_raw - c_mean) / c_sd

    cfg = CKEAConfig(max_len=max_len, latent_rms_target=a.latent_rms)
    cal = calibrate_bandwidth(cfg.latent_dim, device="cpu")
    cfg.two_sigma_sq = cal["two_sigma_sq"]
    print("BANDWIDTH " + json.dumps(cal))
    json.dump(cal, open(out / "mmd_bandwidth_calibration.json", "w"), indent=2)

    meta = {"n_total": int(n), "n_train": int(len(tr_idx)), "n_val": int(len(val_idx)),
            "max_len": max_len, "seed": a.seed, "batch": a.batch,
            "condition_mean": c_mean, "condition_sd": c_sd,
            "condition_source_column": "medicine_likeness_zdist",
            "latent_rms_target": a.latent_rms,
            "config": cfg.to_dict(), "lr": LR, "warmup_steps": WARMUP_STEPS,
            "weight_decay": WEIGHT_DECAY, "grad_clip": GRAD_CLIP}
    json.dump(meta, open(out / "train_meta.json", "w"), indent=2)
    print("META " + json.dumps(meta))

    model = CKEA(cfg).to(device)
    n_par = sum(p.numel() for p in model.parameters())
    print(f"PARAMS {n_par}")
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    tr_ids = torch.from_numpy(ids[tr_idx])
    tr_cond = torch.from_numpy(cond[tr_idx].astype(np.float32))
    loader = DataLoader(TensorDataset(tr_ids, tr_cond), batch_size=a.batch,
                        shuffle=True, drop_last=True, num_workers=2,
                        generator=torch.Generator().manual_seed(a.seed))
    steps_per_epoch = len(loader)
    total_steps = steps_per_epoch * a.epochs

    def lr_at(step):
        if step < WARMUP_STEPS:
            return LR * step / max(WARMUP_STEPS, 1)
        p = (step - WARMUP_STEPS) / max(total_steps - WARMUP_STEPS, 1)
        return LR * 0.5 * (1 + math.cos(math.pi * min(p, 1.0)))

    ckpt_path = out / "checkpoint.pt"
    start_epoch, gstep = 0, 0
    if ckpt_path.exists():
        st = torch.load(ckpt_path, map_location=device)
        model.load_state_dict(st["model"]); opt.load_state_dict(st["opt"])
        start_epoch, gstep = st["epoch"] + 1, st["gstep"]
        print(f"RESUMED from {ckpt_path} at epoch {start_epoch} step {gstep}")

    curve = out / "training_curve.csv"
    fields = ["epoch", "step", "seconds", "lr", "loss", "wcel", "ce_clean",
              "ce_noisy", "m_mmd_raw", "m_mmd_weighted", "token_acc",
              "seq_exact_teacher_forced", "latent_mean", "latent_std"]
    if not curve.exists():
        with open(curve, "w", newline="") as fh:
            csv.writer(fh).writerow(fields)

    val_log = out / "validation.csv"
    if not val_log.exists():
        with open(val_log, "w", newline="") as fh:
            csv.writer(fh).writerow(["epoch", "step", "seconds",
                                     "val_exact_reconstruction", "n_checked"])

    stop_reason = "epochs_completed"
    for epoch in range(start_epoch, a.epochs):
        for bi, bc in loader:
            bi, bc = bi.to(device, non_blocking=True), bc.to(device, non_blocking=True)
            for g in opt.param_groups:
                g["lr"] = lr_at(gstep)
            prior = torch.randn(cfg.n_prior, cfg.latent_dim, device=device)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                terms = model.loss(bi, bc, prior)
            opt.zero_grad(set_to_none=True)
            terms["loss"].backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP)
            opt.step()
            gstep += 1

            if gstep % LOG_EVERY == 0:
                row = [epoch, gstep, round(time.time() - t0, 1), lr_at(gstep)] + [
                    float(terms[k]) for k in
                    ["loss", "wcel", "ce_clean", "ce_noisy", "m_mmd_raw",
                     "m_mmd_weighted", "token_acc", "seq_exact", "latent_mean",
                     "latent_std"]]
                with open(curve, "a", newline="") as fh:
                    csv.writer(fh).writerow(row)
                print("PROGRESS " + json.dumps(dict(zip(fields, row))), flush=True)

            if time.time() - t0 > a.max_seconds:
                stop_reason = "time_budget"
                break

        torch.save({"model": model.state_dict(), "opt": opt.state_dict(),
                    "epoch": epoch, "gstep": gstep, "cfg": cfg.to_dict(),
                    "cond_mean": c_mean, "cond_sd": c_sd, "max_len": max_len},
                   ckpt_path)
        acc, checked = evaluate(model, ids[val_idx], cond[val_idx].astype(np.float32),
                                device, RECON_CHECK_N)
        with open(val_log, "a", newline="") as fh:
            csv.writer(fh).writerow([epoch, gstep, round(time.time() - t0, 1),
                                     acc, checked])
        print(f"VALIDATION epoch={epoch} step={gstep} exact_reconstruction={acc:.4f} "
              f"n={checked} elapsed={time.time()-t0:.0f}s", flush=True)

        if stop_reason == "time_budget":
            break

    json.dump({"stop_reason": stop_reason, "epochs_done": epoch + 1,
               "steps": gstep, "seconds": time.time() - t0,
               "attestation": attest},
              open(out / "train_outcome.json", "w"), indent=2)
    print(f"STAGE_OK train_ckea stop_reason={stop_reason} epochs={epoch+1} steps={gstep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
