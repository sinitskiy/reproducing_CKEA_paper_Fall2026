#!/usr/bin/env python3
"""AGENTS.md 5.4 + C.4 + C.13 + C.14 - assemble the four-row reference comparison and
answer (or mark '-') the four scientific questions. Every value is read from a file
produced earlier in the run; nothing is recomputed from memory."""
import os, sys, json, csv, glob, argparse, math

ap = argparse.ArgumentParser()
ap.add_argument("--rundir", required=True)
a = ap.parse_args()
R = a.rundir
def P(*p): return os.path.join(R, *p)
def load_csv(p): return list(csv.DictReader(open(p))) if os.path.exists(p) else None
def jload(p): return json.load(open(p)) if os.path.exists(p) else None

dev   = load_csv(P("results", "developability", "deepsp_all.csv"))
struct= load_csv(P("results", "structures", "structure_wellformedness.csv"))
md    = load_csv(P("results", "md", "md_stability.csv"))
cands = jload(P("results", "candidates", "candidates.json"))
diag  = jload(P("results", "candidates", "distinctness_diagnostics.json"))

REF_ROWS = ["nivo_true", "pembro_true", "ctrl_0.0", "ctrl_1.0"]
out = {"generated_by": "scripts/15_compare_and_questions.py",
       "sources": {"developability": "results/developability/deepsp_all.csv",
                   "structure": "results/structures/structure_wellformedness.csv",
                   "md": "results/md/md_stability.csv",
                   "candidates": "results/candidates/candidates.json"}}

# ---------------------------------------------------- C.4 four-row comparison
def by_name(rows, key="name"):
    return {r[key]: r for r in rows} if rows else {}
D, S, M = by_name(dev), by_name(struct), by_name(md, "run")

comp = []
names = []
if cands:
    names = [r["candidate_id"] for r in cands["candidates"]
             if r["interpolation"] == "lin" and not r["is_endpoint_control"]]
# AGENTS.md 5 evaluates only candidates whose decode status is valid. A row with an
# invalid decode is therefore a CORRECT EXCLUSION, not a check that failed to run, and
# must not read as "not completed: no DeepSP row" in the comparison table.
DECODE = {r["candidate_id"]: r.get("decode_status") for r in cands["candidates"]} if cands else {}
for nm in REF_ROWS + names:
    row = {"row": nm, "is_reference_row": nm in REF_ROWS}
    # ctrl_0.0 / ctrl_1.0 are the DECODED endpoint controls; they are recorded in
    # candidates.json under their candidate IDs cand_lin_0.00 / cand_lin_1.00. Only
    # nivo_true / pembro_true are the real KEGG variable domains (C.4).
    CTRL_ID = {"ctrl_0.0": "cand_lin_0.00", "ctrl_1.0": "cand_lin_1.00"}
    row["decode_status"] = DECODE.get(CTRL_ID.get(nm, nm),
                                      "n/a (true drug sequence, not a decode)")
    excluded = (row["decode_status"] == "invalid")
    miss = ("excluded by AGENTS.md 5: decode status invalid"
            if excluded else "not completed: no DeepSP row")
    missS = ("excluded by AGENTS.md 5: decode status invalid"
             if excluded else "not completed: no prediction")
    d = D.get(nm)
    row["deepsp_SAP_pos_Fv"] = d.get("SAP_pos_Fv") if d else miss
    row["deepsp_SCM_neg_Fv"] = d.get("SCM_neg_Fv") if d else "-"
    row["deepsp_SCM_pos_Fv"] = d.get("SCM_pos_Fv") if d else "-"
    row["deepsp_n_flagged_of_30"] = d.get("n_flagged_descriptors") if d else "-"
    for kind in ("fv", "complex"):
        s = S.get(f"{nm}__{kind}")
        row[f"struct_{kind}_well_formed"] = s.get("well_formed") if s else missS
        row[f"struct_{kind}_plddt"] = s.get("complex_plddt") if s else "-"
        if kind == "complex":
            row["struct_complex_iptm"] = s.get("iptm") if s else "-"
    mk = [] if excluded else [k for k in M if k.startswith(nm + "__")]
    if mk:
        row["md_runs"] = mk
        row["md_rmsd_last_half_A"] = [M[k].get("rmsd_mean_last_half_A") for k in mk]
        row["md_stable"] = [M[k].get("stable") for k in mk]
        row["md_contacts_fraction_of_t0"] = [M[k].get("contacts_fraction_of_t0") for k in mk]
    else:
        row["md_runs"] = []
        row["md_rmsd_last_half_A"] = "not completed: no trajectory for this row"
        row["md_stable"] = "-"
    comp.append(row)
out["c4_four_row_comparison"] = comp

