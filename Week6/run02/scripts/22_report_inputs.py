#!/usr/bin/env python3
"""AGENTS.md 6.1/7 - collect every value the final report will cite, each tagged with
the file it came from. The report is composed from THIS output, so no number in it can
be one that was not produced by a file in the run tree."""
import os, json, csv, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def P(*p): return os.path.join(R, *p)
def rel(p): return os.path.relpath(p, R)
def jl(p): return json.load(open(P(p))) if os.path.exists(P(p)) else None
def cl(p): return list(csv.DictReader(open(P(p)))) if os.path.exists(P(p)) else None

out = {}
def add(key, value, src):
    out[key] = {"value": value, "source_file": src}

ep = jl("data/endpoints/endpoints_variable_domains.json")
if ep: add("endpoint_variable_domains", ep, "data/endpoints/endpoints_variable_domains.json")
if os.path.exists(P("data/endpoints/crosscheck_report.txt")):
    add("endpoint_crosscheck_vs_therasabdab",
        open(P("data/endpoints/crosscheck_report.txt")).read()[:1200],
        "data/endpoints/crosscheck_report.txt")
corp = jl("data/corpus/corpus_stats.json")
if corp: add("corpus", corp, "data/corpus/corpus_stats.json")
scr = jl("data/corpus/endpoint_screen_removals.json")
if scr: add("endpoint_screen_C11", scr, "data/corpus/endpoint_screen_removals.json")
rm = sorted(glob.glob(P("data", "pd1_residue_map_*.csv")))
if rm: add("pd1_residue_maps_C5", [rel(x) for x in rm], "data/pd1_residue_map_<pdb>.csv")
ev = jl("results/model/model_evidence_4_4.json")
if ev: add("model_evidence_4_4", ev, "results/model/model_evidence_4_4.json")
diag = jl("results/candidates/distinctness_diagnostics.json")
if diag: add("c3a_distinctness", diag, "results/candidates/distinctness_diagnostics.json")
c3a = jl("results/model/c3a_investigation.json")
if c3a: add("c3a_investigation", c3a, "results/model/c3a_investigation.json")
mit = jl("results/model/c3a_mitigation_outcome.json")
if mit: add("c3a_mitigation", mit, "results/model/c3a_mitigation_outcome.json")
cc = jl("results/candidates/conditioning_check.json")
if cc: add("conditioning_check_4_3_4", cc, "results/candidates/conditioning_check.json")
q4 = jl("results/c14_q4_spearman.json")
if q4: add("c14_q4", q4["correlations"], "results/c14_q4_spearman.json")
pd_ = cl("results/structures_pose2/pose_divergence.csv")
if pd_: add("pose_divergence", [{k: r[k] for k in ("name","fv_backbone_rmsd_pose1_vs_pose2_A",
                                                   "approach_vector_angle_deg","distinct_pose")} for r in pd_],
            "results/structures_pose2/pose_divergence.csv")
st = cl("results/structures/structure_wellformedness.csv")
if st:
    add("structures_n", {"n": len(st), "n_well_formed": sum(r["well_formed"]=="True" for r in st),
                         "n_completed": sum(r["status"]=="completed" for r in st)},
        "results/structures/structure_wellformedness.csv")
md = cl("results/md/md_stability.csv")
add("md_stability", md if md else "not completed: results/md/md_stability.csv does not exist yet",
    "results/md/md_stability.csv")
for f in ("configs/08_md_length_rederived.json", "configs/07_md_state_substitution.json",
          "configs/06_boltz_deviations.json", "configs/05_cvae_mitigation.json",
          "configs/03_md_5_3.json", "configs/02_structure_5_2.json",
          "configs/04_c14_q4_metric.json", "configs/01_cvae_main.json"):
    if os.path.exists(P(f)): out.setdefault("configs_present", []).append(f)
out["files_present"] = sorted(rel(p) for p in glob.glob(P("results", "**", "*"), recursive=True)
                              if os.path.isfile(p))[:400]
json.dump(out, open(P("results", "report_inputs.json"), "w"), indent=2, default=str)
print("->", "results/report_inputs.json")
for k, v in out.items():
    if k in ("files_present",): print(f"  {k}: {len(v)} files"); continue
    if k == "configs_present": print(f"  {k}: {v}"); continue
    print(f"  {k}: from {v['source_file']}")
