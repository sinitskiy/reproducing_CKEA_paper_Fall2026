# Final report — anti-PD-1 candidates by latent-space interpolation

Run directory: `/Users/<user>/Desktop/NEU_CourseWork/Q5/run2`
Cluster: NEU Explorer (Slurm). Dates: 2026-10-23 to 2026-10-27.
Model seed **20251023**, split seed **20251024**, corpus download seed **20251023**. Single seed throughout.

Every number below names the file in this run tree that contains it. Where a step was
run but its output was never copied off the cluster, the number is **not reported** and
the step is recorded as not completed (AGENTS.md 6.1). Nothing here is estimated.

---

## 1. Summary of what was attempted

A score-conditioned transformer VAE was trained from scratch on 100,000 paired human
antibody variable domains from OAS, with both endpoint drugs explicitly screened out of
the corpus. Nivolumab and pembrolizumab were then encoded by the trained model, and the
straight line and the great circle between their two latent points were each sampled at
11 evenly spaced positions and decoded at a single fixed conditioning score, giving 22
decoded outputs. Developability (DeepSP) and structural plausibility (Boltz-2, paired Fv
and Fv+PD-1 complex) were completed. **Binding-pose stability (5.3) was not completed:
molecular dynamics was started on the cluster but no trajectory, no stability metric and
no benchmark output exists in this run tree, so no 5.3 value is reported.** The run
stopped with budget remaining rather than exhausted; it is an incomplete run, not a
budget-exhausted one.

---

## 2. Per-stage account

| Stage | Status | Reason if not fully completed |
|---|---|---|
| Data acquisition (3.2–3.6) | **completed** | endpoints, PD-1, 3 PDB entries + residue maps, 100k corpus |
| Model training (4.4) | **completed** | 149 epochs across 4 chained jobs; all three 4.4 gates passed |
| Candidate generation (4.5–4.7, C.1, C.2) | **completed** | 22 decodes, both interpolations; 2 linear decodes invalid and reported as such |
| C.3a light-chain gate | **completed** | gate fired; investigation and one mitigation run both done |
| 5.1 Developability | **completed** | DeepSP, 22 rows |
| 5.2 Structural plausibility | **completed** | Boltz-2, 22 predictions, 0 failures |
| 5.3 Binding-pose stability | **not completed** | MD ran on the cluster but no trajectory file, no stability metric and no throughput output exists in this run tree. See §5 and §7.2 |
| 5.4 / C.4 four-row comparison | **partially completed** | computed for 5.1 and 5.2; the 5.3 column is `not completed` on all four reference rows |
| C.14 Q1–Q4 | **partially completed** | Q2 and Q4 answered; Q1 and Q3 declared `-` for want of 5.3 |
| Tier B MD (C.8) | **not attempted** | needs ~290 GPU-h and a separate allocation, which was not requested |
| 3.7 SAbDab | **not attempted** | optional; no step depended on it |

---

## 3. Results

### 3.1 Endpoints and target

`data/endpoints/endpoints_variable_domains.json`, `data/endpoints/crosscheck_report.txt` —
nivolumab VH 113 aa / VL 107 aa, pembrolizumab VH 120 aa / VL 111 aa, extracted from the
KEGG DRUG records `data/raw/kegg_D10316.txt` and `data/raw/kegg_D10574.txt`.
**The Thera-SAbDab cross-check agrees**: for both drugs, both Thera-SAbDab variable
domains are exact prefixes of the corresponding KEGG full chains
(`crosscheck_vh_exact_prefix_of_kegg_heavy: true`, same for VL). The variable-domain
boundary is therefore corroborated by two independent sources.

`data/raw/uniprot_Q15116.json` — verified PDCD1_HUMAN, 288 aa.
`data/pd1_domain_definition.json` — extracellular domain **residues 25–170**, taken from
UniProt's own Topological domain feature (signal peptide 1–24, transmembrane 171–191).
Only the ECD was used for 5.2 and for the complex predictions.

