#!/usr/bin/env python3
"""AGENTS.md 5.4 + C.4: assemble the comparison table.

C.4 replaces 5.4's premise: there are FOUR reference rows, not two --
  nivo_true, pembro_true   the real KEGG variable domains
  ctrl_0.0, ctrl_1.0       the DECODED endpoint controls
Every candidate is compared against all four, and the gap between a true row and its
control is reported as a result in its own right.
Any check with no file behind it is written as "not completed: <reason>"."""
import os, json, csv, glob
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def read_csv(p, key="row"):
    if not os.path.exists(p): return {}
    with open(p, newline="") as fh:
        return {r[key]: r for r in csv.DictReader(fh)}

dev = read_csv(os.path.join(RUN, "results", "developability_scores.csv"))
sfv = read_csv(os.path.join(RUN, "results", "structure_check_fv.csv"))
scx = read_csv(os.path.join(RUN, "results", "structure_check_complex.csv"))
md  = {}
mdp = os.path.join(RUN, "results", "md_stability_window243.csv")
if os.path.exists(mdp):
    with open(mdp, newline="") as fh:
        for r in csv.DictReader(fh):
            base = r["tag"].rsplit("_pose", 1)[0]
            if base.startswith("md_"):
                base = base[3:]          # md_nivo_true_pose1 -> nivo_true
            md.setdefault(base, []).append(r)

rows = ["nivo_true", "pembro_true", "ctrl_0.0", "ctrl_1.0"]
cands = []
with open(os.path.join(RUN, "results", "candidate_summary.csv"), newline="") as fh:
    for r in csv.DictReader(fh):
        if r["interpolation"] == "linear" and r["decode_status"] == "valid" \
           and float(r["fractional_position"]) not in (0.0, 1.0):
            cands.append(r["candidate_id"])
rows += cands

NC = "not completed: no output file for this row"
out = []
for n in rows:
    d, f, c = dev.get(n), sfv.get(n + "_fv"), scx.get(n + "_complex")
    m = md.get(n, [])
    out.append({
        "row": n,
        "kind": ("true endpoint (C.4)" if n.endswith("_true") else
                 "decoded endpoint control (C.4)" if n.startswith("ctrl_") else "candidate"),
        "developability_oasis_identity": (d or {}).get("oasis_identity", NC),
        "developability_oasis_percentile": (d or {}).get("oasis_percentile", NC),
        "developability_file": "results/developability_scores.csv" if d else NC,
        "fv_well_formed": (f or {}).get("well_formed", NC),
        "fv_plddt": (f or {}).get("complex_plddt", NC),
        "fv_file": (f or {}).get("structure_file", NC),
        "complex_well_formed": (c or {}).get("well_formed", NC),
        "complex_iptm": (c or {}).get("iptm", NC),
        "complex_file": (c or {}).get("structure_file", NC),
        "md_poses_run": len(m) if m else 0,
        "md_ns_analysed": "; ".join("%s=%s" % (x["tag"], x.get("ns_analysed")) for x in m) if m else NC,
        "md_rmsd_mean_A": "; ".join("%s=%.2f" % (x["tag"], float(x["rmsd_mean_A"])) for x in m) if m else NC,
        "md_rmsd_max_A": "; ".join("%s=%.2f" % (x["tag"], float(x["rmsd_max_A"])) for x in m) if m else NC,
        "md_contacts_frame0_final": "; ".join("%s=%s/%s" % (x["tag"], x.get("contacts_frame0"), x.get("contacts_final")) for x in m) if m else NC,
        "md_stable": "; ".join("%s=%s" % (x["tag"], x.get("stable")) for x in m) if m else NC,
        "md_file": "; ".join(x.get("trajectory_file", "") for x in m) if m else NC,
    })
cols = list(out[0].keys())
dest = os.path.join(RUN, "results", "comparison_four_reference_rows.csv")
with open(dest, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols); w.writeheader()
    for r in out: w.writerow(r)
print("wrote", dest, len(out), "rows")
for r in out: print(" ", r["row"], r["kind"])
