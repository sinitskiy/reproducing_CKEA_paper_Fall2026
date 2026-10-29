#!/usr/bin/env python3
"""AGENTS.md 5.2 / C.7 - computed (not eyeballed) well-formedness of every Boltz-2
prediction. Thresholds are those fixed in configs/02_structure_5_2.json BEFORE any
structure was produced."""
import os, sys, json, csv, glob, math, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--structdir", required=True)
ap.add_argument("--config", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
cfg = json.load(open(a.config))["well_formedness_thresholds_CHOSEN_BEFORE_SEEING_RESULTS"]
CA_BREAK = 4.2; CLASH = 2.0

def parse_cif_atoms(path):
    """minimal mmCIF _atom_site reader -> list of dicts"""
    tags, rows, inloop = [], [], False
    for ln in open(path):
        s = ln.strip()
        if s.startswith("_atom_site."):
            tags.append(s.split(".", 1)[1]); inloop = True; continue
        if inloop:
            if s.startswith("#") or s.startswith("_") or s == "loop_":
                if rows: break
                continue
            p = s.split()
            if len(p) == len(tags): rows.append(dict(zip(tags, p)))
            elif rows: break
    return rows

def analyse(cif):
    at = parse_cif_atoms(cif)
    if not at: return None
    chains = {}
    for r in at:
        ch = r.get("label_asym_id") or r.get("auth_asym_id")
        chains.setdefault(ch, []).append(r)
    res = {}
    res["n_chains"] = len(chains)
    # chain breaks on consecutive CA
    breaks, maxd = 0, 0.0
    heavy = []
    for ch, rows in chains.items():
        cas = [(int(r["label_seq_id"]), np.array([float(r["Cartn_x"]), float(r["Cartn_y"]),
                                                  float(r["Cartn_z"])]))
               for r in rows if r.get("label_atom_id") == "CA" and r.get("label_seq_id") not in (".", "?")]
        cas.sort()
        for (i1, p1), (i2, p2) in zip(cas, cas[1:]):
            if i2 == i1 + 1:
                d = float(np.linalg.norm(p2 - p1)); maxd = max(maxd, d)
                if d > CA_BREAK: breaks += 1
    for r in at:
        if r.get("type_symbol") != "H":
            heavy.append((r.get("label_asym_id"), r.get("label_seq_id"),
                          np.array([float(r["Cartn_x"]), float(r["Cartn_y"]), float(r["Cartn_z"])]),
                          r.get("label_comp_id"), r.get("label_atom_id")))
    res["n_chain_breaks"] = breaks
    res["max_consecutive_ca_ca_A"] = round(maxd, 3)
    # clashes via a grid
    cell = CLASH
    grid = {}
    for idx, (ch, sid, p, cmp_, anm) in enumerate(heavy):
        k = tuple((p // cell).astype(int)); grid.setdefault(k, []).append(idx)
    clashes = 0; ssbonds = 0
    for idx, (ch, sid, p, cmp_, anm) in enumerate(heavy):
        k = tuple((p // cell).astype(int))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((k[0]+dx, k[1]+dy, k[2]+dz), []):
                        if j <= idx: continue
                        ch2, sid2, q, cmp2, anm2 = heavy[j]
                        if ch == ch2 and sid not in (".", "?") and sid2 not in (".", "?") \
                           and abs(int(sid) - int(sid2)) < 2: continue
                        d = float(np.linalg.norm(p - q))
                        if d >= CLASH: continue
                        # A disulfide is a COVALENT BOND, not a clash. Boltz places
                        # Cys SG-SG at 1.91-1.93 A (ideal 2.03), so the naive <2.0 A
                        # test counted every intradomain disulfide as a clash and made
                        # all 22 predictions well_formed=False. Measured 2026-10-26;
                        # the 2.0 A threshold itself (configs/02_structure_5_2.json) is
                        # unchanged - only the bonded-pair exclusion is corrected.
                        if cmp_ == "CYS" and cmp2 == "CYS" and anm == "SG" and anm2 == "SG" \
                           and d < 2.5:
                            ssbonds += 1; continue
                        clashes += 1
    res["n_heavy_atom_clashes_lt_2A"] = clashes
    res["n_disulfide_sg_sg_bonds_excluded"] = ssbonds
    res["n_heavy_atoms"] = len(heavy)
    return res

rows = []
for d in sorted(glob.glob(os.path.join(a.structdir, "boltz_results_*"))):
    name = os.path.basename(d).replace("boltz_results_", "")
    kind = "complex" if name.endswith("__complex") else "fv"
    cifs = glob.glob(os.path.join(d, "predictions", "*", "*_model_0.cif"))
    conf = glob.glob(os.path.join(d, "predictions", "*", "confidence_*_model_0.json"))
    r = {"name": name, "kind": kind, "structure_file": cifs[0] if cifs else None}
    if not cifs:
        r["status"] = "not completed: no model_0.cif produced"; rows.append(r); continue
    g = analyse(cifs[0])
    r.update(g or {})
    if conf:
        c = json.load(open(conf[0]))
        for k in ("confidence_score", "ptm", "iptm", "complex_plddt",
                  "complex_iplddt", "complex_pde", "complex_ipde"):
            if k in c: r[k] = round(float(c[k]), 5) if isinstance(c[k], (int, float)) else c[k]
        r["confidence_file"] = conf[0]
    exp = cfg["expected_chain_count"]["complex" if kind == "complex" else "fv"]
    r["expected_chains"] = exp
    ok = (r.get("n_chains") == exp and r.get("n_chain_breaks") == 0
          and r.get("n_heavy_atom_clashes_lt_2A") == 0)
    r["well_formed"] = bool(ok)
    plddt = r.get("complex_plddt")
    r["plddt_band"] = ("confident" if plddt is not None and plddt >= 0.70
                       else "low" if plddt is not None and plddt < 0.50
                       else "intermediate" if plddt is not None else None)
    if kind == "complex" and r.get("iptm") is not None:
        r["iptm_acceptable_ge_0.6"] = bool(r["iptm"] >= 0.60)
    r["status"] = "completed"
    rows.append(r)

keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
print(f"{len(rows)} predictions analysed -> {a.out}")
for r in rows:
    print(f"  {r['name']}: chains={r.get('n_chains')} breaks={r.get('n_chain_breaks')} "
          f"clashes={r.get('n_heavy_atom_clashes_lt_2A')} plddt={r.get('complex_plddt')} "
          f"iptm={r.get('iptm')} well_formed={r.get('well_formed')}")
