#!/usr/bin/env python3
"""Recompute pLDDT summary from CA B-factors, handling the 0-1 scale the
ESMFold API emits. Usage: recompute_plddt.py <out_dir>"""
import csv
import json
import sys

OUT = sys.argv[1]
man = json.load(open(f"{OUT}/fold_manifest.json"))

rows, scales = [], {}
for rec in man["requests"]:
    if rec["status"] != "ok":
        continue
    path = rec["output_file"]
    b = [float(l[60:66]) for l in open(path)
         if l.startswith("ATOM") and l[12:16].strip() == "CA"]
    if not b:
        continue
    # Detect scale from observed range: ESMFold API emits 0-1; canonical
    # pLDDT is 0-100. Rescale to 0-100 so the >70 criterion is meaningful.
    raw_max = max(b)
    scale = 100.0 if raw_max <= 1.0 else 1.0
    scales[path] = {"raw_max": raw_max, "multiplier": scale}
    p = [x * scale for x in b]
    rows.append({
        "file": path, "id": rec["id"], "chain": rec["chain"],
        "source": rec["source"], "n_residues": len(p),
        "mean_plddt": round(sum(p) / len(p), 2),
        "min_plddt": round(min(p), 2),
        "pct_residues_above_70": round(100.0 * sum(1 for x in p if x > 70) / len(p), 2),
    })

with open(f"{OUT}/plddt_summary.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file", "id", "chain", "source", "n_residues",
                                       "mean_plddt", "min_plddt", "pct_residues_above_70"])
    w.writeheader()
    w.writerows(rows)

json.dump({"note": "ESMFold API returns pLDDT in the PDB B-factor column on a 0-1 "
                   "scale. All values in plddt_summary.csv are rescaled to the "
                   "conventional 0-100 pLDDT scale by the multiplier below, so that "
                   "pct_residues_above_70 uses a 0-100 threshold.",
           "per_file_scale_detection": scales},
          open(f"{OUT}/plddt_scale_note.json", "w"), indent=2)

for r in sorted(rows, key=lambda x: -x["mean_plddt"]):
    print(f"{r['id']:16s} {r['chain']} {r['source']:14s} n={r['n_residues']:3d} "
          f"mean={r['mean_plddt']:6.2f} min={r['min_plddt']:6.2f} >70={r['pct_residues_above_70']:6.2f}%")
