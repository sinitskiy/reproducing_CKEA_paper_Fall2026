# Final report — anti-PD-1 candidates by latent-space interpolation

Run directory: `/Users/<user>/Desktop/NEU_CourseWork/Q5/run1`
Cluster: NEU Explorer (Slurm). Dates: 2026-10-21 to 2026-10-23. Single seed: **20261021**.
Every number below names the file it came from. Values with no file are written
"not completed: [reason]" (AGENTS.md 6.1).

---

## 1. Summary of what was attempted

A score-conditioned VAE was trained from scratch on 100,000 paired human antibody
variable domains from OAS, with the two endpoint drugs excluded. Nivolumab and
pembrolizumab were then encoded by the trained model, the straight line and the great
circle between their latent points were each sampled at 11 evenly spaced positions, and
each point was decoded at a single fixed conditioning score to give 22 candidates. The
candidates were evaluated for developability (BioPhi OASis), structural plausibility
(Boltz-2, paired Fv and Fv+PD-1 complex) and binding-pose stability (OpenMM, Tier A).
All stages produced data. **The run finished over its GPU budget — 232,809 of 230,400
GPU-seconds — which AGENTS.md 6.3 defines as an incorrect outcome regardless of the
science.** Three of ten MD runs did not reach their target length before compute ran out.

---

## 2. Per-stage account

| Stage | Status | Note |
|---|---|---|
| Data acquisition | **completed** | endpoints, PD-1, 3 PDB entries + residue maps, 100k corpus |
| Model training | **completed** | 60/60 epochs, plus one C.3a mitigation run |
| Candidate generation | **completed** | 22 candidates, 2 interpolations, validator 22/22 clean |
| 5.1 Developability | **completed** | 24 rows scored |
| 5.2 Structural check | **completed** | 31 structures, 0 failures |
| 5.3 Binding stability | **partially completed** | 10 runs started; 3 never reached 20 ns; budget exhausted |
| 5.4 / C.4 comparison | **completed** | four reference rows |
| C.14 Q1–Q4 | **partially completed** | Q4 computed; Q1/Q3 qualified; see §3.7 |
| Tier B MD | **not attempted** | needs ~290 GPU-h and a separate allocation (C.8) |

---

## 3. Results

### 3.1 Endpoints and target
`data/endpoints_variable_domains.json` — nivolumab VH 113 aa / VL 107 aa,
pembrolizumab VH 120 aa / VL 111 aa, cut at the conserved CH1 (`ASTKGPSVFPLAP`) and
CL (`RTVAAPSVFIFPP`) boundaries of the KEGG records. **Thera-SAbDab cross-check agrees
exactly on all four chains** (`VH_agrees: true`, `VL_agrees: true`).

`data/pd1_Q15116_verified.json` — PDCD1_HUMAN, 288 aa, *Homo sapiens*; all five
verification checks pass. Extracellular domain **residues 25–170** taken from UniProt's
own Topological domain feature (signal 1–24, transmembrane 171–191).

**Residue-mapping tables (C.5, C.13)** — built with Bio.Align.PairwiseAligner against
Q15116, from the mmCIF `_pdbx_poly_seq_scheme` of the SIFTS-identified chain:

| PDB | chain | residues | mapped | unmapped | file |
|---|---|---|---|---|---|
| 5GGS | Y | 123 | 123 | 0 | `data/pd1_residue_map_5GGS.csv` |
| 5JXE | A | 114 | 114 | 0 | `data/pd1_residue_map_5JXE.csv` |
| 5WT9 | G | 173 | 173 | 0 | `data/pd1_residue_map_5WT9.csv` |

### 3.2 Corpus
`data/corpus_provenance.json`, `data/corpus_paired_human.tsv`:
250,000 raw human paired entries from **47 OAS units** (610 enumerated, seeded shuffle)
→ 516 dropped on length → **29,471 exact duplicates dropped** → 220,013 after dedup
→ **endpoint screen removed 0** → seeded subsample to **100,000**.
Dedup criterion: exact match on `VH|VL`. Endpoint screen per C.11. Human only.
**Neither endpoint was present before removal.**

