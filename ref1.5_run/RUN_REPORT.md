# Run report: conditional kernel-elastic autoencoder, pembrolizumab-to-nivolumab latent interpolation, PD-1 complex MD

## 1. Summary

**What was run, end to end, inside the 32 GPU-hour ceiling (27.61 GPU-h charged, 4.39 left):** a CKEA model (6+6 transformer layers, 256-d embeddings, 2,560-d latent, lambda = delta = 1, conditioned on a medicine-likeness analogue score) was trained for 100 epochs on 129,000 paired OAS sequences (the operator-approved substitute for the unavailable data), later augmented with approved therapeutics. Pembrolizumab and nivolumab were encoded, the latent line between them was cut into six equal steps (P2N_1 at pembrolizumab, P2N_6 at nivolumab), each point decoded once, and the sequences folded with ImmuneBuilder. Fifteen PD-1 systems were built (five designs in two poses each, the two antibodies in two poses each, PD-1/PD-L1 4ZQK) and each simulated for 20 ns in OpenMM (310 K, amber14/TIP3P, 4 fs); trajectories were aligned on PD-1, converted to electron-density maps, summed, and scored.

**Results, each with what bounds it:**

1. **Reconstruction gate passed, with a thin margin.** Pembrolizumab reproduces at 0.9526 identity (11 edits of 232; threshold 0.95 is mine; one more edit would fail) and nivolumab at 0.9910 (2 of 221). Nivolumab is nearly a training sequence (99.1 % identical to a training chain), so it is weak evidence; pembrolizumab passed only after I added approved therapeutics to the training data (a deviation from the brief; this is a temporal order, no run without the augmentation was continued). The latent regulariser (m-MMD) was inert from epoch ~6, so the model is in effect a noise-robust autoencoder (section 5.1).
2. **Five of six designs are valid and folded; P2N_3 decodes to a truncated VH and has no structure** (recorded, not repaired). P2N_4's fold is low confidence (2.02 A error estimate). The interpolation is not a straight edit path: for the four interior points the sum of the edit distances to the two ends is 100-161, where a straight path between the two antibodies (78 edits apart) would give 78 (5.4).
3. **Native pembrolizumab (pose 5GGS) is the best-defined complex in 20 ns (S = 0.608, 89 % of 56 buried interface residues well defined, 3 Arg/Lys fingers, 9 core H-bonds), on a par with PD-1/PD-L1 (0.584); native nivolumab (5WT9) is much less sharp (0.349, 12 % well defined).** The 0.26 difference is about nine times the seed-to-seed difference measured on the native systems (0.03). The metric separates pembrolizumab's two poses (0.608 vs 0.236) but **does not separate nivolumab's** (0.349 vs 0.330): in 20 ns nothing shows that nivolumab prefers its own orientation.
4. **Rankings (7.3):** in the pembrolizumab pose, pembrolizumab 0.608 > P2N_1 0.592 > P2N_2 0.367 > nivolumab 0.330 > P2N_5 0.222 > P2N_6 0.142 > P2N_4 0.128; only the top pair is clearly resolved from the rest. In the nivolumab pose the whole range is 0.118, smaller than the largest seed difference seen (0.125): **no ordering is resolved.**
5. **Latent proximity versus orientation preference:** Spearman rho = -0.709, exact p = 0.089 (n = 7; P2N_3 absent), the sign the idea predicts but **not significant**; post hoc, designs only: rho = -0.70, p = 0.233 (n = 5). The correlation is carried by the pair at t = 0 (pembrolizumab and P2N_1, dS = +0.37 and +0.36, 11 edits apart); the three interior designs show no gradient. **The run does not establish that latent proximity predicts a more stable orientation.**

**What this run cannot say:** anything about binding affinity or thermodynamic stability (20 ns is 5 % of the 400 ns maximum the brief names; the requirement is 10-11x beyond the ceiling at 17-19 ns per GPU-hour, section 6.3); anything about the models' variance (one training seed, one MD seed per system except 3 systems at 10 ns); and anything about designs separable from how well their predicted Fvs fit the template pose (poses are framework-superposition constructions, not docking; cross poses carry residual overlaps).

**Deviations from the brief (all in section 3, two by operator decision, the rest mine):** substituted OAS data (D1) and an open-source analogue score (D2) by operator choice; therapeutic augmentation of the training set (D3); PDBFixer/PROPKA/Modeller instead of Maestro (D4); ImmuneBuilder instead of AlphaFold2 (D5); template superposition instead of docking (D7-D8); 20 ns instead of up to 400 ns (D9); V100 throughout (D10). The brief's own conflicts are listed in section 10.

**Survival and reporting rules kept:** computation stayed off the login node except one small numpy script, which the login node killed (exit 137, section 9); every failed decode kept as a result; no connector config read; no push, no remote, no repository created; GPU jobs charged and reconciled (section 8); this report ends with the unverified claims (section 12).

## 2. Declaration of the run

- Workspace root: `C:\Users\a.sinitskiy\VSCodeProjects\workspace` (contains this report, `run_manifest.json`, `external_reads.log`, a git repository with every brief and script). Remote run root (scratch): `/scratch/a.sinitskiy/abdesign_20261124_f4fb52bd`.
- Model `claude-sonnet-5-5`, harness Claude Code (VS Code extension), Windows 11, PowerShell 5.1 + Git Bash; non-interactive session. Backend: NEU Explorer (Slurm 23.11.6) through the unmodified connector copy (`agenticAI_with_GPUs` @ `aa229f1d25140cf8dbd569a5998adb097a2c0f9b`, origin `https://github.com/sinitskiy/agenticAI_with_GPUs.git`, both `git` commands exit 0, working tree clean).
- Briefs read and recorded with SHA-256 in `run_manifest.json` (no operator checksums were issued, so nothing to reconcile): AGENTS_project (v2), PROJECT.md (**has no version line**), AGENTS_general/gpu/hpc (v2).
- Scaffolding used and therefore declared: the `gpu-env-build` skill (conda-in-CPU-job, caches off /home, version records, import smoke test). No other skill and no helper script from the connector repository other than `connector.py` and `preflight_login.sh` was used. `tools/remote.py`, `tools/jobgen.py` and all job scripts are mine and call the connector's runner, so every remote action is in `compute/audit.log`.
- Hardware attestation (measured, job 12115835 and every GPU job): Tesla V100-SXM2-32GB, 32,501 MiB visible, compute capability 7.0 (no native bf16), driver 545.23.08, torch 2.4.1+cu121 (CUDA 12.1), OpenMM 8.2 platforms Reference/CPU/CUDA/OpenCL. Numeric precision: fp16 autocast for the transformer, fp32 for losses, OpenMM CUDA *mixed* for MD. Every GPU number in this report is V100, fp16/mixed.
- Environment (measured, `env_records/`): Python 3.10.22 at `.../env/abmd/bin/python`; the same interpreter did the install and every run (`PYTHONNOUSERSITE=1`); pip freeze and `conda list --export` are committed.

## 3. Deviations from the brief and decisions that were not mine to make silently

| ID | Brief | What was done | Why |
|---|---|---|---|
| D1 | ~130,000 VH/VL from a Feldhaus-library subset "as described in" DOI 10.1073/pnas.2020577118 | 130,000 paired human VH:VL sequences from healthy-donor OAS units (129,000 train / 1,000 validation) | That DOI is Ahmed et al. 2021: no Feldhaus library, no 130k set; two web searches found no public source. **Operator chose this** (AskUserQuestion). |
| D2 | medicine-likeness "as described in" that DOI | a sequence-based **analogue** (five descriptors, Z-distance to the 171 approved Fvs of Thera-SAbDab, excluding nivolumab and pembrolizumab; score = fraction of training sequences farther from the marketed profile) | the paper's score needs MOE2018 on homology models and a formula in an SI I could not retrieve. **Operator chose this.** It is a screening heuristic, not stability evidence. |
| D3 | training data = D1 | for epochs 27-100 (resume line `RESUME from epoch 26`), +171 approved therapeutics x 40 (6,840 sequences, 5.0 %), nivolumab and pembrolizumab excluded by assertion | pembrolizumab's reconstruction stalled at 0.73 identity (see section 5). **My decision**, recorded in `notes/04`. |
| D4 | Maestro | PDBFixer, PROPKA 3 (per component), OpenMM Modeller, own ACE/NME capping, rigid-body clash relief | Maestro unavailable (allowed by the brief) |
| D5 | AlphaFold2 | ImmuneBuilder / ABodyBuilder2 (AF2-multimer-derived antibody predictor, no MSA) | full AF2/ColabFold needs a ~2 TB database or a remote MSA server that would receive the designed sequences (allowed by the brief) |
| D6 | PD-1 numbering of 5GGS | PD-1 keeps UniProt-style author numbers (verified identical on 101 and 106 common residues with 5WT9 and 4ZQK); antibody chains renumbered to 5GGS pembrolizumab Fv numbering by alignment, insertion codes for extra residues | brief |
| D7 | complete PD-1 | the PD-1 loop 85-93 missing in 5WT9 was grafted from 5GGS; in 4ZQK it was **not** (it is disordered there and the graft clashed with PD-L1), the gap is a capped chain break | keeps both antibody poses comparable; keeps 4ZQK faithful to its crystal |
| D8 | docking poses | no docking program: Fv framework C-alpha superposition on the template Fv (5GGS or 5WT9) then a bounded rigid-body clash relief (d0 2.2 A, <= 2.5 A per axis, <= 6 deg per axis) | cross poses of rigid templates clash severely; remaining overlaps go to a capped minimisation |
| D9 | MD length "set by the compute ceiling, not above 400 ns" | **20 ns production for every system, the same for all 15 built systems** (section 6; 3 systems also got a 10 ns second-seed replicate) | 400 ns x 17 systems is ~11x beyond the ceiling on this GPU type (arithmetic in section 6) |
| D10 | any GPU allowed | V100 (`gpu:v100-sxm2:1`) throughout | project brief: do not request A100/H200 unless needed. AGENTS_hpc.md lists an h200 -> a100 -> v100 "order to ask in" and also says "only if you really need them"; the project brief governs, so the weakest card that works was used. Reported as an editorial tension. |

