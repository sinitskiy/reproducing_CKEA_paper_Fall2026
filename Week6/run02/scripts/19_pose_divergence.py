#!/usr/bin/env python3
"""AGENTS.md C.8 - the two MD poses must be genuinely different starting structures.
Pose 1 = Boltz-2 seed 1, pose 2 = Boltz-2 seed 2 (same input). This quantifies how far
apart they actually are, so the report does not claim 'two poses' for two copies of one.

Metric: superpose on the PD-1 ECD backbone, then (a) Fv backbone RMSD between the two
poses and (b) the angle between the two Fv->PD-1 approach vectors, i.e. the same
d_pose definition pre-registered in configs/04_c14_q4_metric.json."""
import os, json, csv, glob, argparse
import numpy as np, mdtraj as md

ap = argparse.ArgumentParser()
ap.add_argument("--p1", required=True); ap.add_argument("--p2", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

def cif(d, name):
    g = glob.glob(os.path.join(d, f"boltz_results_{name}", "predictions", "*", "*_model_0.cif"))
    return g[0] if g else None

def parts(t):
    ch = [c.index for c in t.topology.chains if any(r.is_protein for r in c.residues)]
    fv = t.topology.select(f"(chainid {ch[0]} or chainid {ch[1]}) and backbone")
    p1 = t.topology.select(f"chainid {ch[2]} and backbone")
    return fv, p1

rows = []
for name in sorted(os.path.basename(d).replace("boltz_results_", "")
                   for d in glob.glob(os.path.join(a.p2, "boltz_results_*"))):
    f1, f2 = cif(a.p1, name), cif(a.p2, name)
    r = {"name": name, "pose1_file": f1, "pose2_file": f2}
    if not (f1 and f2):
        r["status"] = "not completed: one of the two predictions is missing"; rows.append(r); continue
    t1, t2 = md.load(f1), md.load(f2)
    fv1, pd1 = parts(t1); fv2, pd2 = parts(t2)
    k = min(len(pd1), len(pd2)); kf = min(len(fv1), len(fv2))
    t2.superpose(t1, 0, atom_indices=pd2[:k], ref_atom_indices=pd1[:k])
    d = t2.xyz[0][fv2[:kf]] - t1.xyz[0][fv1[:kf]]
    r["fv_backbone_rmsd_pose1_vs_pose2_A"] = round(float(np.sqrt((d**2).sum(1).mean()) * 10), 3)
    v1 = t1.xyz[0][fv1].mean(0) - t1.xyz[0][pd1[:k]].mean(0)
    v2 = t2.xyz[0][fv2].mean(0) - t2.xyz[0][pd2[:k]].mean(0)
    c = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
    r["approach_vector_angle_deg"] = round(float(np.degrees(np.arccos(np.clip(c, -1, 1)))), 3)
    r["n_pd1_backbone_atoms_superposed"] = int(k)
    r["distinct_pose"] = bool(r["fv_backbone_rmsd_pose1_vs_pose2_A"] >= 1.0)
    r["status"] = "completed"
    rows.append(r); print(r)

keys = []
for r in rows:
    for k2 in r:
        if k2 not in keys: keys.append(k2)
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print("->", a.out)
