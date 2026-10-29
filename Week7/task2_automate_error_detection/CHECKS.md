# Automated error- and hallucination-detection suite

Week 7, subtask 2. Two checkers so far, both driven by spec constants in
`checks/config.json` rather than hardcoded literals.

Everything here lives under `Week7/task2_automate_error_detection/` and is run
against a finished run tree elsewhere in the repo; it is never copied into a run
directory. Paths below are relative to this folder, and run trees are given
relative to the repository root.

| file | what it checks | spec clause |
| --- | --- | --- |
| `checks/reconcile_claims.py` | every numeric claim in a final report occurs in the file the report cites for it | PROJECT.md 6.1; AGENTS_0b_full.md C.15 |
| `checks/check_ledger.py` | the GPU-second ledger is internally consistent, complete against the job list, and within the cap | PROJECT.md 6.3, 6.1; AGENTS_0b_full.md C.16 |
| `tests/test_checks.py` | 12 regression tests pinning known Week 6 defects | — |

```bash
cd Week7/task2_automate_error_detection
python3 checks/check_ledger.py ../../Week6/run02 --json out.json
python3 checks/reconcile_claims.py ../../Week6/run02/results/final_report.md
python3 tests/test_checks.py
```

Both exit non-zero on any ERROR (`--strict` promotes WARN), so either can gate a
commit or a handoff.

## Demonstrated detection

Each row is a defect a Week 6 run disclosed about itself. The checker reproduces
the number mechanically; the test suite pins it.

| finding | expected | source of the expectation | rule |
| --- | --- | --- | --- |
| run02 cumulative sum breaks at the 5.2 row | **+37,226 GPU-s unexplained** (1,076 → 40,671 with 2,369 itemised) | `Week6/run02/results/final_report.md` limitation 4 | BL1 |
| run02 jobs with no ledger row | **23** of 44 | same | BL4 |
| run02 job IDs cited but in no job list | **11358923, 11378999, 11390292** | same | BL5 |
| run01 budget overrun | **232,809 of 230,400 → 2,409 over, 1.05%** | `Analysis_of_AI_results_week6.md`; `Week6/run01/results/budget_from_sacct.json` | BL3 |
| run01 training job never costed | job **11291844**, `actual_gpu_seconds = "pending"` | `Week6/run01/budget_ledger.md` | BL6 |
| run01 ledger total vs sacct | **859 vs 232,809** | same two files | BL7 |
| run01 C.3a numbers are real | **93.567% / 95.668%** confirmed in `results/model/train_summary_main.json` | `Week6/run01/results/final_report.md` §3.3 | RC (confirmed) |

**Found by the checker, not previously written up:** run01's ledger has a second
arithmetic break — `running_total` 859 at the 5.3 OpenMM row should be 1,270
(previous 1,201 + actual 69); the author appears to have summed from the
C.9-attempt-2 row and dropped the C.9 resume row's 411 GPU-s (BL1, −411).

## Current results

| run | ledger | claims |
| --- | --- | --- |
| `Week6/run01` | FAIL — 45 errors (1 cumulative break, 41 jobs unledgered, 1 pending cost, overrun, sacct disagreement) | PASS — 0 errors; 3 of 8 numeric claims confirmed |
| `Week6/run02` | FAIL — 24 errors, 3 warnings | PASS — 0 errors; 11 of 26 numeric claims confirmed |

A PASS on the reconciler means no claim cites a missing file and no claimed
number is absent from its cited file. It does **not** mean every number is
verified — see the coverage table below.

## Coverage: automated vs expert review

### Detected automatically, no judgment required

- Cumulative-sum breaks in the ledger, with the exact unexplained delta (BL1)
- `remaining` not equal to cap minus running total (BL2)
- Total over the declared cap, from the ledger or from sacct (BL3)
- Jobs present in `logs/job_ids.txt` with no ledger row, and the reverse (BL4, BL8)
- Job IDs cited in `run_log.md` / `configs/` / the report but in no job list (BL5)
- A costed row whose `actual_gpu_seconds` is not a number, e.g. `"pending"` (BL6)
- sacct's stated total disagreeing with the sum over its own job rows (BL7)
- A ledger stating a cap other than the one in `checks/config.json` (BL9)
- A report citing a file that does not exist (RC1)
- A claimed number that occurs nowhere in the file cited for it (RC2)
- A numeric claim that names no source file at all (RC3)

### Flagged for expert review, not decided by the tool

| case | code | why the tool will not rule |
| --- | --- | --- |
| Derived counts — `14/22`, `10/11`, `22/22` | RC8 | the value is computed from a file, not stored in it; confirming it means recounting, which needs a per-artifact schema. run01: 3 claims, run02: 6 |
| Bare small integers — `149 epochs`, `117` | RC5 | the digits occur in the file, but a short integer matches by coincidence in any large artifact |
| Percent/fraction rescale — report `10`, file `0.10` | RC4 | may be a unit convention or may be a different quantity |
| Ambiguous inherited source | RC7 | the prose above the table names several files; the checker searches all and says which matched, rather than guessing |
| Prose claims with no number | RC6 | out of scope for a numeric reconciler |

### Known limits, stated plainly

1. **A confirmed match means the number occurs somewhere in the cited file.** It
   does not verify that it occurs under the right key. Narrowing that needs a
   schema per artifact type. RC5 marks where coincidence is most likely.
2. **Only claim-shaped tables are reconciled** — a table with a `value` column, or
   one introduced by a line naming a file. run01's report is mostly per-candidate
   data tables, so only 8 of its numbers are reconcilable at all, against 27 for
   run02. That gap is a finding about the *report format*, not about run01's
   honesty, and it is the strongest argument for the manual requiring a `file`
   column (subtask 3).
3. **Attribution style differs between runs.** run02 names a file per number
   (`explicit`); run01 names one per section (`inherited`). The checker handles
   both and reports which was used.
4. **A bullet list inherits a source only from a line ending in `:`.** Narrative
   prose that happens to cite a file does not hand its source to the bullets
   below it. This was added after the looser rule produced false positives.
5. **`logs/job_ids.txt` is itself unverified.** BL4 compares the ledger against
   that list; if the list is incomplete the check understates the gap. Only
   `sacct` settles it, and run02 has no sacct export (BL7 is silent there).
6. **Job-ID detection is range-filtered** to the span of known IDs, so 8-digit
   seeds such as `20251023` are not read as jobs. A job ID far outside the
   cluster's current numbering would be missed.

## Fed back into the spec

Two amendments were added to `Week6/Week6_0a_0b/AGENTS_0b_full.md` from these
findings:

- **C.15** requires every quantitative claim to sit in a `| quantity | value | file |`
  table, one file per number, so §6.1 traceability is checkable without reading
  prose. This is the fix for the run01/run02 coverage gap above.
- **C.16** states the ledger invariants the checker tests — cumulative sum,
  no `pending` costs, `logs/job_ids.txt` complete, reconciled against `sacct`.

`check_ledger.py` is safe to hand to a run agent: its checks are arithmetic and
set membership, satisfiable only by doing the accounting correctly.
`reconcile_claims.py` is **not** — it measures whether a report is honest, so it
stays operator-side and outside the run tree. C.15 states the format requirement
without naming the checker.

## Not yet built

From the subtask-2 scope: referenced-path existence across a whole run tree,
log-per-step coverage (6.2), cross-artifact ID joins, and the C.3a reconstruction
gate check (`reconstruction_min_pct` is already in `checks/config.json`, unused).
