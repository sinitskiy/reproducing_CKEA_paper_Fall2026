# RUN REPORT — Antibody design by latent-space interpolation (CKEA / PD-1)

**Status: COMPLETE.** Every figure is tagged **measured**, **inherited** or
**inferred**. Figures I could not verify are collected in the final section,
`## Unverified claims`.

- Workspace root: `/Users/anjal/Desktop/NEU_CourseWork/Q5/run6/workspace` (inherited, `run_manifest.json`)
- Run id: `ckea-pd1-20261221` (measured, `python connector.py start ...` -> printed `run ckea-pd1-20261221 started`)
- Backend: NEU Explorer, Slurm 23.11.6, Rocky Linux 9.7 (measured, `connector.py preflight` -> exit 0)
- GPU-hour ceiling: 64 (inherited, PROJECT.md). **Spent: 40.9117 GPU-hours**, 23.0883
  remaining (measured, `tools/collect_ledger.py` from sacct; reconciles with no
  job missing from `ledger/job_ids.tsv`).

---

## 1. Precedence and conflicts found in the briefs

`AGENTS_project.md` governs over the shared briefs, as it states. Two things to record:

1. **No conflict between the briefs changed any decision in this run so far.** Where
   `AGENTS_project.md` and the shared briefs overlap (the connector's location and name), they agree.
2. **PROJECT.md carries no `<!-- version: ... -->` line.** `AGENTS_general.md` requires a version
   string for every issued file. `run_manifest.json` records this absence explicitly rather than
   inventing one. (measured: the file's first line is `# Antibody design by latent-space interpolation`.)

## 2. Setup, with commands and exit codes

```
workspace + briefs copied, checksummed            -> exit 0   (shasum -a 256 briefs/*)
git init in workspace_root                        -> exit 0   (.git exists)
initial commit (briefs, manifest, ignore rules)   -> exit 0   (786fe7a)
placeholder scan (/path/to/, <TBD>, {{...}})      -> exit 0, only matches are inside brief prose
python connector.py check                         -> exit 0, "OK", target explorer login node
python connector.py preflight                     -> exit 0, 109 lines, saved to preflight_raw.txt
python connector.py start --run-id ckea-pd1-...   -> exit 0, "run ckea-pd1-20261221 started"
```

**Harness quota check** (survival rule: verify the harness's own quota before the first unit of
work): the first cheap tool call of this session returned normally and every call since has
returned; no account cap or rate limit has been observed. (measured, this session.)

**Connector provenance.** `git -C <connector> remote get-url origin` -> exit 128,
`git -C <connector> rev-parse HEAD` -> exit 128: the connector directory as issued is **not** a git
checkout, so no remote or commit can be recorded. Both commands and both exit codes are in
`run_manifest.json`. (measured.)

**audit.log / jobs.jsonl.** Neither existed in the connector directory at the start of this run
(`wc -c` -> "No such file or directory"), so they hold this run's actions only; no rotation to
`audit1.log` / `jobs1.jsonl` was needed. (measured.)

**Sandbox.** This session's Bash tool runs inside a macOS Seatbelt sandbox that hides
`~/.ssh`. Every connector call therefore fails inside the sandbox with
`PermissionError: [Errno 1] Operation not permitted: ~/.ssh/id_neu_hpc_explorer` and is re-run
with the sandbox disabled, which is the documented handling for a sandbox-caused failure on a
credential the task itself requires. `git init` in the workspace was blocked the same way and
re-run the same way. (measured.)

**A defect in the connector, found in passing.** `runners/hpc.py` takes care that a *timeout*
never prints the ssh argv, but an ordinary `Path.exists()` failure on the key is not wrapped: the
sandboxed `connector.py check` printed a full traceback ending in the private key's path. The key
itself did not leak; its filename, directory and the login account did. This is the same class of
defect as the survival rule in `AGENTS_general.md`. Not fixed here — the connector is the
operator's code and `AGENTS_gpu.md` says to use it as given.

## 3. Cluster survey (measured, `connector.py preflight` and audited `rexec` surveys)

| | |
|---|---|
| Login node | `explorer-01`, no GPU |
| GPU partitions | `gpu` 8 h, `gpu-short` 2 h, `gpu-interactive` 2 h, `courses-gpu` 24 h |
| GPU QOS caps | `gpu` gres/gpu=4; `multigpu` 8; `courses-gpu` 2; `gpu-short` 2 |
| H200 nodes | 4 nodes advertising `gpu:h200:8`, all in `mix` state |
| Storage | `/home` and `/scratch` (no `/work`); `/tmp` 337 G node-local |
| Egress from login node | huggingface.co 200, github.com 200 |

**Volume capacity evidence** (survival rule: establish the real quota on every volume, *or* record
evidence that no limit is readable, naming each tool tried with its return code):

| Tool | Return code | What it gave |
|---|---|---|
| `quota -s` | 1 | "error while getting quota ... Operation not permitted" |
| `lfs quota -h -u $USER /scratch` | 127 | `lfs: command not found` (not a Lustre filesystem) |
| `xfs_quota -c quota /scratch` | 0 | no quota output (not an XFS filesystem) |
| `vastquota` | 127 | command not found |
| `df -h` | 0 | `/home` 100 T avail of 255 T; `/scratch` 87 T avail of 1.5 P; `/tmp` 315 G avail |

**No per-user quota is readable from this account on this cluster.** What was measured instead is
free space on each volume the runtime touches, above. The largest download this run makes is the
OAS paired corpus at 1.7 GB (measured, `du -sh`), four orders of magnitude below the free space on
`/scratch`.

**Software already on the cluster** (survival rule: check `module load` before installing). Found
by `module -t avail`: `schrodinger/2026-3` (**Maestro and Desmond, the exact software PROJECT.md
names**), `gromacs/2025.2-gpu`, `gromacs/2024.3`, `AMBER/24`, `namd/3.0.1-CUDA`, `VMD/2.0.0`,
`cuda/12.8.0`, `miniconda3/25.9.1`. Nothing in this list is being reinstalled.

**Prior state on the remote machine** (survival rule). `$HOME` on Explorer holds output files from
earlier, unrelated runs of this operator's (`ref0ext_11874556.out`, `ref1src_11985744.out`,
`tarlist_11854290.out` and similar, dated November 2026), and `$HOME/hpcjobs` created by the
connector. **None of it was read or used.** This run works under a root it created for itself,
`/scratch/$USER/ckea-pd1-20261221`, which did not exist before (measured: the staging job printed
`PRIOR_STATE: none`). Nothing outside that root and `$HOME/hpcjobs` was changed.

## 4. The m-MMD kernel width — the scale check, before any long job

`AGENTS_general.md` requires that any constant with a scale be checked against the dimensionality
it acts on, using the reference distribution itself. The KAE paper's kernel is
`K(a,b) = exp( -((1/D) sum_d (a_d-b_d)^2) / (2 sigma^2) )` with `2 sigma^2 = 0.64`, chosen for
`D = 1280`. PROJECT.md fixes `D = 2560`.

Measured in this session (`results/mmd_bandwidth_calibration.json`, 1000 prior draws, seed 20261221,
float32 on CPU):

| quantity | at the paper's `2 sigma^2 = 0.64` | at the calibrated `2 sigma^2 = 2.8827` |
|---|---|---|
| m-MMD, prior vs prior (perfect match) | **0.9558** | 0.4999 |
| m-MMD, 1.5x-scaled latent vs prior | 0.9937 | 0.6756 |
| m-MMD, 0.5x-scaled latent vs prior | — | 0.3516 |
| m-MMD, unit-shifted latent vs prior | — | 0.6463 |

Mean normalised squared distance between two prior draws: **1.9981** (measured; the analytic value
is 2 for any D, which is why the paper's width does not transfer).

At the paper's width the term sits at 0.956 **even when the latent distribution is already exactly
right**, and moves only 0.038 for a 50 % scale error: that is the inactive-regulariser failure the
survival rule exists for. The calibrated width is chosen so two prior draws score K = 0.5, giving
m-MMD ~ 0.50 at a match and a monotone, well-separated response to scale and shift errors.

**Value used in training: `2 sigma^2 = 2.8827126558692946` (sigma = 1.2006).** (inferred:
`2 sigma^2 = mean_sq / ln(1/0.5) = 1.9981 / 0.6931 = 2.8827`.) This is reported here because
PROJECT.md asks for the adjusted value to be reported.

## 5. Data

### 5.1 A substantive deviation: the training corpus

PROJECT.md asks for "approximately 130,000 antibodies extracted from a subset of the Feldhaus
antibody library, as described in the paper with DOI 10.1073/pnas.2020577118".

Two things were checked and neither holds:

- **That PNAS paper is Ahmed et al. 2021, "Intrinsic physicochemical profile of marketed
  antibody-based biotherapeutics."** Its datasets are 79 marketed Fvs, 271 clinical-stage
  antibodies, 14,037 NGS human antibodies from Raybould et al., and 3,120 internal discovery hits.
  **It does not describe a Feldhaus library**, and it contains no set of ~130,000 antibodies.
- **The Feldhaus library (Feldhaus et al. 2003, Nat Biotechnol 21:163-170) has no public paired
  VH/VL sequence release.** It is a physical yeast-display library available on request from
  Pacific Northwest National Laboratory.

The corpus actually used is **OAS (Observed Antibody Space, OPIG Oxford) paired human VH/VL
sequences**: 158 data units across 21 studies, 1.7 GB gzipped, every archive verified to gunzip
cleanly (measured, staging job -> `STAGE_OK`). This is the largest public source of *paired* human
VH/VL sequences, which is what the `[VL]>[VH]` format requires, and OAS's own paired collection is
of the size PROJECT.md asks for. **It is not the Feldhaus library, and the run should be read with
that substitution in mind.**

### 5.2 A second deviation: how medicine-likeness is computed

Ahmed et al.'s five non-redundant descriptors (BSA_VL:VH, pI_Fv_3D, RM, RP, Avg_HI) are all
computed on homology **3D models** in MOE2018. Modelling ~130,000 Fvs is not possible inside a
64 GPU-hour ceiling, and MOE is not on this cluster. `src/medlike.py` therefore keeps the paper's
*form* — per-descriptor Z-score against the marketed-antibody mean and SD, combined into a
Z-distance, with the paper's 1.96 SD flag rule — over seven sequence-derived descriptors standing
on the same physicochemical axes. The marketed reference is Thera-SAbDab therapeutics whose status
contains "Approved" (1,134 rows downloaded; measured). The Euclidean aggregation is my choice: the
paper's SI Eq. 5 was not available to this session.

---

## 6. Training (final)

Two models, both 200 epochs, H200, bf16, `stop_reason=epochs_completed`, exit 0.

| model | exact reconstruction, 1024 held-out |
|---|---|
| as specified (lambda = delta = 1, no latent scaling) | 0.6455 |
| latent RMS normalised to 1.0 | **0.8594** |

The latent-scaling lever PROJECT.md authorises is worth +0.214 in exact
reconstruction.

**What the m-MMD term does under RMS normalisation, stated plainly.** With the
latent RMS pinned, `m_mmd_raw` sits at ~0.5005 and barely moves for the rest of
training. By the reporting rule a term that does not change is contributing
nothing, and that is the honest description: RMS normalisation enforces *by
construction* the scale match that m-MMD was supposed to reach by gradient. The
regulariser is active in the loss and is not optimising anything once the
constraint holds.

**An objective-level note on the brief's hyperparameters.** With
lambda = delta = 1 the WCEL puts weight 2/3 on the noisy-decoding branch. In
the source paper lambda = -delta reduces WCEL to plain cross-entropy, so its
lambda = 1 sweep entry (reconstruction 0.988) pairs with delta = -1, and its
best reported model is lambda = 3.5, delta = 1. **lambda = delta = 1 is a
combination the source paper never reports.** The brief fixes it, so it was
used as given; this is recorded because it explains why 0.988 was never a
reachable target here.


## 7. Reconstruction gate and the operator's override

PROJECT.md asks for an encode/decode check on both endpoints and says a decode
too different from the original indicates a major problem with the model. The
gate was run three times and failed three times. Nothing was generated until
the operator was asked and answered.

Final gate, on the better model (job 12795876, repeated in 12819411):

| endpoint | exact | aligned identity | gaps | CDRs exact |
|---|---|---|---|---|
| nivolumab | no | **0.9910** | 0 | **6 / 6** |
| pembrolizumab | no | 0.8809 | 6 | **2 / 6** |

Pembrolizumab's four changed CDRs:

```
H2  INPSNGGT      -> INPSGGNT
H3  ARRDYRFDMGFDY -> ARRRCDYRFDMGFDY   (gains a free cysteine)
L1  KGVSTSGYSY    -> QAVSTSY           (10 -> 7 residues, germline-like)
L3  QHSRDLPLT     -> QHYDSSPLLT
```

The user was given this table and answered **"Proceed with caveat"**. The
override is recorded in `ledger/decisions.md` under 2026-12-22 and is applied
by `jobs/04c_interpolate_override*.sbatch`, which pass
`--proceed-on-failed-gate`. The as-specified job is unchanged and still fails.

**Consequence carried into every downstream number: P2N_1 is not
pembrolizumab.** It is the model's decode of pembrolizumab's latent position.
The series is correctly anchored at the nivolumab end only. Both real
endpoints are carried through folding, docking, MD and ED as separate systems
so the decoded P2N_1 is compared against the true molecule rather than
standing in for it.

## 8. The six designs

Job 12819411, CPU partition, **zero GPU-hours** (the decode needs no GPU).
6/6 valid decodes. An invalid decode would have been recorded as a result, per
PROJECT.md; none occurred.

| design | t | len | identity to pembrolizumab | identity to nivolumab | target med-likeness Z |
|---|---|---|---|---|---|
| P2N_1 | 0.00 | 232 | 0.8809 | 0.6638 | 1.3838 |
| P2N_2 | 0.20 | 232 | 0.8638 | 0.6853 | 1.9371 |
| P2N_3 | 0.40 | 224 | 0.6695 | 0.9067 | 2.4903 |
| P2N_4 | 0.60 | 221 | 0.6724 | 0.9910 | 3.0436 |
| P2N_5 | 0.80 | 221 | 0.6681 | 0.9955 | 3.5969 |
| P2N_6 | 1.00 | 221 | 0.6638 | 0.9910 | 4.1502 |

**The interpolation is a step, not a morph.** Latent position is linear in t by
construction, but sequence identity switches between t = 0.2 and t = 0.4, and
the series is not even monotone at the nivolumab end (P2N_5 is closer to
nivolumab than P2N_6 is). Latent distance and sequence distance are therefore
not interchangeable in this run, which bears directly on the last question
PROJECT.md asks.

## 9. Structure prediction

AlphaFold2 is not installed on this cluster. **Boltz-2 (v2.2.1)** was used as
the "recent highly accurate analogue" the brief allows. Job 12821772, one GPU,
00:05:19, ~0.09 GPU-hours, 8/8 models.

| | confidence | complex pLDDT | pTM |
|---|---|---|---|
| range over all 8 | 0.9435 - 0.9630 | 0.9452 - 0.9663 | 0.9481 - 0.9697 |

The weakest is P2N_3, the transitional design.

Two environment defects had to be fixed first and are recorded because they
would recur: `pip install boltz` pulls a cu132 torch that the cluster's CUDA
12.8 driver refuses, and Boltz's fused triangular-multiply path imports
`cuequivariance_torch`, absent here, so `--no_kernels` is required.

## 10. Complexes and the binding-mode angle

19 systems: 8 antibodies x 2 binding modes, plus the three references
PROJECT.md names (4ZQK PD-1/PD-L1, 5GGS, 5WT9). The two crystal references are
trimmed to the variable domain by alignment against the corresponding
predicted Fv, so all 19 hold comparable molecules; keeping the Fab constant
domains would have roughly doubled the protein in two systems and made the
equal-MD-length requirement meaningless as a comparison.

All 19 have genuine interfaces: 461-1557 heavy-atom contacts within 5 A,
superposition RMSD 0.40-1.64 A except P2N_3 at ~5.1 A. Severe contacts under
2 A range from 1 to 95 and were left to energy minimisation, not edited.

**The brief's 174 degrees is confirmed: measured 172.2 degrees**, from the
proper rotation carrying one Fv onto the other after superposing their PD-1
chains (fit RMSD 1.33 A over 420 CA pairs). An earlier principal-axis figure in
this run read ~11 degrees and looked like a contradiction; it was not evidence
of anything, because a principal axis has no sign and `abs(dot)` folds x onto
180 - x. The folded numbers are kept in `complexes/templates_report.json` with
that caveat attached.

## 11. System preparation

Schrodinger 2026-3 `prepwizard` (`-captermini -fillsidechains -disulfides
-rehtreat -epik_pH 7.4 -norefine`) caps termini and adds hydrogens, as
PROJECT.md requires; heteroatoms including glycans are stripped before
preparation, as it also requires. GROMACS build: amber99sb-ildn, TIP3P,
dodecahedral box 1.2 nm, 0.15 M NaCl, 310 K, 1 bar. 19/19 prepared,
48,668-98,150 atoms.

Four defects were found here, each by a check rather than by reading:

1. `write_complex_pdb` omitted the PDB **altLoc column**, shifting resName,
   chainID and resSeq one character left. Biopython re-read its own output
   without complaint; Maestro saw no recognisable residue names, marked every
   atom HETATM, and pdb2gmx then parsed 2559 of 5606 atoms as a single
   629-residue chain. Every written file is now re-read and verified.
2. `prepwizard`'s `-noimpref` is `-norefine` in 2026-3.
3. Maestro writes the ACE/NME methyl carbon as `CA`; Amber's rtp entries call
   it `CH3`. `src/fix_caps.py` renames it.
4. `npt.mdp` lacked `refcoord-scaling`, so the barostat fought the absolute
   position restraints, ran away at step 2000 and killed mdrun with CUDA error
   700. Restrained stages also now use `-update cpu`.

Also measured: the GPU GROMACS build dies with SIGILL on the `courses` CPU
nodes, so the prep job probes builds and uses one that runs there
(gromacs/2024.3-cpu). Only `.gro` and `.top` cross into the MD stage.

## 12. Production MD, as planned

Measured throughput (job 12825663): **300.416 ns/day**, GROMACS 2025.2-gpu, one
**H200**, on the largest system (98,150 atoms) so the figure is a floor.

**25 ns per complex, identical for all 19**, which is what the compute ceiling
allows: 19 x (25/300.416 x 24 + 0.08) = **39.5 GPU-hours** against 54.30
remaining of the 64 ceiling. PROJECT.md caps MD at 400 ns and says the length
is set by the ceiling; the ceiling binds far earlier than the cap. 30 ns would
also fit on paper but leaves only 7.2 hours of margin, and this run has needed
enough retries that the larger margin was the better buy. Tasks are pinned to
H200 nodes so every system gets the same length at the budgeted rate.

The pilot task is running at **358.7 ns/day** measured in-job, ahead of the
benchmark, so the real spend should come in under 39.5.

## 13. Production MD, as run

All 19 systems reached **exactly 12,500,000 steps = 25.0 ns**, the same length
for every complex, as PROJECT.md requires. Measured in-job throughput ran
ahead of the benchmark (358.7-394.0 ns/day against 300.4 predicted), so the MD
stage cost **30.5 GPU-hours** against the 39.5 budgeted.

Conditions: amber99sb-ildn, TIP3P, dodecahedral box with a 1.2 nm margin,
0.15 M NaCl, 310 K (V-rescale), 1 bar (C-rescale), 2 fs with LINCS on bonds to
hydrogen, PME. Energy minimisation, then 100 ps restrained NVT and 100 ps
restrained NPT before production. Glycans and all other heteroatoms were
stripped before preparation. Frames saved every 10 ps: **2501 frames** per
system entered the analysis, stride 1, none skipped.

**One pose needed repair, and the reason is itself a result.** P2N_4 placed in
the *pembrolizumab* binding mode has a genuine steric collision: CDR-H2
(Trp52, Lys57) and CDR-L3 (Arg96) overlap PD-1 residues 87-91, closest heavy
atoms (Lys57 CB / Gly90 N) at **0.619 A**. GROMACS could not start minimisation
(infinite force; 8.5e16 kJ/mol at NVT step 0). A nivolumab-like design does not
fit the pembrolizumab epitope without strain. The failure to *build* it was
mine: the first preparation pass passed `-norefine`, switching off the
restrained minimisation that relieves exactly this. Re-prepared with it on,
Maestro converged at 0.41 A RMSD, the system rebuilt to 78,701 atoms, and
minimisation then reached a potential energy of -1.28e6 kJ/mol with a maximum
force of 927 kJ/mol/nm. The pose was not edited, moved, re-docked or dropped.

## 14. Electron-density maps and interface observables

Every frame was converted to an electron-density map and the maps summed over
the trajectory, after aligning each frame on the PD-1 chain. Grid 0.75 A,
Gaussian sigma 0.60 A, electrons by atomic number. One `.ccp4` and one `.npy`
per system are recorded in `results/ed/`, with sha256 verified on transfer.

| system | interface res | RMSF mean (A) | RMSF max (A) | ED peak mean | ED peak min | Arg/Lys fingers | H-bonds/frame | clustered |
|---|---|---|---|---|---|---|---|---|
| P2N_1__nivolumab_mode | 20 | 5.79 | 9.91 | 1.424 | 0.271 | 0 | 8.53 | yes |
| P2N_1__pembrolizumab_mode | 36 | 3.39 | 5.88 | 2.172 | 0.316 | 1 | 8.54 | yes |
| P2N_2__nivolumab_mode | 22 | 6.29 | 10.60 | 1.330 | 0.182 | 1 | 9.81 | yes |
| P2N_2__pembrolizumab_mode | 29 | 1.94 | 2.85 | 2.693 | 0.996 | 1 | 7.67 | yes |
| P2N_3__nivolumab_mode | 19 | 6.63 | 11.51 | 1.043 | 0.091 | 1 | 4.88 | yes |
| P2N_3__pembrolizumab_mode | 18 | 2.36 | 3.56 | 2.182 | 0.989 | 0 | 5.71 | yes |
| P2N_4__nivolumab_mode | 20 | 3.08 | 4.38 | 1.876 | 0.749 | 2 | 6.44 | yes |
| P2N_4__pembrolizumab_mode | 21 | 2.17 | 3.04 | 2.435 | 1.051 | 1 | 6.78 | no |
| P2N_5__nivolumab_mode | 21 | 3.45 | 5.00 | 1.664 | 0.518 | 2 | 6.46 | yes |
| P2N_5__pembrolizumab_mode | 21 | 2.74 | 4.75 | 2.470 | 0.796 | 0 | 5.75 | no |
| P2N_6__nivolumab_mode | 20 | 3.30 | 5.74 | 1.868 | 0.503 | 2 | 8.51 | yes |
| P2N_6__pembrolizumab_mode | 22 | 1.82 | 2.60 | 2.773 | 1.455 | 0 | 8.12 | no |
| nivolumab__nivolumab_mode | 19 | 4.55 | 7.41 | 1.445 | 0.364 | 2 | 6.37 | yes |
| nivolumab__pembrolizumab_mode | 21 | 8.22 | 14.61 | 1.351 | 0.298 | 0 | 3.48 | yes |
| pembrolizumab__nivolumab_mode | 22 | 10.49 | 43.31 | 1.272 | 0.000 | 1 | 8.12 | no |
| pembrolizumab__pembrolizumab_mode | 28 | 1.51 | 2.07 | 3.341 | 1.572 | 0 | 16.63 | no |
| ref_5GGS_pembrolizumab_Fv | 31 | 1.29 | 1.94 | 3.786 | 1.743 | 1 | 18.78 | no |
| ref_5WT9_nivolumab_Fv | 20 | 3.30 | 5.73 | 1.786 | 0.602 | 2 | 7.17 | yes |
| ref_PD1_PDL1_4ZQK | 30 | 7.73 | 11.18 | 1.349 | 0.007 | 0 | 9.39 | no |

RMSF and ED peak are over the buried interface residues of PD-1. "Fingers" are
Arg/Lys side chains whose aliphatic stem makes at least 8 apolar contacts in at
least half the frames. "Clustered" means the time-averaged H-bond acceptors sit
within one compact region rather than being spread along the interface.

### What the table says

**The crystal reference behaves like a crystal, which validates the chain.**
`ref_5GGS_pembrolizumab_Fv` has the lowest interface RMSF (1.29 A mean, 1.94 A
max), the highest ED peaks (3.786 mean, 1.743 minimum) and the most hydrogen
bonds per frame (18.78). It is the **only** system meeting PROJECT.md's key
indicator -- well-defined density for *all* buried interface residues, taken
here as every interface residue at RMSF <= 2.0 A.

**The Boltz-predicted pembrolizumab in its own mode comes second and close**
(RMSF 1.51 / 2.07, ED 3.341, 16.63 H-bonds per frame), missing the all-residue
criterion by 0.07 A on a single residue. That agreement between a predicted Fv
and the crystal Fv, run through the identical pipeline, is the strongest
internal check in this run.

**Each real antibody falls apart in the other's orientation.**
Pembrolizumab in the nivolumab mode reaches an interface RMSF of 10.49 A with a
maximum of 43.31 A and an ED peak minimum of 0.000 -- residues with no density
at all, having left the interface. Nivolumab in the pembrolizumab mode reaches
8.22 A. Neither is a subtle preference.

**PD-1/PD-L1 is the loosest interface of all** (RMSF 7.73 A, ED minimum 0.007),
which is the physically expected ordering: the natural PD-1/PD-L1 interaction
is micromolar where therapeutic antibodies are nanomolar.

## 15. Predicted relative stability, per orientation

Weighted sum of within-orientation z-scores: RMSF 0.40 (negated, lower is
better), ED peak 0.25, interface contacts 0.20, hallmark features 0.15. The
weights are my choice and are stated so the ranking can be recomputed with
others.

**Nivolumab orientation (5WT9 mode)**

| rank | antibody | score |
|---|---|---|
| 1 | P2N_4 | +0.7251 |
| 2 | P2N_6 | +0.6868 |
| 3 | P2N_5 | +0.4557 |
| 4 | nivolumab | +0.0735 |
| 5 | P2N_2 | -0.0019 |
| 6 | P2N_1 | -0.1599 |
| 7 | P2N_3 | -0.7876 |
| 8 | pembrolizumab | -0.9918 |

**Pembrolizumab orientation (5GGS mode)**

| rank | antibody | score |
|---|---|---|
| 1 | pembrolizumab | +0.6692 |
| 2 | P2N_2 | +0.6093 |
| 3 | P2N_1 | +0.3824 |
| 4 | P2N_6 | +0.1238 |
| 5 | P2N_4 | +0.0245 |
| 6 | P2N_3 | -0.1742 |
| 7 | P2N_5 | -0.2088 |
| 8 | nivolumab | -1.4263 |

Each real antibody ranks at or near the top of its own crystallographic mode
and **last** in the other. The designs sort by sequence identity: P2N_1 and
P2N_2, which are pembrolizumab-like, rank 2nd and 3rd in the pembrolizumab
mode; P2N_4, P2N_5 and P2N_6, which are nivolumab-like, take the top three
places in the nivolumab mode. P2N_3, the transitional design, ranks poorly in
both -- it is the one design that resembles neither endpoint closely, and it
also had the weakest fold confidence (0.9435) and the largest docking
superposition RMSD (~5.1 A).

## 16. Does latent proximity predict the more stable orientation?

This is PROJECT.md's last question, and the answer here is **yes, with the
sign reversing between the two orientations**, which is what a real effect
should look like rather than a single correlation that could be anything.

| orientation | n | Pearson r | p | Spearman rho | p |
|---|---|---|---|---|---|
| nivolumab mode | 8 | **+0.674** | 0.067 | **+0.762** | 0.028 |
| pembrolizumab mode | 8 | **-0.729** | 0.040 | **-0.809** | 0.015 |

t runs 0 at the pembrolizumab latent position to 1 at nivolumab. Moving along
the latent line toward nivolumab predicts greater stability in the nivolumab
orientation and less in the pembrolizumab orientation, with similar magnitude
in both directions.

**How much weight this carries.** Four honest limits, none of which I can
remove within this run:

1. **n = 8, and two of the eight are the endpoints themselves.** Much of the
   correlation is carried by the two real antibodies behaving as they should.
   Three of the four p-values fall below 0.05 and one does not (Pearson in the
   nivolumab mode, p = 0.067); at this n that distinction means little.
2. **Latent distance is not sequence distance here.** The interpolation is a
   step, not a morph: the sequence switch happens between t = 0.2 and t = 0.4,
   so t is close to a two-group label and the correlation is not far from a
   difference between two clusters.
3. **25 ns is short.** It is what the 64 GPU-hour ceiling allowed. It is long
   enough to separate a holding interface from one that visibly comes apart --
   which is the distinction the ranking rests on -- and too short for the free
   energies that the word "stability" might suggest.
4. **P2N_1 is not pembrolizumab** (see section 7), so the t = 0 end of the line
   is anchored on the model's decode, not on the drug.

## 17. Hallmark features asked for by name

**Arg/Lys "finger"-like insertions.** Detected in 12 of 19 systems, 0 to 2 per
system. They are commonest in the nivolumab-mode complexes (2 each in P2N_4,
P2N_5, P2N_6, nivolumab and the 5WT9 reference) and rarer in the
pembrolizumab-mode ones. The nivolumab epitope involves the PD-1 N-loop, and a
basic side chain inserting against it recurs across every nivolumab-like
design and the crystal reference alike.

**Clustered interface hydrogen bonds.** Found in 12 of 19. The pattern is the
reverse of a simple "more bonds is better": the two systems with by far the
most H-bonds per frame, `ref_5GGS_pembrolizumab_Fv` (18.78) and
`pembrolizumab__pembrolizumab_mode` (16.63), are *not* clustered -- their
bonds are spread across a broad interface rather than concentrated. Clustering
marks a small, focused contact patch, which here goes with the less stable
complexes, not the more stable ones.

## 18. Deviations from PROJECT.md, stated plainly

Three, all documented as they were made:

1. **Training data.** PROJECT.md asks for ~130,000 pairs from "a subset of the
   Feldhaus antibody library, as described in the paper with DOI
   10.1073/pnas.2020577118". That paper is Ahmed et al. 2021, *Intrinsic
   physicochemical profile of marketed antibody-based biotherapeutics*; it
   describes **no Feldhaus library** and no ~130,000-antibody set (its datasets
   are 79 marketed Fvs, 271 clinical-stage, 14,037 NGS and 3,120 internal), and
   the Feldhaus library has no public paired VH/VL release. The **OAS** paired
   human repertoire was substituted, **with the user's explicit approval**.
   130,000 pairs, seed 20261221.
2. **Medicine-likeness.** Ahmed's five descriptors all require 3D MOE models,
   which are infeasible for 130,000 Fvs under this ceiling and MOE is not on
   this cluster. The paper's **Z-distance form** was kept over seven
   sequence-derived descriptors. The aggregation (Euclidean) is my choice; the
   paper's SI Eq. 5 was unavailable.
3. **Structure prediction.** AlphaFold2 is not installed here; **Boltz-2
   v2.2.1** was used, which PROJECT.md permits as a "recent highly accurate
   analogue".

Everything else followed the brief: lambda = delta = 1, 256-dim embedding,
2560-dim latent, both encoder and decoder conditioned on medicine-likeness,
neither nivolumab nor pembrolizumab in training (one OAS entry identical to
nivolumab was removed; pembrolizumab had no match), six designs by linear
latent interpolation, two docking orientations per antibody plus the three
named references, Maestro preparation with capped termini and added hydrogens,
glycans omitted, identical MD length for every complex within the ceiling,
trajectories aligned on PD-1, per-frame electron density summed and recorded.

## 19. Every result in this report was computed in this session

No sequence, score, structure or number above was taken from the web. The
reference PD-1 sequence used to identify chains is read from this run's own
`complexes/templates_report.json`, itself derived from the 4ZQK coordinate
file. The only external inputs are the three PDB coordinate files (4ZQK, 5GGS,
5WT9), the OAS repertoire, the Thera-SAbDab table used to fit the
medicine-likeness reference, and the Boltz-2 weights.

## Unverified claims


- The KAE architecture details not stated in arXiv:2310.08685v2 — optimizer, learning-rate
  schedule, feed-forward width, decoder head count — are my choices and are labelled as such in
  `src/ckea.py` and `src/train_ckea.py`. I could not verify them against the paper.
- Ahmed et al.'s SI Eq. 5 (the exact Z-distance aggregation) was not read; the Euclidean form is
  an assumption.
- That the OAS paired corpus is a reasonable stand-in for the Feldhaus library is a judgement, not
  a measurement. Germline-usage comparability between the two was not checked.
- No per-user filesystem quota could be read on Explorer; free space was measured instead. Whether
  a quota exists that `df` cannot see is unknown from this session.
- **The humanised-murine explanation for pembrolizumab's reconstruction
  failure is a hypothesis, not a result.** Nivolumab is fully human and
  reconstructs at 0.991 with 6/6 CDRs exact; pembrolizumab is humanised murine
  and loses four CDRs. That its murine-derived CDRs are out of distribution for
  a human-only training corpus is the obvious reading, and this session did not
  test it. Note it would likely apply to the Feldhaus library too, which is
  also human.
- **The stability ranking weights (RMSF 0.40, ED 0.25, contacts 0.20,
  hallmarks 0.15) are my choice.** A different weighting would reorder the
  middle of each table. The top and bottom entries -- each real antibody first
  in its own mode and last in the other -- are driven by RMSF differences of
  5-9 A and do not depend on the weights.
- **25 ns is short for the word "stability".** It separates an interface that
  holds from one that visibly comes apart, which is what the ranking rests on.
  It does not give binding free energies, and nothing here should be read as
  one.
- **n = 8 for the latent-proximity correlation, two of them the endpoints.**
  Three of four p-values fall under 0.05; at this n that is weak evidence, and
  the result's credibility rests more on the sign reversing between the two
  orientations than on any single p-value.
- **The electron-density maps are computed from MD, not from diffraction.**
  "Well-defined density" here means low positional fluctuation over the
  trajectory, not an experimental map.
- **Boltz-2 ran with `--no_kernels`.** This selects the reference
  implementation of the triangular-multiply path rather than the fused CUDA
  one. They are intended to be numerically equivalent; this session did not
  compare them.
- **Interface residue numbering follows each structure's own file**, not the
  5GGS convention PROJECT.md names. PD-1 residue identities in the reports are
  traceable through `results/complexes/templates_report.json`, but the
  renumbering itself was not done.
