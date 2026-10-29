#!/usr/bin/env python3
"""AGENTS.md C.8 - generate one sbatch per (state, pose). connector.py submit pushes
only the sbatch file and does not carry environment variables, so STATE/POSE/NS are
baked into each wrapper rather than exported at submit time.

NS is NOT a constant: it must be the value re-derived from THIS run's measured ns/day
(C.8 rule 1), passed in on the command line, with the arithmetic recorded by the
caller in budget_ledger.md."""
import os, json, argparse
ap = argparse.ArgumentParser()
ap.add_argument("--states", required=True, help="comma-separated")
ap.add_argument("--poses", default="1,2")
ap.add_argument("--ns", type=float, required=True)
ap.add_argument("--outdir", default="scripts/cluster/md_jobs")
a = ap.parse_args()
body = open("scripts/cluster/md_prod.sbatch").read()
os.makedirs(a.outdir, exist_ok=True)
made = []
for st in a.states.split(","):
    for po in a.poses.split(","):
        s = body.replace("STATE=${STATE:?set STATE}", f'STATE=${{STATE:-{st}}}')
        s = s.replace("POSE=${POSE:-1}", f"POSE=${{POSE:-{po}}}")
        s = s.replace("NS=${NS:-40}", f"NS=${{NS:-{a.ns:g}}}")
        s = s.replace("#SBATCH --job-name=pd1-mdprod",
                      f"#SBATCH --job-name=md-{st}-p{po}")
        p = os.path.join(a.outdir, f"md_{st}__pose{po}.sbatch")
        open(p, "w").write(s); made.append(p)
print(json.dumps({"n": len(made), "ns_per_trajectory": a.ns, "files": made}, indent=2))
