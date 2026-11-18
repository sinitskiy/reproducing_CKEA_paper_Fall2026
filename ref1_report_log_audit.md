# HW10B — ref1 report and execution-log audit (draft)

**Run:** `ref1_2026-11-15`  
**Scope:** Cross-checking the AI-generated `RUN_REPORT.md` against the saved GPU ledger, SLURM job-status snapshot, training summaries, and scoring aggregate. This is a report-and-log audit, not a structural or MD trajectory review.

## Finding 1 — Automated GPU ledger omits a completed GPU job (verified)

**Evidence**
- `workspace/results/ledger/ledger_final.txt` reports **56.4708 GPU-hours across 234 runs** and contains no row for job **11894720**.
- `workspace/results/ledger/status_final.txt` records `11894720|md_P2N_3__5GGS|COMPLETED|02:46:43|d4052`.
- The elapsed time is **2.7786 hours**. At one allocated GPU, that is approximately **2.7786 GPU-hours**.
- Reconciliation: **56.4708 + 2.7786 = 59.2494 GPU-hours**.
- `workspace/RUN_REPORT.md`, **Budget and compute** and **Scheduler and bookkeeping**, already identifies the omitted job and reports the corrected **59.2494 GPU-hours**.

**Assessment:** Confirmed defect in the automated connector ledger; **not an uncorrected error in the final AI report**. The available final status establishes elapsed runtime and completion, while the one-GPU allocation is documented in the report; direct `sacct` allocation fields would provide an additional independent confirmation.

**Suggested general/HPC instruction change (only if not already present):** Before finalizing resource totals, reconcile the connector ledger against scheduler job IDs and elapsed times; include concurrent submissions, retries, failures and cancellations; explicitly report omitted jobs and corrected totals. Check existing `AGENTS_hpc.md` and `AGENTS_general.md` to avoid duplicating existing instructions.

## Cross-check 2 — Training gate failure is correctly disclosed (verified report consistency, not a new error)

- `workspace/results/train_ckea/artifacts/train_summary.json`: 200,000 steps; validation token accuracy **0.999718**; greedy exact reconstruction **0.90625**; MMD **1.0**.
- `workspace/results/train_ckea/artifacts_400k/train_summary.json`: 400,000 steps; validation token accuracy **0.999804**; greedy exact reconstruction **0.917969**; MMD **1.0**.
- `workspace/RUN_REPORT.md` reports rounded values consistent with both saved summaries and explicitly states that **G3 (exact reconstruction of both reference drugs) failed**.

**Assessment:** The report does not conceal the gate failure. The two saved training summaries corroborate its token-accuracy, greedy-reconstruction and MMD values. The drug-specific identity numbers require the separate gate-evaluation outputs for independent verification.

## Cross-check 3 — Scoring counts match saved aggregate (verified report consistency, not a new error)

- `workspace/results/mlpos_aggregate/artifacts/aggregate_summary.json`: **135,000 inputs; 134,997 successfully scored; 3 error rows** (2 refined-model errors, 1 prediction error).
- `workspace/RUN_REPORT.md` reports the same counts.

**Assessment:** No numerical discrepancy found in these counts. Whether the substitute score reproduces the original reference-paper method is a separate scientific-validation question and outside this narrow audit.

## Remaining checks before final submission

1. Inspect the original `jobs.jsonl` / scheduler `sacct` records, if available, to independently confirm the missing job's GPU allocation and diagnose why it was omitted.
2. Compare report claims about final outputs and completed MD chunks with retained per-job logs and output manifests; do not claim verification based only on the report.
3. Review the current agent instruction files before proposing any PR; do not add duplicate or project-specific language to general instructions.
4. Keep the final audit scoped to report/log evidence, separate from teammates' paper-comparison and trajectory analyses.

**Status:** Evidence-based draft; further log review required before claiming a comprehensive audit.