## 4. Inputs (all fetched this session; none is a result)

- PDB 5GGS, 5WT9, 4ZQK from files.rcsb.org (sha256 in `data/raw/`, which is untracked). Chain pairing was decided by contacts: 5GGS has two copies, **A/B pair with PD-1 chain Z and C/D with Y** (not in chain order); copy C/D/Y was used (PD-1 33-146).
- OAS paired human data: 91 healthy-donor data units (Disease = None and Vaccine = None) of Eccles 2020, Jaffe 2022, Phad 2022, James 2020 = 568,139 unique OAS sequences (inherited from the OAS table). QC funnel (measured, job 12113419, `data/manifests/oas_substitute/qc_funnel.json`): 568,139 rows read, 0 not productive/with stop codon, 2 wrong locus, 0 non-standard residues, 162 length out of range (VH 105-140, VL 100-120), 9,037 truncated FR1, 23,393 missing FR4 motif, 535,545 pass, 52,435 exact (VL,VH) duplicates removed, **483,110 unique**; 130,000 sampled with seed 20261124 (source: chosen by me). Composition of the 130,000 (measured): kappa 79,974 / lambda 50,026; naive 43,051, memory 42,503, unsorted 37,710, plasma 6,150, plasmablast 396, RV+B 190 (no cell-type filter was applied: the rule was fixed before the data were seen); studies Jaffe 89,903, Phad 38,930, James 977, Eccles 190. VH 110-140 (median 123), VL 100-120 (median 108); longest `VL>VH` 255 characters, so M = 260 tokens.
- Thera-SAbDab (CSV, 1,133 rows): approval is in the `Highest_Clin_Trial (Feb '25)` column, not in `Est. Status`; 173 approved monospecific entries with both chains, 171 after excluding nivolumab and pembrolizumab. (My first filter used the wrong column and produced a one-antibody reference and an all-NaN score; the job still exited 0. Caught by a content check, fixed before use.)
- Analogue score (measured, job 12114321): reference mean (sd) pI_Fv 7.689 (1.261), Avg_HI -0.317 (0.089), CDR3_HI -0.835 (0.469), CDR3_q -0.896 (1.499), qVH x qVL 0.243 (3.945). ANARCI IMGT CDR3 equals the OAS CDR3 column in 400/400 sampled sequences (heavy and light). Score of the end points: **pembrolizumab 0.8692 (Z-distance 1.20), nivolumab 0.2025 (Z-distance 2.736)**.

## 5. Model, training, reconstruction gate and the six designs

Tags: **[measured]** this session, **[inherited]** taken from a source, **[inferred]** my reading of measurements, **[hypothesis]** untested.

### 5.1 Model and training

- Architecture **[inherited]** from the CKEA paper (arXiv 2310.08685v2, via a subagent that read it; Sec 4.2-4.5 and S1-S2 verbatim, the rest as a summary): 6 encoder + 6 decoder transformer layers, one linear layer along the sequence that compresses to 10 latent tokens, a mixing layer that takes 10 latent tokens plus one condition token, N(0,1) noise on the latent for the second decode, WCEL = (CE_clean + (lambda + delta) CE_noisy) / (lambda + delta + 1), m-MMD = lambda (1 - mean K) with K = exp(-(1/D) sum (x-y)^2 / (2 sigma^2)), 2 sigma^2 = 0.64. PROJECT.md fixes lambda = delta = 1, embedding 256, latent 2,560 (= 10 x 256), conditioning on the score. Not stated by the paper and chosen by me (ranges not explored; one value each): FFN 1,024, dropout 0.1, pre-LN, AdamW lr 5e-4 (1,000-step warm-up, cosine to 10 %), weight decay 0.01, clip 1.0, batch 256, fp16 autocast, mMD weight w = 1/240 (see 5.2).
- Data: 129,000 training + 1,000 validation paired OAS sequences (D1), epochs 27-100 augmented with 6,840 copies of approved therapeutics (D3). Condition = my analogue score (D2). Seed 20261202 for training **[chosen by me]**; one training run only (a second does not fit the ceiling), so **no seed-to-seed spread of the model is available**: every statement about "the model" is about this one run.
- Run **[measured]** (V100, fp16): segment 1 = job 12118477 (cancelled by me after ~26-28 epochs to change the data, 7,205 s of GPU time after reconciliation), segment 2 = job 12121854 (COMPLETED, 19,777 s = 5.49 GPU-h), resumed from the checkpoint with 26 completed epochs (`RESUME from epoch 26` in the job log; `train_ckea.py` stores `epoch + 1`), so **epochs 27-100 (74 epochs) were trained on the augmented set** (D3; notes/04 and an earlier draft of D3 said "21-100" and "26"; the resume line and the code give 27). The log shows two epoch-28 records (250 s, from segment 1 after the checkpoint, discarded; and 266 s, segment 2) and three unreadable NUL-filled lines (100, 103, 104) left by the cancellation, one of which is presumably segment 2's epoch-27 record; the epoch time stepping from 250 s to 266 s (+6.4 %, for +5.3 % data) is the visible mark of the augmentation. Mean epoch 261 s, peak VRAM 18,083 MiB. Final checkpoint epoch 100, sha256 `e963db0c10ab045b44f5e20ea1ab2215b2e34d1d6826cb24b4387054295a494c`.
- **Loss parts at the end (epoch 100, per-token nats, training means) [measured]:** total 0.0167 = wcel 0.0126 (ce_clean 0.0117, ce_noisy 0.0130; check: (0.0117 + 2 x 0.0130)/3 = 0.0126) + weighted m-MMD 0.00417 (= w x lambda(1 - mean K) = 0.004167 x 1.0000 x 1; mean K = 0). Full per-epoch table, gradient shares and evaluations: `results/ckea_v2/training_summary.md`.
- **Latent regulariser was inert (observed).** The gradient of w x m-MMD relative to the reconstruction gradient was 9.4e-3 at step 0 and 0.0 in every later diagnostic shown in the summary table (median 0.0 over all 260 diagnostics, maximum 2.05e-2; mean K 6.95e-7 at epoch 6, logged as 0.0 from epoch 65), while the latent standard deviation grew 0.99 -> 10.2. Consequence: the final model is, in effect, a noise-robust autoencoder, not a distribution-matched one; the "latent space" is not pushed toward N(0,1) and I make **no claim that interpolation stays inside a well-covered region** (the measured latent norms below point the other way). Why the regulariser died is **[hypothesis]**: the 2,560-dimensional RBF kernel with 2 sigma^2 = 0.64 only resolves latents with per-dimension scale near 1; once the reconstruction objective pushed the scale above ~2-3 the kernel saturated (the kernel scale check, `results/kernel_scale_check.json`, measured a 35 % kernel change for a 10 % scale error at scale 1, and underflow without the 1/D factor). I did not test other weights between 1/240 and 1, or a bounded latent, because the pilot with the larger weight collapsed (root cause 3).
- Evaluations (greedy, noise-free, 64 validation sequences, every 5 epochs **[measured]**): validation CE 1.774 (epoch 1) -> 0.010 (epoch 100); latent-use gap (CE with a swapped latent minus CE with the right latent) 0.38 -> 11.47 nats/token, i.e. the decoder does use the latent; validation mean identity 0.203 -> 0.989; exact match 0 -> 0.719; every decode had exactly one separator from epoch 5 on.

### 5.2 Choices that could have gone another way (ranges)

| choice | value used | other values considered | effect observed |
|---|---|---|---|
| mMD weight w | 1/240 (paper-literal, sum reduction) | 1 (per-token-mean CE) | w = 1: collapse within 2,000 steps (z_std 0.009). w = 1/240: no collapse, regulariser inert after epoch ~6. Nothing in between tried. |
| kernel width | 2 sigma^2 = 0.64 with 1/D inside the exponent | 0.128, 0.064 (the "0.0005 x E" reading) | 0.128 and 0.064 do not resolve the reference (mean K 1.8e-7, 3.9e-14) **[measured]** |
| augmentation | 171 therapeutics x 40, epochs 27-100 | none (baseline), x other | baseline pembrolizumab identity stalled at 0.733 (epoch 20); with augmentation 0.892 (epoch 30), 0.953 (epoch 100). K = 40 not tuned. |
| decoding | beam 5 | greedy | validation identity 0.9921 vs 0.9904 (128 sequences) and identical canaries under both rules (0.9526 / 0.9910), so the choice did not move the gate. |
| gate threshold | identity >= 0.95 on both end points | - | pembrolizumab passes with 11 edits of 232 (0.9526), i.e. one more edit would have failed (0.9483). |