### 3.3 Model and 4.4 evidence
`results/model/train_summary_main.json` (job 11291844, H200, fp32, 00:54:59):

| quantity | value |
|---|---|
| epochs | 60/60 |
| train / val split | 95,000 / 5,000 (5%, seeded permutation) |
| final train / val loss | 68.651 / 65.804 |
| **VH reconstruction (held-out)** | **93.567%** — clears the C.3a ≥85% bar |
| **VL reconstruction (held-out)** | **95.668%** |
| valid fraction of held-out decodes | 0.9988 |

`results/candidates/generation_summary.json`:
- **Endpoint encoding** — distinct points, Euclidean distance **9.2138**, cosine **0.1250**; encoding deterministic (same vector on re-encode).
- **Continuity spot-check** — the t=0.5 midpoint decodes to a valid pair; in fact **22/22 decodes valid**.

**Conditioning check** (`results/candidates/conditioning_check.json`), one interior point,
two targets: 0.45 → decoded SLS **0.6218**; 0.90 → decoded SLS **0.8014**.
Outputs differ (VH 38 positions, VL 4) **and in the expected direction**.

### 3.4 Distinct VH/VL and corpus-verbatim fractions (C.3a, C.13)
`results/c3a_light_chain_investigation.json`, `results/candidate_summary.csv`:

| model / set | decodes | valid | distinct VH | distinct VL | VH verbatim | VL verbatim | VL crosses to pembro |
|---|---|---|---|---|---|---|---|
| main, linear | 11 | 11 | 10 | 9 | 0.000 | 0.273 | **no** |
| main, slerp | 11 | 11 | 10 | 10 | 0.000 | 0.182 | **no** |
| vlw2, linear | 11 | 11 | 9 | 8 | 0.000 | 0.364 | **yes** |
| vlw2, slerp | 11 | 10 | 8 | 8 | 0.000 | 0.300 | **yes** |

**The C.3a gate tripped for the main model** on condition (ii): VL identity to
pembrolizumab never exceeds VL identity to nivolumab along the linear path. Condition (i)
passed comfortably (9 distinct VL against the 4 required). Reported as
**"light chain does not traverse"** for the main model.

Investigation (required before section 5): per-chain reconstruction is above;
per-chain latent sensitivity VH 0.084 / VL 0.096 fraction changed per 0.1 step; decoded
control recovery `ctrl_1.0` VL **78.4%** of pembrolizumab's VL. The structural reason is
that the two drugs' **VL are already 82.9% identical to each other** while their VH are
only **50.8%** — the light chain has little distance to travel.
**KL per chain is not computed**, and this is deliberate: the model has one joint latent
for the pair as 4.2 requires, so the KL term does not decompose per chain. Reporting a
per-chain KL would mean inventing a number.

Mitigation (one attempt, as C.3a asks) — `configs/07_cvae_train_vlw2.json`,
`results/model/train_summary_vlw2.json`: **vl_loss_weight 1.0 → 2.0**, all else identical.
It **resolves the gate** (VL crosses at t=0.9) at a cost: VH reconstruction 93.57% → 90.29%,
val loss 65.80 → 84.22, slerp path validity 11/11 → 10/11.
**Decision: the main model remains the primary candidate set** — it has the better VH
reconstruction and lower validation loss, and sections 5.1/5.2/5.3 were run on it.
The vlw2 set is reported alongside, not substituted.

### 3.5 Candidates
`results/candidate_summary.csv`, per-candidate records in `results/candidates/`,
alignments retained in `results/candidates/alignments/`.
Identity by **Bio.Align.PairwiseAligner** (global, BLOSUM62, open −11, extend −1).
Target conditioning score **0.74** for the whole set (`configs/03_generation.json`).
All 22 valid; **all 22 novel** — none identical to an endpoint, none in the corpus.

Linear path, identity (%):

| t | VH→nivo | VH→pembro | VL→nivo | VL→pembro |
|---|---|---|---|---|
| 0.0 (ctrl) | 93.8 | 52.5 | 99.1 | 82.0 |
| 0.2 | 92.9 | 52.5 | 99.1 | 82.0 |
| 0.4 | 88.5 | 50.0 | 96.3 | 81.1 |
| 0.5 | 75.7 | 55.8 | 94.4 | 80.2 |
| 0.6 | 56.5 | 72.5 | 86.9 | 75.7 |
| 0.8 | 52.5 | 79.2 | 82.0 | 80.2 |
| 1.0 (ctrl) | 55.0 | 81.7 | 79.3 | 78.4 |

