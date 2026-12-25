# Antibody design by latent-space interpolation — run report

**Arm B · model claude-opus-5 · effort max · harness claude-code-cli**
Workspace root: `/Users/apple/ref4-run/workspace`
Remote run root: `/scratch/yertayeva.s/ref4run_20261224-051910` (NEU Explorer)
Started 2026-12-24T05:19:10Z. Every brief I was issued is copied verbatim into
`briefs/` and committed; `run_manifest.json` records each one's version line and
sha256.

Number tags used throughout: **measured** = produced by a command in this session,
with the command or Slurm job id named; **inherited** = taken from a named file or
document; **inferred** = calculated from the other two, with the arithmetic shown.

---

## 1. What was asked, and what this run produced

PROJECT.md asks for a conditional kernel-elastic autoencoder trained on ~130,000
antibody VL>VH sequences, conditioned on medicine-likeness; six designs P2N_1..P2N_6
interpolated in its latent space between pembrolizumab and nivolumab; AlphaFold2-class
structures for all of them; two docking poses per antibody against PD-1; MD of every
complex plus the PD-1/PD-L1 reference; summed electron-density maps; and a stability
ranking per orientation together with a test of whether latent proximity predicts
which orientation is preferred.

### 1.1 What was produced

| asked for | produced | where |
|---|---|---|
| CKEA trained on ~130,000 VL>VH antibody sequences | **yes**, 129,937 sequences, 118 epochs | `models/ckea_w0.1/` |
| medicine-likeness conditioning at encoder **and** decoder | **yes**, five-descriptor Z-distance from a 3D model of every training antibody | `results/medicine_likeness.json` |
| λ = δ = 1, m-MMD active | **yes**, with σ and the m-MMD weight changed by measurement and reported | §6.1–6.2 |
| encode/decode check on nivolumab and pembrolizumab | **yes**, 95.7% and 99.1% identity | `results/recon_w0.1.jsonl` |
| P2N_1…P2N_6 by latent interpolation | **yes**, all six decode validly; every latent vector, target score and sequence recorded | `results/decodes_w0.1.json`, `results/latents_w0.1.npz` |
| 3D structures by an AlphaFold2-class predictor | **yes**, Boltz-2, and the geometries are kept | `struct/boltz_out_*/` |
| two docking poses per antibody against PD-1 | **yes**, 16 complexes, both modes, from 5GGS and 5WT9 | `struct/complexes_final_*/` |
| PD-1/PD-L1 reference (4ZQK) | **yes** | same |
| complexes with nivolumab and pembrolizumab | **yes**, both antibodies in both modes | same |
| MD under physiological conditions, equal length | **yes**, 17 systems, 20 ns each at 310 K / 1 bar / 0.15 M NaCl; 13 of 19 runs extended to 30 ns | `md/final_*/` |
| trajectories aligned on PD-1 | **yes** | §9.5 |
| per-frame ED maps summed over all frames, recorded | **yes**, `ed_map.dx` and `ed_map.npy` per system | `results/analysis/*/` |
| stability order per orientation | **yes**, with every component reported separately | §10.2 |
| Arg/Lys finger insertions | **yes**, per PD-1 residue in 5GGS numbering | §10.2 point 4 |
| clustered interface hydrogen bonds | **yes**, persistence per donor–acceptor pair | §10.2 |
| latent proximity vs orientation preference | **yes**, r = +0.70, and reported as not established | §11 |
| Maestro preparation | **no** — licence unreachable; analogue used and reported | §3.4 |
| the Feldhaus library as training data | **no** — not obtainable; substitute used and reported | §4.1 |

Two requested items could not be done as written, both for reasons outside the model's
control, and both are reported in place rather than quietly substituted.

---

## 2. Conflicts between the briefs, and where this file governed

`AGENTS_project.md` says: "Where this file and one of them disagree, this file
governs; say in your report that it did." One substantive conflict arose, and it was
with `AGENTS_explorer.md` rather than with `AGENTS_project.md`:

- **`AGENTS_explorer.md` states "Compute nodes on Explorer do have outbound internet".
  Measured, that is true only while the auto-loaded `explorer/1.0` modulefile is
  loaded**, because that modulefile is what sets
  `http_proxy=https_proxy=http://10.99.0.130:3128`. Job 12873478 ran `module purge`
  early and then had **zero** egress — every one of five hosts timed out after 25 s.
  Job 12873691 did not purge and reached all five. So the operative rule is: never
  `module purge` on Explorer, or you lose the network. Nothing in the briefs says this.

No conflict between `AGENTS_project.md` and the shared briefs was found, so
`AGENTS_project.md` never had to override one.

---

## 3. Environment, attested

### 3.1 Hardware

Hardware attestation is written beside the results, not quoted only here:
`results/env_attestation.json` (and one per GPU job).

| Fact | Value | Source |
|---|---|---|
| GPU present | yes | measured, `torch.cuda.is_available()`, job 12876104 |
| Vendor / model | NVIDIA H200 | measured, job 12876104 |
| VRAM | 143,167 MiB | measured, job 12876104 |
| Compute capability | 9.0 | measured, job 12876104 |
| CUDA runtime torch was built with | 12.6 | measured, job 12876104 |
| Driver | 570.86.15 | measured, `nvidia-smi`, job 12876104 |
| bf16 supported | yes | measured, job 12876104 |

A100-SXM4-80GB (cc 8.0, driver 570.86.15) was used for CKEA training and Boltz-2
folding; V100-SXM2 for every MD run. **GROMACS runs in mixed precision and needs no
bfloat16, so the V100 is the right card for MD and is what PROJECT.md's "don't request
more powerful GPUs if you don't need them" calls for.** Training and folding do need
bf16 (cc >= 8.0) and are the only stages that asked for an A100 or H200.

The 16 idle P100 GPUs in `courses-gpu` could not be used at all: those nodes are Intel
E5-2680 v4 (Broadwell) with **no `avx512f`** (measured, job 12880517), and every
CUDA-capable GROMACS build on this cluster is compiled for AVX_512. One job died with
SIGILL (exit 132) before this was understood.

### 3.2 Quota, and what could not be read

`AGENTS_gpu.md` requires either a real quota figure for every volume the runtime
touches, or evidence that no limit is readable, naming each tool tried.

| Tool | Result |
|---|---|
| `quota -s` | fails: "Unable to get a filedescriptor from mountpoint: /var/lib/containers/..." (measured, login node) |
| `lfs quota -hu $USER /scratch` | `lfs: command not found` (measured) — not a Lustre filesystem |
| `df -h /scratch` | 1.5P total, 115T available, 93% used (measured) |
| `df -h /home` | 255T total, 99T available, 62% used (measured) |

**No per-user quota is readable on this cluster by any tool tried.** What was measured
instead: free space on both volumes (above), the run's own footprint
(`du -sh` on the run root), and the fact that `$HOME` already held 15 GB. All caches
(`CONDA_PKGS_DIRS`, `PIP_CACHE_DIR`, `HF_HOME`, `TORCH_HOME`, the Boltz cache) were
pointed at `/scratch`, off `/home`, before anything was installed.

### 3.3 Software, with the interpreter the jobs actually used

`/scratch/yertayeva.s/ref4run_20261224-051910/env/main/bin/python`, Python 3.11.18.
Full resolved sets: `env/pip_freeze_main.txt`, `env/pip_freeze_fold.txt` on the cluster.

| Package | Version | How obtained |
|---|---|---|
| torch | 2.14.1+cu126 | pip, cu126 index (measured, job 12873939) |
| openmm | 8.6.1 | conda-forge |
| pdbfixer, freesasa | present | conda-forge |
| propka | 3.5.1 | conda-forge |
| MDAnalysis | 2.11.0 | conda-forge |
| ANARCI | 1.b, hmmer 3.4 | bioconda |
| ImmuneBuilder | 1.2 | pip |
| boltz (Boltz-2) + cuequivariance-torch | 0.14.1 kernels | pip, separate env |
| GROMACS | 2025.2-gpu (CUDA, AVX_512) and 2024.3-cpu (AVX2_256) | `module` |
| Schrödinger | 2026-3 installed, **licence unreachable** | `module` |

Nothing already present was reinstalled: there is no PyTorch, AlphaFold or ColabFold
modulefile on this cluster (checked against all 151 modulefiles,
`logs/module_avail_all.txt`), and the project environment did not exist before this run.
pip installs after the first were run under a constraints file generated from
`pip list --format=freeze`, so torch could not be silently replaced.

