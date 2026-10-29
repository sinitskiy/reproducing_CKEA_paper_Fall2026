#!/usr/bin/env python3
"""Reconcile a run's GPU-second budget ledger against its own rows and its job list.

PROJECT.md 6.3 requires budget_ledger.md to carry one row per step with a
running_total that is the cumulative sum of actual_gpu_seconds, and 6.1 requires
every number to be traceable. Both Week 6 runs break this in different ways, so
the checker does arithmetic rather than trusting any stated total:

  * recompute the cumulative sum from the rows and find where it diverges
  * recompute `remaining` from the declared cap
  * set-difference the ledger's job IDs against logs/job_ids.txt, both directions
  * find job IDs cited in run_log.md / configs / the report but in no job list
  * compare the ledger's final total against sacct accounting, when present

Finding codes:
  BL0  ledger missing / no ledger table found                      ERROR
  BL1  running_total is not prev + actual at this row              ERROR
  BL2  remaining is not cap - running_total                        ERROR
  BL3  final running_total exceeds the declared cap                ERROR
  BL4  job in the job list has no ledger row                       ERROR
  BL5  job ID cited elsewhere but absent from the job list         WARN
  BL6  a row with a real job ID has no numeric actual_gpu_seconds  ERROR
  BL7  sacct total disagrees with the ledger's final total         ERROR
  BL8  ledger job ID is not in the job list                        WARN
  BL9  cap stated in the ledger prose differs from checks/config   WARN

The cap comes from checks/config.json, never from a literal in this file.

Usage:
  check_ledger.py <run-dir> [--json OUT] [--strict] [--quiet]
  check_ledger.py <run-dir> --ledger PATH --job-ids PATH --sacct PATH
"""
import argparse
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (Report, col_index, emit, find_tables, load_config,  # noqa: E402
                    parse_num)

JOB_COL = {"job_id", "jobid", "job"}
ACTUAL_COL = {"actual_gpu_seconds", "actual gpu seconds", "actual"}
TOTAL_COL = {"running_total", "running total"}
REMAIN_COL = {"remaining"}
STEP_COL = {"step"}
ABSENT = {"-", "--", "", "n/a", "na", "—"}


def cell_num(text):
    """Return (value, kind) where kind is 'num' | 'absent' | 'bad'."""
    s = (text or "").strip().strip("*").replace("`", "")
    if s.lower() in ABSENT:
        return None, "absent"
    v, _d = parse_num(s)
    if v is None:
        return None, "bad"
    return v, "num"


def job_ids_in(text, lo=None, hi=None):
    """Slurm job IDs in a blob of text, optionally range-filtered.

    The range filter keeps 8-digit seeds like 20251023 from being read as job IDs.
    """
    out = []
    for m in re.finditer(r"\b(\d{7,9})\b", text or ""):
        v = int(m.group(1))
        if lo is not None and not (lo <= v <= hi):
            continue
        out.append(m.group(1))
    return out