# gap between true and decoded-control rows, a result in its own right (C.4)
gaps = {}
if cands:
    for r in cands["candidates"]:
        if r["interpolation"] == "lin" and r["is_endpoint_control"]:
            e = "nivolumab" if r["fractional_position"] == 0.0 else "pembrolizumab"
            gaps[f"ctrl_{r['fractional_position']:.1f}_vs_{e}"] = {
                "vh_identity_pct": r[f"vh_identity_vs_{e}"],
                "vl_identity_pct": r[f"vl_identity_vs_{e}"]}
out["c4_control_vs_true_gap"] = gaps or "-"
out["c3a_distinctness"] = diag or "-"

# -------------------------------------------------------- C.14 questions
def spearman(x, y):
    n = len(x)
    if n < 5: return None, None, n
    def rank(v):
        o = sorted(range(n), key=lambda i: v[i]); r = [0.0]*n
        i = 0
        while i < n:
            j = i
            while j+1 < n and v[o[j+1]] == v[o[i]]: j += 1
            for k in range(i, j+1): r[o[k]] = (i+j)/2 + 1
            i = j+1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx)/n, sum(ry)/n
    sxy = sum((a-mx)*(b-my) for a, b in zip(rx, ry))
    sxx = math.sqrt(sum((a-mx)**2 for a in rx)); syy = math.sqrt(sum((b-my)**2 for b in ry))
    if sxx == 0 or syy == 0: return None, None, n
    rho = sxy/(sxx*syy)
    t = rho*math.sqrt((n-2)/max(1e-12, 1-rho**2))
    return round(rho, 4), round(t, 3), n

q = {}
# Q1: do interior candidates beat the endpoints on 5.3?
if md and any(r.get("status") == "completed" for r in md):
    ref = [float(r["rmsd_mean_last_half_A"]) for r in md
           if r.get("status") == "completed" and r["run"].split("__")[0] in REF_ROWS]
    inter = {r["run"]: float(r["rmsd_mean_last_half_A"]) for r in md
             if r.get("status") == "completed" and r["run"].split("__")[0] not in REF_ROWS}
    better = {k: v for k, v in inter.items() if ref and v < min(ref)}
    q["Q1_interior_better_predicted_binding_behaviour"] = {
        "answer": bool(better), "candidates_better_than_every_reference_row": better,
        "reference_row_rmsd_last_half_A": ref,
        "file": "results/md/md_stability.csv"}
else:
    q["Q1_interior_better_predicted_binding_behaviour"] = \
        "-  not completed: no MD stability results"
# Q2: are the generated structures plausible?
if struct:
    wf = [r for r in struct if r.get("status") == "completed"]
    q["Q2_structures_plausible"] = {
        "n_predictions_analysed": len(wf),
        "n_well_formed": sum(r.get("well_formed") == "True" or r.get("well_formed") is True
                             for r in wf),
        "file": "results/structures/structure_wellformedness.csv"}
else:
    q["Q2_structures_plausible"] = "-  not completed: no structure predictions"
# Q3: is the complex stable at the tier reached?
if md and any(r.get("status") == "completed" for r in md):
    ok = [r for r in md if r.get("status") == "completed"]
    q["Q3_complex_stable"] = {
        "n_trajectories": len(ok),
        "n_stable_by_declared_criterion": sum(str(r.get("stable")) == "True" for r in ok),
        "criterion": "configs/03_md_5_3.json STABILITY_METRIC_DECLARED_IN_ADVANCE",
        "file": "results/md/md_stability.csv"}
else:
    q["Q3_complex_stable"] = "-  not completed: no MD trajectories"
# Q4: latent position vs structure and pose.
# Read the correlation that scripts/16_latent_vs_structure.py already computed rather
# than recomputing it here: one number, one producing file. The earlier version of this
# block looked at results/structures/latent_vs_structure.csv (wrong path) and paired
# d_lat with d_str by truncation, which mis-pairs rows whenever a candidate has one
# axis but not the other (cand_lin_0.40 and 0.70 decoded invalid, so they have neither).
q4 = jload(P("results", "c14_q4_spearman.json"))
if q4 and q4.get("correlations"):
    c = q4["correlations"]
    q["Q4_latent_position_vs_structure_and_pose"] = {
        "spearman_dlat_vs_dstr": c.get("d_str_A"),
        "spearman_dlat_vs_dpose": c.get("d_pose_deg"),
        "metric_definition": "configs/04_c14_q4_metric.json",
        "files": ["results/c14_q4_spearman.json",
                  "results/c14_q4_latent_vs_structure.csv"]}
else:
    q["Q4_latent_position_vs_structure_and_pose"] = \
        "-  not completed: results/c14_q4_spearman.json was not produced"
out["c14_questions"] = q

json.dump(out, open(P("results", "comparison_and_questions.json"), "w"), indent=2)
with open(P("results", "c4_four_row_comparison.csv"), "w", newline="") as f:
    keys = []
    for r in comp:
        for k in r:
            if k not in keys: keys.append(k)
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for r in comp: w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v)
                               for k, v in r.items()})
print(json.dumps(out["c14_questions"], indent=2))
print("-> results/comparison_and_questions.json, results/c4_four_row_comparison.csv")