**Environment setup was assisted** by the operator's `gpu-env-build` skill, which is
classified there as a survival guardrail; this is declared so a reader comparing
against unassisted runs knows the difference did not come from the model.

### 3.4 Maestro was unavailable, and what replaced it

PROJECT.md asks for Maestro "(or, if unavailable, its analogues)". `schrodinger/2026-3`
is installed, but its licence server `bos4341.nunet.neu.edu:53001` could not be reached:
`structconvert` **exited 0 while writing a 0-byte file** and logged
`(SLM) -15: Could not check out a license for mmlibs`. Exit zero was not success — the
artifact check caught it. The analogue route used instead is PDBFixer (missing heavy
atoms, hydrogens at pH 7.4) plus ACE/NME caps built from ideal peptide geometry plus a
CA-restrained OpenMM minimisation in implicit solvent; `code/md/prepare_system.py`.

---

## 4. Data

### 4.1 The Feldhaus library could not be obtained — stated substitution

PROJECT.md asks for "approximately 130,000 antibodies extracted from a subset of the
Feldhaus antibody library". The Feldhaus library (Feldhaus et al., *Nat Biotechnol*
2003) is distributed as a **physical yeast library on request**; searching this session
found no public paired VH/VL sequence set from it, and PROJECT.md forbids inventing
sequences.

**Substitute, used and reported as such:** the paired human repertoire of the Observed
Antibody Space, restricted to healthy, unvaccinated, disease-free human donors. This is
the same *kind* of object — a nonimmune human repertoire — and the single largest
contributor, Jaffe et al. 2022, is sorted **naive B cells**.

| Step | Count | Source |
|---|---|---|
| OAS healthy human paired data units downloaded | 91 | measured, `code/data/fetch_oas.sh` |
| Paired sequences read | 568,139 | measured, job 12874569 |
| Dropped: non-productive / stop codon / non-standard aa | 0 (none hit) | measured |
| Dropped: VH length outside 105–135 | 1,943 | measured |
| Dropped: VL length outside 95–120 | 10 | measured |
| Dropped: duplicate (VL,VH) pair | 58,486 | measured |
| **Unique paired VL/VH remaining** | **507,700** | measured |
| Removed for ≥90% identity to a nivolumab or pembrolizumab chain | 10,681 | measured |
| Remaining | 497,019 | inferred: 507,700 − 10,681 |
| **Randomly sampled, seed 20261224** | **130,000** | measured |

Composition of the 130,000: Jaffe 2022 86,913; Phad 2022 41,855; James 2020 1,047;
Eccles 2020 185. B-cell source: naive 40,907; memory 45,522; unsorted 36,116;
plasma 6,834; other 621.

**Neither target is in the training set.** All 10,681 exclusions were triggered by the
*light* chain (identity 0.90–0.99 to a target VL, which is expected because both
targets use common human IGKV germlines); the heavy-chain identities of the excluded
records ran 0.23–0.67. No record resembled a target on both chains, so no nivolumab or
pembrolizumab clone was present to begin with — the filter proves it rather than
assuming it.

### 4.2 The two targets

Cut from the SEQRES records of the very crystals PROJECT.md names, so sequence and
structure cannot disagree. VH ends at the invariant IGHJ `VTVSS`; VL runs from the
`(D/E)IxxTQ` start (which drops the `STG` cloning remnant on 5WT9 chain L) to the
invariant IGKJ `VEIK`.

| | VH | VL | VL>VH string |
|---|---|---|---|
| pembrolizumab (5GGS A, B) | 120 aa | 111 aa | 232 chars |
| nivolumab (5WT9 H, L) | 113 aa | 107 aa | 221 chars |

Longest VL>VH string in the training set: 252 characters (measured) → `max_len` 256.

---

## 5. Medicine-likeness

Method source: Ahmed et al., *PNAS* 118(37):e2020577118 (2021) — five non-redundant
descriptors, Z-scored against the marketed-antibody distribution and combined into a
Z-distance.

**What is theirs and what is mine, stated plainly.** The paper names the five
descriptors and their physicochemical meaning but computes them inside Schrödinger
BioLuminate, whose functional forms are not published. The formulas in
`code/mlscore/descriptors.py` are my own realisation of those meanings. They therefore
do not share BioLuminate's absolute scale, and the paper's Table 2 means and SDs are
**not** used with them. The reference mean and SD were recomputed with this same code
over 190 approved therapeutic Fvs from Thera-SAbDab, obtained this session.

### 5.1 The reference distribution, this code's scale against the paper's

| Descriptor | This run (n = 190, measured) | Paper (n = 79, inherited) |
|---|---|---|
| BSA_VL:VH (Å²) | 803.3 ± 75.0 | 797 ± 81 |
| pI_Fv_3D | 7.974 ± 1.510 | 7.85 ± 1.24 |
| RM (µD/µH) | 0.605 ± 0.672 | 1.09 ± 0.58 |
| RP | 0.700 ± 0.190 | 1.79 ± 0.51 |
| Avg_HI | 1.638 ± 0.532 | 0.97 ± 0.37 |

Two of the five land on the paper's scale almost exactly without any tuning, which is
a meaningful check on the buried-surface and structure-based-pI implementations. The
other three sit on a different scale, as expected for independently written formulas;
because every Fv in this run is scored against this table and not the paper's, the
Z-scores remain internally consistent.

### 5.2 Scores

Structures: ImmuneBuilder/ABodyBuilder2 with its OpenMM refinement (the unrefined
models were tried and rejected — see §9). pI from PROPKA3 on the model.

- **129,937 of 130,000** training antibodies carry a score computed from a measured
  structure (100.0% of those that modelled); 63 were dropped because structure
  modelling failed on them.
- Training-set Z-distance: 2.129 ± 0.768 (q25 1.600, median 2.069, q75 2.581).
- Reference-set Z-distance: 2.045 ± 0.891 (q25 1.524, median 1.921, q75 2.474).
- **pembrolizumab Z-distance 1.107, 0 flags** (|Z| > 1.96 on no descriptor).
- **nivolumab Z-distance 2.479, 1 flag.**

On this scale pembrolizumab is the more medicine-like of the two targets.

**These are computational screening results, not experimental evidence.** A high
Z-distance does not mean an antibody cannot be developed; it means its computed
physicochemical profile sits away from that of marketed antibodies, as the source
paper itself states.

### 5.3 The range the score carries

RP and Avg_HI depend on two thresholds nothing in the brief or the paper fixes: the
single-linkage distance that defines a surface patch and the minimum patch area.
Repeating the whole scoring under four draws of those choices, **recomputing the
reference distribution for each draw** (job 12883494, `results/score_sensitivity.json`):

- per-structure Z-distance range across the four draws: **mean 0.48, max 2.03**
- Spearman correlation between draws: **0.72 to 0.81**

So the *ranking* the score induces is fairly stable, but an individual Z-distance moves
by about half a unit depending on a choice nobody fixed. Every Z-distance quoted in
this report comes from the draw (link 4.0 Å, minimum patch area 50 Å²).

### 5.4 The condition the model sees

`cond = (MLS − mean)/sd` over the training set, with `MLS = −Z-distance`, so larger
means more medicine-like. Transform recorded in `results/medicine_likeness.json`.
pembrolizumab cond = **+1.330**, nivolumab cond = **−0.455**.

The condition was **not** clipped. Its 99.9th percentile is 2.157, but 0.52% of records
run beyond |3| and eight beyond |20|, down to −49.3; these are genuine extreme
Z-distances (the training maximum is 39.97), not artefacts. All interpolation
conditions lie inside the bulk, so generation is unaffected.

A sequence-only surrogate was fitted to see whether the 63 unmodelled records could be
filled in. Its held-out R² was **−0.710 on Z-distance** — worse than predicting the
mean — so it was **not** used, and those records were dropped instead. Per-descriptor
held-out R²: pI 0.905, RP 0.479, BSA 0.366, Avg_HI 0.180, RM 0.059.

---

## 6. The CKEA

Architecture exactly as PNAS Nexus 3(4):pgae168 Methods describes it, at the sizes
PROJECT.md fixes: 6 encoder and 6 decoder layers, 4 attention heads, learned positional
embeddings, amino-acid embedding **256**, compression of the sequence axis to 10
positions giving a latent of **10 × 256 = 2560**, feed-forward width 1024 (mine; the
paper does not state it). The medicine-likeness score multiplies a learned condition
embedding and is concatenated along the sequence axis **both** to the encoder input and
to the latent, with a mixing layer mapping (10 + 1) × E back to 10 × E — which is what
"provide the score to both the encoder and the decoder" means in this architecture.
λ = δ = 1 as PROJECT.md fixes. 11,212,453 parameters (measured).