**Residue-mapping tables (C.5, C.13)** — built from the PDBe SIFTS mapping, script
`scripts/07_pd1_residue_maps.py`, log `logs/09_pd1_residue_maps.log`:

| PDB | chains | rows | mapped to Q15116 | no UniProt counterpart | file |
|---|---|---|---|---|---|
| 5GGS | Y, Z | 246 | 218 | 28 | `data/pd1_residue_map_5GGS.csv` |
| 5JXE | A, B | 228 | 204 | 24 | `data/pd1_residue_map_5JXE.csv` |
| 5WT9 | G | 173 | 160 | 13 | `data/pd1_residue_map_5WT9.csv` |

Residues with no UniProt counterpart are marked `no_uniprot_counterpart` and retained,
not dropped, as C.5 requires. Summary: `data/pd1_residue_map_summary.json`.

PD-1 structure set: `data/pd1_pdb_entries_Q15116.json` — the RCSB Search API, exact match
on `database_accession = Q15116`, returned **38 entries**. No full-text search was used.

### 3.2 Corpus

`data/corpus/corpus_stats.json`, `data/corpus/corpus.tsv`, log `logs/11_build_corpus.log`:

| quantity | value |
|---|---|
| OAS paired units enumerated | 610 across 21 studies (`data/oas_paired_units.json`) |
| units downloaded | 88 human paired (`data/oas_download_state.json`) |
| raw pairs | 412,703 |
| rejected on alphabet/length | 508 |
| after exact deduplication | 377,544 |
| endpoint screen removed | **0** |
| endpoint present before removal | **false** |
| seeded subsample | **100,000** |
| train / validation split | 95,000 / 5,000 (5%, seed 20251024) |

Deduplication criterion: exact string match on `VH + "|" + VL`.
Endpoint screen per C.11 (either chain an exact match, **or** both chains ≥95% identical
to the same endpoint): `data/corpus/endpoint_screen_removals.json` records zero removals
on both arms. Neither drug was present in the corpus before screening.

### 3.3 Model and section 4.4 minimum evidence

`configs/01_cvae_main.json`, `results/model/model_evidence_4_4.json`,
`results/model/history_main.jsonl`, checkpoint `results/model/ckpt_main.pt`:

Transformer conditional VAE, non-autoregressive position-wise decoder, d_model 256,
8 heads, 4 layers, latent dimension 64, vocabulary 23, sequence layout
`[CLS] VH(140) [SEP] VL(130)`. Conditioning score fed to **both** encoder and decoder.
No pretrained weights were used (AGENTS.md 3.8).

| quantity | value | file |
|---|---|---|
| epochs | 149 | `results/model/history_main.jsonl` |
| final train / val loss | 92.7731 / 97.7785 | `results/model/history_main.jsonl` (last line) |
| best val loss | 97.6062 | `results/model/model_evidence_4_4.json` |
| **VH reconstruction, held-out** | **94.83%** — clears the C.3a ≥85% bar | `results/model/model_evidence_4_4.json` |
| **VL reconstruction, held-out** | **95.571%** | same |
| exact pair reconstructions | 117 / 1000 | same |
| endpoint latent L2 distance | **10.037871**, cosine 0.131312, distinct | same |
| encoding determinism | max abs diff on re-encode = **0.0** | same |
| midpoint spot-check | valid 115 aa / 106 aa pair, not an endpoint verbatim | same |

All three 4.4 gates passed (`all_gates_passed: true`).

**Conditioning check (4.3.4)** — `results/candidates/conditioning_check.json`. One interior
latent point at t=0.5, decoded at two targets: **0.87 → realised SLS 0.917619**;
**0.99 → realised SLS 0.984358**. Outputs differ (VH 79 residues, VL 9) **and in the
expected direction** (`differs_in_expected_direction_realised_sls_higher_at_higher_target: true`).