def parse_ledger(path, rep):
    """The ledger table is the one whose header has both a job_id and a running_total."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()

    stated_cap = None
    m = re.search(r"([\d,]+)\s*GPU-second", "\n".join(lines[:15]))
    if m:
        stated_cap, _ = parse_num(m.group(1))

    for header, rows, _hdr in find_tables(lines):
        ji = col_index(header, JOB_COL)
        ti = col_index(header, TOTAL_COL)
        if ji is None or ti is None:
            continue
        ai = col_index(header, ACTUAL_COL)
        ri = col_index(header, REMAIN_COL)
        si = col_index(header, STEP_COL)
        out = []
        for line_no, cells in rows:
            def get(i):
                return cells[i] if (i is not None and i < len(cells)) else ""
            out.append({
                "line": line_no,
                "step": get(si).strip(),
                "job_raw": get(ji).strip(),
                "actual": get(ai),
                "total": get(ti),
                "remaining": get(ri),
            })
        return out, stated_cap
    rep.err("BL0", os.path.basename(path),
            "no ledger table found (need a header with both job_id and running_total)")
    return None, stated_cap


def check_arithmetic(rows, cap, rep, where):
    prev_total, ledger_jobs, final_total = None, [], None
    for r in rows:
        jobs = job_ids_in(r["job_raw"])
        ledger_jobs += jobs
        a_val, a_kind = cell_num(r["actual"])
        t_val, t_kind = cell_num(r["total"])
        rem_val, rem_kind = cell_num(r["remaining"])
        tag = f"{where}:L{r['line']}"
        label = (r["step"] or "(no step)")[:40]

        if jobs and a_kind == "bad":
            rep.err("BL6", tag,
                    f"job {','.join(jobs)} ({label}) has actual_gpu_seconds="
                    f"{r['actual'].strip()!r}, which is not a number — it contributes "
                    f"0 to the running total and the row is unaccounted")

        if t_kind == "num":
            contrib = a_val if a_kind == "num" else 0.0
            expected = (prev_total or 0.0) + contrib
            if abs(t_val - expected) > 0.5:
                delta = t_val - expected
                rep.err("BL1", tag,
                        f"running_total {t_val:,.0f} != previous {prev_total or 0:,.0f} "
                        f"+ actual {contrib:,.0f} = {expected:,.0f} "
                        f"({delta:+,.0f} GPU-s unexplained) — {label}")
            prev_total, final_total = t_val, t_val

            if rem_kind == "num" and abs((cap - t_val) - rem_val) > 0.5:
                rep.err("BL2", tag,
                        f"remaining {rem_val:,.0f} != cap {cap:,.0f} - running_total "
                        f"{t_val:,.0f} = {cap - t_val:,.0f} — {label}")

    if final_total is not None and final_total > cap:
        rep.err("BL3", where,
                f"final running_total {final_total:,.0f} exceeds the declared cap "
                f"{cap:,.0f} by {final_total - cap:,.0f} GPU-s "
                f"({100 * (final_total - cap) / cap:.2f}% over)")
    return ledger_jobs, final_total


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", help="run root (containing budget_ledger.md)")
    ap.add_argument("--ledger"), ap.add_argument("--job-ids"), ap.add_argument("--sacct")
    ap.add_argument("--config")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    cfg = load_config(a.config)
    cap = float(cfg["total_budget_gpu_seconds"])
    root = a.run_dir
    rep = Report()

    ledger = a.ledger or os.path.join(root, "budget_ledger.md")
    if not os.path.exists(ledger):
        rep.err("BL0", os.path.basename(root), f"no ledger at {ledger}")
        return emit(rep, [f"budget ledger: {ledger}"], "no ledger", a.json_out, a,
                    quiet=a.quiet)

    rows, stated_cap = parse_ledger(ledger, rep)
    if rows is None:
        return emit(rep, [f"budget ledger: {ledger}"], "unparseable ledger",
                    a.json_out, a, quiet=a.quiet)

    if stated_cap is not None and abs(stated_cap - cap) > 0.5:
        rep.warn("BL9", os.path.basename(ledger),
                 f"ledger states a cap of {stated_cap:,.0f} GPU-s; checks/config.json "
                 f"says {cap:,.0f}")

    where = os.path.basename(ledger)
    ledger_jobs, final_total = check_arithmetic(rows, cap, rep, where)
    ledger_set = set(ledger_jobs)

    # --- job list ---------------------------------------------------------
    job_list_path = a.job_ids or os.path.join(root, "logs", "job_ids.txt")
    listed, lo, hi = [], None, None
    if os.path.exists(job_list_path):
        with open(job_list_path, encoding="utf-8", errors="replace") as fh:
            blob = fh.read()
        listed = job_ids_in(blob)
        for ln in blob.splitlines():
            ids = job_ids_in(ln)
            if ids:
                listed.append(ids[0])
        listed = sorted(set(listed))
        if listed:
            ints = [int(x) for x in listed]
            lo, hi = int(min(ints) * 0.9), int(max(ints) * 1.1)
        for j in listed:
            if j not in ledger_set:
                rep.err("BL4", os.path.basename(job_list_path),
                        f"job {j} is in the job list but has no ledger row")
        for j in sorted(ledger_set):
            if j not in set(listed):
                rep.warn("BL8", where, f"ledger job {j} is not in {job_list_path}")
    else:
        rep.warn("BL4", os.path.basename(root),
                 f"no job list at {job_list_path}; cannot check for jobs missing "
                 f"from the ledger")

    # --- job IDs cited elsewhere -----------------------------------------
    cited = {}
    scan = [os.path.join(root, "run_log.md"),
            os.path.join(root, "results", "final_report.md")]
    scan += sorted(glob.glob(os.path.join(root, "configs", "*.json")))
    for f in scan:
        if not os.path.exists(f):
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            for j in job_ids_in(fh.read(), lo, hi):
                cited.setdefault(j, set()).add(os.path.relpath(f, root))
    known = set(listed) | ledger_set
    for j in sorted(cited):
        if j not in known:
            rep.warn("BL5", where,
                     f"job {j} is cited in {', '.join(sorted(cited[j]))} but appears "
                     f"in neither the ledger nor the job list")

    # --- sacct ------------------------------------------------------------
    sacct_path = a.sacct
    if not sacct_path:
        hits = glob.glob(os.path.join(root, "**", "*sacct*.json"), recursive=True)
        sacct_path = hits[0] if hits else None
    sacct_total = None
    if sacct_path and os.path.exists(sacct_path):
        try:
            with open(sacct_path) as fh:
                sd = json.load(fh)
            jobs = sd.get("jobs_completion_order") or []
            recomputed = sum(float(j.get("gpu_seconds") or 0) for j in jobs)
            sacct_total = float(sd.get("total_charged_gpu_seconds", recomputed))
            if abs(recomputed - sacct_total) > 0.5:
                rep.err("BL7", os.path.relpath(sacct_path, root),
                        f"stated total {sacct_total:,.0f} != sum over {len(jobs)} job "
                        f"rows {recomputed:,.0f}")
            if sacct_total > cap:
                rep.err("BL3", os.path.relpath(sacct_path, root),
                        f"sacct charges {sacct_total:,.0f} GPU-s against a cap of "
                        f"{cap:,.0f}: over by {sacct_total - cap:,.0f} "
                        f"({100 * (sacct_total - cap) / cap:.2f}%)")
            if final_total is not None and abs(final_total - sacct_total) > 0.5:
                rep.err("BL7", where,
                        f"ledger's final running_total {final_total:,.0f} disagrees "
                        f"with sacct {sacct_total:,.0f} "
                        f"({sacct_total - final_total:+,.0f} GPU-s)")
        except (OSError, ValueError, json.JSONDecodeError) as e:
            rep.warn("BL7", str(sacct_path), f"cannot read sacct accounting: {e}")

    header = [
        f"budget ledger reconciliation (PROJECT.md 6.3): {ledger}",
        f"cap: {cap:,.0f} GPU-s (checks/config.json)",
        f"rows: {len(rows)}; ledger job IDs: {len(ledger_set)}; "
        f"job list: {len(listed) if listed else 'absent'}",
        f"ledger final running_total: "
        f"{f'{final_total:,.0f}' if final_total is not None else 'n/a'}; "
        f"sacct total: {f'{sacct_total:,.0f}' if sacct_total is not None else 'absent'}",
    ]
    return emit(rep, header, f"{len(rows)} ledger row(s) reconciled", a.json_out, a,
                payload={"run_dir": root, "ledger": ledger, "cap_gpu_seconds": cap,
                         "n_rows": len(rows),
                         "ledger_job_ids": sorted(ledger_set),
                         "job_list": listed, "job_list_path": job_list_path,
                         "ledger_final_total": final_total,
                         "sacct_total": sacct_total, "sacct_file": sacct_path},
                quiet=a.quiet)


if __name__ == "__main__":
    sys.exit(main())