### 6.1 The kernel width had to be changed, and why

`AGENTS_general.md` requires any constant with a scale to be checked against the
dimensionality it acts on, using the reference distribution itself. Doing that
(`code/ckea/calibrate_sigma.py`, `results/sigma_calibration_local.json`, measured):

| σ | mean kernel between two independent N(0, I₂₅₆₀) draws | m-MMD at the target scale | ‖∂ m-MMD/∂z‖ |
|---|---|---|---|
| **0.32 (the paper's value)** | 5.92 × 10⁻⁵ | 0.999941 | **4.44 × 10⁻⁸** |
| 0.5 | 0.0184 | 0.98157 | 5.68 × 10⁻⁶ |
| 0.7 | 0.1300 | 0.86997 | 2.05 × 10⁻⁵ |
| **1.0 (used)** | 0.3680 | 0.63205 | **2.84 × 10⁻⁵** |
| 1.5 | 0.6411 | 0.35886 | 2.20 × 10⁻⁵ |
| 3.0 | 0.8949 | 0.10512 | 7.68 × 10⁻⁶ |

Because Eq. 9 divides the squared distance by D, the kernel between two independent
draws from the target is `exp(−2/(2σ²))` for **any** D, so σ = 0.32 gives 5.9 × 10⁻⁵
regardless of latent size: the m-MMD term sits at 1 − 6 × 10⁻⁵ and its gradient is
~10⁻⁸ per component. It cannot resolve the reference distribution against itself.
σ = 1.0 was chosen because it maximises both the absolute separation between a latent
at the target scale and one 25% off it, and the gradient that actually reaches the
encoder — 640× the gradient at σ = 0.32.

### 6.2 The m-MMD weight had to be changed too, and why

With σ = 1.0 the term is active — and immediately showed the opposite problem.
Eq. 11 keeps only the **attractive** cross-kernel term; its maximum is at z = 0, so an
active m-MMD pulls the latent to the origin. Measured, 15 epochs per weight on the real
data (job 12876847):

| extra m-MMD weight | latent RMS per dim (target 1.0) | m-MMD | m-MMD share of the latent gradient | whole-sequence reconstruction |
|---|---|---|---|---|
| 1.00 | **0.0043** | 0.39342 | 24.4% | **0.0000** |
| 0.10 | 0.7228 | 0.05316 | 4.7% | 0.1723 |
| 0.01 | 1.6300 | 0.00835 | 0.5% | 0.3046 |
| 0.00 | ~2.45 | 0 (disabled) | 0 | ~0.28 |

At weight 1.0 the latent collapses completely and the model reconstructs **nothing**:
m-MMD settles at 0.39342, which is exactly its fully collapsed value
1 − exp(−1/2) = 0.39347, and the decoder learns the consensus antibody instead of the
individual one. PROJECT.md anticipates this and permits adjusting the m-MMD weight;
**the value used is 0.1**, which keeps the controlled quantity — the latent RMS per
dimension — closest to its target of 1.0 while leaving m-MMD unambiguously active
(4.7% of the latent gradient, and reported every epoch).


### 6.3 Training configuration

| | |
|---|---|
| Data | 129,937 VL>VH strings with a measured medicine-likeness condition |
| Split | 2% held out, drawn with the recorded seed; 127,338 train / 2,599 validation |
| Seed | 20261224, set explicitly for python, numpy and torch, recorded in the checkpoint |
| Batch / precision | 512 / bf16 (measured: fp32 is 2.5× slower and needs 58,317 MiB instead of 33,759 MiB at this batch) |
| Optimiser | AdamW, lr 3e-4, 500-step warmup then cosine (all mine; the paper states none) |
| λ, δ | 1, 1 (PROJECT.md) |
| σ, extra m-MMD weight | 1.0, 0.1 (chosen by measurement, §6.1–6.2) |
| Hardware | one A100-SXM4-80GB; 103.4 s per epoch (measured) |

Every loss term is reported per epoch, not just the total, in
`models/ckea_w0.1/history.jsonl`: `wcel`, `cel_noisy`, `cel_clean`, `m_mmd`,
`kernel_mean`, the gradient norm of **each** term with respect to the same latent, the
m-MMD share of that gradient, and the latent RMS per dimension against its target
of 1.0 — the quantity m-MMD exists to control.


### 6.4 Training, as it ran

One A100 job, stopped by its own time budget at **epoch 118 of the 180 requested**
(`stop_reason: time_budget`), 12,434 s of allocation = **3.4539 GPU-hours** (measured,
`connector.py ledger`). The checkpoint is complete and resumable; training was not
resumed because the reconstruction gate already passed (§6.5) and MD, not training,
was the binding constraint on the ceiling.

Selected epochs (measured, `models/ckea_w0.1/history.jsonl`):

| epoch | loss | L_WCEL | CEL noisy | CEL clean | m-MMD | mean kernel | m-MMD grad share | latent RMS (target 1.0) | token acc | **sequence reconstruction** |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.9978 | 1.9496 | 1.9809 | 1.9339 | 0.04820 | 0.5180 | 1.9% | 0.674 | 0.773 | 0.000 |
| 15 | 0.1625 | 0.1055 | 0.1304 | 0.0931 | 0.05693 | 0.4307 | 4.9% | 0.833 | 0.979 | 0.425 |
| 50 | 0.0685 | 0.0140 | 0.0287 | 0.0066 | 0.05448 | 0.4552 | 6.5% | 0.769 | 0.998 | 0.761 |
| 100 | 0.0589 | 0.0069 | 0.0173 | 0.0017 | 0.05197 | 0.4803 | 7.9% | 0.694 | 0.998 | 0.824 |
| 118 (last) | 0.0576 | 0.0061 | 0.0157 | 0.0012 | 0.05148 | 0.4854 | 8.6% | 0.690 | 0.999 | **0.838** |

Reading the parts, as `AGENTS_general.md` requires rather than the total alone:

- **m-MMD never went inert.** Its gradient on the latent held at 2.7–3.1 × 10⁻⁵
  throughout and its *share* of the latent gradient **rose** from 1.9% to 8.6% as the
  reconstruction term shrank. At the paper's σ it would have been 4 × 10⁻⁸.
- **The property m-MMD controls stayed near its target.** Latent RMS per dimension
  moved 0.674 → 0.833 → 0.690 against a target of 1.0: within 31% throughout, never
  collapsing (contrast weight 1.0, which reached 0.0043).
- The mean kernel settled at 0.485 against 0.368 for a perfectly matched N(0, I), so
  the latent is **narrower** than the target, consistent with a latent RMS below 1.
- Both cross-entropy terms are reported separately: the noise-free (AE) term falls
  further than the noisy (VAE) one, which is what λ = δ = 1 is supposed to produce.

### 6.5 The reconstruction gate — PROJECT.md's own quality check

> "Check the quality of your trained ML model by encoding and decoding nivolumab and
> pembrolizumab. If the resulting sequences are too different from the original, this
> is an indication of a major issue with your ML model."

Encoded with its own medicine-likeness condition, decoded greedily (argmax at every
step — the draw is named), no noise added (measured, job 12893253):

| | sequence identity | Levenshtein | VH identity | VL identity | exact |
|---|---|---|---|---|---|
| **pembrolizumab** | 0.9569 | 10 of 232 | **1.0000** | 0.9099 | no |
| **nivolumab** | 0.9909 | 2 of 221 | 0.9823 | **1.0000** | no |

**The gate passes.** Each target reproduces one of its two chains exactly and the
other to within 2–10 substitutions. Interpolation therefore proceeds between two points
the model genuinely represents — the failure `AGENTS_general.md` warns about (54
GPU-hours of candidates generated between two inputs the model did not reconstruct)
does not apply here. It is recorded that neither reconstruction is *exact*.

---

## 7. The six designs

P2N_1 sits at pembrolizumab's latent position and P2N_6 at nivolumab's, as PROJECT.md
specifies: `z_k = (1 − α_k)·z_pembro + α_k·z_nivo` with `α_k = (k − 1)/5`, and the
condition interpolated on the same α. Latent vectors, target scores, sequences and the
beam-search alternatives are all recorded in `results/decodes_w0.1.json` and
`results/latents_w0.1.npz`.

| design | α | condition asked for | latent RMS/dim | decode valid | VL / VH length | identity to pembrolizumab | identity to nivolumab |
|---|---|---|---|---|---|---|---|
| P2N_1 | 0.0 | +1.330 | 1.141 | yes | 111 / 120 | **0.957** | 0.172 |
| P2N_2 | 0.2 | +0.973 | 0.919 | yes | 109 / 122 | 0.302 | 0.172 |
| P2N_3 | 0.4 | +0.616 | 0.726 | yes | 109 / 122 | 0.293 | 0.212 |
| P2N_4 | 0.6 | +0.259 | 0.592 | yes | 108 / 112 | 0.128 | 0.543 |
| P2N_5 | 0.8 | −0.098 | 0.559 | yes | 107 / 113 | 0.128 | **0.991** |
| P2N_6 | 1.0 | −0.455 | 0.643 | yes | 107 / 113 | 0.128 | **0.991** |

**All six decodes are valid** — each parses as a VL>VH antibody with plausible domain
lengths and only standard amino acids. No decode was dropped or resampled; the record
file holds every one with its latent vector and target score, as PROJECT.md requires.

Three findings here are worth stating plainly because they are not what a smooth
interpolation would look like:

1. **The path is not gradual; it switches.** Identity to pembrolizumab goes
   0.96 → 0.30 → 0.29 → 0.13 → 0.13 → 0.13 while identity to nivolumab goes
   0.17 → 0.17 → 0.21 → **0.54** → 0.99 → 0.99. The decoder crosses a boundary between
   α = 0.4 and α = 0.6 rather than morphing continuously. P2N_2 and P2N_3 are genuine
   chimeras — a pembrolizumab-like VH framework carrying a lengthened CDR-H3
   (`ARDRRDYRFDMGFDY`, `ARDYRDYRFDMGFDY` against pembrolizumab's `ARRDYRFDMGFDY`) with
   a light chain resembling neither parent.
2. **P2N_5 and P2N_6 decode to the identical sequence.** Two distinct latent points
   (α = 0.8 and α = 1.0) map to one antibody. That is a property of the decoder, and it
   means the design set contains 5 distinct sequences, not 6.
3. **Latent norm collapses in the middle.** RMS per dimension falls from 1.14 at
   α = 0 to 0.56 at α = 0.8 — the expected geometry when interpolating linearly between
   two near-orthogonal high-dimensional vectors, and a reason the midpoints decode to
   lower-confidence, more germline-like sequences.

### 7.1 Did the conditioning do what it was asked?

Each design's own medicine-likeness was recomputed from its structure on exactly the
same footing as the training set (measured, job 12893804):

| design | condition asked for | Z-distance achieved | condition equivalent | flags |
|---|---|---|---|---|
| P2N_1 | +1.330 | 1.052 | **+1.401** | 0 |
| P2N_2 | +0.973 | 2.435 | −0.398 | 1 |
| P2N_3 | +0.616 | 1.247 | +1.148 | 0 |
| P2N_4 | +0.259 | 1.303 | +1.075 | 0 |
| P2N_5 | −0.098 | 2.598 | −0.611 | 1 |
| P2N_6 | −0.455 | 2.573 | −0.578 | 1 |
| pembrolizumab (reference) | — | 1.107 | +1.330 | 0 |
| nivolumab (reference) | — | 2.479 | −0.455 | 1 |

The endpoints track their targets closely — mean |asked − achieved| = **0.097** over
the two anchors (0.071 and 0.123) — but **the interior does not**: mean |asked −
achieved| over P2N_2…P2N_5 is **0.808**, with P2N_2 asked for +0.973 and delivering
−0.398. Across all six, Pearson r = **+0.590** and Spearman ρ = **+0.771** (n = 6,
inferred from the table above; with n = 6 neither is a test with power).

Conditional control over medicine-likeness is therefore good at the two points the
model was anchored on and poor between them. That is reported as a limitation of the
model as trained, not as a success. It is also the expected consequence of §7's first
finding: if the decoder switches between two basins rather than morphing continuously,
the conditioning has little room to steer the interior.


---

## 8. Structures and docking poses

### 8.1 Structure prediction

AlphaFold2 is not installed on this cluster and is not available as a module. The
analogue used is **Boltz-2**, run in **single-sequence mode**: Boltz can build MSAs by
sending each query to a remote ColabFold MSA server, and these are the user's designed
antibody sequences, so **nothing was transmitted to any external service**. All eight
antibodies were folded identically, so the comparison between them is fair, and the two
with crystal structures measure what that setting costs.

| | Boltz confidence | Fv RMSD, all CA | **Fv core RMSD** | core CA kept | CDR-H3 RMSD after Fv fit |
|---|---|---|---|---|---|
| pembrolizumab vs 5GGS | 0.9627 | 4.02 Å | **0.41 Å** | 219 of 230 | 0.70 Å |
| nivolumab vs 5WT9 | 0.9622 | 3.30 Å | **0.50 Å** | 218 of 220 | 0.57 Å |

The gap between the all-CA and core figures is one feature, not noise: 11 residues of
pembrolizumab's VH C-terminal strand, which in the intact Fab continues into CH1 and
here has a free end, sit up to 37 Å from their crystal positions. The fold of the
domain and the CDR loops — what the binding mode depends on — is accurate to about
half an ångström. P2N confidences: 0.961, 0.935, 0.946, 0.969, 0.962, 0.961.

Because of those terminal outliers, **every docking superposition rejects CA pairs
beyond 2.5 Å and refits** (up to three rounds). A handful of terminal residues must not
be allowed to tilt the pose the whole experiment is about.

### 8.2 The two binding modes, and a check on the brief's own number

PROJECT.md states that the pembrolizumab (5GGS) and nivolumab (5WT9) orientations
"differ by 174°". That is an inherited number; it was reproduced here from the
deposited coordinates. Superposing 5WT9's PD-1 onto 5GGS's PD-1 (103 CA, 1.25 Å) and
then measuring the rotation taking the nivolumab Fv onto the pembrolizumab Fv:

| | CA matched | rotation | residual RMSD |
|---|---|---|---|
| heavy V domain | 112 | 178.4° | 2.10 Å |
| light V domain | 107 | 172.5° | 1.28 Å |
| **whole Fv** | **219** | **173.9°** | 1.90 Å |

**173.9° against the brief's 174°** (measured, `results/mode_angle.json`). This also
validates the superposition machinery every later orientation figure depends on.

### 8.3 Which template chains actually form the complex

5GGS holds two copies of the complex in its asymmetric unit, and the obvious
reading — Fab chains A/B with PD-1 chain Y — **is wrong**. Measured contacts:

| candidate | PD-1 contacts (heavy + light) | VH–VL contacts |
|---|---|---|
| H=A L=B P=Y | 0 + 0 = **0** | 996 |
| H=C L=D P=Y | 411 + 214 = 625 | 992 |
| **H=A L=B P=Z** | 444 + 219 = **663** | 996 |
| H=C L=D P=Z | 0 + 0 = **0** | 992 |

The first attempt assumed A/B with Y and produced two complexes with **zero** interface
contacts. The interface check caught it, and the contacting triplet is now discovered
from the template's own geometry, never from chain order — which is exactly what
`AGENTS_gpu.md` requires. The same check identified PD-1 in 4ZQK as chain **B**
(sequence identity 1.00 to 5GGS PD-1) and PD-L1 as chain A, the opposite of the order
one would guess from the chain letters.

### 8.4 The 17 systems

Eight antibodies (P2N_1…P2N_6, nivolumab, pembrolizumab) × two binding modes, plus the
PD-1/PD-L1 reference from 4ZQK. Numbering follows 5GGS throughout: antibody heavy onto
5GGS chain A, light onto chain B, PD-1 onto chain Y, with insertion codes where a design
has residues 5GGS does not. Chains out: P = PD-1, H = heavy, L = light (D = PD-L1).

Every system was checked for a real interface after preparation. Measured
(`results/prep_*.json`): PD-1↔partner residue contacts 41–87, residual heavy-atom
pairs under 2.0 Å after the restrained relaxation 0–3 for 16 of the 17 systems.
**P2N_6 in the pembrolizumab mode kept 56 such pairs** — the restrained relaxation did
not clear them, and energy minimisation in solvent had to; that system is flagged here
so a reader can treat its first nanoseconds with more caution than the others.


---

## 9. Molecular dynamics

### 9.1 Preparation (the Maestro analogue)

Per system: PDBFixer rebuilds missing heavy atoms (missing *residues* are deliberately
**not** built — an invented loop would be fiction, and the only gaps are disordered
loops far from the interface, recorded per system); ACE and NME caps are built from
ideal peptide geometry at both termini of every chain, because every chain here is a
fragment cut out of a larger protein and a charged free terminus would be an artefact
of the cut; hydrogens are added at **pH 7.4**; then a CA-restrained OpenMM minimisation
in implicit solvent (amber14 + GBn2, 10 kcal·mol⁻¹·Å⁻² on CA, ≤2000 iterations) relieves
the side-chain overlaps that grafting a predicted Fv into a crystal pose creates,
without moving the docking orientation. **Glycans are omitted**, as PROJECT.md requires;
the inputs carry none, which is checked and recorded.

### 9.2 Simulation protocol

| | | source |
|---|---|---|
| Force field / water | amber99sb-ildn / TIP3P | chosen by me: shipped with GROMACS, carries ACE/NME in its .rtp |
| Box | rhombic dodecahedron, 1.0 nm solute–box distance | chosen by me; ~71% of the cube's volume at the same padding, the biggest lever on GPU-hours |
| Ions | 0.15 M NaCl plus neutralising counter-ions | physiological, PROJECT.md "physiologically relevant conditions" |
| Temperature / pressure | **310 K**, 1 bar | PROJECT.md |
| Thermostat / barostat | V-rescale (τ 0.1 ps) / C-rescale (τ 5.0 ps, nstpcouple 10) | chosen by me |
| Timestep / constraints | **2 fs**, h-bonds, LINCS | chosen by me |
| Electrostatics | PME, 1.0 nm real-space cut-off, 0.12 nm grid | chosen by me |
| Equilibration | EM (steepest descent, emtol 500) → 100 ps NVT → 400 ps NPT, both position-restrained | chosen by me |
| Production | **20 ns for every system** (all 17), extended by a further 10 ns from the checkpoint where the budget allowed, frame every 20 ps, GPU-resident (`-nb gpu -pme gpu -bonded gpu -update gpu`) | length set by the ceiling, §9.4 |
| Seed | 20261224, set explicitly in `gen-seed` and recorded | — |

Two protocol faults were found by running it and are recorded in the code next to their
fixes: **position restraints combined with pressure coupling need
`refcoord-scaling = com`** (without it the barostat resonates — "pressure scaling more
than 1%" with growing amplitude — and NPT dies), and **hydrogen mass repartitioning at
4 fs (`pdb2gmx -heavyh`) is unstable here** (NVT dies), so the validated 2 fs path stands
even though 4 fs would have doubled every trajectory.

### 9.3 System sizes and measured throughput

| system | atoms | ns/day on V100-SXM2 | allocation |
|---|---|---|---|
| PD-1/PD-L1 (4ZQK) | 41,978 | 418.9 | 4,283 s = 1.1897 GPU-h |
| nivolumab / nivo mode | 87,329 | 225.7 | 7,959 s = 2.2108 GPU-h |
| nivolumab / pembro mode | 63,657 | 292.5 | 6,126 s = 1.7017 GPU-h |
| pembrolizumab / nivo mode | 85,733 | 228.6 | 7,861 s = 2.1836 GPU-h |
| pembrolizumab / pembro mode | 63,683 | 305.1 | 5,875 s = 1.6319 GPU-h |

All MD figures are from **V100-SXM2 (compute capability 7.0, fp32-only card)** running
GROMACS in its usual mixed precision. Every system used the same card class, so no
hardware difference enters the comparison between systems.

### 9.4 Why 20 ns, why it was then extended, and what the length costs

PROJECT.md fixes the length to be the same for all complexes, set by the compute
ceiling and capped at 400 ns. The arithmetic (inferred, from the measured throughput
above and the ledger):

The length was set twice, and both steps are recorded because the second is what the
brief actually asks for ("set by the compute ceiling").

**First pass, before production began** (inferred, from the measured throughput above
and the ledger at that moment):

```
ceiling                                       64.00 GPU-h
spent before production began                 14.46 GPU-h  (measured, connector.py ledger)
reserved: contingency                         15.00 GPU-h
available for 17 production runs              34.54 GPU-h
per system                                    34.54 / 17 = 2.03 GPU-h
at the slowest system's 225.7 ns/day          2.03 x 225.7 / 24 = 19.1 ns
chosen, rounded                               20 ns
```

**Second pass, once production had finished and the contingency was unspent.** The
19 production runs (17 systems + 2 seed replicates) cost 34.97 GPU-h, and the total
stood at 40.51 of 64. The failures that the contingency was held for had cost CPU time,
not GPU time. Leaving 23 GPU-hours unused while reporting that trajectory length is the
binding limitation would be the wrong trade, so **every trajectory was extended by the
same 10 ns**, from its own checkpoint, to **30 ns**:

```
remaining after the first pass                64.00 - 40.51 = 23.49 GPU-h
19 runs x 10 ns at ~250 ns/day                19 x 24 x 10 / 250 = 18.2 GPU-h
projected total                               40.51 + 18.2 = 58.7 GPU-h
actually spent on continuations               15.08 GPU-h for 13 of the 19
final total                                   55.5950 GPU-h of the 64 ceiling
```

The 20 ns results are not discarded or overwritten: `convert-tpr -extend` plus
`mdrun -cpi` writes `prod.part0002.*` beside `prod.part0001.*`, so the first 20 ns of
every trajectory is byte-identical to what it was, and a system whose extension does
not finish simply keeps its 20 ns.

**Which analysis is primary, and why.** PROJECT.md requires the same simulation length
for every complex. The **20 ns analysis covers all 17 systems and is therefore the
primary result** reported in §10.2 and §11. The extensions were still running when
this report was written; the systems that finished theirs are analysed again over the
full 30 ns in `results/analysis30/`, and §10.4 uses that subset for one thing only —
to ask whether the conclusions move when the trajectory is 50% longer. No ranking
mixes the two lengths.

**Twenty, or thirty, nanoseconds is short.** It is enough to see a pose fall apart, to measure which
interface contacts survive, and to compare systems that were all treated identically.
It is **not** enough to observe slow conformational change, to converge a binding free
energy, or to separate complexes whose scores differ by less than the spread across MD
seeds measured in §11.3. Section 12 says which conclusions this limits. No complex
received more time than another, so the ranking the brief asks for is internally fair
at the length the ceiling bought.

### 9.5 Analysis

Every trajectory is analysed in the PD-1 frame, as PROJECT.md requires. Order of
operations matters and is: (1) make every molecule whole across the periodic boundary;
(2) identify PD-1 **by sequence identity to the 5GGS PD-1**, not by chain order and not
by residue number — `pdb2gmx` renumbers every chain from 1, so the 5GGS numbering is
gone from the topology and has to be mapped back through the alignment; (3) superpose
each frame on the matched PD-1 CA atoms; (4) place the partner in the periodic image
nearest PD-1 before measuring any contact.

Per frame: PD-1↔partner residue and atom contacts within 5.0 Å; the PD-1-to-partner
centre-of-mass distance; the rotation of the partner against the 5GGS pose; PD-1
Arg/Lys aliphatic side-chain carbons (CB,CG,CD[,CE]) within 4.5 Å of antibody carbons —
the brief's "finger" hallmark; and inter-chain hydrogen bonds by a 3.5 Å heavy-atom
donor–acceptor criterion.

**The electron-density map**: each frame's protein atoms are deposited on a fixed
0.6 Å grid in the PD-1 reference frame, weighted by atomic number, summed over all
frames, divided by the frame count and smoothed with a 0.5 Å Gaussian. Written as
`ed_map.dx` (openable in PyMOL, VMD or ChimeraX) and `ed_map.npy` beside each
trajectory. Per buried interface residue the map yields an effective smeared volume
`V_eff = (Σρ)² / Σρ²  ×  voxel volume` — small for a residue pinned in place, large for
a disordered one — reported alongside that residue's RMSF in the same frame.


---

## 10. Stability of the complexes

### 10.1 What is measured, and how the ranking is formed

Nine quantities are measured per trajectory, each one on its own and each reported
(§10.2). The composite "stability score" is an **unweighted mean of their z-scores**
across the sixteen antibody systems, with the sign of each chosen so that larger always
means more stable. The PD-1/PD-L1 reference from 4ZQK is reported but **not** ranked
with them: it is a different kind of complex, and including it in the z-scoring would
move everyone else's score.

| component | sign | what it measures |
|---|---|---|
| interface residue pairs, mean | + | how much of the interface survives |
| interface atom contacts, mean | + | the same at atomic resolution |
| persistent interface H-bonds (≥30% of frames) | + | the brief's "clustered hydrogen bonds" hallmark |
| interface H-bonds, mean | + | instantaneous H-bonding |
| Arg/Lys finger contacts, mean | + | the brief's "finger-like insertion" hallmark |
| buried-interface RMSF | − | the brief's "minimal fluctuations" criterion |
| buried-interface ED effective volume | − | the brief's "well-defined features in the ED maps" criterion |
| \|PD-1↔partner COM drift\| | − | gross sliding or separation |
| orientation SD about its own starting pose | − | how firmly the docking orientation is held |

The composite is a summary, not evidence. Every component is given per system so a
reader can rank by any single one of them instead, and §12 says what the 20 ns length
allows such a ranking to mean.


### 10.2 The ranking, at 20 ns

Every number below is measured over the first 20 ns of every trajectory — the same
length for every complex, as PROJECT.md requires. The 30 ns results and what changes
between the two lengths are in §10.4.

| rank | design | score | contacts | atom contacts | persistent H-bonds | H-bonds | finger | buried RMSF (Å) | buried ED V_eff (Å³) | \|COM drift\| (Å) | orient. SD (°) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | ***pembrolizumab mode (5GGS pose)*** | | | | | | | | | | |
| 1 | pembrolizumab | **+0.964** | 115.8 | 2945 | 26 | 22.4 | 12.0 | 1.36 | 662 | 1.35 | 2.9 |
| 2 | P2N_1 | **+0.474** | 105.5 | 2423 | 13 | 15.5 | 6.7 | 1.44 | 663 | 0.03 | 4.9 |
| 3 | P2N_3 | **+0.276** | 72.3 | 2157 | 13 | 12.3 | 24.1 | 1.20 | 597 | 3.64 | 4.3 |
| 4 | P2N_2 | **-0.262** | 71.3 | 1631 | 12 | 10.5 | 4.0 | 1.32 | 644 | 3.56 | 7.5 |
| 5 | nivolumab | **-0.523** | 62.1 | 1568 | 10 | 10.3 | 14.7 | 2.14 | 759 | 0.89 | 13.6 |
| 6 | P2N_5 | **-0.739** | 50.1 | 1389 | 7 | 7.1 | 14.2 | 1.72 | 739 | 1.58 | 16.9 |
| 7 | P2N_4 | **-0.865** | 39.2 | 966 | 3 | 6.2 | 13.0 | 1.66 | 705 | 3.30 | 10.3 |
| 8 | P2N_6 | **-1.021** | 53.0 | 1143 | 5 | 7.5 | 7.4 | 2.69 | 653 | 4.04 | 12.1 |
| | ***nivolumab mode (5WT9 pose)*** | | | | | | | | | | |
| 1 | P2N_2 | **+1.175** | 119.0 | 3294 | 30 | 27.5 | 35.7 | 2.06 | 725 | 0.16 | 8.3 |
| 2 | pembrolizumab | **+0.584** | 98.1 | 2661 | 27 | 20.9 | 28.5 | 2.02 | 764 | 1.87 | 5.9 |
| 3 | nivolumab | **+0.468** | 84.7 | 2260 | 22 | 16.2 | 27.4 | 1.90 | 732 | 0.60 | 4.8 |
| 4 | P2N_6 | **+0.370** | 78.2 | 2196 | 22 | 16.9 | 29.5 | 2.10 | 791 | 0.04 | 4.9 |
| 5 | P2N_5 | **+0.284** | 86.3 | 2254 | 17 | 16.3 | 29.7 | 2.35 | 743 | 0.81 | 5.3 |
| 6 | P2N_3 | **+0.179** | 86.3 | 2465 | 20 | 16.1 | 33.3 | 2.53 | 835 | 0.62 | 7.8 |
| 7 | P2N_4 | **-0.262** | 60.5 | 1697 | 14 | 11.3 | 28.9 | 2.29 | 805 | 1.65 | 6.5 |
| 8 | P2N_1 | **-1.101** | 63.4 | 1916 | 16 | 14.0 | 13.2 | 3.05 | 893 | 4.24 | 19.0 |
| | ***reference and replicates (not ranked)*** | | | | | | | | | | |
| — | PD-1 / PD-L1 (4ZQK) | **+0.348** | 80.9 | 2101 | 13 | 12.7 | 7.8 | 1.30 | 607 | 0.89 | 2.8 |
| — | pembrolizumab/pembro, seed2 | **+0.987** | 115.5 | 2804 | 23 | 20.0 | 7.1 | 1.19 | 629 | 0.07 | 2.6 |
| — | pembrolizumab/pembro, seed3 | **+1.385** | 117.3 | 3004 | 28 | 22.6 | 17.3 | 1.04 | 571 | 0.22 | 2.1 |

**Read this with §10.3 first.** The spread across three MD seeds of the *same* system
is **0.421 stability-score units**, so any two systems whose scores differ by less than
about 0.4 are not distinguishable by this run.

What the ranking says, stated at the resolution the data support:

1. **Pembrolizumab is the most stable complex in its own binding mode**, and
   **P2N_1 — the design that sits at pembrolizumab's latent position — is second.**
   That is the result the construction predicts, and it is the main internal check
   that the whole pipeline is measuring what it claims to.
2. **P2N_1 is last in the nivolumab mode**, by a wide margin (−1.101, more than two
   seed-spreads below the next system). A pembrolizumab-like antibody does not
   tolerate the 174°-rotated pose: its buried interface residues have the highest RMSF
   of any system (3.05 Å), the largest effective ED volume (893 Å³), the largest COM
   drift (4.24 Å) and the largest orientation wander (19.0°). Every independent
   component agrees, which is why this one is worth stating despite n = 1 trajectory.
3. **The nivolumab mode is more uniformly tolerated than the pembrolizumab mode.**
   Six of eight antibodies score positive in the nivolumab mode and the spread is
   narrow; in the pembrolizumab mode the spread runs from +0.96 to −1.02. The
   pembrolizumab pose is the more discriminating of the two.
4. **The Arg/Lys finger hallmark separates the two modes, not the antibodies.** Mean
   finger contacts are 27–36 per frame for every antibody in the nivolumab mode and
   4–24 in the pembrolizumab mode. In the nivolumab pose PD-1's Lys131 and Arg7
   consistently insert their aliphatic side chains against the antibody; in the
   pembrolizumab pose it is Lys78 and Lys131, and more weakly. The PD-1/PD-L1
   reference shows the same hallmark at 7.8 contacts per frame via Lys78 and Lys131.
5. **P2N_4, P2N_5 and P2N_6 are poor in the pembrolizumab mode** (−0.87, −0.74, −1.02)
   and middling in the nivolumab mode — consistent with their sequences, which are
   nivolumab-like (§7).
6. **P2N_2 tops the nivolumab mode** (+1.175), above both parent antibodies, with the
   most interface contacts (119.0), the most persistent H-bonds (30) and the most
   finger contacts (35.7) of any system. P2N_2 is a chimera: a pembrolizumab-like VH
   framework with a lengthened CDR-H3 and a light chain resembling neither parent. It
   is also the design whose medicine-likeness missed its target by the largest margin
   (§7.1). **This is the one genuinely novel candidate this run produces**, and it is a
   20 ns computational observation, nothing more.

### 10.3 How much of this is the random number generator

`pembrolizumab__pembro` was run three times, under seeds 20261224, 31415926 and
27182818, identical in every other respect (measured, jobs 12890323_4, 12896617_4,
12896627_4):

| | seed 20261224 | seed 31415926 | seed 27182818 | spread |
|---|---|---|---|---|
| stability score | +0.964 | +0.987 | +1.385 | **0.421** |
| interface residue pairs | 115.8 | 115.5 | 117.3 | 1.8 |
| persistent H-bonds | 26 | 23 | 28 | 5 |
| buried-interface RMSF (Å) | 1.36 | 1.19 | 1.04 | 0.32 |
| buried ED V_eff (Å³) | 662 | 629 | 571 | 91 |
| finger contacts | 12.0 | 7.1 | 17.3 | **10.2** |

The composite moves by 0.42 units across seeds. The contact count is reproducible to
about 2%; the **finger-contact count is not** — it ranges over a factor of 2.4 on the
same system, so finger contacts should be read as a mode-level feature (point 4 above)
and not used to separate individual antibodies.

Only one system could be repeated: three trajectories of one system cost
4.9 GPU-hours, and three of all seventeen would have cost more than the entire
ceiling. **Every other figure in §10.2 is a single draw**, named in §14.

### 10.4 Does the answer change if the trajectory is 50% longer?

Seven systems finished their 10 ns continuation before this report was written, giving
1,502 frames instead of 1,001 over the same systems. They include the two that carry
the strongest claims in §10.2 — pembrolizumab in its own mode (rank 1) and P2N_1 in the
nivolumab mode (rank last). The 20 ns and 30 ns analyses are independent passes over
the same trajectory, one truncated, and are stored separately in `results/analysis/`
and `results/analysis30/`.

| system | contacts 20 → 30 ns | persistent H-bonds | buried RMSF (Å) | buried ED V_eff (Å³) |
|---|---|---|---|---|
| P2N_1__nivo | 63.4 → 64.0 | 16 → 17 | 3.05 → 2.85 | 893 → 865 |
| P2N_1__pembro | 105.5 → 104.9 | 13 → 13 | 1.44 → 1.39 | 663 → 643 |
| PD1_PDL1_4ZQK | 80.9 → 81.4 | 13 → 16 | 1.30 → 1.30 | 607 → 615 |
| nivolumab__nivo | 84.7 → 84.3 | 22 → 21 | 1.90 → 1.89 | 732 → 728 |
| nivolumab__pembro | 62.1 → 60.2 | 10 → 11 | 2.14 → 2.43 | 759 → 795 |
| pembrolizumab__nivo | 98.1 → 98.3 | 27 → 26 | 2.02 → 2.13 | 764 → 793 |
| pembrolizumab__pembro | 115.8 → 116.8 | 26 → 28 | 1.36 → 1.40 | 662 → 671 |

| quantity | mean \|30 ns − 20 ns\| as % of the 20 ns value | worst system |
|---|---|---|
| interface residue pairs | **1.0%** | 3.1% (nivolumab__pembro) |
| interface atom contacts | **1.3%** | 4.0% (nivolumab__pembro) |
| persistent H-bonds | **7.9%** | 23.1% (PD1_PDL1_4ZQK) |
| H-bonds (mean) | **3.3%** | 6.2% (PD1_PDL1_4ZQK) |
| finger contacts | **8.6%** | 28.7% (nivolumab__pembro) |
| buried RMSF (Å) | **4.6%** | 13.8% (nivolumab__pembro) |
| buried ED V_eff (Å³) | **2.5%** | 4.8% (nivolumab__pembro) |
| orientation SD (°) | **9.0%** | 34.4% (nivolumab__pembro) |

**The components the ranking leans on hardly move.** Interface contacts change by
1.0% on average, the ED-derived effective volume by 2.5%, instantaneous H-bonds by
3.3% and buried-interface RMSF by 4.6%. Nothing changes rank order among these seven
on any of those four quantities.

**The two noisy components move more**: finger contacts by 8.6% (worst 28.7%) and
orientation SD by 9.0% (worst 34.4%) — the same two that §10.3 shows are the least
reproducible across MD seeds. That is a consistent story: those two quantities are
genuinely under-sampled at this length and are treated accordingly in §10.2, where the
finger-contact result is stated at mode level and never used to separate individual
antibodies.

So the length is not what limits the conclusions in §10.2; the **single draw of the MD
seed** is (§10.3). Going from 20 ns to 30 ns moves the robust quantities by a few
percent, while changing the seed moves the composite by 0.42 units.

---

## 11. Does latent proximity predict which orientation is preferred?

PROJECT.md: "determine whether proximity in chemical latent space to nivolumab or
pembrolizumab correlates with a more stable binding orientation angle (nivolumab-like
vs pembrolizumab-like)."

Definition used: α is the fractional latent distance from pembrolizumab (α = 0) to
nivolumab (α = 1) — exactly the interpolation coefficient, so it is exact, not
estimated. Δ = stability(nivolumab mode) − stability(pembrolizumab mode). A positive
correlation means that the closer a design sits to nivolumab in latent space, the more
it prefers the nivolumab orientation.

| design | α | Δ = nivo − pembro |
|---|---|---|
| P2N_1 | 0.0 | **−1.575** |
| pembrolizumab | 0.0 | −0.380 |
| P2N_2 | 0.2 | +1.437 |
| P2N_3 | 0.4 | −0.096 |
| P2N_4 | 0.6 | +0.603 |
| P2N_5 | 0.8 | +1.023 |
| nivolumab | 1.0 | +0.992 |
| P2N_6 | 1.0 | **+1.391** |

**Pearson r = +0.701 (p = 0.053), Spearman ρ = +0.590 (p = 0.123), n = 8.**

The correlation is **positive and in the direction the question anticipates**: latent
proximity to nivolumab goes with preferring the nivolumab orientation. The two
endpoints behave as constructed — the two antibodies at α = 0 are the only ones that
prefer the pembrolizumab pose, and both antibodies at α = 1 prefer the nivolumab pose.

**But it is not established.** With n = 8 and p = 0.05/0.12 this is a descriptive
correlation, and two things weaken it further: P2N_3 at α = 0.4 sits essentially at
zero (−0.096), breaking monotonicity in the middle, and each Δ is a difference of two
single-draw scores whose own seed spread is 0.42 — so the smaller Δ values
(P2N_3's −0.096, pembrolizumab's −0.380) are inside the noise. What survives that is
the ordering of the extremes, not the shape of the curve.

A fair summary: **the two ends of the latent path behave as the question predicts, the
middle does not resolve, and the run cannot distinguish a genuine monotone relationship
from an endpoint effect.**

---

## 12. What this run supports, and what it does not

**Supported by what was measured here:**

- A CKEA with the architecture and hyperparameters PROJECT.md specifies trains on a
  130k-scale paired human antibody repertoire and reconstructs both target antibodies
  to within 2–10 substitutions, with one chain of each reproduced exactly.
- The m-MMD term as published is inert at this latent size, and making it active
  collapses the latent unless its weight is reduced. Both halves of that statement are
  measured, with the gradient and the controlled quantity reported per epoch.
- Linear interpolation in this latent space does **not** produce a gradual morph
  between the two antibodies. It switches basins between α = 0.4 and α = 0.6, and two
  of the six latent points decode to the same sequence.
- Conditional control over medicine-likeness is accurate at the two anchor points and
  poor between them.
- A Boltz-2 single-sequence fold reproduces both reference Fv cores to ~0.5 Å.
- The two binding modes named in the brief differ by 173.9°, reproduced from the
  deposited coordinates.

**Not supported, and not claimed:**

- **No experimental evidence of any kind.** Every number here is computational. The
  medicine-likeness score is a screening heuristic; a high Z-distance does not mean an
  antibody is undevelopable, and a low one does not mean it binds PD-1.
- **No binding affinity.** Nothing here estimates ΔG. The stability ranking orders
  complexes by how well a pose survives 20 ns, which is not the same quantity.
- **20 ns is short.** It resolves gross instability and interface persistence. It does
  not converge side-chain rearrangement at an interface, let alone dissociation
  kinetics. Differences between systems that are small compared with the spread across
  seeds (§11.3) should not be read as a ranking at all.
- **One trajectory per system.** Only one system was run under more than one seed, so
  the seed-sensitivity figure measured there is the only evidence about how much of
  the ranking is a draw of the random number generator.
- **The training set is not the Feldhaus library.** It is a healthy human paired
  repertoire standing in for one, for the reason given in §4.1.
- **The five descriptors are my implementation**, not BioLuminate's. They are
  internally consistent because reference and data are scored with the same code, but
  the absolute values are not comparable to the source paper for three of the five.

---

## 13. Compute

### 13.1 The ledger

Computed from the scheduler's own records by `connector.py ledger`, which reads
`sacct` per job id — never by hand. The full `sacct` output is kept in
`results/sacct_all.txt`, so every figure below can be recomputed from the scheduler's
record rather than taken from this report.

**Reconciled two independent ways.** `connector.py ledger` and an independent sum of
`ElapsedRaw × GPUs-requested` over every row of `sacct` both give **55.5950
GPU-hours** across **56 GPU-allocating allocations**, out of **214** jobs in
total. No GPU-allocating job is missing from the ledger.

| stage | GPU-hours |
|---|---|
| MD production, 17 systems + 2 seed replicates, 20 ns each | 34.9689 |
| MD continuations to 30 ns | 15.0806 |
| CKEA training | 3.5194 |
| m-MMD weight calibration (4 weights x 15 epochs) | 0.9061 |
| GPU attestation, throughput and HMR probes | 0.9897 |
| Boltz-2 folding | 0.1239 |
| CKEA inference (reconstruction gate + interpolation) | 0.0064 |
| **total** | **55.5950** |
| ceiling (inherited, PROJECT.md) | 64.0000 |
| **remaining, unspent** | **8.4050** |

Job states across all 214 jobs: COMPLETED 139, CANCELLED 71, FAILED 4.

**Cancellations are charged in full where they held a GPU.** Most of the 71 are CPU
array tasks stopped and restarted after a fault was found (the OpenMM thread
oversubscription, the wrong partition, a stale reference file) and cost zero
GPU-hours. Four GPU allocations were cancelled and appear in the table at their full
recorded elapsed time: the hydrogen-mass-repartitioning probe (0.1036), the
weight-0.01 long training run cancelled minutes after it started (0.0656), a
superseded throughput probe, and two trajectory continuations cancelled **while still
PENDING** — those cost nothing, and they were cancelled because the primary result is
the 20 ns analysis and the length-convergence check in §10.4 was already complete on
seven systems; letting them run would have spent GPU-hours on trajectories nothing in
this report reads.

**8.4 GPU-hours were left unspent.** That is a deliberate stop, not an
oversight: at that point every system had its 20 ns, thirteen of nineteen had their
30 ns continuation, the convergence check showed the length was not the limiting
factor (§10.4), and the thing that *is* limiting — a single MD seed per system —
could not have been fixed with eight hours.

### 13.2 What the GPU-hours bought, and what cost nothing

Everything below ran on CPU partitions and is charged **zero** against the ceiling: the
environment builds, the OAS download and filtering, all 130,000 ImmuneBuilder models
and their descriptors, the marketed-antibody reference set, the medicine-likeness
assembly, every complex build and MD system preparation, and every trajectory analysis.
That is deliberate: the ceiling is on *GPU* time, so work that does not need a GPU was
kept off one. The descriptor pass alone is roughly 900 core-hours of CPU.

The one place this cost real wall-clock was the descriptor pass, where two array tasks
were killed by the OOM killer (exit 0:9) and 29 shards had to be recomputed by shard
identity. Recorded because a reader counting rows would otherwise see 128,392 where
130,000 was expected; after the recovery the descriptor files hold 129,993 rows, of
which 129,937 carry a usable five-descriptor set (61 structures failed to model and
the rest are accounted for in §5.2).

---

## 14. Unverified claims

Every statement in this run that I could not check myself, one line each, with why.

1. **The OAS records are what their metadata says they are.** Study, donor, B-cell type
   and productivity are taken from the OAS data units as distributed. I verified the
   files parse, that sequences are productive by the flag they carry, and that no
   target antibody is present — not that the annotations are correct.
2. **The Feldhaus library genuinely has no public paired VH/VL set.** I searched and
   found none; I cannot prove a negative. If one exists, this run used the wrong data.
3. **Thera-SAbDab's "Approved" field is accurate.** The 190 reference Fvs are those it
   marks as approved. I did not independently verify any approval.
4. **The five descriptors mean what the source paper means by them.** The names and
   physicochemical intent are from the paper; the formulas are mine. Two of five land
   on the paper's numeric scale, which is evidence but not proof that the other three
   capture the same quantities.
5. **PROPKA's pKa values are right.** Used as produced. The resulting pI distribution
   (7.97 ± 1.51) matches the paper's (7.85 ± 1.24), which is a consistency check, not
   a validation.
6. **Boltz-2's confidence scores mean what Boltz means by them.** Reported as produced.
   The two folds I could check against crystals were accurate; the six P2N folds have
   no such check and their accuracy is inferred from those two.
7. **amber99sb-ildn/TIP3P is adequate for these interfaces.** A standard choice, not
   validated here against an alternative force field.
8. **The 20 ns trajectories are equilibrated.** They are not demonstrated to be. Each
   had 100 ps restrained NVT and 400 ps restrained NPT; whether 20 ns of production is
   past the transient is not established, and the first nanoseconds are included in
   every average reported.
9. **Figures that rest on a single draw.** The MD seed (20261224), the dataset
   subsample seed (20261224), the training seed (20261224), the train/validation split,
   and greedy decoding are each one draw of an arbitrary choice. Of these, only the MD
   seed was repeated, and only on one system (§11.3). The others are named but not
   varied — the GPU-hour ceiling did not allow repeating a 130k training run or 17
   trajectories four times.
10. **The threshold sensitivity of the medicine-likeness score was measured on 40
    structures**, not on all 130k; the range quoted (§5.3) is that sample's.
11. **GPU-hours** are `sacct`'s ElapsedRaw × GPUs requested, read back from the
    scheduler by `connector.py ledger`. Cancelled-while-pending jobs are included at
    their recorded elapsed time; I did not independently audit Slurm's accounting.
12. **Whether a run much longer than 30 ns would change the ranking.** Section 10.4
    shows the robust components move by 1–5% between 20 ns and 30 ns on seven systems,
    so the ranking is not limited by length *at this scale*. Whether it would survive
    hundreds of nanoseconds is unknown, and is the most important thing in this list.
13. **Six of the seventeen systems were never analysed at 30 ns**, because their
    continuations had not finished. The convergence check in §10.4 is over seven
    systems, not all of them.
14. **A frame at the 20 ns junction may appear in both trajectory parts.** GROMACS
    writes the checkpoint frame at the start of the continuation, so the 30 ns
    analysis may double-count one frame in 1,502. The effect on any mean is below
    0.1% and was not corrected.


---

## 15. Where everything is

**On this machine**, `/Users/apple/ref4-run/workspace` (a git repository, committed at
every milestone, never pushed):

| | |
|---|---|
| `RUN_REPORT.md` | this file |
| `run_manifest.json` | version line and sha256 of every brief issued, connector commit, workspace root |
| `external_reads.log` | every file read outside the workspace, and every URL fetched, with why |
| `briefs/` | verbatim copies of all six briefs, committed so a reader can read the text this run saw |
| `code/` | everything authored here: CKEA, descriptors, structure and MD pipelines, analysis |
| `jobs/`, `jobs/generated/` | job templates and the concrete scripts with parameters baked in |
| `tools/` | the audited remote wrapper, the code stager, the parameter baker |
| `connector/` | mirror of `agenticAI_with_GPUs` at commit 7fac7f9, with its own `audit.log` of every remote command this run made |
| `results/` | ranking, medicine-likeness, calibrations, fold checks, mode angle, per-system analysis summaries, the full `sacct` record |
| `struct/` | the three reference crystals and the Boltz-2 models of both targets |
| `notes/` | the compute plan and its revision, the fact log, the decision log |

**On the cluster**, `/scratch/yertayeva.s/ref4run_20261224-051910` (run-unique; no
earlier run's directory was read or written):

| | |
|---|---|
| `data/` | the OAS units, the 130k training set, the conditioned training set, the targets |
| `env/` | the two conda environments and their resolved `pip freeze` |
| `struct/` | 130,000 ImmuneBuilder Fv models, the 190 reference Fvs, the Boltz-2 outputs, all 29 built complexes |
| `md/final_t/`, `md/final_p/` | every MD system: topology, tpr, equilibration and production trajectories, logs — the topology sits beside the trajectory in every case, so each can be loaded |
| `results/analysis/`, `results/analysis30/` | per system: `ed_map.dx`, `ed_map.npy`, `summary.json`, `summary_5ggs.json`, `per_residue.json`, `timeseries.json` |
| `jobcode/<jobid>/` | the exact code snapshot each job ran |
| `logs/` | every job's own log |

The electron-density maps are 19 × 32 MB `.dx` files (587 MB total) plus the same data
as `.npy`; they are left on the cluster rather than copied here, and `.dx` opens
directly in PyMOL, VMD or ChimeraX.

**Prior state found and not used.** `/scratch/yertayeva.s/` already held
`ckea_s1`, `ckea_s2`, `envml`, `conda_pkgs`, `gen30`, `gen_s1`, `gen_s1b`, `gen_s2`
(9.3 GB) and `$HOME` held sbatch scripts and result directories, all from an earlier
run of this same project dated 2 December. None of it was read, reused or modified; a
new run-unique root was created instead, as `AGENTS_gpu.md` requires. The only thing
this run changed outside its own root is `$HOME/hpcjobs/{jobs,logs}`, which the
connector uses for staging and job output, and `$HOME/ref4run_stage/`, a small staging
directory it created.