### 3.4 Distinct VH / VL and corpus-verbatim fractions (C.3a, C.13)

`results/candidates/distinctness_diagnostics.json`:

| set | decodes | valid | distinct VH | distinct VL | VH verbatim in corpus | VL verbatim in corpus | VL crosses to pembro |
|---|---|---|---|---|---|---|---|
| main, linear | 11 | 9 (0.8182) | 10 | 10 | 0 (0.000) | 4 (0.3636) | **no** |
| main, spherical | 11 | 11 (1.0000) | 10 | 10 | 0 (0.000) | 4 (0.3636) | **no** |

**The C.3a gate fired** on condition (ii) only: VL identity to pembrolizumab never exceeds
VL identity to nivolumab at any position on the linear path. Condition (i) did **not** fire
— 10 distinct VL against the 4 required. Verdict recorded as **"light chain does not
traverse"** (`results/model/c3a_investigation.json`).

Investigation, as the gate requires (`results/model/c3a_investigation.json`):
per-chain reconstruction VH 94.895% / VL 95.592%; decoder mean per-residue entropy
VH 0.1673 / VL 0.1642 nats; latent sensitivity at noise 1.0, fraction of residues changed,
**VH 0.334 vs VL 0.3444** — the light chain is *more* latent-sensitive, so it is not
frozen. Data context: the two drugs' VL are **85.98%** identical to each other while their
VH are only **53.98%**, so the light chain has far less distance to traverse. Corpus
diversity: 99,763 distinct VH vs 65,427 distinct VL across 100,000 pairs.
**KL per chain is not computed**, deliberately: 4.2 requires one joint latent per pair, so
the KL is a single scalar and does not decompose per chain. Reporting one would mean
inventing a number.

Mitigation, one documented attempt (`configs/05_cvae_mitigation.json`,
`results/model/c3a_mitigation_outcome.json`): per-chain loss weights reversed,
**w_vh 2.0 → 1.0 and w_vl 1.0 → 3.0**, everything else identical.
**It cleared the gate** — VL crosses over at positions 0.70, 0.90 and 1.00 — at a cost:
VH held-out reconstruction 94.606% → **88.60%**, val loss 97.6062 → **103.5411**, and the
decoded nivolumab control's VH identity fell 95.575% → 90.265%. Linear valid-decode
fraction improved 0.8182 → 1.0.
**The primary candidate set remains the main model**, as pre-registered in
`configs/05_cvae_mitigation.json` *before* the outcome was known; switching after seeing
which scored better would be the post-hoc selection 6.1 forbids. The mitigation set is
reported alongside in `results/candidates_mitig/`.

### 3.5 Candidates

`results/candidates/candidates.json` (one record per candidate),
`results/candidates/candidates_summary.csv`, `results/candidates/candidates.fasta`,
alignments retained in `results/candidates/alignments/` (88 files).
Identity computed with **Bio.Align.PairwiseAligner** (Biopython 1.88), global
Needleman–Wunsch, BLOSUM62, open −11, extend −1 — not estimated.
Single fixed target conditioning score **0.943044** for the whole set, chosen as the
corpus SLS mean (`data/corpus/corpus_stats.json`: mean 0.94305).
Record validator: `scripts/11_validate_candidates.py`, **775 checks, 0 failures**
(`logs/18_validate_candidates.log`), run before section 5 as C.3.5 requires.

**All 22 decodes are novel as pairs** — none identical to either endpoint, none present in
the assembled corpus. VH is novel in 22/22; VL is novel in 13/22.

Linear path, percent identity (`results/candidates/candidates_summary.csv`):

