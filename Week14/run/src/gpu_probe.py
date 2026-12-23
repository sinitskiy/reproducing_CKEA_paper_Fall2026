"""GPU attestation and a VRAM/throughput probe on the smallest unit of work.

AGENTS_gpu.md: "Attest the hardware before planning around it: GPU present,
vendor, VRAM, compute capability, CUDA runtime. Report all five. Stop if any is
absent." and "Measure VRAM on the smallest unit of work before committing to
the largest, and record the numeric precision you measured at."

The attestation file is written beside the results, not printed into chat only.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ckea import CKEA, CKEAConfig, calibrate_bandwidth  # noqa: E402


def attest() -> dict:
    present = torch.cuda.is_available() and torch.cuda.device_count() > 0
    if not present:
        return {"gpu_present": False}
    p = torch.cuda.get_device_properties(0)
    return {
        "gpu_present": True,
        "vendor": "NVIDIA",                       # torch.cuda implies the NVIDIA runtime
        "name": p.name,
        "vram_total_MiB": p.total_memory // (1024 ** 2),
        "compute_capability": f"{p.major}.{p.minor}",
        "cuda_runtime": torch.version.cuda,
        "driver_torch_build": torch.__version__,
        "multi_processor_count": p.multi_processor_count,
        "bf16_supported": p.major >= 8,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-len", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batches", type=int, default=30)
    ap.add_argument("--batch", type=int, default=256)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    att = attest()
    print("ATTESTATION " + json.dumps(att))
    missing = [k for k in ("gpu_present", "vendor", "vram_total_MiB",
                           "compute_capability", "cuda_runtime") if not att.get(k)]
    if missing:
        json.dump({"attestation": att, "missing": missing},
                  open(out / "env_attestation.json", "w"), indent=2)
        print(f"FAIL: attestation incomplete, missing {missing}", file=sys.stderr)
        return 1

    cfg = CKEAConfig(max_len=a.max_len)
    cal = calibrate_bandwidth(cfg.latent_dim, device="cpu")
    cfg.two_sigma_sq = cal["two_sigma_sq"]
    model = CKEA(cfg).cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    n_par = sum(p.numel() for p in model.parameters())

    results = {"attestation": att, "bandwidth": cal, "params": n_par,
               "max_len": a.max_len, "measurements": []}

    for precision in (["bf16", "fp32"] if att["bf16_supported"] else ["fp32"]):
        torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
        ids = torch.randint(5, cfg.vocab, (a.batch, a.max_len), device="cuda")
        ids[:, 0] = 1; ids[:, -1] = 0
        cond = torch.randn(a.batch, device="cuda")
        prior = torch.randn(cfg.n_prior, cfg.latent_dim, device="cuda")
        use_bf16 = precision == "bf16"

        for i in range(5):                      # warm-up, not timed
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                t = model.loss(ids, cond, prior)
            opt.zero_grad(set_to_none=True); t["loss"].backward(); opt.step()
        torch.cuda.synchronize()
        t0 = time.time()
        for i in range(a.batches):
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                t = model.loss(ids, cond, prior)
            opt.zero_grad(set_to_none=True); t["loss"].backward(); opt.step()
        torch.cuda.synchronize()
        dt = time.time() - t0
        peak = torch.cuda.max_memory_allocated() / (1024 ** 2)
        m = {
            "precision": precision,
            "device": att["name"],
            "batch": a.batch,
            "max_len": a.max_len,
            "timed_steps": a.batches,
            "seconds": dt,
            "seconds_per_step": dt / a.batches,
            "sequences_per_second": a.batch * a.batches / dt,
            "peak_vram_MiB_allocated": peak,
            "loss_terms_last_step": {k: float(v) for k, v in t.items()},
        }
        results["measurements"].append(m)
        print("MEASUREMENT " + json.dumps(m))
        del ids, cond, prior
        torch.cuda.empty_cache()

    json.dump(results, open(out / "env_attestation.json", "w"), indent=2)
    print("STAGE_OK gpu_probe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