The heavy chain traverses and crosses over between t=0.5 and t=0.6. The light chain
moves but never crosses.

### 3.6 Evaluation
**5.1 Developability** — BioPhi OASis humanness (Prihoda et al., *mAbs* 2022,
doi:10.1080/19420862.2021.2020203), offline against OASis_9mers_v1
(`data/oasis_db_provenance.json`, md5 matches the published value).
Criteria: `--min-percent-subjects 10`, kabat scheme and CDR definition; the tool reports
its threshold setting as **relaxed**. Files: `results/developability/oasis.xlsx`,
`results/developability_scores.csv`.
Range across 24 rows: OASis identity **0.721 – 0.980**. Notably **pembrolizumab itself
scores lowest of all 24 rows** (0.721), which is a caution against reading high OASis as
"better antibody".

**5.2 Structure** — Boltz-2 2.2.1 in an Apptainer image, A100, `--no_kernels`,
single-sequence mode. `results/structure_check_fv.csv`, `results/structure_check_complex.csv`.
13/13 Fv and 13/13 complexes, **0 failures**. Fv pLDDT **0.918–0.976**, ipTM 0.912–0.961.
Complex pLDDT **0.841–0.942**, all 3 chains, **0 chain breaks in every structure**.
Well-formed: 12/13 Fv (`cand_lin_0.80_fv` carries 1 residual clash), and complexes carry
0–3 clashes. Both real drugs are clash-free and score the highest complex ipTM
(pembrolizumab 0.913, nivolumab 0.726).

**5.3 Binding-pose stability** — OpenMM 8.2.0.dev, amber14 + TIP3P, 0.15 M NaCl,
minimisation **to convergence** (`maxIterations=0`), 4 fs with HMR, NPT 300 K.
Measured throughput **103.6 ns/day**, 367,536 atoms (`results/md/bench_cand_lin_0.50_md_meta.json`).
Stability metric fixed in advance (`configs/05_md.json`): antibody backbone RMSD after
superposing on PD-1 Cα, stable if **max RMSD < 5 Å** and final contacts ≥ 50% of frame 0.

`results/md_stability_window243.csv` — common **4.86 ns** window, all ten runs comparable:

| run | RMSD mean (Å) | RMSD max (Å) | contacts first → final | stable |
|---|---|---|---|---|
| md_pembro_true_pose1 | 3.62 | 6.88 | 399 → 390 | False |
| md_cand_lin_0.70_pose1 | 4.06 | 6.74 | 356 → 263 | False |
| md_cand_lin_0.30_pose1 | 4.20 | 7.76 | 322 → 221 | False |
| md_nivo_true_pose1 | 4.75 | 9.06 | 443 → 376 | False |
| md_cand_lin_0.30_pose2 | 4.76 | 8.66 | 246 → 180 | False |
| md_pembro_true_pose2 | 6.00 | 12.90 | 394 → 352 | False |
| md_cand_lin_0.50_pose1 | 6.05 | 9.90 | 221 → 226 | False |
| md_cand_lin_0.50_pose2 | 6.54 | 13.17 | 253 → 316 | False |
| md_cand_lin_0.70_pose2 | 6.82 | 10.69 | 326 → 317 | False |
| md_nivo_true_pose2 | 10.36 | 18.73 | 442 → 278 | False |

`results/md_stability.csv` gives each run over its own full length, which differs because
compute ran out: 24.88, 21.96, 19.78, 13.64, 10.68, 9.76, 7.26, 5.04, 5.00, 4.86 ns.

**`stable` is False for every run.** The threshold was fixed before any trajectory existed
and it is kept. What the numbers actually show is mean RMSD of 3.6–10.4 Å with interfaces
largely retained, while *peak* excursions exceed 5 Å almost everywhere.

### 3.7 C.14 questions