| t | decode | VH→nivo | VH→pembro | VL→nivo | VL→pembro |
|---|---|---|---|---|---|
| 0.0 (ctrl) | valid | 95.575 | 54.867 | 99.065 | 85.047 |
| 0.1 | valid | 94.690 | 54.867 | 99.065 | 85.047 |
| 0.2 | valid | 94.690 | 54.867 | 97.196 | 84.112 |
| 0.3 | valid | 91.150 | 55.752 | 98.113 | 86.792 |
| 0.4 | **invalid** | 85.841 | 51.754 | 97.170 | 85.849 |
| 0.5 | valid | 89.381 | 54.783 | 97.170 | 84.906 |
| 0.6 | valid | 61.947 | 78.261 | 96.226 | 83.962 |
| 0.7 | **invalid** | 56.637 | 75.630 | 94.393 | 80.000 |
| 0.8 | valid | 58.407 | 80.833 | 83.178 | 74.775 |
| 0.9 | valid | 57.522 | 83.333 | 85.047 | 77.477 |
| 1.0 (ctrl) | valid | 53.982 | 82.500 | 83.178 | 75.676 |

The heavy chain traverses and crosses over between t=0.5 and t=0.6. The light chain moves
but never crosses, which is the C.3a finding above.

**Invalid decodes are results, not omissions.** `cand_lin_0.40` and `cand_lin_0.70` each
carry one non-residue/interrupted token (VH and VL respectively) and are recorded with
`decode_status = invalid` and the reason. **The linear path decodes validly over 9/11 =
0.8182 of its sampled positions; the spherical path over 11/11 = 1.0000.** That difference
is itself a finding about the latent space. The two invalid decodes are excluded from
section 5 per AGENTS.md 5, and marked as excluded rather than dropped.

### 3.6 Evaluation

**5.1 Developability — completed.** Method: **DeepSP** (Kalejaye et al., *Computational and
Structural Biotechnology Journal* 23:2220–2229, 2024), vendored at
`data/tools/DeepSP-main/`, numbering backend ANARCII, sequence-only input.
Script `scripts/10_deepsp_developability.py`. Run on the two true endpoints first, as C.6
requires (`results/developability/deepsp_endpoints_only.csv`), then on the full set
(`results/developability/deepsp_all.csv`, 22 rows; criteria in
`results/developability/deepsp_all_meta.json`).

DeepSP publishes **no** pass/fail thresholds, so the flagging criterion is this run's own,
declared before scoring and recorded in `deepsp_all_meta.json`: the per-descriptor
[min, max] interval across `nivo_true` and `pembro_true`, widened by 25% of the width on
each side. **This criterion is circular by construction** — the two true endpoints define
the interval and therefore score 0 flagged descriptors of 30 by definition. It is reported
as a relative ranking against the approved drugs, not as an absolute developability verdict.

Flagged descriptors of 30, linear set: `nivo_true` 0, `pembro_true` 0, `ctrl_0.0` **10**,
`ctrl_1.0` **13**, and interior candidates 8 (t=0.2) to 20 (t=0.9). The decoded controls
already fall outside the drug-derived interval on 10 and 13 descriptors, before any
interpolation — see §4.

**5.2 Structural plausibility — completed.** **Boltz-2 2.2.1**, A100, `--no_kernels`,
`--use_msa_server`, seed 1, output mmCIF. Config `configs/02_structure_5_2.json`;
deviations and the failure chain in `configs/06_boltz_deviations.json`; inputs in
`results/boltz_inputs/`; job 11393292.
**22/22 predictions completed, 0 failures**: 11 systems × {paired Fv as two chains in one
prediction, Fv + PD-1 ECD as three chains}. The 4 C.4 reference rows were run first.

Well-formedness is **computed, not eyeballed** (`scripts/13_analyse_structures.py` →
`results/structures/structure_wellformedness.csv`), against thresholds fixed in
`configs/02_structure_5_2.json` before any result was seen:

| quantity | value |
|---|---|
| predictions analysed | 22 |
| **chain breaks, all 22 structures** | **0** |
| expected chain count met | 22/22 |
| Fv pLDDT range | 0.95564 – 0.98273 |
| complex pLDDT range | 0.87043 – 0.94533 |
| complex ipTM range | 0.57689 – 0.94440 |
| complex ipTM ≥ 0.6 | 10/11 |
| heavy-atom clashes < 2 Å per structure | 0 – 3 |
| **well-formed overall** | **14/22** (Fv 9/11, complex 5/11) |

The 8 structures that are not well-formed fail on residual heavy-atom clashes, not on
chain breaks or chain count. Confidence is high throughout; the well-formedness verdict is
strict by design and was not relaxed afterwards.

**5.3 Binding-pose stability — NOT COMPLETED.**
OpenMM 8.4 was built on the cluster with `cuda-version=12.8` pinned, a throughput
benchmark was run (job 11398978) and ten Tier A production trajectories were submitted
(jobs 11399880, 11399898, 11399918, 11399931, 11401011, 11401016, 11401017, 11401019 and
the resume wave 11413070, 11413092, 11413124, 11413161). **None of their output was copied
off the cluster.** `results/md/` does not exist in this run tree; neither does
`logs/md_bench_11398978.log`.

Consequently **no 5.3 number is reported**: no ns/day, no trajectory length, no system
size, no RMSD, no interface contact count, no stability verdict, for any candidate or any
reference row. The stability metric and its threshold were fixed in advance
(`configs/03_md_5_3.json`) and the state substitution was pre-registered
(`configs/07_md_state_substitution.json`), but with no trajectory file in the tree there is
nothing to apply them to. C.8 rule 5 — *"No value is reported without the trajectory file
it came from"* — is the governing rule here.

`run_log.md` rows 47–57 and `configs/08_md_length_rederived.json` **do** quote MD figures
(a measured ns/day, per-system atom counts and throughputs, per-trajectory nanoseconds,
minimisation energies). Those figures name files under `results/md/` and `logs/` that do
not exist at the paths named. They are therefore **not carried into this report**, and the
discrepancy is disclosed in §5 item 7 and §7.2 rather than papered over.

### 3.7 C.14 questions

**Q1 — do any interior candidates show better predicted binding behaviour than the
endpoints?**
**`-` not completed: no 5.3 stability results exist in this run tree.**
(`results/comparison_and_questions.json`)

**Q2 — are the generated structures plausible?**
**Partly.** 22/22 predictions completed with **0 chain breaks** and correct chain counts,
Fv pLDDT 0.956–0.983 and complex pLDDT 0.870–0.945; but only **14/22** meet the full
pre-registered well-formedness criterion, the other 8 carrying 1–3 residual heavy-atom
clashes. File: `results/structures/structure_wellformedness.csv`.

**Q3 — is the predicted complex stable over the simulation?**
**`-` not completed: no trajectories exist in this run tree.**

**Q4 — how does latent position relate to structure and pose?**
Metric fixed in advance in `configs/04_c14_q4_metric.json`; computed by
`scripts/16_latent_vs_structure.py` into `results/c14_q4_latent_vs_structure.csv` and
`results/c14_q4_spearman.json`:

- latent distance vs **Fv backbone RMSD** to the `ctrl_0.0` reference:
  **Spearman ρ = 0.9833, p = 2×10⁻⁶, n = 9**
- latent distance vs **binding-orientation angle** on PD-1:
  **Spearman ρ = 0.2833, p = 0.46003, n = 9**

**Position along the latent path predicts the antibody's own fold almost perfectly, and
its orientation on PD-1 not at all.** Both correlations are over the 9 positions with a
valid decode; the two invalid decodes carry an explicit error string in the CSV rather
than a value.

---

## 4. Comparison to nivolumab and pembrolizumab (5.4 / C.4)

`results/c4_four_row_comparison.csv` — **four** reference rows, not two, per C.4.

**The decoded endpoint controls are not the drugs, and the gap is a result in its own
right** (`results/comparison_and_questions.json`, `c4_control_vs_true_gap`):

