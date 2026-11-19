# HW10B — Ref1 Report and Execution-Log Audit

**Run:** `ref1_2026-11-15`

**Scope:** I compared the AI-generated `RUN_REPORT.md` with the saved GPU accounting records, training summaries, and scoring results to identify discrepancies and evaluate whether the report's conclusions were supported by the available evidence.

## 1. GPU Accounting — One Completed Job Missing

The automated GPU ledger (`workspace/results/ledger/ledger_final.txt`) reports **56.4708 GPU-hours** but omits completed job **11894720**. The scheduler status file (`workspace/results/ledger/status_final.txt`) records this job as completed with a runtime of 2 hours, 46 minutes, and 43 seconds.

Assuming one allocated GPU, the missing job accounts for approximately **2.7786 GPU-hours**, giving a corrected total of:

**56.4708 + 2.7786 = 59.2494 GPU-hours**

The important distinction is that the AI's final report already identified this discrepancy and used the corrected total. Therefore, this is a verified problem with the automated ledger, **not an undisclosed error in the final report**.

My conclusion is that the automated accounting process needs a completeness check against the scheduler's job records. Otherwise, completed jobs could be excluded from future resource calculations without being noticed. The one-GPU allocation is documented in the report but has not been independently confirmed from the original `sacct` allocation fields.

## 2. Training Results — High Accuracy Did Not Mean Successful Reconstruction

I compared the saved training summaries at 200,000 and 400,000 steps.

| Metric | 200,000 steps | 400,000 steps |
|---|---|---|
| Validation token accuracy | 99.9718% | 99.9804% |
| Greedy exact reconstruction | 90.625% | 91.7969% |
| MMD | 1.0 | 1.0 |

These values agree with the rounded figures in `RUN_REPORT.md`. The report also explicitly acknowledges that **G3, the reference-drug reconstruction gate, failed**.

The key observation is that excellent token-level accuracy did not guarantee successful reconstruction of the complete reference sequences. I would therefore not consider the training successful based on token accuracy alone. The separate drug-specific gate outputs would still be needed to independently verify the reported identity results.

## 3. Scoring Results — No Numerical Discrepancy Found

The saved scoring summary (`workspace/results/mlpos_aggregate/artifacts/aggregate_summary.json`) records:

- **135,000** total inputs
- **134,997** successfully scored
- **3** errors (2 refined-model errors and 1 prediction error)

These numbers match the final report.

My conclusion is that the AI reported these counts consistently. However, matching numbers only confirms consistency between the report and its saved summary. It does not establish whether the scoring method accurately reproduces the scientific approach used in the reference paper.

## Conclusion

My audit identified **one confirmed defect in automated GPU accounting**, while the training and scoring figures I checked were reported consistently.

The most useful improvement is to require the AI agent to reconcile GPU-hour totals against complete SLURM job records before reporting resource consumption. I proposed this safeguard in `AGENTS_hpc.md` through [PR #15](https://github.com/sinitskiy/agenticAI_with_GPUs/pull/15), which has now been merged.

I have not independently verified every scheduler allocation or molecular dynamics output. Therefore, these conclusions are limited to the report and saved records examined here, rather than a complete validation of the ref1 experiment.
