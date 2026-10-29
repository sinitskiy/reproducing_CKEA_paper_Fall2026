#!/usr/bin/env python3
"""AGENTS.md C.14 question 4 - compute d_lat, d_str and d_pose exactly as defined in
configs/04_c14_q4_metric.json (written before any candidate existed)."""
import os, json, csv, glob, argparse
import numpy as np, mdtraj as md

ap = argparse.ArgumentParser()
ap.add_argument("--candidates", required=True)
ap.add_argument("--structdir", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
doc = json.load(open(a.candidates))
recs = {r["candidate_id"]: r for r in doc["candidates"]}
zn = np.array(doc["z_nivolumab"]); zp = np.array(doc["z_pembrolizumab"])
den = np.linalg.norm(zp - zn)

def model(name, kind):
    g = glob.glob(os.path.join(a.structdir, f"boltz_results_{name}__{kind}",
                               "predictions", "*", "*_model_0.cif"))
    return g[0] if g else None

def load(p):
    t = md.load(p)
    return t

REF = "ctrl_0.0"
ref_fv = model(REF, "fv"); ref_cx = model(REF, "complex")
rows = []
order = [r for r in doc["candidates"] if r["interpolation"] == "lin"]
for r in order:
    p = r["fractional_position"]
    nm = ("ctrl_0.0" if p == 0.0 else "ctrl_1.0" if p == 1.0 else r["candidate_id"])
    z = np.array(r["latent_vector"])
    row = {"name": nm, "fractional_position": p,
           "d_lat": round(float(np.linalg.norm(z - zn) / den), 6)}
    f = model(nm, "fv")
    if ref_fv and f:
        try:
            t, tr = load(f), load(ref_fv)
            n = min(t.topology.n_residues, tr.topology.n_residues)
            ai = t.topology.select(f"backbone and resid 0 to {n-1}")
            bi = tr.topology.select(f"backbone and resid 0 to {n-1}")
            k = min(len(ai), len(bi))
            t.superpose(tr, 0, atom_indices=ai[:k], ref_atom_indices=bi[:k])
            d = t.xyz[0][ai[:k]] - tr.xyz[0][bi[:k]]
            row["d_str_A"] = round(float(np.sqrt((d**2).sum(-1).mean()) * 10), 3)
            row["d_str_n_backbone_atoms"] = int(k)
        except Exception as e:
            row["d_str_A"] = "-"; row["d_str_error"] = repr(e)[:160]
    else:
        row["d_str_A"] = "-"; row["d_str_error"] = "no Fv prediction for this row or for ctrl_0.0"
    c = model(nm, "complex")
    if ref_cx and c:
        try:
            def approach(path):
                t = md.load(path)
                chains = [ch.index for ch in t.topology.chains
                          if any(rr.is_protein for rr in ch.residues)]
                fv = t.topology.select(f"(chainid {chains[0]} or chainid {chains[1]}) and backbone")
                p1 = t.topology.select(f"chainid {chains[2]} and backbone")
                return (t.xyz[0][fv].mean(0) - t.xyz[0][p1].mean(0)), t, fv, p1
            v1, t1, _, p1 = approach(c)
            v0, t0, _, p0 = approach(ref_cx)
            k = min(len(p1), len(p0))
            t1.superpose(t0, 0, atom_indices=p1[:k], ref_atom_indices=p0[:k])
            chains = [ch.index for ch in t1.topology.chains
                      if any(rr.is_protein for rr in ch.residues)]
            fv1 = t1.topology.select(f"(chainid {chains[0]} or chainid {chains[1]}) and backbone")
            v1 = t1.xyz[0][fv1].mean(0) - t1.xyz[0][p1[:k]].mean(0)
            cosang = float(np.dot(v1, v0) / (np.linalg.norm(v1) * np.linalg.norm(v0)))
            row["d_pose_deg"] = round(float(np.degrees(np.arccos(np.clip(cosang, -1, 1)))), 3)
        except Exception as e:
            row["d_pose_deg"] = "-"; row["d_pose_error"] = repr(e)[:160]
    else:
        row["d_pose_deg"] = "-"; row["d_pose_error"] = "no complex prediction for this row or for ctrl_0.0"
    rows.append(row); print(row)

keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print("->", a.out)

# configs/04_c14_q4_metric.json requires the Spearman rank correlation of d_lat against
# d_str and against d_pose, with n and p, and the '-' fallback when n < 5.
from scipy.stats import spearmanr
summary = {"metric_config": "configs/04_c14_q4_metric.json",
           "source_table": a.out, "correlations": {}}
for axis in ("d_str_A", "d_pose_deg"):
    pairs = [(r["d_lat"], r[axis]) for r in rows
             if isinstance(r.get(axis), (int, float))]
    if len(pairs) < 5:
        summary["correlations"][axis] = {
            "spearman_rho": "-", "p_value": "-", "n": len(pairs),
            "status": f"not completed: fewer than 5 structures available (n={len(pairs)})"}
        continue
    x = [p[0] for p in pairs]; y = [p[1] for p in pairs]
    rho, p = spearmanr(x, y)
    summary["correlations"][axis] = {"spearman_rho": round(float(rho), 4),
                                     "p_value": round(float(p), 6),
                                     "n": len(pairs), "status": "completed"}
out2 = os.path.join(os.path.dirname(a.out) or ".", "c14_q4_spearman.json")
json.dump(summary, open(out2, "w"), indent=2)
print("->", out2); print(json.dumps(summary["correlations"], indent=2))