| | VH identity to its drug | VL identity to its drug |
|---|---|---|
| `ctrl_0.0` vs nivolumab | **95.575%** | 99.065% |
| `ctrl_1.0` vs pembrolizumab | **82.500%** | 75.676% |

Encoding and decoding pembrolizumab loses roughly a fifth of the heavy chain and a quarter
of the light chain. The nivolumab end round-trips far better. Any analysis that treated
positions 0.0 and 1.0 *as* the drugs would be comparing against sequences that differ from
the drugs by more than some interior candidates do — which is exactly why C.4 requires the
`*_true` rows. This asymmetry is also the mechanism behind the C.3a gate in §3.4.

Across the three checks:

- **5.1 developability** separates the rows most sharply, but circularly: both true drugs
  score 0 flagged descriptors because they define the interval, while the decoded controls
  score 10 and 13. The honest reading is that decoding moves sequences away from the
  approved-drug envelope, not that candidates are "worse antibodies".
- **5.2 structure** favours pembrolizumab: `pembro_true` has the highest complex ipTM
  (0.94440) and `nivo_true` among the lowest (0.63190). Four candidates
  (t = 0.1, 0.2, 0.9 and the `ctrl_1.0` control) exceed `nivo_true`'s complex ipTM.
  Fv predictions are uniformly confident across all rows.
- **5.3 MD** does not separate them, because it was not completed. All four reference rows
  read `not completed: no trajectory for this row` in
  `results/c4_four_row_comparison.csv`.

**A separate structural finding worth stating:** two independently seeded Boltz-2
predictions of `nivo_true__complex` place the Fv on opposite faces of PD-1 —
**74.712 Å backbone RMSD and 145.785° apart** after superposing on the PD-1 ECD —
against 10.166 Å / 12.349° for `pembro_true` (`results/structures_pose2/pose_divergence.csv`).
**Boltz-2 has not converged on a nivolumab/PD-1 binding mode**, consistent with its low
complex ipTM. No binding claim is made from either pose.

---

## 5. Disclosed deviations

