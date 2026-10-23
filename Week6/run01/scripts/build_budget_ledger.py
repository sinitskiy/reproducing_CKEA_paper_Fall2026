#!/usr/bin/env python3
"""AGENTS.md 6.3 / B.6: rebuild the budget ledger rows from Slurm accounting.
Charge basis: elapsed seconds x GPUs allocated, read from `sacct`. Jobs with no
gres/gpu in AllocTRES are charged 0 (CPU jobs). Running total is in COMPLETION order."""
import subprocess, re, sys, json, os, datetime
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Every job this run submitted, by Slurm job id >= the first one (the B.5 smoke test).
# Jobs below that id on this account belong to earlier runs and are NOT charged here.
# Listing ids by hand missed the 70+ chained MD jobs, so they are enumerated from sacct.
FIRST_JOB_ID = 11291536
HOST = "anjal.m@login.explorer.northeastern.edu"
KEY = os.path.expanduser("~/.ssh/id_neu_hpc_explorer")
fmt = "JobID,JobName%16,Partition,AllocTRES%60,Submit,Start,End,Elapsed,State,ExitCode"
cmd = ["ssh", "-i", KEY, "-o", "BatchMode=yes", HOST,
       "sacct -X -P -S 2026-10-21T18:00 --format=%s" % fmt]
out = subprocess.run(cmd, capture_output=True, text=True, timeout=300).stdout
rows = [l.split("|") for l in out.strip().splitlines()]
hdr, rows = rows[0], rows[1:]
def hms(s):
    s = s.split("-")[-1] if "-" not in s else s
    parts = [int(x) for x in s.split(":")]
    while len(parts) < 3: parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]
recs = []
for r in rows:
    d = dict(zip(hdr, r))
    try:
        if int(str(d["JobID"]).split("_")[0].split(".")[0]) < FIRST_JOB_ID:
            continue
    except ValueError:
        continue
    m = re.search(r"gres/gpu=(\d+)", d["AllocTRES"] or "")
    ngpu = int(m.group(1)) if m else 0
    el = hms(d["Elapsed"]) if d["Elapsed"] else 0
    recs.append({"job_id": d["JobID"], "name": d["JobName"], "partition": d["Partition"],
                 "alloc_tres": d["AllocTRES"], "end": d["End"], "elapsed_s": el,
                 "gpus": ngpu, "gpu_seconds": el * ngpu, "state": d["State"],
                 "exit": d["ExitCode"]})
recs.sort(key=lambda x: (x["end"] if x["end"] not in ("", "Unknown") else "9999", x["job_id"]))
tot = 0
for r in recs:
    tot += r["gpu_seconds"]; r["running_total"] = tot; r["remaining"] = 230400 - tot
json.dump({"generated_utc": datetime.datetime.utcnow().isoformat() + "Z",
           "charge_basis": "sacct elapsed x GPUs allocated (AGENTS.md 6.3)",
           "total_budget_gpu_seconds": 230400,
           "total_charged_gpu_seconds": tot,
           "remaining_gpu_seconds": 230400 - tot,
           "jobs_completion_order": recs},
          open(os.path.join(RUN, "results", "budget_from_sacct.json"), "w"), indent=1)
with open(os.path.join(RUN, "results", "budget_from_sacct.md"), "w") as fh:
    fh.write("| job_id | name | partition | alloc_tres | elapsed_s | gpus | gpu_seconds | running_total | remaining | state |\n")
    fh.write("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
    for r in recs:
        fh.write("| %s | %s | %s | %s | %d | %d | %d | %d | %d | %s |\n" %
                 (r["job_id"], r["name"], r["partition"], r["alloc_tres"], r["elapsed_s"],
                  r["gpus"], r["gpu_seconds"], r["running_total"], r["remaining"], r["state"]))
print("TOTAL CHARGED GPU-SECONDS: %d  (%.2f GPU-hours)  remaining %d" % (tot, tot / 3600, 230400 - tot))
