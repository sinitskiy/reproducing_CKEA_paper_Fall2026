#!/usr/bin/env python3
"""Queue wait per job (Start - Submit) and GPU type, for this run's jobs.
6.3: queue wait is NOT charged against the GPU-second budget; it is reported only."""
import csv, datetime, os, re, collections, json
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = 11291536
rows = list(csv.DictReader(open(os.path.join(RUN, "data", "sacct_full.psv")), delimiter="|"))
def ts(x):
    try: return datetime.datetime.strptime(x, "%Y-%m-%dT%H:%M:%S")
    except Exception: return None
out = []
for r in rows:
    try:
        if int(r["JobID"].split(".")[0].split("_")[0]) < FIRST: continue
    except ValueError: continue
    s, st = ts(r["Submit"]), ts(r["Start"])
    wait = (st - s).total_seconds() if s and st else None
    m = re.search(r"gres/gpu:([a-z0-9\-]+)=", r["ReqTRES"] or "")
    gpu = m.group(1) if m else ("gpu(untyped in sacct)" if "gres/gpu=" in (r["ReqTRES"] or "") else "cpu-only")
    out.append({"job": r["JobID"], "name": r["JobName"], "partition": r["Partition"],
                "gpu_type": gpu, "submit": r["Submit"], "start": r["Start"],
                "wait_s": wait, "elapsed": r["Elapsed"], "state": r["State"]})
with open(os.path.join(RUN, "results", "queue_wait.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); [w.writerow(r) for r in out]
g = collections.defaultdict(list)
for r in out:
    if r["wait_s"] is not None: g[(r["partition"], r["gpu_type"])].append(r["wait_s"])
print("%-14s %-24s %5s %10s %10s %10s" % ("partition", "gpu", "n", "median_s", "mean_s", "max_s"))
for k in sorted(g):
    v = sorted(g[k])
    print("%-14s %-24s %5d %10.0f %10.0f %10.0f" % (k[0], k[1], len(v), v[len(v)//2], sum(v)/len(v), v[-1]))
print()
byname = collections.defaultdict(list)
for r in out:
    if r["wait_s"] is not None: byname[r["name"]].append(r["wait_s"])
print("%-18s %5s %10s %10s" % ("job name", "n", "median_s", "max_s"))
for k in sorted(byname, key=lambda x: -max(byname[x])):
    v = sorted(byname[k]); print("%-18s %5d %10.0f %10.0f" % (k, len(v), v[len(v)//2], v[-1]))
print("\nwrote results/queue_wait.csv")