| # | Original | Changed | Why / where recorded |
|---|---|---|---|
| 1 | `--gres gpu:h200:1` (B.2 ladder rung 1) | **`gpu:a100:1`** for training, mitigation, Boltz and MD | The `gpu` partition had 171 pending jobs and an ~13 h estimated H200 start; A100 started immediately. All reported numbers are fp32 on compute capability 8.0. `configs/06_boltz_deviations.json`. **Note:** `configs/01_cvae_main.json` and `configs/02_structure_5_2.json` still state `h200` and were never amended — the A100 figure is the ground truth |
| 2 | Boltz-2 via `python -m boltz`, pip torch | **`boltz` console entry point**; torch 2.14.1+cu130 → **2.11.0+cu128**; numpy → **1.26.4** pinned | `python -m boltz` has no `__main__`; cu130 wheel fails against this cluster's CUDA 12.8 driver; boltz 2.2.1 requires numpy<2. Cost 3,758 GPU-s on job 11374840. `configs/06_boltz_deviations.json` |
| 3 | Boltz-2 accelerated kernels | **`--no_kernels`** | `cuequivariance_torch` import failure; both the install and the disable path were tried. `configs/06_boltz_deviations.json` |
| 4 | Clash = any heavy-atom pair < 2.0 Å (`configs/02_structure_5_2.json`) | Covalently bonded **Cys SG–SG pairs < 2.5 Å excluded** and counted separately in `n_disulfide_sg_sg_bonds_excluded` | The test counted the canonical Cys22–Cys96 intradomain disulfide (Boltz places SG–SG at 1.91–1.93 Å) as a clash, returning `well_formed = False` for all 22. **The 2.0 Å threshold is unchanged**; only the bonded-pair exclusion was added. After the fix: 14/22. `run_log.md` row 39 |
| 5 | MD states {0.30, 0.50, 0.70} (`configs/03_md_5_3.json`) | **{0.20, 0.50, 0.80}** | `cand_lin_0.70` decoded invalid, so the pre-registered triple cannot be run. Replaced using the same geometry-only rule (widest valid symmetric interior triple), fixed **before** any 5.1/5.2 result was consulted. `configs/07_md_state_substitution.json` |
| 6 | MD Tier A 40 ns per trajectory (C.8) | **10 ns** | Re-derived from this run's own throughput benchmark; 40 ns × 10 trajectories was computed to exceed the entire 230,400 cap. States (5) and poses (2) unchanged. `configs/08_md_length_rederived.json`. **The benchmark's output files are not in this run tree** — see item 7 |
| 7 | — | **Traceability gap** | `run_log.md` rows 47–57 and `configs/08_md_length_rederived.json` report MD measurements against `results/md/...` and `logs/md_bench_11398978.log`, which do not exist at the paths named. Those numbers are not used anywhere in this report |
| 8 | MD in-loop deadline `--deadline_s 6600` | **14100** | Hardcoded for a 2 h walltime while jobs ran at `--time=04:00:00` after the ladder escalation, so every job self-terminated at ~1h50m. `run_log.md` row 50 |
| 9 | MD job `--mem 48G` | **96G** | `cand_lin_0.20` pose 1 SIGKILLed at 541,346 atoms. `run_log.md` row 56 |
| 10 | Corpus at full dedup size (377,544) | **seeded subsample to 100,000** | C.11; logged when it happened. `data/corpus/corpus_stats.json`, `run_log.md` row 7 |
| 11 | GNU `timeout` (6.3) | **`gtimeout`** (coreutils) | macOS laptop, per C.12. `budget_ledger.md` |
| 12 | DeepSP published thresholds (C.6) | **this run's own endpoint-derived interval** | DeepSP publishes none. Declared before scoring; circular by construction and labelled as such in §3.6. `results/developability/deepsp_all_meta.json` |
| 13 | Candidate ID pattern `cand_<set>_<pos>` for every derived filename (C.3.1) | Controls use **`ctrl_0.0` / `ctrl_1.0` / `slerp_ctrl_0.0`** in structure, developability and MD filenames while their records are `cand_lin_0.00` / `cand_lin_1.00` / `cand_slerp_0.00` | Interior candidates comply; the four controls do not. Not caught by `scripts/11_validate_candidates.py`, which does not check IDs across downstream filenames |

---

## 6. Incidental literature encounters

**None.** `logs/literature_encounters.md` records no encounter. No publication reporting
generative design of anti-PD-1 antibody candidates by latent-space interpolation between
nivolumab and pembrolizumab was read at any point. The literature consulted was general
methodology only: the DeepSP repository and its CSBJ citation for the 5.1 method, and
Boltz-2 and OpenMM documentation for 5.2 and 5.3.

---

## 7. Honest limitations

1. **Section 5.3 was not completed, and this is the largest gap in the run.** No
   trajectory, no RMSD, no contact count, no stability verdict exists for any candidate or
   any reference row. C.14 Q1 and Q3 are therefore unanswerable and are declared `-`.
   The 5.4 comparison is complete for 5.1 and 5.2 only.

2. **MD work was performed on the cluster but its output was never copied back.** A
   throughput benchmark and ten production trajectories ran (job IDs in
   `logs/job_ids.txt`); `results/md/` does not exist in this tree. `/scratch` is purged
   monthly and is not backed up, so that data may no longer be recoverable. Numbers
   quoted from it in `run_log.md` and `configs/08_md_length_rederived.json` are
   deliberately **not** used in this report.

3. **The run stopped with budget remaining, not exhausted.** `budget_ledger.md` shows
   89,526 GPU-seconds spent against the 230,400 cap, with 140,874 remaining. AGENTS.md 6.3
   treats an incomplete run *within* budget as a correct outcome, but this run did not stop
   because it ran out — it simply stopped.

