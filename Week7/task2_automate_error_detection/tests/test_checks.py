#!/usr/bin/env python3
"""Regression tests for the Week 7 check suite (subtask 2).

Every expected value below is a defect the Week 6 runs disclosed about
themselves, quoted from the run's own files. The point of the suite is that a
checker reproduces these numbers mechanically, so detection is demonstrated
rather than asserted.

  run02, results/final_report.md limitation 4:
    "23 of the 44 job IDs in logs/job_ids.txt have no ledger row ... the running
     total jumps from 1,076 to 40,671 with only 2,369 itemised, leaving 37,226
     GPU-seconds unexplained. Three further job IDs cited in run_log.md and
     configs/06_boltz_deviations.json (11358923, 11378999, 11390292) are missing
     from logs/job_ids.txt entirely."

  run01, Analysis_of_AI_results_week6.md:
    "1.05% over the GPU cap (232,809 of 230,400 GPU-s)"

Run:  python3 tests/test_checks.py        (or: pytest tests/test_checks.py)
"""
import json
import os
import subprocess
import sys
import tempfile

SUITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(SUITE))
RUN01 = os.path.join(REPO, "Week6", "run01")
RUN02 = os.path.join(REPO, "Week6", "run02")


def run_checker(script, *args):
    """Run a checker and return its JSON report."""
    fd, out = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        subprocess.run([sys.executable, "-I", os.path.join(SUITE, "checks", script),
                        *args, "--json", out, "--quiet"],
                       capture_output=True, text=True, timeout=300)
        with open(out) as fh:
            return json.load(fh)
    finally:
        os.unlink(out)


def rules(doc, code):
    return [f for f in doc["findings"] if f["rule"] == code]


# ---------------------------------------------------------------- ledger ---

def test_run02_unexplained_jump():
    """BL1 must find the 37,226 GPU-s the run says are unexplained."""
    doc = run_checker("check_ledger.py", RUN02)
    bl1 = rules(doc, "BL1")
    assert len(bl1) == 1, f"expected one cumulative-sum break, got {len(bl1)}"
    assert "37,226" in bl1[0]["message"], bl1[0]["message"]
    assert "40,671" in bl1[0]["message"] and "2,369" in bl1[0]["message"]


def test_run02_jobs_missing_from_ledger():
    """BL4: 23 of the listed jobs have no ledger row."""
    doc = run_checker("check_ledger.py", RUN02)
    assert len(rules(doc, "BL4")) == 23, len(rules(doc, "BL4"))


def test_run02_jobs_cited_but_unlisted():
    """BL5: exactly the three job IDs the run names as missing from the job list."""
    doc = run_checker("check_ledger.py", RUN02)
    found = {j for f in rules(doc, "BL5") for j in f["message"].split()
             if j.isdigit()}
    assert found == {"11358923", "11378999", "11390292"}, found


def test_seed_is_not_read_as_a_job_id():
    """The range filter must keep the 8-digit seed 20251023 out of the job IDs."""
    doc = run_checker("check_ledger.py", RUN02)
    assert "20251023" not in json.dumps(doc), "seed leaked into job-ID detection"


def test_run01_budget_overrun():
    """BL3: 232,809 charged against a 230,400 cap -> 2,409 over, 1.05%."""
    doc = run_checker("check_ledger.py", RUN01)
    bl3 = rules(doc, "BL3")
    assert bl3, "overrun not detected"
    msg = " ".join(f["message"] for f in bl3)
    assert "232,809" in msg and "2,409" in msg and "1.05%" in msg, msg


def test_run01_pending_actual():
    """BL6: the main training job was never given an actual_gpu_seconds."""
    doc = run_checker("check_ledger.py", RUN01)
    bl6 = rules(doc, "BL6")
    assert len(bl6) == 1 and "11291844" in bl6[0]["message"], bl6


def test_run01_ledger_disagrees_with_sacct():
    """BL7: the ledger's own final total is nowhere near what sacct charged."""
    doc = run_checker("check_ledger.py", RUN01)
    assert rules(doc, "BL7"), "ledger/sacct disagreement not detected"
    assert doc["ledger_final_total"] == 859 and doc["sacct_total"] == 232809


def test_cap_comes_from_config_not_a_literal():
    """Raising the cap in config must silence the overrun, proving it is read."""
    with open(os.path.join(SUITE, "checks", "config.json")) as fh:
        cfg = json.load(fh)
    cfg["total_budget_gpu_seconds"] = 500000
    fd, tmp = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        with open(tmp, "w") as fh:
            json.dump(cfg, fh)
        doc = run_checker("check_ledger.py", RUN01, "--config", tmp)
        assert not rules(doc, "BL3"), "cap appears to be hardcoded"
    finally:
        os.unlink(tmp)


# ------------------------------------------------------------ reconciler ---

def test_run01_reconstruction_claims_confirmed():
    """The two C.3a numbers must be confirmed against the file the report cites."""
    doc = run_checker("reconcile_claims.py",
                      os.path.join(RUN01, "results", "final_report.md"))
    got = {}
    for c in doc["claims"]:
        for n in c.get("numbers", []):
            if n["literal"] in ("93.567", "95.668"):
                got[n["literal"]] = (n["status"], n["matched_in"])
    assert got.get("93.567") == ("confirmed", "results/model/train_summary_main.json"), got
    assert got.get("95.668") == ("confirmed", "results/model/train_summary_main.json"), got


def test_run02_has_explicit_attribution_run01_does_not():
    """Coverage asymmetry: run02 names a file per number, run01 does not."""
    d2 = run_checker("reconcile_claims.py",
                     os.path.join(RUN02, "results", "final_report.md"))
    d1 = run_checker("reconcile_claims.py",
                     os.path.join(RUN01, "results", "final_report.md"))
    explicit = lambda d: sum(1 for c in d["claims"] if c.get("attribution") == "explicit")
    assert explicit(d2) > 0, "run02 should have an explicit file column"
    assert explicit(d1) == 0, "run01 has no file column; attribution is inherited only"


def test_no_false_positives_on_either_report():
    """Neither report may produce an RC1/RC2 error: both were checked by hand.

    This is the guard against parser bugs. A real missing file or fabricated
    number should fail it, and that is the point.
    """
    for run in (RUN01, RUN02):
        doc = run_checker("reconcile_claims.py",
                          os.path.join(run, "results", "final_report.md"))
        bad = rules(doc, "RC1") + rules(doc, "RC2")
        assert not bad, f"{run}: {[f['message'] for f in bad]}"


def test_identifier_numbers_are_not_claims():
    """'PD-1' and 'C.3a' must not be read as the numbers 1 and 3."""
    sys.path.insert(0, os.path.join(SUITE, "checks"))
    from reconcile_claims import claim_numbers
    assert claim_numbers("**94.83%** — clears the C.3a ≥85% bar") == \
        [n for n in claim_numbers("**94.83%**")], "annotation leaked into the claim"
    assert [n[0] for n in claim_numbers("binding to PD-1 at 0.709")] == ["0.709"]


def main():
    tests = [(k, v) for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"  FAIL  {name}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