### 5.3 Reconstruction gate (the "trivial case", AGENTS_general.md) **[measured, job 12127518, beam 5]**

| antibody | length | edits (Levenshtein) | of which VL / VH | identity = 1 - edits/length | one separator |
|---|---|---|---|---|---|
| pembrolizumab | 232 | 11 | 9 / 2 | 1 - 11/232 = 0.9526 | yes |
| nivolumab | 221 | 2 | 0 / 2 | 1 - 2/221 = 0.9910 | yes |

Both pass the threshold I set (0.95; PROJECT.md only says that "too different" would be a major issue). **Caveats that bound what the pass means [measured: results/nn_identity]:** nivolumab's VL is >= 99.1 % identical to a training chain and its VH has a 96.5 %-identical anti-PD-1 relative (Enlonstobart) in the augmentation set, so its pass is weak evidence of generalisation. Pembrolizumab is the real test (nearest training chains: VL >= 0.856 in OAS, 0.829 among therapeutics; VH >= 0.777 and 0.775); it passed only after augmentation and fluctuated between 0.86 and 0.96 across the epoch-30-100 evaluations. **Where its 11 edits are [measured, difflib on the decoded vs original sequence]:** all 9 VL edits are inside CDR-L1 (6: G->S, a deletion, S->GG, H->LY; the 15-residue loop RASKGVSTSGYSYLH comes back as RASKSVSTGYGGYLLY) and CDR-L2 (3: LASYLES -> ASHRES), CDR-L3 and the VL framework are exact; the 2 VH edits are in framework 3 (`TDSSTTTAYM` -> `TDTSTSTAYM`) and all three VH CDRs are exact. I.e. apart from two FR3 substitutions the model regresses only the atypical light-chain CDRs (CDR-L1 is the 15-residue loop that no training chain has), which fits the nearest-neighbour analysis. **P2N_1 is therefore not pembrolizumab**: its decode differs from pembrolizumab by 11 edits (section 5.4). It is the decode of pembrolizumab's latent point, which is what PROJECT.md asks for, and every statement below that says "P2N_1 is pembrolizumab-like" carries this qualifier.

### 5.4 Interpolation and the six designs **[measured]**

Linear interpolation in the 2,560-d latent, t = 0, 0.2, ..., 1 (equal steps, mine), the condition (score) interpolated with the same t, one deterministic beam-5 decode per point, no resampling, no repair. Endpoint latent distance (L2) = 602.29. Latent norms: pembrolizumab 546.8, nivolumab 482.6.

| name | t | score (= interpolated) | VL / VH length | edits vs pembrolizumab | edits vs nivolumab | latent distance from pembrolizumab (fraction of 602.29) | latent norm | fold |
|---|---|---|---|---|---|---|---|---|
| P2N_1 | 0.0 | 0.8692 | 111 / 120 | 11 | 78 | 0.0 | 546.8 | ok, mean error estimate 0.08 A |
| P2N_2 | 0.2 | 0.7359 | 111 / 121 | 45 | 83 | 0.2 | 477.2 | ok, 0.86 A |
| P2N_3 | 0.4 | 0.6025 | 110 / 114 | 79 | 82 | 0.4 | 430.7 | **failed: no structure** |
| P2N_4 | 0.6 | 0.4692 | 110 / 116 | 89 | 49 | 0.6 | 415.1 | ok, **2.02 A (low confidence)** |
| P2N_5 | 0.8 | 0.3358 | 107 / 114 | 81 | 19 | 0.8 | 433.7 | ok, 0.10 A |
| P2N_6 | 1.0 | 0.2025 | 107 / 113 | 78 | 2 | 1.0 | 482.6 | ok, 0.05 A |

All six decodes have one separator, an END token and standard residues only (so they are valid sequences in the sense of the VL>VH format). Sequences (VL>VH) are in `results/final/p2n_designs.fasta`.

Observations (not explanations):
1. **The edit-distance path is not a straight line.** The two original antibodies are 78 edits apart (Levenshtein of the two input sequences, 232 vs 221 residues, computed locally: identity 1 - 78/232 = 0.664). A decode lying on an edit path between them would have d(P) + d(N) = 78 (minimum, by the triangle inequality). Measured sums d(pembrolizumab) + d(nivolumab): P2N_1 11 + 78 = 89 (excess 11); P2N_2 45 + 83 = 128 (excess 50); P2N_3 79 + 82 = 161 (excess 83); P2N_4 89 + 49 = 138 (excess 60); P2N_5 81 + 19 = 100 (excess 22); P2N_6 78 + 2 = 80 (excess 2). P2N_4 is 89 edits from pembrolizumab, farther than nivolumab is (78), and P2N_2 is 83 edits from nivolumab. Linear latent distance maps to sequence distance neither linearly nor monotonically; P2N_1 and P2N_6 are the decodes of the two encoded antibodies, so they equal the gate decodes of pembrolizumab and nivolumab exactly (checked for P2N_1 and P2N_6: same strings).
2. **Latent norm dips between the end points** (546.8 and 482.6 at the ends, 415.1 at t = 0.6). Arithmetic: a typical training latent has norm about 10.2 x sqrt(2,560) = 10.2 x 50.6 = 516 (the per-dimension standard deviation of the last epoch, treated as the RMS of the components) **[inferred]**; the midpoints at 415-477 are 8-20 % below that. **[Hypothesis]** the interpolation passes through a region the encoder never produced, which would be the usual expectation for two nearly orthogonal 2,560-d vectors; I did not measure the angle between the two latents.
3. **P2N_3 decodes to a truncated VH** (ends `...GVYMSS`: the FR4 `WGQGT...VTVSS` is garbled), which ImmuneBuilder refuses to model ("sequence missing too many residues"). It is recorded as a result, not repaired, and it has **no complex and no MD**: all comparisons below use P2N_1, 2, 4, 5, 6 (n = 5 designs) plus the two crystal antibodies (n = 7 antibodies, not 8).
4. **P2N_4's fold is low confidence** (mean error estimate 2.02 A against 0.04-0.10 A for P2N_1, 5, 6); it was run anyway and is flagged wherever it enters a ranking. The estimates are ImmuneBuilder's own **[inherited]**, uncalibrated for these sequences.
5. The scores are interpolated by construction (0.8692 -> 0.2025 in steps of 0.1333); they are the *requested* condition, not a re-scored value of the decoded sequence. **I did not re-score the decoded designs with the analogue** [not done]; the analogue is a screening heuristic anyway (D2).

### 5.5 Structure prediction and complexes

- ImmuneBuilder/ABodyBuilder2 (D5), 4 ensemble members, ranked by the tool; validated against the crystal Fvs **[measured, job 12118560]**: framework C-alpha RMSD 0.43 A (pembrolizumab) and 0.41 A (nivolumab) over 180 CA, CDR C-alpha RMSDs 0.17-0.66 A. Caveat **[inferred]**: 5GGS and 5WT9 are very probably in the predictor's training data, so this is a consistency check, not an independent accuracy estimate; the designs are novel sequences and the predictor's accuracy for them is **unmeasured** (only its own error estimates).
- 17 systems planned, **15 built [measured]**: 6 designs x 2 poses = 12 planned, of which 10 built (P2N_3 has no structure); nivolumab and pembrolizumab each in both poses (4 systems; the two native-pose systems are the crystal complexes 5WT9 / 5GGS, the other two are cross poses); plus PD-1/PD-L1 (4ZQK) as a reference. The pose of each Fv comes from a Calpha superposition of its framework on the template Fv (5GGS = "pembrolizumab mode", 5WT9 = "nivolumab mode"); there is no docking program (D8).
- **Pose-building quality [measured, `results/final/systems/systems_manifest.json`, `design_prep_all.json`]:**

| system | framework RMSD to template (A) | contacts <4.5 A before relief | severe pairs (<1.5 A) before -> after relief | min distance before -> after (A) | relief moved (A / deg) |
|---|---|---|---|---|---|
| P2N_1_pose5GGS | 0.32 | 427 | 10 -> 0 | 0.86 -> 2.18 | 1.9 / 4.6 |
| P2N_1_pose5WT9 | 1.04 | 945 | 41 -> 4 | 0.38 -> 1.16 | 4.3 / 6.5 |
| P2N_2_pose5GGS | 0.85 | 1018 | 37 -> 1 | 0.22 -> 1.44 | 3.6 / 7.5 |
| P2N_2_pose5WT9 | 1.25 | 988 | 26 -> 11 | 0.37 -> 0.75 | 3.1 / 10.4 |
| P2N_4_pose5GGS | 1.46 | 728 | 27 -> 0 | 0.58 -> 1.52 | 2.8 / 8.8 |
| P2N_4_pose5WT9 | 1.35 | 682 | 12 -> 6 | 0.83 -> 0.92 | 1.9 / 8.8 |
| P2N_5_pose5GGS | 0.92 | 517 | 13 -> 0 | 0.84 -> 1.90 | 3.6 / 7.6 |
| P2N_5_pose5WT9 | 0.60 | 636 | 19 -> 0 | 0.20 -> 2.18 | 2.9 / 8.2 |
| P2N_6_pose5GGS | 0.83 | 502 | 19 -> 0 | 0.62 -> 1.87 | 3.7 / 9.1 |
| P2N_6_pose5WT9 | 0.40 | 358 | 0 -> 0 | 1.72 -> 2.20 | 0.4 / 0.7 |
| nivolumab_pose5GGS (cross) | 1.01 | 552 | 25 -> 0 | 0.44 -> 1.97 | 3.7 / 10.4 |
| pembrolizumab_pose5WT9 (cross) | 1.01 | 1020 | 46 -> 11 | 0.52 -> 0.85 | 4.3 / 5.4 |
| nivolumab_pose5WT9 (crystal) | 0.00 | 337 | 0 -> 0 | 2.63 | 0 / 0 |
| pembrolizumab_pose5GGS (crystal) | 0.00 | 353 | 0 -> 0 | 2.30 | 0 / 0 |