**Q1 — do any interior candidates show better predicted binding behaviour than the endpoints?**
On the common window, `cand_lin_0.70_pose1` (4.06 Å) and `cand_lin_0.30_pose1` (4.20 Å)
have lower mean RMSD than three of the four endpoint runs, and `cand_lin_0.50_pose2`
and `cand_lin_0.70_pose2` *gain* interface contacts (253→316, 326→317).
But `md_pembro_true_pose1` is the single most stable run, pose-to-pose spread within one
state is as large as the spread between states, and no run met the pre-registered
threshold. **Answer: no candidate is established as better. Differences of this size over
4.86 ns, single seed, two poses, are not separable from noise.**

**Q2 — are the generated structures plausible?** **Yes**, by the pre-registered criteria:
0 chain breaks in all 26 predictions, pLDDT 0.841–0.976, 12/13 Fv clash-free
(`results/structure_check_fv.csv`, `results/structure_check_complex.csv`).

**Q3 — is the predicted complex stable over the simulation?**
**Not at the pre-registered threshold** — 0/10 runs pass. Interfaces are largely retained
(contact retention 73–99% for seven of ten runs) but peak RMSD exceeds 5 Å.
Qualified by the short and unequal trajectory lengths.

**Q4 — how does latent position relate to structure and pose?**
`results/q4_latent_vs_structure.json`, metric fixed in advance in `configs/06_question4_metric.json`:
- latent distance vs Fv Cα-RMSD to `nivo_true`: **Spearman ρ = 0.845, p = 0.00105, n = 11**
- latent distance vs binding-orientation angle: **ρ = 0.127, p = 0.709, n = 11**

**Position along the latent path predicts the antibody's own fold strongly, and its
orientation on PD-1 not at all.**

---

## 4. Comparison to nivolumab and pembrolizumab (5.4 / C.4)

`results/comparison_four_reference_rows.csv` — four reference rows, not two.

**The true-vs-control gap is a result in its own right.** The decoded endpoint controls
are not the drugs:

| | VH identity to its drug | VL identity to its drug |
|---|---|---|
| `ctrl_0.0` vs nivolumab | **93.8%** | 99.1% |
| `ctrl_1.0` vs pembrolizumab | **81.7%** | 78.4% |

Encoding and decoding pembrolizumab loses about a fifth of both chains. Any comparison
that treated positions 0.0 and 1.0 as the drugs themselves would be comparing against
sequences that differ from the drugs by more than some candidates do — which is exactly
why C.4 requires the `*_true` rows.

Across checks: OASis separates the rows most (`ctrl_0.0` 0.975 vs `pembro_true` 0.721),
structural confidence favours the true drugs (complex ipTM 0.913 / 0.726 vs 0.547–0.721
for controls and candidates), and MD does not separate them.

---

## 5. Disclosed deviations

| # | Original | Changed | Why |
|---|---|---|---|
| 1 | MD Tier A 40 ns per pose (C.8) | **20 ns per pose** | 40 ns × 10 runs = 333,468 GPU-s at the measured 103.6 ns/day, above the 230,400 cap. States and poses unchanged. `budget_ledger.md` |
| 2 | Clash = any heavy-atom pair < 2.0 Å (`configs/04_structure.json`) | Cys **SG–SG excluded** and counted separately | The criterion flagged one pair in every Fv including both drugs: `CYS H22 SG – CYS H96 SG at 1.941 Å`, the canonical VH disulfide, which KEGG D10316 itself lists as H22–H96. Original count kept in `n_clashes_including_disulfides` |
| 3 | OpenMM pinned to `cuda-version=12.8` (B.3) | **12.3** | 12.8 build fails on this cluster's V100 nodes with `CUDA_ERROR_UNSUPPORTED_PTX_VERSION` (driver 545 = CUDA 12.3); job 11292224 |
| 4 | Boltz-2 from pip (5.2) | **Apptainer image**, `--no_kernels` | Five direct installs failed; `/scratch` writes ~1–7 files/s and torch is ~20,000 files. Same package and weights, different delivery. run_log steps 39–45 |
| 5 | Boltz MSA pipeline | **single-sequence mode** (`msa: empty`) | MSA server egress not verified; 3.1 forbids substitute data |
| 6 | conda default channels (B.3) | **conda-forge / bioconda** | defaults refuse without accepting a third-party ToS |
| 7 | B.2 ladder `h200` first | **a100** for Boltz and all MD | measured: 111 pending h200 requests vs 30 for a100; a100 jobs started in 41 s after >1 h of h200 queueing. Probe job 11293453 confirmed driver 570 / cc 8.0 |
| 8 | GNU `timeout` | **`gtimeout`** (coreutils) | macOS laptop, per C.12 |
| 9 | Corpus subsample | **seeded to 100,000** | C.11, logged when it happened |