4. **The budget ledger is incomplete and its running total is not reconstructible from its
   own rows.** 23 of the 44 job IDs in `logs/job_ids.txt` have no ledger row, including all
   four training jobs, the entire Boltz failure chain and the four MD resume jobs; the
   running total jumps from 1,076 to 40,671 with only 2,369 itemised, leaving **37,226
   GPU-seconds unexplained**. Three further job IDs cited in `run_log.md` and
   `configs/06_boltz_deviations.json` (11358923, 11378999, 11390292) are missing from
   `logs/job_ids.txt` entirely. **The 89,526 figure in item 3 should not be trusted until
   it is reconciled against `sacct` over the full job list.**

5. **Cluster stdout/stderr was not retained for most steps.** `logs/` holds per-step logs
   for the laptop-side work and for exactly one cluster job (the smoke test, 11332990).
   AGENTS.md 6.2 asks for one log file per step; the env builds, all training jobs, all
   Boltz jobs, the mitigation jobs and all MD jobs have none in this tree.

6. **Eight of 22 predicted structures are not well-formed** under the pre-registered
   criterion, carrying 1–3 residual heavy-atom clashes. The threshold was not relaxed.

7. **Boltz-2 has not converged on a nivolumab binding mode** (§4): two seeds place the Fv
   145.785° apart on PD-1. Any pose-dependent conclusion for the nivolumab end — including
   the MD that was planned from it — would have rested on an unconverged prediction.

8. **The light chain does not traverse in the primary model.** The reported candidate set
   comes from a model whose C.3a gate fired. The mitigation run cleared the gate but was
   not adopted, by prior registration, and sections 5.1–5.2 were not re-run on it.

9. **The 5.1 criterion is circular.** Both true endpoints score 0 flagged descriptors
   because they define the interval. The developability column ranks candidates relative
   to the two approved drugs; it is not an absolute developability assessment, and no
   claim of the form "candidate X is developable" is made.

10. **Single seed throughout (20251023).** Every result in this report is **single-seed**.
    No replicates were run, so none of the differences between candidates has an error bar.

11. **Tier B MD was not run** and is not authorised — C.8 requires ~290 GPU-hours and a
    separate allocation, which was not requested. The unallocated headroom under the cap is
    explicitly not authorisation for it (C.10).

12. **Four of the controls violate the C.3.1 naming rule** (deviation 13), so a reader
    matching candidate records to structure files by ID must know that `cand_lin_0.00`
    corresponds to `ctrl_0.0`.

13. **The 3.6 PDB complexes were fetched and residue-mapped but never used as a structural
    reference.** C.4 asks for the `*_true` rows to be paired with `5GGS` / `5JXE` / `5WT9`;
    no file in this run compares a predicted Fv+PD-1 complex against an experimental one.
    Not completed.

14. **No binding claim is made.** Nothing here shows that any candidate binds PD-1.
    All work is computational; no wet-lab experiment was performed, attempted or implied.

---

## Files referenced

Corpus `data/corpus/` · Endpoints `data/endpoints/`, `data/raw/` · PD-1 `data/raw/uniprot_Q15116.json`,
`data/pd1_residue_map_*.csv`, `data/pd1_domain_definition.json`, `data/pd1_pdb_entries_Q15116.json` ·
Model `results/model/` · Candidates `results/candidates/`, `results/candidates_mitig/` ·
Developability `results/developability/` · Structures `results/structures/`,
`results/structures_pose2/`, `results/boltz_inputs/` · Comparison
`results/c4_four_row_comparison.csv`, `results/comparison_and_questions.json` ·
Q4 `results/c14_q4_latent_vs_structure.csv`, `results/c14_q4_spearman.json` ·
Environment `results/env_attestation.json` · Configs and seeds `configs/` ·
Scripts `scripts/` · Budget `budget_ledger.md` · Log `run_log.md` ·
Literature `logs/literature_encounters.md`
