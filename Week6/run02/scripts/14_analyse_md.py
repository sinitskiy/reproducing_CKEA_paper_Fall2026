#!/usr/bin/env python3
"""AGENTS.md 5.3 / C.8 - trajectory analysis against the stability metric declared
in advance in configs/03_md_5_3.json."""
import os, sys, json, csv, glob, argparse
import numpy as np, mdtraj as md

ap = argparse.ArgumentParser()
ap.add_argument("--mddir", required=True); ap.add_argument("--config", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
cfg = json.load(open(a.config))["STABILITY_METRIC_DECLARED_IN_ADVANCE"]
RMSD_MAX, DRIFT_MAX, CONTACT_CUT = 5.0, 1.0, 0.45   # A, A, nm

rows = []
for sd in sorted(glob.glob(os.path.join(a.mddir, "*"))):
    if not os.path.isdir(sd): continue
    name = os.path.basename(sd)
    dcds = glob.glob(os.path.join(sd, "*.dcd")); pdbs = glob.glob(os.path.join(sd, "*_system.pdb"))
    stj = glob.glob(os.path.join(sd, "*_state.json"))
    r = {"run": name, "trajectory_file": dcds[0] if dcds else None,
         "topology_file": pdbs[0] if pdbs else None,
         "state_file": stj[0] if stj else None}
    if stj: r.update({k: json.load(open(stj[0])).get(k) for k in
                      ("phase", "steps_done", "measured_ns_per_day", "production_ns",
                       "n_atoms", "minimisation_cap")})
    if not dcds or not pdbs:
        r["status"] = "not completed: no trajectory or topology produced"; rows.append(r); continue
    t = md.load(dcds[0], top=pdbs[0])
    top = t.topology
    # PD-1 ECD is chain index 2 (H, L, P order in the Boltz yaml); Fv = chains 0,1
    chains = [c.index for c in top.chains if any(res.is_protein for res in c.residues)]
    if len(chains) < 3:
        r["status"] = f"not completed: expected 3 protein chains, found {len(chains)}"
        rows.append(r); continue
    pd1 = top.select(f"chainid {chains[2]} and backbone")
    fv  = top.select(f"chainid {chains[0]} or chainid {chains[1]}")
    fvb = top.select(f"(chainid {chains[0]} or chainid {chains[1]}) and backbone")
    t.superpose(t, 0, atom_indices=pd1, ref_atom_indices=pd1)
    d = t.xyz[:, fvb, :] - t.xyz[0][None, fvb, :]
    rmsd = np.sqrt((d ** 2).sum(-1).mean(-1)) * 10.0          # nm -> A
    half = len(rmsd) // 2
    tail = rmsd[half:]
    tt = np.arange(len(tail), dtype=float)
    drift = float(np.polyfit(tt, tail, 1)[0] * (len(tail) - 1)) if len(tail) > 2 else float("nan")
    pairs = md.compute_neighbors(t, CONTACT_CUT, pd1, haystack_indices=fv)
    contacts = np.array([len(p) for p in pairs], dtype=float)
    r.update({"n_frames": int(t.n_frames),
              "sim_ns_analysed": round(float(t.n_frames) * 0.05, 3),
              "rmsd_mean_last_half_A": round(float(tail.mean()), 3),
              "rmsd_max_A": round(float(rmsd.max()), 3),
              "rmsd_drift_last_half_A": round(drift, 3),
              "contacts_t0": float(contacts[0]),
              "contacts_mean_last_half": round(float(contacts[half:].mean()), 2),
              "contacts_fraction_of_t0": round(float(contacts[half:].mean() /
                                                     max(1.0, contacts[0])), 4),
              "stable": bool(tail.mean() <= RMSD_MAX and abs(drift) <= DRIFT_MAX),
              "criterion": f"mean RMSD over final 50% <= {RMSD_MAX} A AND |drift| <= {DRIFT_MAX} A",
              "status": "completed"})
    rows.append(r)
    print(f"{name}: ns={r['sim_ns_analysed']} rmsd_last_half={r['rmsd_mean_last_half_A']}A "
          f"drift={r['rmsd_drift_last_half_A']}A contacts={r['contacts_fraction_of_t0']} "
          f"stable={r['stable']}")
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} runs -> {a.out}")
