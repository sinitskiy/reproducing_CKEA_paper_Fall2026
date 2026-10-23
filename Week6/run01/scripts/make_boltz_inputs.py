#!/usr/bin/env python3
"""AGENTS.md 5.2 / C.7: write Boltz-2 YAML inputs.
Two predictions per row: (a) the PAIRED Fv (VH + VL as two chains in ONE prediction),
(b) Fv + PD-1 extracellular domain (three chains) for 5.3.
The four C.4 reference rows are written first.
MSA: single-sequence mode (`msa: empty`). Disclosed deviation -- the Boltz MSA server
is an external service (api.colabfold.com) that the compute-node egress check in
logs/08 did not cover; AGENTS.md 3.1 forbids substituting data, and no local MSA
database is available within budget."""
import json, os, csv, sys
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RUN, "results", "boltz_inputs")
os.makedirs(OUT, exist_ok=True)
ep = json.load(open(os.path.join(RUN, "data", "endpoints_variable_domains.json")))["endpoints"]
pd1 = json.load(open(os.path.join(RUN, "data", "pd1_Q15116_verified.json")))
ECD = pd1["ecd_sequence"]

rows = []
rows.append(("nivo_true", ep["nivolumab"]["VH"], ep["nivolumab"]["VL"]))
rows.append(("pembro_true", ep["pembrolizumab"]["VH"], ep["pembrolizumab"]["VL"]))
cs = os.path.join(RUN, "results", "candidate_summary.csv")
for r in (csv.DictReader(open(cs, newline="")) if os.path.exists(cs) else []):
    if True:
        if r["interpolation"] != "linear" or r["decode_status"] != "valid":
            continue
        pos = float(r["fractional_position"])
        name = ("ctrl_0.0" if pos == 0.0 else "ctrl_1.0" if pos == 1.0 else r["candidate_id"])
        rows.append((name, r["vh_sequence"], r["vl_sequence"]))

manifest = []
for name, vh, vl in rows:
    fv = os.path.join(OUT, "%s_fv.yaml" % name)
    with open(fv, "w") as fh:
        fh.write("version: 1\nsequences:\n"
                 "  - protein:\n      id: H\n      sequence: %s\n      msa: empty\n"
                 "  - protein:\n      id: L\n      sequence: %s\n      msa: empty\n" % (vh, vl))
    cx = os.path.join(OUT, "%s_complex.yaml" % name)
    with open(cx, "w") as fh:
        fh.write("version: 1\nsequences:\n"
                 "  - protein:\n      id: H\n      sequence: %s\n      msa: empty\n"
                 "  - protein:\n      id: L\n      sequence: %s\n      msa: empty\n"
                 "  - protein:\n      id: P\n      sequence: %s\n      msa: empty\n" % (vh, vl, ECD))
    manifest.append({"row": name, "vh": vh, "vl": vl,
                     "fv_yaml": "results/boltz_inputs/%s_fv.yaml" % name,
                     "complex_yaml": "results/boltz_inputs/%s_complex.yaml" % name,
                     "pd1_ecd_range": pd1["ecd_range_used"]})
json.dump(manifest, open(os.path.join(RUN, "results", "boltz_manifest.json"), "w"), indent=1)
print("rows:", len(rows), "yaml files:", 2 * len(rows))
for m in manifest: print(" ", m["row"])