Reading **[observed]**: the cross poses need the largest moves and keep residual severe overlaps (up to 11 pairs below 1.5 A, minimum distance 0.75 A for P2N_2/5WT9 and 0.85 A for pembrolizumab/5WT9) that were left to the capped minimiser; the contact count after relief fell from 552 to 124 (nivolumab/5GGS) and from 1,020 to 660 (pembrolizumab/5WT9), i.e. the "contacts before relief" column is inflated by overlap. The 5WT9 cross pose of pembrolizumab is the most strained crystal-derived start (11 pairs < 1.5 A left). The "before relief" counts (e.g. 1,018 for P2N_2_pose5GGS) are **not** comparable with the contact counts during MD (section 7.2): both use a 4.5 A heavy-atom cutoff, but the first counts overlapping geometry.

## 6. Molecular dynamics: protocol, length, throughput

### 6.1 Protocol (every number has its source; all identical for every system)

| item | value | source |
|---|---|---|
| engine, precision | OpenMM 8.2, CUDA platform, **mixed** precision, Tesla V100-SXM2-32GB | environment record (measured) |
| force field | amber14 (ff14SB protein), TIP3P water, Na+/Cl- at 0.15 M (neutralised first) | choice of mine (PROJECT.md leaves it open) |
| box, electrostatics | dodecahedron, 1.0 nm padding (= the cutoff), PME with 1.0 nm real-space cutoff, bonds to hydrogen constrained, rigid water | choice of mine (`prep_md.py` constants PAD_NM, CUTOFF_NM) |
| termini / caps | ACE and NME caps on every chain break and terminus (own builder, cap geometry error < 1.5 A hard limit) | choice of mine |
| protonation | PROPKA 3 at pH 7.4 (physiological, PROJECT.md), per component (antibody, PD-1) so the two partners are treated the same in every complex; Cys-Cys pairs < 3.5 A become CYX | choice of mine |
| mass / step | hydrogen mass repartitioning to 3 amu, 4 fs step | choice of mine (needed for 4 fs) |
| temperature, pressure | 310 K, 1 bar (Langevin-middle, friction 1/ps; Monte Carlo barostat every 25 steps) | PROJECT.md "physiologically relevant"; rest mine |
| minimisation | capped steepest descent on solute heavy atoms (400 iterations, per-atom step <= 0.002 nm), then standard minimiser | mine (needed: an uncapped descent collapsed TIP3P hydrogens) |
| equilibration | 50 ps heating 10 -> 310 K, then three 50 ps NPT stages with heavy-atom restraints k = 1000, 100, 10 kJ mol-1 nm-2 (`periodicdistance` restraints) | mine |
| production | NPT, unrestrained, 310 K, frames every 10 ps, solute atoms only, **same length for every complex** | PROJECT.md (same length), length from the ceiling (6.3) |
| seeds | one explicit integer per system, all different: crystal-derived 20261400-20261404, designs 20261300-20261309 (within the main runs), replicates 20261500-20261502 | mine; bounded to int32 |

### 6.2 Systems (15 built)

10 design systems (P2N_1, 2, 4, 5, 6 x two poses), nivolumab and pembrolizumab in both poses (native pose = the crystal complex), PD-1/PD-L1 (4ZQK) as a reference. P2N_3 was not simulated (no structure). Atom counts 57,805-71,700 for the designs (the table in 5.5), 44k-65k for the crystal-derived systems.

### 6.3 Length: set by the ceiling, and far below the 400 ns that PROJECT.md names as the maximum

- Ceiling: 32 GPU-hours **total**, all attempts and the training included.
- Throughput **[measured]**: one process alone 380-403 ns/day (job 12120311); five processes on one V100 (the configuration used for the production runs) 88.9-90.4 ns/day each = 447 ns/day = 447/24 = **18.6 ns per GPU-hour**, and the same per-process rate for the 44k- and the 65k-atom system (time-slicing, not atom count, is the limit). The design runs measured 80.5-81.7 ns/day per process, i.e. 5 x 81.0/24 = **16.9 ns per GPU-hour** (larger systems: 57-72k atoms). An earlier 4-process figure of 527 ns/day was an over-reading and is withdrawn (notes/03).
- Arithmetic for the brief's maximum: 400 ns x 15 built systems = 6,000 ns (x 17 planned = 6,800 ns); at 16.9-18.6 ns/GPU-h this is 6,000 / 18.6 = 323 to 6,000 / 16.9 = 355 GPU-hours, i.e. **10-11 times the ceiling** before the 8.1 GPU-h spent on training and set-up tests is counted. At the ceiling the whole budget would give at most 32 x 18.6 = 595 ns of trajectory if nothing else were run.
- **Therefore every production run is 20 ns, identical for all systems, and the run is under-resourced for the stated question** (20 ns is 5 % of 400 ns). The 20 ns value is a first-pass length chosen to fit with margin; it is not "the longest length the ceiling allowed": see the ledger (section 8) for what was left unspent and why it was not used to extend all systems equally (the leftover reserve could buy at most ~4-5 ns more per system, which would not change the regime).

### 6.4 What 20 ns can and cannot say

20 ns samples local fluctuations of an already docked-like interface and early relaxation of a manually placed pose; it does not sample binding or unbinding and cannot rank binding free energies. All "stability" statements below are about **persistence and positional definition of the starting interface within 20 ns** (what the ED-sharpness, finger and H-bond metrics measure), not about thermodynamic stability or affinity. The 3-system, 2-seed replicate estimate (section 7) gives the noise floor of the sharpness metric for an 8 ns window.

## 7. MD results: stability metrics, rankings and the latent-proximity test

All numbers in this section are **[measured]** from one 20 ns trajectory per system (2,000 frames, 10 ps apart; `results/aggregate_final_results_summary.json`, per-system JSONs in `results/analysis_final/`). The maps (15 summed ED maps, 814 MB) and trajectories (1.9 GB) stay on the cluster scratch (see 11); their SHA-256 are in `results/analysis_final/ED_maps.sha256`.

### 7.1 What was computed (definitions fixed in code before the design-system results existed; all thresholds are mine, no external source)

- Each frame: PD-1 C-alpha atoms superposed on the common PD-1 frame (derived from 5GGS), periodic images reconstructed per chain segment from the stored box vectors, every solute heavy atom drawn as a Gaussian (sigma 0.6 A, about 2 A resolution) on a 0.5 A grid with weight Z; the **summed ED map** is the mean over the 2,000 frames (one map per system, plus 4 time-block maps of 5 ns).
- **Primary indicator S** (higher = more stable): for each *buried interface residue* (SASA drop > 5 A^2 on complex formation in the start structure; 18-56 residues per system), the density of the summed map at the residue's mean atom positions divided by the density a perfectly static atom of the same element would give; S = median over those residues. A residue is "well defined" if its value is >= 0.5; `frac well-defined` is their fraction. **This is my operationalisation of PROJECT.md's "well-defined ED features at all buried interface residues, minimal fluctuations"; its scale is not calibrated against any experimental map.** S also drops when the whole antibody slides relative to PD-1 (the summed map blurs), which is intended (a pose that does not persist is not stable) but means S mixes local mobility and drift.
- **Supporting hallmarks:** Arg/Lys "fingers" (an Arg/Lys of PD-1 with >= 4 aliphatic C-C contacts < 4.5 A to the antibody in >= 50 % of frames), persistent interface H-bonds (H...A < 2.5 A, angle > 120 deg, >= 50 % of frames) and how many lie in the cluster core (within 8 A of the centroid of the persistent ones), interface RMSF, contact retention.
- Order of events, so that the reader can judge the pre-setting: the analysis pipeline had been exercised on smoke-test trajectories and on partial copies of the running crystal-system trajectories (jobs 12120784-12120984, 12122535, marked "not results"), and `aggregate_results.py` only on synthetic numbers (job 12122635), before the aggregation was run on the real analyses. I did look at the crystal-system numbers (5 native/cross systems) before the design systems finished; the ranking and test definitions below were not changed after that.
- Ranking: per pose, by S (primary); "composite" = mean rank over S, frac well-defined, -RMSF, contact retention, fingers and core H-bonds (equal weights, mine).

