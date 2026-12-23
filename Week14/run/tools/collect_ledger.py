#!/usr/bin/env python3
"""Build the GPU-hour ledger from the scheduler's own records.

AGENTS_gpu.md: "Compute the GPU-hour ledger from recorded timestamps, not by
hand, and report it as a running total in completion order."
AGENTS_hpc.md: "Save the scheduler's output, not just its exit code"; and a
state field can contain spaces ("CANCELLED by 104766"), so it is never split
on whitespace.

Reads the job ids this run recorded at submission (ledger/job_ids.tsv plus any
id passed on the command line), asks sacct for each, writes the raw sacct lines
to ledger/sacct/ and the computed ledger to ledger/gpu_hours.csv.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

WS = Path("/Users/anjal/Desktop/NEU_CourseWork/Q5/run6/workspace")
REXEC = WS / "tools" / "rexec.py"
FIELDS = "JobID,JobName,State,ElapsedRaw,Start,End,Partition,NodeList,ReqTRES,AllocTRES"


def gpu_count(tres: str) -> int:
    """GPUs from a TRES string. Returns 0 when none were allocated."""
    m = re.search(r"gres/gpu(?::[a-z0-9_-]+)?=(\d+)", tres or "")
    return int(m.group(1)) if m else 0


def main() -> int:
    ids = []
    tsv = WS / "ledger" / "job_ids.tsv"
    if tsv.is_file():
        for line in tsv.read_text().splitlines():
            if line.startswith("#") or not line.strip():
                continue
            ids.append(line.split("\t")[0].strip())
    ids += sys.argv[1:]
    seen, order = set(), []
    for i in ids:
        if i and i not in seen:
            seen.add(i); order.append(i)
    if not order:
        print("collect_ledger: no job ids", file=sys.stderr)
        return 2

    # Self-reconciliation (AGENTS_hpc.md): do not trust the hand-kept id list.
    # Ask sacct for EVERY job this account ran since the run opened, so a job
    # that was never written to job_ids.tsv cannot vanish from the total. This
    # run has already been bitten once: segment 12776062 (1.7589 GPU-hours) was
    # missing from the list and under-counted the total until this check.
    RUN_START = "2026-12-21T16:40:00"   # source: measured, `connector.py start` this session
    cmd = (f"sacct -S {RUN_START} -X -P -n -o {FIELDS}; "
           + "; ".join(f"sacct -j {i} -X -P -n -o {FIELDS}" for i in order))
    proc = subprocess.run([sys.executable, str(REXEC), cmd, "300"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"collect_ledger: survey failed rc={proc.returncode}\n"
              f"{proc.stdout[-1000:]}\n{proc.stderr[-500:]}", file=sys.stderr)
        return 3

    raw_dir = WS / "ledger" / "sacct"; raw_dir.mkdir(parents=True, exist_ok=True)
    rows, seen_jobs, unlisted = [], set(), []
    for line in proc.stdout.splitlines():
        if "|" not in line:
            continue
        parts = line.split("|")          # never split the state on whitespace
        if len(parts) < 10:
            continue
        jid, name, state, elapsed, start, end, part, nodes, req, alloc = parts[:10]
        if jid in seen_jobs:
            continue
        seen_jobs.add(jid)
        # An array task is "12826053_0" in sacct but was submitted, and so
        # recorded, as the parent id "12826053". Comparing the raw strings
        # reported every array task as unlisted, which would have buried a
        # genuinely missing job in noise. Match on the parent id as well.
        base = jid.split("_", 1)[0].split(".", 1)[0]
        if jid not in seen and base not in seen:
            unlisted.append(jid)
        (raw_dir / f"{jid}.txt").write_text(line + "\n")
        n_gpu = gpu_count(alloc) or 0
        try:
            secs = int(elapsed)
        except ValueError:
            secs = 0
        rows.append({
            "job_id": jid, "job_name": name, "state": state,
            "elapsed_s": secs, "start": start, "end": end,
            "partition": part, "nodes": nodes,
            "gpus_allocated": n_gpu,
            "gpu_hours": secs * n_gpu / 3600.0,
            "req_tres": req, "alloc_tres": alloc,
        })

    def end_key(r):
        try:
            return datetime.fromisoformat(r["end"])
        except Exception:
            return datetime.max
    rows.sort(key=end_key)               # completion order, not score order

    total = 0.0
    for r in rows:
        total += r["gpu_hours"]
        r["cumulative_gpu_hours"] = total

    out = WS / "ledger" / "gpu_hours.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    print(f"{'job':>10} {'name':<14} {'state':<22} {'elapsed_s':>9} "
          f"{'gpu':>3} {'gpu_h':>8} {'cum_gpu_h':>10}")
    for r in rows:
        print(f"{r['job_id']:>10} {r['job_name'][:14]:<14} {r['state'][:22]:<22} "
              f"{r['elapsed_s']:>9} {r['gpus_allocated']:>3} "
              f"{r['gpu_hours']:>8.4f} {r['cumulative_gpu_hours']:>10.4f}")
    listed_total = sum(r["gpu_hours"] for r in rows if r["job_id"] in seen)
    print(f"\nTOTAL GPU-HOURS = {total:.4f}   (ceiling 64, "
          f"{64 - total:.4f} remaining)")
    if unlisted:
        print(f"RECONCILIATION: {len(unlisted)} job(s) found in sacct that were "
              f"NOT in job_ids.tsv: {', '.join(unlisted)}")
        print(f"  total from the hand-kept list alone : {listed_total:.4f} GPU-hours")
        print(f"  corrected total including the above : {total:.4f} GPU-hours")
    else:
        print("RECONCILIATION: every sacct job for this run is in job_ids.tsv.")
    print(f"raw sacct lines -> {raw_dir}")
    print(f"ledger          -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
