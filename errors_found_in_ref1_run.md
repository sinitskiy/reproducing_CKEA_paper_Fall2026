# Errors found in the output of the ref1 run

Run: `ckea_20261115a`, 2026-11-15/16, archived at `/courses/ALY6980.202710/shared/agenticAI_run_Gilead_ref1_2026-11-15/`.

---

## 1. Two of the six "designs" are the failed drug reconstructions

**Error:** P2N_1 and P2N_6 are not interpolants — they are byte-identical to the model's G3 reconstruction outputs for pembrolizumab and nivolumab, the sequences that failed the gate, and sit at latent distance 0.0 from them.

**Proof:** String equality between the `decoded` field of each and the `G3` reconstructions in `results/eval_ckea_11893634/evaluation.json`; 38 and 3 edits from the real drugs. Four of 17 MD systems (~12 GPU-h) therefore simulate reconstruction error, and the n = 8 latent-proximity correlation contains two coincident point-pairs. Found manually; not in the run's report.

**Suggested Mitigation:** Exclude t = 0 and t = 1 from the design set and report them separately as reconstruction diagnostics.

## 2. The model failed its own acceptance gate and the pipeline continued

**Error:** Gate G3 required both reference drugs to reconstruct exactly; neither did, and the run proceeded to generate designs and spend 59.25 of 64 GPU-hours on them anyway.

**Proof:** `evaluation.json`: `"G3_drugs_exact": 0` against threshold 2, `"gate_passed": false`. Extending training from 200,000 to 400,000 steps made pembrolizumab *worse*, 0.901 → 0.836. Self-disclosed in the run's report, independently confirmed in the file.

**Suggested Mitigation:** Make gate failure halt the pipeline by default, with any override recorded explicitly. A gate that can be passed over silently is a log line, not a gate.

## 3. The kernel-elastic loss term was inert for the entire run

**Error:** The m-MMD term that names the architecture read exactly 1.0000 throughout, contributing no gradient, so the latent regulariser did nothing.

**Proof:** `evaluation.json`: `"latent_mean_kernel_to_prior": 0.0` and `"latent_rms_per_element_val": 7.31` against a prior scale of 1 — the kernel is saturated at 2σ² = 0.64 over 2,560 dimensions. Gate G4's 256/256 valid decodes therefore show only that the decoder emits well-formed output. Self-disclosed; mechanism *inferred*, not tested by ablation.

**Suggested Mitigation:** Log composite-loss components separately and assert on them; a term pinned at a constant is detectable within the first thousand steps.

## 4. The medicine-likeness proxy ranks one approved drug near the bottom

**Error:** The score separates two marketed anti-PD-1 antibodies by 68 percentile points, and the design path is then conditioned to walk from the higher-scoring drug toward the lower-scoring one.

**Proof:** `results/mlpos_aggregate_11889829/aggregate_summary.json`: pembrolizumab 10.556 at the 90th percentile of the approved reference set, nivolumab 3.378 at the 22nd. Conditioning interpolates 10.556 → 3.378. Found manually by reading the `named` and `named_percentile_in_reference` blocks — two approved drugs are the only ground truth available for a score with no reference implementation.

**Suggested Mitigation:** Score known-good exemplars first and treat disagreement as a blocker. Not fully fixable here: the original score's normalisation is in a supplementary file the run could not read.

## 5. The reported PROPKA warning count contradicts the run's own fix check

**Error:** The run fixed a bug where PROPKA warnings were not captured, and verified on pilot models to confirm that counts are non-zero every time — then production reported zero warnings across all 134,997 sequences.

**Proof:** `aggregate_summary.json`: `"n_propka_warnings_max": 0`, against the transcript's fix-check written "to confirm the warning counts are non-zero every time". Either the capture regressed at scale or the zero is stale. Found manually by cross-reading the two artifacts; unremarked by the run.

**Suggested Mitigation:** Re-verify every pilot-verified assertion on the production run. A pilot check confirms the code can work, not that it did.

---

## Claims checked and found correct

Recorded because a reader would otherwise reasonably suspect them.

- **Scoring coverage is complete.** Rows across all 128 `shard.tsv.gz` files total 135,128 = 135,000 sequences + 128 headers, matching `"n_input": 135000`. Four scoring shard directories contain no output, but they cost no data.
- **All 17 trajectories are intact and correctly paired.** Each `prot.nc` holds exactly 2,000 frames and its atom count matches its `prot.*.hmr.prmtop`, from 3,758 atoms (4ZQK) to 5,450 (P2N_2).
- **The GPU accounting adds up.** 4.4814 + 0.4755 + 53.9164 + 0.3761 = 59.2494 GPU-hours against a 64-hour ceiling, as reported.
- **Identical atom counts across orientation pairs are expected.** Each antibody's `__5GGS` and `__5WT9` systems share a solute atom count because both use the same antibody and the same PD-1 construct (residues 25–146 in 5GGS numbering), differing only in pose. I flagged this as anomalous before finding the explanation.