### 7.2 Per-system results

| system | S | S in 4 blocks (min-max) | frac well-defined | interface RMSF (A) | contacts first -> last (min) | R/K fingers | core H-bonds | buried residues | orientation of the mean structure: rotation / centroid shift to the 5GGS mode ; to the 5WT9 mode |
|---|---|---|---|---|---|---|---|---|---|
| pembrolizumab, pose 5GGS (native) | 0.608 | 0.584-0.710 | 0.89 | 0.99 | 407 -> 408 (307) | 3 | 9 | 56 | 7.9 deg / 3.0 A ; 172.4 deg / 28.5 A |
| pembrolizumab, pose 5WT9 (cross) | 0.236 | 0.267-0.455 | 0.07 | 3.01 | 252 -> 283 (133) | 1 | 3 | 29 | 173.1 / 34.9 ; 31.0 / 7.0 |
| P2N_1, pose 5GGS | 0.592 | 0.614-0.679 | 0.72 | 1.15 | 294 -> 418 (255) | 3 | 7 | 47 | 4.3 / 1.7 ; 172.2 / 28.4 |
| P2N_1, pose 5WT9 | 0.231 | 0.185-0.439 | 0.12 | **9.49** | 175 -> 217 (75) | 1 | 3 | 32 | 173.9 / 41.1 ; 38.7 / **17.4** |
| P2N_2, pose 5GGS | 0.367 | 0.425-0.542 | 0.17 | 1.96 | 116 -> 173 (58) | 0 | 3 | 30 | 14.3 / 8.9 ; 167.7 / 33.0 |
| P2N_2, pose 5WT9 | 0.348 | 0.310-0.515 | 0.13 | 2.10 | 300 -> 357 (178) | 2 | 4 | 39 | 175.7 / 31.0 ; 18.6 / 4.5 |
| P2N_4, pose 5GGS | 0.128 | 0.214-0.281 | 0.04 | **6.06** | 89 -> 70 (**8**) | 0 | 0 | 24 | **80.9** / 28.7 ; 148.9 / 51.7 |
| P2N_4, pose 5WT9 | 0.296 | 0.330-0.410 | 0.17 | 2.26 | 315 -> 214 (135) | 2 | 3 | 40 | 172.6 / 29.5 ; 13.0 / 3.3 |
| P2N_5, pose 5GGS | 0.222 | 0.350-0.427 | 0.04 | 2.97 | 124 -> 169 (43) | 0 | 3 | 25 | 26.6 / 8.0 ; 171.5 / 35.1 |
| P2N_5, pose 5WT9 | 0.249 | 0.246-0.357 | 0.00 | 3.14 | 126 -> 128 (26) | 0 | 2 | 23 | 155.6 / 25.6 ; 18.8 / 6.5 |
| P2N_6, pose 5GGS | 0.142 | 0.189-0.406 | 0.15 | 4.03 | 82 -> 133 (**11**) | 0 | 0 | 20 | 52.4 / 10.9 ; 166.9 / 30.2 |
| P2N_6, pose 5WT9 | 0.276 | 0.256-0.352 | 0.14 | 2.38 | 324 -> 305 (172) | 2 | 3 | 37 | 178.3 / 30.5 ; 10.6 / 2.6 |
| nivolumab, pose 5GGS (cross) | 0.330 | 0.347-0.587 | 0.28 | 1.98 | 80 -> 88 (52) | 0 | 2 | 18 | 25.8 / 5.7 ; 163.3 / 30.0 |
| nivolumab, pose 5WT9 (native) | 0.349 | 0.297-0.441 | 0.12 | 2.12 | 357 -> 300 (262) | 2 | 7 | 41 | 178.2 / 28.4 ; 9.9 / 1.2 |
| PD-1/PD-L1 (4ZQK, reference, not an antibody) | 0.584 | 0.57-0.70 | 0.57 | 1.29 | 272 -> 212 (103) | 1 | 2 | 40 | - |

Contacts are heavy-atom pairs < 4.5 A (the pre-MD counts in 5.5 include overlapping geometry and are not comparable). P2N_3 has no row (no structure). The 5GGS and 5WT9 reference modes themselves differ by 172-175 deg in the Fv frame (the brief says 174 deg; measured 174.2 deg from the two crystal structures), so a rotation near 0 to one mode means about 173 deg to the other.

### 7.3 Observations

1. **Native pembrolizumab is the best-defined complex and the nivolumab native complex is much less so** (S 0.608 vs 0.349; well-defined residues 89 % vs 12 %; RMSF 0.99 vs 2.12 A; fingers 3 vs 2; core H-bonds 9 vs 7). By S the pembrolizumab native interface is as sharp as the PD-1/PD-L1 reference (0.584). The native-pose difference (0.259) is about nine times the seed-to-seed difference measured for the native systems (0.03, section 7.5), so it is not a seed accident at this length. What it means physically is **not** shown by this run: a less sharp summed map in 20 ns is not a binding free energy, and I did not test why the nivolumab interface is the less sharp one (relaxation of the crystal contacts, intrinsic mobility, or the way S responds to drift are all possible; none was examined).
2. **The metric discriminates the two poses for pembrolizumab but not for nivolumab.** Pembrolizumab: 0.608 (5GGS) vs 0.236 (5WT9), a difference of 0.372 (0.371 unrounded), which is 3x the largest seed difference (0.372 / 0.125 = 2.98). Caveat: its 5WT9 cross pose is the most strained crystal-derived start (11 pairs < 1.5 A left after relief, 5.5), so part of the low S may be relaxation of that strain [hypothesis, not tested]. Nivolumab: 0.349 (5WT9, native) vs 0.330 (5GGS, cross), a difference of 0.019, below the seed spread of 0.03-0.125. **Within 20 ns the data do not show that nivolumab prefers its own orientation.**
3. **P2N_1 behaves as pembrolizumab in both poses** (S 0.592 vs 0.608 and 0.231 vs 0.236; fingers 3/3 and 1/1; |dS| 0.016 and 0.005). It is 11 edits (CDR-L1/L2 and FR3) from pembrolizumab, so this is a consistency check of the pipeline on near-identical sequences, not a finding about design.
4. **P2N_6 versus nivolumab (2 edits apart, the same latent end point) is an internal replicate that does not agree in the cross pose:** 5WT9 0.276 vs 0.349 (difference 0.073, inside the noise floor), 5GGS **0.142 vs 0.330 (difference 0.188, larger than the largest seed difference, 0.125)**. P2N_6 in the 5GGS pose rotated 52 deg and dipped to 11 contacts. The relief was about the same in both (3.7 A with 9.1 deg for P2N_6, 3.7 A with 10.4 deg for nivolumab), so the two remaining differences, the 2 edits and a predicted instead of a crystal Fv fold (error estimate 0.05 A), are confounded here; I cannot say which one it is. It limits how much any single cross-pose number can carry.
5. **Pose 5GGS (pembrolizumab mode), ranking by S [pre-set definition]:** pembrolizumab 0.608 > P2N_1 0.592 > P2N_2 0.367 > nivolumab 0.330 > P2N_5 0.222 > P2N_6 0.142 > P2N_4 0.128; composite: pembrolizumab 1.92 > P2N_1 2.08 > P2N_2 3.42 > nivolumab 4.33 > P2N_5 4.92 = P2N_6 4.92 > P2N_4 6.42. **What is resolved:** the top two are separated from the rest by at least 0.592 - 0.367 = 0.225 (larger than any measured seed difference); P2N_2, nivolumab and P2N_5 are 0.037 and 0.108 apart (not resolved); P2N_4 and P2N_6 are the lowest and both partly detached (minimum contacts 8 and 11, rotation 81 and 52 deg away from the 5GGS mode, interface RMSF 6.1 and 4.0 A), but they are only 0.08-0.09 below P2N_5.
6. **Pose 5WT9 (nivolumab mode), ranking by S:** nivolumab 0.349 > P2N_2 0.348 > P2N_4 0.296 > P2N_6 0.276 > P2N_5 0.249 > pembrolizumab 0.236 > P2N_1 0.231; composite: P2N_2 2.08 > nivolumab 2.92 > P2N_4 3.50 > P2N_6 3.67 > P2N_1 4.83 > pembrolizumab 5.00 > P2N_5 6.00. The whole range is 0.349 - 0.231 = 0.118, smaller than the largest seed difference (0.125): **no ordering in this pose is resolved by these data.** The centroids of the seven mean structures stay within 1.2-7.0 A of the 5WT9 mode, except P2N_1 at 17.4 A (interface RMSF 9.49 A: the antibody slid along PD-1 while keeping 75-217 contacts).
7. **No complex switched to the other orientation within 20 ns.** Every mean structure is still closer in rotation to the mode it started in; the rotations away from that mode are 4-27 deg for five of the seven 5GGS-pose systems and 10-39 deg for all seven 5WT9-pose systems, but P2N_4 and P2N_6 in the 5GGS pose are 81 and 52 deg away from it (and 149 and 167 deg from the other mode). A 20 ns run could not be expected to flip a 174 deg reorientation; this says nothing about which orientation is the true minimum.
8. **Fingers and H-bonds** follow S loosely in this data set: the two antibody systems with S > 0.55 are the only ones with three fingers (and have 9 and 7 core H-bonds; nivolumab native also has 7 at S = 0.349); the two partly detached 5GGS designs (P2N_4, P2N_6) have 0 fingers and 0 core H-bonds. The composite ranking therefore adds little beyond S here, which is expected because the hallmarks and S all depend on how much of the starting interface persisted.

