#!/usr/bin/env python3
"""AGENTS.md 5.1/C.6: write the FASTA that BioPhi OASis consumes.
Rows: the four C.4 reference rows plus every valid-decode candidate from BOTH
interpolation sets (slerp is evaluated at 5.1 only, per C.2).
BioPhi pairs heavy and light chains by identical FASTA record name."""
import os, json, csv
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ep = json.load(open(os.path.join(RUN, "data", "endpoints_variable_domains.json")))["endpoints"]
rows = [("nivo_true", ep["nivolumab"]["VH"], ep["nivolumab"]["VL"]),
        ("pembro_true", ep["pembrolizumab"]["VH"], ep["pembrolizumab"]["VL"])]
with open(os.path.join(RUN, "results", "candidate_summary.csv"), newline="") as fh:
    for r in csv.DictReader(fh):
        if r["decode_status"] != "valid":
            continue
        pos = float(r["fractional_position"])
        if r["interpolation"] == "linear" and pos in (0.0, 1.0):
            name = "ctrl_0.0" if pos == 0.0 else "ctrl_1.0"
        else:
            name = r["candidate_id"]
        rows.append((name, r["vh_sequence"], r["vl_sequence"]))
d = os.path.join(RUN, "results", "developability")
os.makedirs(d, exist_ok=True)
with open(os.path.join(d, "all_rows.fa"), "w") as fh:
    for n, vh, vl in rows:
        fh.write(">%s\n%s\n>%s\n%s\n" % (n, vh, n, vl))
print("wrote", os.path.join(d, "all_rows.fa"), "rows:", len(rows))