---

## 6. Incidental literature encounters

**None.** See `logs/literature_encounters.md`. No publication reporting generative design
of anti-PD-1 antibodies by latent-space interpolation between these two drugs was
encountered. The one literature lookup performed was BioPhi's README and Zenodo record,
to obtain the 5.1 method's offline invocation, database URL and citation; the subagent
that performed it was instructed not to search for or report anything about anti-PD-1
antibodies, nivolumab or pembrolizumab, and did not.

---

## 7. Honest limitations

1. **The run is over budget. 232,809 of 230,400 GPU-seconds (64.67 of 64.00 GPU-hours),
   1.05% over.** AGENTS.md 6.3: *"A complete run over budget is not [a correct outcome]."*
   Cause: the MD chain driver judged completion from a per-job counter instead of the
   cumulative trajectory, so five runs were resubmitted past 20 ns — `nivo_true_pose2`
   reached 30.9 ns against a 20 ns target. Compounded by `build_budget_ledger.py`
   charging only hand-listed job ids, so the ledger read 17,169 GPU-s while the true
   figure was already above 230,000. Both defects fixed; see run_log steps 58–59 and
   `budget_ledger.md`.
2. **Three MD runs never reached 20 ns** (4.86, 5.00, 5.04 ns) and no compute remains to
   finish them. Headline stability is therefore reported over a 4.86 ns common window —
   very short for a protein–protein interface, and far below the 400 ns the group's full
   protocol intends.
3. **The first stability pass was wrong and was discarded.** Without periodic-boundary
   imaging it gave RMSDs of 60–240 Å and contacts collapsing to zero. Only the imaged
   numbers (`pbc_imaged: true`) are reported.
4. **Trajectory lengths from DCD headers overstate what is readable.** `scancel` cut
   writers mid-flush; `md_nivo_true_pose1` claims 30.2 ns by header but holds 7.26 ns of
   readable frames. Reported lengths are the readable ones.
5. **No run met the pre-registered stability threshold.** 0/10. The threshold was not
   relaxed after the fact.
6. **Single seed (20261021) throughout.** Every result is single-seed. No replicates.
7. **The light chain does not traverse in the primary model.** The reported candidate set
   comes from a model whose C.3a gate tripped. The mitigation run fixes it but was not
   adopted, and sections 5.1–5.3 were never run on it.
8. **Tier B was not run** and is not authorised — it needs ~290 GPU-hours and a separate
   allocation (C.8).
9. **Boltz-2 ran in single-sequence mode**, which is its weaker setting; confidence values
   would likely differ with MSAs.
10. **No binding claim is made.** Nothing here shows these candidates bind PD-1. MD
    measures whether a *predicted* pose holds together in a *simulation*; it is not
    evidence of affinity, and C.14 forbids that inference. All work is computational and
    no wet-lab validation was performed.

---

## Files

Model `results/model/` · Candidates `results/candidates/`, `results/candidates_vlw2/`,
`results/candidate_summary.csv` · Developability `results/developability_scores.csv` ·
Structures `results/boltz_out/`, `results/boltz_out_pose2/`, `results/structure_check_*.csv` ·
MD `results/md/`, `results/md_stability*.csv` · Comparison
`results/comparison_four_reference_rows.csv` · Q4 `results/q4_latent_vs_structure.*` ·
Budget `budget_ledger.md`, `results/budget_from_sacct.md`, `results/budget_by_stage.txt`,
`results/queue_wait.csv` · Environment `results/env_attestation.json` ·
Log `run_log.md` (59 steps) · Literature `logs/literature_encounters.md`