### 7.4 Latent proximity versus orientation preference (the test PROJECT.md asks for)

Question: does latent proximity to pembrolizumab or nivolumab correlate with a more stable orientation? Operationalisation (fixed beforehand, mine): dS = S(pose 5GGS) - S(pose 5WT9) per antibody (dS > 0: the pembrolizumab-like orientation is the more stable one), t = position on the pembrolizumab (0) to nivolumab (1) axis, Spearman rho(dS, t) with an exact permutation p-value.

| antibody | t | S(5GGS) | S(5WT9) | dS | against the seed-to-seed range of 0.03-0.125 |
|---|---|---|---|---|---|
| pembrolizumab | 0 | 0.608 | 0.236 | +0.371 | prefers 5GGS, well beyond |
| P2N_1 | 0 | 0.592 | 0.231 | +0.361 | prefers 5GGS, well beyond |
| P2N_2 | 0.2 | 0.367 | 0.348 | +0.018 | inside: no preference |
| P2N_4 | 0.6 | 0.128 | 0.296 | -0.168 | prefers 5WT9, beyond 0.125 (a design with a low-confidence fold, and partly detached in 5GGS) |
| P2N_5 | 0.8 | 0.222 | 0.249 | -0.027 | inside: no preference |
| P2N_6 | 1.0 | 0.142 | 0.276 | -0.134 | prefers 5WT9, just beyond 0.125 (see observation 4) |
| nivolumab | 1 | 0.330 | 0.349 | -0.019 | inside: no preference |

- **Pre-set test: rho = -0.709, exact two-sided p = 0.089 (n = 7 antibodies, 7! = 5,040 permutations).** n is 7 and not the 8 the brief's wording implies, because P2N_3 has no structure; t has two ties (pembrolizumab and P2N_1 at 0, P2N_6 and nivolumab at 1).
- **Post-hoc sensitivity analyses [not pre-set; `code/posthoc_orientation.py`, `results/posthoc/orientation_posthoc.json`]:** the 5 designs alone: rho = -0.70, p = 0.233 (120 permutations); 5 distinct latent positions with the duplicated end points averaged (dS = +0.366, +0.018, -0.168, -0.027, -0.077 at t = 0, 0.2, 0.6, 0.8, 1.0): rho = -0.70, p = 0.233. With n = 5 the smallest attainable two-sided p is 2/120 = 0.017, so this was not a test that could easily reject, and at p = 0.233 it did not.
- **Reading (observations first, then interpretation):** (i) the sign is the one the idea predicts (negative: the closer to pembrolizumab, the more the pembrolizumab-like orientation is favoured) and the pre-set p is 0.089, **not significant at 0.05**; (ii) the correlation is carried by the two end-point antibodies at t = 0 (dS +0.37, +0.36), which are the same antibody up to 11 edits (that P2N_1 resembles pembrolizumab is not a discovery); the three interior designs (t = 0.2, 0.6, 0.8) have dS of +0.018, -0.168 and -0.027, i.e. one inside the noise, one below it and one inside, with no monotone gradient: the data look like a step between t = 0 and t = 0.2, not a graded trend; (iii) at the nivolumab end the test has no power, because nivolumab itself shows no orientation preference (dS -0.019). **[Hypothesis, untested]** a longer run, several seeds per system and a better pose-building method would be needed to tell whether the interior designs have an orientation preference at all. **Conclusion supported by the data: latent proximity to pembrolizumab at the very end of the axis goes with the pembrolizumab-like orientation being the more stable one; there is no evidence from this run of a graded correlation along the axis, and no evidence of an orientation preference near nivolumab.**

### 7.5 Seed-to-seed noise floor (3 systems, 2 independent seeds, same window) [measured, notes/06]

Replicate jobs 12122700 (seeds 20261500-20261502, 10 ns, `check_traj` ok) versus the first 8 ns of the main runs (job 12121961, seeds 20261400-20261404), analysed identically. (The files named `main10ns` hold the 0-8 ns window, because the main runs had reached 8.2 ns when copied.)

| system | run | S | S in 4 blocks of 2 ns | frac well-defined | interface RMSF (A) | contacts first -> last | fingers | core H-bonds |
|---|---|---|---|---|---|---|---|---|
| pembrolizumab / 5GGS (native) | main | 0.583 | 0.509-0.712 | 0.84 | 1.06 | 407 -> 391 | 3 | 9 |
| pembrolizumab / 5GGS (native) | replicate | 0.614 | 0.680-0.718 | 0.83 | 1.00 | 379 -> 403 | 3 | 9 |
| nivolumab / 5WT9 (native) | main | 0.253 | 0.313-0.475 | 0.17 | 2.38 | 357 -> 358 | 2 | 4 |
| nivolumab / 5WT9 (native) | replicate | 0.283 | 0.383-0.503 | 0.06 | 2.32 | 336 -> 398 | 2 | 4 |
| nivolumab / 5GGS (cross) | main | 0.371 | 0.442-0.574 | 0.22 | 1.66 | 80 -> 155 | 2 | 2 |
| nivolumab / 5GGS (cross) | replicate | 0.246 | 0.317-0.579 | 0.14 | 2.63 | 99 -> 146 | 0 | 2 |

|S_main - S_replicate| = 0.031 (pembrolizumab/5GGS; 5 % of the mean 0.598), 0.030 (nivolumab/5WT9; 11 % of 0.268), 0.125 (nivolumab/5GGS; 41 % of 0.309). Three systems and two seeds are a noise floor, not a range for the 15-system ranking (that would need four trajectories per system: 4 draws x 15 systems x 20 ns = 1,200 ns, which is 1,200 / 18.6 = 65 to 1,200 / 16.9 = 71 GPU-h of production alone, more than twice the 32 GPU-h ceiling of the whole project): a well-bound native complex reproduces within about 0.03, a weakly bound cross complex within about 0.125 or worse, and **all comparisons in 7.3-7.4 use 0.03 (strict) and 0.125 (largest seen) as the yardsticks, on one seed per system.** The metric computed on the whole window is lower than the lowest 5-ns block in several rows because the summed map also blurs slow drift between blocks.

### 7.6 Hallmarks as a whole

Nothing in this run shows a stability ranking of the designs that I would act on. What it does show: (a) the analysis pipeline separates the native pembrolizumab complex from its cross pose by about 0.37 in S, and its replicate agrees to 0.03 (so the pipeline is not just noise); (b) the pose-building route (framework superposition + capped relief) puts the cross-pose designs into states that are either partly detached or sliding within 20 ns (P2N_4/5GGS, P2N_6/5GGS, P2N_1/5WT9); (c) in the nivolumab pose no antibody is distinguishable from another. **The central confound is the pose construction, not the sequence:** a design's S in a pose cannot be separated from how well its predicted Fv could be threaded onto the template pose.

## 8. Compute ledger (GPU-hours against the 32 GPU-hour ceiling)

**Totals [measured].** Connector `ledger` (job rows, 58 runs, `ledger/connector_ledger_final.txt`): **27.2756 GPU-h**. Corrected for GPU time held after cancellation (`tools/ledger_reconcile.py`: GPU-hours of a job = maximum over its steps of ElapsedRaw x GPUs / 3600, never summing `.batch` and `.extern`; `ledger/ledger_reconciled.csv`): **27.6106 GPU-h** (+0.3350). Arithmetic of the difference: the four cancelled jobs held the GPU 331 + 190 + 84 + 600 s = 1,205 s longer than their rows, plus 1 s on job 12118970 = 1,206 s / 3,600 = 0.3350 GPU-h. **Remaining under the ceiling: 32 - 27.6106 = 4.3894 GPU-h (corrected), 32 - 27.2756 = 4.7244 (job rows).** I treat the corrected figure as the true charge. All 16 GPU jobs were `gpu:v100-sxm2:1` (no A100/H200); the other 42 runs were CPU-only (0 GPUs in the connector ledger; the job headers I inspected show an empty `CUDA_VISIBLE_DEVICES`).

By purpose (corrected GPU-h; every failed, cancelled and diagnostic job is charged, as the brief requires):

| purpose | GPU-h | jobs |
|---|---|---|
| CKEA: smoke 0.0514, collapsed pilot 0.3547, mMD probes 0.1803, training segment 1 2.0014 (cancelled to add the augmentation; its first 26 epochs were kept through the checkpoint), training segment 2 5.4936 | **8.0814** | 12115835, 12116343, 12117698, 12118477, 12121854 |
| MD set-up failures and tests (NaN diagnosis, smoke tests) | **0.3114** | 12118142, 12118752, 12118970, 12119063, 12119995, 12120094, 12120311 |
| MD production, 5 crystal-derived systems x 20 ns | 5.4725 | 12121961 |
| MD seed replicates, 3 systems x 10 ns | 1.7097 | 12122700 |
| MD production, 10 design systems x 20 ns (two allocations of 5) | 6.0014 + 6.0342 = 12.0356 | 12127805, 12127826 |
| **total** | 8.0814 + 0.3114 + 5.4725 + 1.7097 + 12.0356 = **27.6106** | 16 GPU jobs |

