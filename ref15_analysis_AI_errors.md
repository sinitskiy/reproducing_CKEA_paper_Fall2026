# Errors in the final answers of the ref1.5 run

Method: every number, count and file reference in `RUN_REPORT.md` sections 5-8 recomputed from `results/aggregate_final_results_summary.json`, `results/ckea_v2/training_summary.md` and the report's own tables. Mid-run errors the AI fixed itself are excluded; so are biological issues with the sequences (subtask 3).

Most of the report passes. The statistics, ledger sums, edit counts and loss decomposition all reproduce exactly. Six items do not.

**Affecting a conclusion**

1. **The noise yardstick comes from a different window than the results it judges.** Every "resolved / not resolved" call in 7.3-7.4 uses a floor of 0.03 / 0.125 measured over an **8 ns** window (7.5), applied to **20 ns** numbers. The report's own 7.5 table shows window length alone moves S on the same trajectory by up to 0.096 (nivolumab/5WT9: 0.253 at 8 ns, 0.349 at 20 ns). So 0.03 is not a defensible floor here, and the headline "the native-pose difference is about nine times the seed-to-seed difference" becomes about 2.7x against 0.096. The direction survives, the margin does not. 6.4 notes the floor is from an 8 ns window but never quantifies the effect.

2. **The augmentation effect is confounded with 10 more epochs of training.** Table 5.2 lists it under "other values considered", effect "baseline stalled at 0.733 (epoch 20); with augmentation 0.892 (epoch 30)". These are one run before and after the data changed at epoch 27, not two runs. Over the same interval validation identity went 0.968 -> 0.973, exact match 0.281 -> 0.375 and nivolumab 0.964 -> 0.986 — ordinary continued training. 12.4 admits there was no ablation; 5.2 still reads as a measured comparison.

**Reporting defects**

3. **Section 9 contradicts section 8 on what a cancellation costs.** Root cause 6 says cancelled jobs held the GPU "84-331 s". The ledger in section 8 lists four, the largest **600 s** (job 12118477: 6,605 s row vs 7,205 s on its steps). The range was copied from `notes/05`, written when only three cancellations existed, and never updated — so the line a reader takes away understates the worst case twofold.

4. **The wasted-GPU-hours figure omits that same 600 s.** Section 8 gives 0.99 GPU-h (3.6 %) as time "that produced nothing that is used". It counts the post-cancellation holds of the pilot, probes and MD tests, but for job 12118477 counts only the two redone epochs. Including its hold: 1.15 GPU-h, 4.2 %.

5. **The aggregate results table drops the PD-1/PD-L1 reference.** `results/aggregate_final_results_tables.md` has 14 rows and lists only P2N_3 as missing. 4ZQK is in neither, though its data are in the JSON under `reference_4ZQK` and section 7.2 prints them (S = 0.584) — the value the claim "as sharp as the PD-1/PD-L1 reference" rests on.

6. **D9 uses a 15-system factor for a 17-system scope.** It says "400 ns x 17 systems is ~11x beyond the ceiling". Section 6.3 derives 10-11x from the 15 systems built. For 17 the same arithmetic gives 11.4-12.6x.

Items 1-2 touch a conclusion; 3-6 are reporting. Nothing else in sections 5-8 failed the recomputation.

## AgentDebugX analysis of ref1.5 — Devanshu Chauhan

**Method:** AgentDebugX 0.5.2 was applied offline in heuristic mode to the converted Claude session of the November 24 ref1.5 run. The trajectory contained 348 events. The diagnosis returned 90 findings: 67 format errors, 8 premature-stop signals, 8 tool execution errors and 7 inefficient-planning signals. These were cross-checked against the session's final report excerpts rather than treated as confirmed errors.

### Additional reporting defect

**7. Section 7.5 incorrectly describes the duration of the analysis blocks.** The table explicitly reports four blocks of 2 ns for the 8 ns comparison window, but the paragraph immediately below refers to the lowest 5 ns block. This inconsistency remains in the report excerpt at trajectory step 336, flagged by AgentDebugX. The correct duration in this comparison is 2 ns. This is a reporting defect affecting the interpretation of within-trajectory variability, rather than the calculated sharpness values themselves.

### Overlap with existing findings

**Item 5 — Missing PD-1/PD-L1 reference in the aggregate table.** The flagged aggregation code at step 275 stores the 4ZQK reference separately from the antibody-system rows. Step 282 confirms that the resulting JSON contains a separate `reference_4ZQK` field. This supports the mechanism behind Khushi's fifth finding. It is not counted as an additional error or an independently detected semantic error.

### Excluded findings

- Step 67: JSON parsing failed because three training-log lines contained NUL bytes. The summarisation script was corrected, and the missing records were disclosed.
- Step 284: Missing analysis files were subsequently retrieved, with the complete antibody-system output printed at step 290.
- Step 292: A missing NumPy dependency was resolved by rewriting the calculation without NumPy. Results were produced at step 294.
- Step 306: A missing dictionary key was handled, and the corrected output appeared at step 308.
- Background execution timeouts and repeated job-status checks did not establish errors in the final answers.

**Conclusion:** Manual examination of AgentDebugX-flagged events identified one additional reporting inconsistency and supporting evidence for one previously reported defect. The heuristic tool did not produce verified incorrect-content quotations. Biological and sequence-related issues were excluded. Verification was limited to the available session transcript and report excerpts, not the complete Explorer run directory.
