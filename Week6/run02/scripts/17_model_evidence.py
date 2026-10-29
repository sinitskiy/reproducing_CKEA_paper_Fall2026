#!/usr/bin/env python3
"""AGENTS.md 4.4 'Minimum evidence that the model trained at all' - all three checks.
1. Reconstruction of HELD-OUT sequences, encode->decode with NO interpolation,
   per-residue identity, reported per chain (C.3a.3 requires VH and VL separately).
2. Endpoint encoding: both drugs encode to distinct latent points; report the distance.
3. Continuity spot-check: decode one midpoint and confirm it is a valid sequence.
Run BEFORE generating the candidate set. If any check fails the run stops here."""
import os, sys, json, random, argparse
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "model"))
import cvae, importlib.util
spec = importlib.util.spec_from_file_location("sls", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "08_conditioning_score.py"))
slsm = importlib.util.module_from_spec(spec); spec.loader.exec_module(slsm)

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True); ap.add_argument("--corpus", required=True)
ap.add_argument("--endpoints", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--n_val", type=int, default=1000); ap.add_argument("--seed", type=int, default=20251023)
a = ap.parse_args()
dev = "cuda" if torch.cuda.is_available() else "cpu"
ck = torch.load(a.ckpt, map_location=dev); ta = ck["args"]
m = cvae.CVAE(ta["d_model"], ta["nhead"], ta["nlayers"], ta["dff"], ta["latent"], ta["dropout"]).to(dev)
m.load_state_dict(ck["model"]); m.eval()
S_MU, S_SD = ck["score_mu"], ck["score_sd"]
print(f"checkpoint epoch={ck['epoch']} best_val_loss={ck['best']:.4f} "
      f"state_hash={ck['state_hash']} device={dev}")

@torch.no_grad()
def enc(vh, vl, s):
    t = torch.tensor([cvae.encode_pair(vh, vl)], device=dev)
    return m.encode(t, torch.tensor([(s - S_MU) / S_SD], device=dev, dtype=torch.float))[0][0]
@torch.no_grad()
def dec(z, s):
    o = m.decode(z[None], torch.tensor([(s - S_MU) / S_SD], device=dev, dtype=torch.float))
    return cvae.decode_tokens(o.argmax(-1)[0].tolist())

# -------------------------------------------------------- 1. reconstruction
val = []
with open(a.corpus) as f:
    h = f.readline().rstrip("\n").split("\t"); ci = {k: i for i, k in enumerate(h)}
    for ln in f:
        r = ln.rstrip("\n").split("\t")
        if r[ci["split"]] == "val": val.append((r[ci["vh"]], r[ci["vl"]], float(r[ci["sls"]])))
random.Random(a.seed).shuffle(val); val = val[:a.n_val]
def pid(x, y):
    n = min(len(x), len(y)); 
    return 100.0 * sum(p == q for p, q in zip(x[:n], y[:n])) / max(1, max(len(x), len(y)))
vh_ids, vl_ids, exact = [], [], 0
for vh, vl, s in val:
    z = enc(vh, vl, s); rvh, rvl, bh, bl = dec(z, s)
    vh_ids.append(pid(vh, rvh)); vl_ids.append(pid(vl, rvl))
    exact += (vh == rvh and vl == rvl)
mean = lambda v: sum(v) / len(v)
rec = {"n_held_out": len(val), "note": "encode->decode, NO interpolation; deterministic (z = mu)",
       "vh_per_residue_identity_mean_pct": round(mean(vh_ids), 3),
       "vl_per_residue_identity_mean_pct": round(mean(vl_ids), 3),
       "pair_per_residue_identity_mean_pct": round(mean([(a_ + b_) / 2 for a_, b_ in zip(vh_ids, vl_ids)]), 3),
       "exact_pair_reconstructions": exact,
       "vh_pass_bar_85pct_C3a": bool(mean(vh_ids) >= 85.0)}
print(json.dumps(rec, indent=2))

# ----------------------------------------------------- 2. endpoint encoding
ep = json.load(open(a.endpoints))
sn = slsm.sls(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"])[0]
sp = slsm.sls(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"])[0]
zn, zp = enc(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"], sn), \
         enc(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"], sp)
zn2 = enc(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"], sn)
endp = {"l2_distance": round(float((zn - zp).norm()), 6),
        "cosine": round(float(torch.nn.functional.cosine_similarity(zn[None], zp[None])[0]), 6),
        "norm_z_nivolumab": round(float(zn.norm()), 6),
        "norm_z_pembrolizumab": round(float(zp.norm()), 6),
        "distinct": bool(float((zn - zp).norm()) > 1e-6),
        "encoding_deterministic_max_abs_diff_on_reencode": float((zn - zn2).abs().max()),
        "sls_nivolumab": round(sn, 6), "sls_pembrolizumab": round(sp, 6)}
print(json.dumps(endp, indent=2))

# -------------------------------------------------- 3. continuity spot-check
zm = 0.5 * (zn + zp)
mvh, mvl, bh, bl = dec(zm, S_MU)
reasons = []
if bh or bl: reasons.append(f"non-residue/interrupted tokens VH={bh} VL={bl}")
if not (90 <= len(mvh) <= 140): reasons.append(f"VH length {len(mvh)} outside 90-140")
if not (90 <= len(mvl) <= 130): reasons.append(f"VL length {len(mvl)} outside 90-130")
mid = {"position": 0.5, "target_conditioning_score": round(S_MU, 6),
       "vh_length": len(mvh), "vl_length": len(mvl),
       "vh_identity_vs_nivolumab_quick": round(pid(mvh, ep["nivolumab"]["vh"]), 2),
       "vh_identity_vs_pembrolizumab_quick": round(pid(mvh, ep["pembrolizumab"]["vh"]), 2),
       "valid": not reasons, "reasons": reasons,
       "equals_an_endpoint_verbatim": bool(
           (mvh, mvl) in ((ep["nivolumab"]["vh"], ep["nivolumab"]["vl"]),
                          (ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"])))}
print(json.dumps(mid, indent=2))

gates = {"reconstruction_vh_ge_85": rec["vh_pass_bar_85pct_C3a"],
         "endpoints_distinct": endp["distinct"],
         "midpoint_valid": mid["valid"],
         "midpoint_is_not_an_endpoint_verbatim": not mid["equals_an_endpoint_verbatim"]}
allpass = all(gates.values())
out = {"section": "AGENTS.md 4.4 minimum evidence", "checkpoint": os.path.basename(a.ckpt),
       "epoch": ck["epoch"], "best_val_loss": round(float(ck["best"]), 4),
       "state_hash": ck["state_hash"], "seed": ta["seed"],
       "reconstruction": rec, "endpoint_encoding": endp, "continuity_spot_check": mid,
       "gates": gates, "all_gates_passed": allpass}
json.dump(out, open(a.out, "w"), indent=2)
print(f"\nGATES: {gates}\nALL PASSED: {allpass}\n-> {a.out}")
sys.exit(0 if allpass else 2)