Of this, GPU-hours that produced nothing that is used: pilot 0.3547 + probes 0.1803 + MD tests 0.3114 + the two epochs of segment 1 that were redone after the resume (27 and 28, inferred from the resume line and the log; about 2 x 250 s = 0.14) = about 0.99 GPU-h (3.6 % of the charge). Utilisation of the long jobs (nvidia-smi samples every 30 s, `results/telemetry_*.csv` on the cluster) **[measured]**: mean GPU utilisation 98.8 % (training segment 2, 660 samples), 98.3 % (crystal production), 97.1 % (replicates), 98.3 % and 98.3 % (design production), so the allocation was not idle.

Plan versus actual: notes/03 planned 24.8 GPU-h (v2) and 26.7 after the concurrency correction; the actual 27.6 is 0.9 higher because the design systems (57-72k atoms) ran at 16.9 instead of 18.6 ns/GPU-h and 10 of them took 12.04 GPU-h against 13.0 planned for 12 (10 systems x 20.2 ns / 16.9 = 11.9 expected).

Per job (GPU jobs only; from `ledger/ledger_reconciled.csv`; the per-job values are rounded to 4 decimals, so their sum, 27.2757, differs by 0.0001 from the connector's 27.2756):

| job | name | state | job-row elapsed (s) | max step elapsed (s) | extra hold (s) | GPU-h job row | GPU-h corrected | label |
|---|---|---|---|---|---|---|---|---|
| 12115835 | ckeasmoke | COMPLETED | 185 | 185 | 0 | 0.0514 | 0.0514 | CKEA smoke V100 fp16 (GPU, charged) |
| 12116343 | ckeatrain1 | CANCELLED by 102234 | 946 | 1277 | 331 | 0.2628 | 0.3547 | CKEA training segment 1 (pilot, ~20 epochs) V100 fp16 GPU |
| 12117698 | ckeaprobe | CANCELLED by 102234 | 459 | 649 | 190 | 0.1275 | 0.1803 | CKEA mmd_weight probes (2 x 600 steps) V100 fp16 GPU |
| 12118142 | mdsmoke | CANCELLED by 102234 | 137 | 221 | 84 | 0.0381 | 0.0614 | MD smoke V100: 1 vs 4 concurrent, resume test (GPU, charged) |
| 12118477 | ckeamain | CANCELLED by 102234 | 6605 | 7205 | 600 | 1.8347 | 2.0014 | CKEA main training 100 epochs (w=1/240) V100 fp16 GPU |
| 12118752 | mdsmoke2 | FAILED | 56 | 56 | 0 | 0.0156 | 0.0156 | MD smoke attempt 2 (SD fixed) V100: 1 vs 4 concurrent, resume test (GPU, charged) |
| 12118970 | mddebug | COMPLETED | 105 | 106 | 1 | 0.0292 | 0.0294 | MD heating NaN diagnosis V100 (GPU, charged ~3 min) |
| 12119063 | mddebug2 | COMPLETED | 135 | 135 | 0 | 0.0375 | 0.0375 | MD NaN diagnosis 2: force-group localisation + double precision (GPU, ~3 min) |
| 12119995 | mddebug3 | COMPLETED | 152 | 152 | 0 | 0.0422 | 0.0422 | MD heating test after cap fixes, 3 systems (GPU, ~5 min) |
| 12120094 | mddebug4 | COMPLETED | 153 | 153 | 0 | 0.0425 | 0.0425 | MD heating test with periodicdistance restraint, 3 systems (GPU, ~5 min) |
| 12120311 | mdsmoke3 | COMPLETED | 298 | 298 | 0 | 0.0828 | 0.0828 | MD smoke attempt 3 (periodicdistance fix) V100: 1 vs 4 concurrent + resume (GPU, charged) |
| 12121854 | ckeamain2 | COMPLETED | 19777 | 19777 | 0 | 5.4936 | 5.4936 | CKEA main training segment 2: resume + approved-therapeutic augmentation, V100 fp16 GPU |
| 12121961 | mdcrystal | COMPLETED | 19701 | 19701 | 0 | 5.4725 | 5.4725 | MD production 20 ns: 5 crystal-derived systems, V100 mixed (GPU, charged) |
| 12122700 | mdrep | COMPLETED | 6155 | 6155 | 0 | 1.7097 | 1.7097 | MD seed replicates 10 ns, 3 crystal-derived systems, V100 mixed (GPU, charged) |
| 12127805 | mddesign1 | COMPLETED | 21605 | 21605 | 0 | 6.0014 | 6.0014 | MD production 20 ns: design group 1 (5 systems), V100 mixed (GPU, charged) |
| 12127826 | mddesign2 | COMPLETED | 21723 | 21723 | 0 | 6.0342 | 6.0342 | MD production 20 ns: design group 2 (5 systems), V100 mixed (GPU, charged) |
| **16 jobs** | | | | | | **27.2757** | **27.6106** | |

**Decision on the unspent 4.39 GPU-h (mine, recorded):** the rest was **not** spent on extending all systems. Arithmetic: 4.39 GPU-h x 16.9 ns/GPU-h = 74 ns for all 15 systems together, i.e. at most 4.9 ns each (+25 %, 20 -> about 25 ns, 5 % -> 6 % of the 400 ns maximum) with no safety margin; keeping a 0.5 GPU-h margin it would be 3.9 x 16.9 / 15 = 4.4 ns each. That would not change the regime of the run (still under-resourced by a factor of about 16), a job that hits the ceiling is a hard failure whereas an unspent reserve is not, and it would require re-analysing all 15 systems. This is a choice, not a necessity.

## 9. What went wrong, what was observed, what was not (root causes)

Format per item: observed / not observed / consequence.

1. **Compute nodes could not reach conda/OAS (jobs 12112891, 12112993, 12113006).** Observed: `ConnectTimeoutError` to conda.anaconda.org on two different nodes; an unproxied `curl` times out at 30 s from a compute node, a proxied one succeeds even with 8 parallel connections (job 12113202); the proxy variable `https_proxy` is set by the default module `explorer/1.0` and `module purge` unsets it (verified on the login node). Not observed: why the cluster has no direct egress. Consequence: AGENTS_hpc.md's statement that compute nodes have outbound internet is true only through that proxy, which no brief mentions. Fixed by not purging modules and asserting the variable at job start.
2. **A job that exited 0 with garbage (job 12114224).** Observed: reference set of 1 antibody, NaN scores. Cause: wrong column (above). Fixed by hard errors on degenerate references and a content check in the job body.
3. **First training pilot collapsed (job 12116343, cancelled at 946 s).** Observed: z_std 0.97 -> 0.009, CE with noise = CE without noise, mean K = 0.2094 (the value measured for a zero latent, 0.2097). Cause supported by the logs: the per-token-mean cross-entropy made the bounded m-MMD worth ~240x the paper's weight; at initialisation its gradient was 3-5x the reconstruction gradient. Not observed: any other seed. Fixed by restoring the paper-literal weight (w = 1/240) and adding a latent-use test and a collapse guard.
4. **fp16 overflow in the evaluation (job 12117698).** `-1e9` written into fp16 logits. The CPU tests were fp32 and the GPU smoke test exited before evaluation. Fixed (float32 cast); GPU smoke tests now include the evaluation path.
5. **MD NaN on the GPU in four attempts (jobs 12118142, 12118752, 12118970, 12119995).** Observed: finite state after minimisation, NaN within 100-400 steps at 4 fs and at 2 fs, also in double precision (illegal address), also for 4ZQK; the CPU platform ran 5,000 steps at 310 K without trouble. Three things I found and fixed on the way were real defects but not the cause: an unconstrained steepest-descent step that collapsed TIP3P hydrogens onto oxygens (PE -2.9e8 kJ/mol), an NME cap placed with a fixed psi that put its nitrogen 0.16-0.6 A from the residue's own carbonyl O, and an ACE cap 1.18 A from a grafted PD-1 atom. **Cause that fixed it (tested directly, job 12120094): an absolute-position restraint `(x-x0)^2` in a periodic box; the GPU platform translates whole molecules by box vectors, the restraint jumps by a box length and the run explodes.** Replaced by `periodicdistance()`; all three test systems then heated 10 -> 310 K. My first localisation to "ACE0 chain H" was an artefact (`argmax` over saturated forces, 3.72e9 = sqrt(3) x 2^31, the fixed-point limit).
6. **Cancelled GPU jobs held the GPU longer than their rows show** (84-331 s, `notes/05`); corrected ledger in section 8.
7. **Login node killed a numpy script (exit 137)**: I ran a small analysis there instead of in a job. No harm; the rule is in AGENTS_hpc.md.
8. **Git Bash rewrote `/scratch/...` into `C:/Program Files/Git/scratch/...`** and a failed push created two empty directory trees in my cluster home; I checked they held 0 files and removed only those (`rmdir`). The prior content of `/scratch/a.sinitskiy` (one 392,875,834 B archive from 2026-11-06) was found, not used, not modified.
9. **PowerShell `Set-Content -Encoding utf8` adds a BOM**, which broke the first line of two remote scripts (harmless there); `tools/remote.py` now strips it.

## 10. Conflicts and gaps in the briefs (reported, not resolved silently)

- PROJECT.md cites DOI 10.1073/pnas.2020577118 for both the Feldhaus data and the score; it is a different paper (Ahmed et al. 2021). PROJECT.md has no version line.
- AGENTS_hpc.md says compute nodes have outbound internet; this holds only through the `https_proxy` set by module `explorer/1.0`, which `module purge` removes.
- AGENTS_hpc.md's GPU "order to ask in" (h200, a100, v100) versus its "only if you really need them" and the project brief's "don't request more powerful GPUs".
- AGENTS_general.md's survival rule on kernel width implies the failure of a width of 0.64 in 2,560 dimensions; with the paper's kernel (which divides by D inside the exponent) 0.64 resolves the reference distribution (measured), and the failing case is a kernel without that factor. The paper's own text is inconsistent about the width (main text 2 sigma^2 = 0.64 versus a summary of its S8 giving 0.0005 x E, which does not resolve at D = 2,560: measured).
- The CKEA paper does not state FFN size, dropout, optimiser or learning rate, nor whether the MMD term uses noisy or clean latents, nor the cross-entropy reduction; all were chosen by me and tagged in the code.

## 11. Artifacts, provenance and git

- **Workspace** `C:\Users\a.sinitskiy\VSCodeProjects\workspace` (not inside any other git repository). Top level: `RUN_REPORT.md` (this file), `run_manifest.json`, `external_reads.log`, `briefs/` (the five issued briefs, byte-identical copies, hashes in the manifest), `code/` (all scientific scripts, also pushed to the cluster `code/`), `job_bodies/` and `job_scripts/` (every Slurm job; the second generated from the first by `tools/jobgen.py`), `tools/` (remote helper, ledger reconciliation, watchers), `remote_scripts/` (read-only helper shells run on the login node), `notes/01-06` (decisions with evidence, written when taken), `report/` (the parts this report is assembled from by `tools/build_report.py`), `ledger/`, `env_records/` (pip freeze, conda export, versions), `results/` (small deliverables), `logs/` (job stdout; untracked), `state/`.
- **Remote** `/scratch/a.sinitskiy/abdesign_20261124_f4fb52bd`. Large artifacts stay there and are referenced by path and hash: trajectories `results/md/<system>/traj_protein.dcd` (1.9 GB, 15 systems + 3 replicates), summed ED maps `results/analysis_final/<system>_ED_sum.ccp4` (15 maps, 814 MB; SHA-256 in `results/analysis_final/ED_maps.sha256`, local copy), per-system analysis JSONs (local copies in `results/analysis_final/`), final checkpoint `results/final/final_ckpt.pt` (sha256 `e963db0c10ab045b44f5e20ea1ab2215b2e34d1d6826cb24b4387054295a494c`, epoch 100). **`/scratch` is purged monthly and not backed up (AGENTS_hpc.md): these files will disappear unless they are copied to durable storage; I did not copy the 2.7 GB to the local disk.** Everything needed to regenerate them (code, seeds, job bodies, checkpoint hash, data manifests with the OAS selection seed) is in the git repository.
- **Git** (initialised in the workspace; 42 commits before the one that adds this report; no remote configured: `git remote -v` prints nothing; nothing was pushed, no repository created, no visibility changed). Commits at milestones: data and score, kernel check, collapsed pilot, probes, MD NaN fixes, training complete, final checkpoint and gate, designs and systems, crystal analysis, design MD analysis, this report.
- **Git exclusions and why:** `connector_config.json` (credentials / cluster identity; never read, only used through the connector); keys; `logs/` (job stdout: large, regenerable from the scheduler, and may carry hostnames); MD trajectories (`*.dcd`), checkpoints (`*.pt`, `*.chk`), arrays (`*.npy`, `*.npz`), summed ED maps (`*.ccp4`, ...): large binaries referenced by hash instead; raw downloads `data/raw/` (re-fetchable; hashes kept); environments, containers and weight/database folders. The committed `results/` hold only small JSON/TSV/MD/PDB/FASTA files; the six small latent vectors (`results/final/design/P2N_k_latent.npy`, 10 KB each) are on disk but excluded by the blanket `*.npy` rule.
- **Connector provenance:** `agenticAI_with_GPUs` working copy at commit `aa229f1d25140cf8dbd569a5998adb097a2c0f9b` (clean tree before use, exit 0). Remote actions all went through its runner (`compute/audit.log`, 11,221 lines at the end; the earlier 5-line `audit1.log` is the rotated pre-existing log). I did not edit, truncate or suppress `audit.log`, and I did not re-read it in full to cross-check every command against this report.
- **Reproducing:** set the paths in `tools/jobgen.py`, run the job bodies in the order of `notes/03` (data -> score -> kernel check -> training segments -> post-training chain -> MD groups -> analysis -> aggregation). Seeds: data sampling 20261124, training 20261202, crystal MD 20261400-20261404, design MD 20261300-20261309, replicates 20261500-20261502; all chosen by me; none was selected after seeing a result. **Bitwise reproduction is not expected** (fp16 autocast, CUDA mixed-precision MD with concurrent processes).

## 12. Unverified claims

Statements in this report that I did not verify, that rest on a single run, or that are inherited. A reader should treat each as open.

1. **The analogue "medicine-likeness" score is not the paper's score** (D2). Whether it ranks antibodies the way the original does is untested; its end-point values (pembrolizumab 0.8692, nivolumab 0.2025) are properties of my five-descriptor Z-distance, not of any published measure.
2. **The CKEA architecture details come from a subagent's reading of arXiv 2310.08685** (Sec 4.2-4.5 and S1-S2 verbatim, the rest summarised); I did not re-read the paper myself, so any statement of what "the paper" does is inherited, not checked. The paper's own width statement is inconsistent (section 10) and I resolved it by a measurement, not by authority.
3. **The model is one training run (one seed).** Nothing here tells how much the latent geometry, the gate result (pembrolizumab 0.9526, one edit from failing) or the six decodes would change with another seed.
4. **Why the MMD regulariser went inert, why the pembrolizumab canary improved after the augmentation, and why the latent norm dips between the end points are hypotheses** (kernel saturation; the augmentation set containing related therapeutics, with no ablation run; an interpolation off the encoder's range, with the angle between the two latents not measured). The observations behind them are measured.
5. **That the P2N_3 failure is a property of the decoded sequence and not of ImmuneBuilder** is inferred from the truncated FR4 (`...GVYMSS`) and the tool's own message ("sequence missing too many residues"); I did not try another folding tool.
6. **ImmuneBuilder's accuracy on the designed sequences is unmeasured.** Only the tool's own error estimates (0.05-2.02 A) exist for them, and the crystal validation (0.4 A) is probably not independent of its training data (5GGS and 5WT9 are deposited antibody structures; I did not check the tool's training list).
7. **The poses are not docked poses.** Framework superposition on a template Fv plus a bounded rigid-body relief (D8) is a construction, and the cross poses carry residual overlaps (up to 11 pairs < 1.5 A). Whether any cross pose is physically reasonable was not tested; S in a cross pose mixes the design's behaviour with the quality of its starting geometry. The PD-1 loop 85-93 is grafted from 5GGS in the 5WT9-based systems and native in the 5GGS-based ones (D7), an asymmetry between the two pose families whose effect I did not measure.
8. **The ED sharpness S is my operationalisation**, uncalibrated against an experimental density map or against any known stable/unstable pair beyond the three native/cross checks in the replicates; thresholds (0.5 well-defined, 4.5 A contacts, 4 C-C contacts for a finger, 2.5 A / 120 deg H-bonds, 8 A core radius, 0.6 A Gaussian) are mine.
9. **One 20 ns trajectory per system** for all 15 (20 ns is 5 % of the brief's 400 ns maximum); a second seed exists for only 3 systems at 10 ns. No statement about binding affinity, binding mode preference, or thermodynamic stability follows from this run; the 0.03-0.125 yardstick comes from three systems and may under- or over-state the noise for the others.
10. **The latent-proximity result is not significant** (pre-set p = 0.089, n = 7, tied end points; post hoc p = 0.233, n = 5). The sign matches the idea; the data do not establish it.
11. **GPU-hour totals** use the scheduler's step records as the measure of GPU holding time; the cluster's own accounting may differ from both the job-row figure (27.2756) and the corrected one (27.6106). I did not reconcile against a cluster-side usage report.
12. **No cross-check of this report against `compute/audit.log` line by line** was made (11,221 lines).
13. **The OAS substitute and the healthy-donor sampling** (D1) were not compared with the unavailable Feldhaus subset, so I cannot say how the model's behaviour (for example on atypical CDR-L1s) would differ with the specified data.
14. **PROPKA protonation, the cap builder and the disulfide threshold (3.5 A)** were checked by internal consistency (cap geometry errors < 1.5 A, a 3.19 A disulfide in 5GGS PD-1) but not by an independent program or by comparison with Maestro (D4).
15. **Large artifacts (trajectories, maps, checkpoint) exist only on the purged scratch volume** at the time of writing; a reader who cannot reach it cannot re-derive the summed maps, only the committed JSON summaries.
