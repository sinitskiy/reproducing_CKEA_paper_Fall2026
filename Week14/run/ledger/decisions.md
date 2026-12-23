## 2026-12-21T18:5xZ — cancelled the folding-env warm-up after its download finished

`05a_fold_env.sbatch` job 12775553 (CPU-only, `courses`, 0 GPU-hours) existed to
stage the Boltz weights outside any GPU allocation. The download completed:

```
7.5G  /scratch/$USER/ckea-pd1-20261221/env/boltz_cache
  boltz2_conf.ckpt  2,286,561,469 B
  boltz2_aff.ckpt   2,062,139,170 B
  mols.tar          1,855,662,080 B  (+ unpacked mols/)
```
(measured, `du -sh` and `ls -la` through the connector, this session.)

The job then entered its CPU-only warm-up *prediction*, which Boltz runs at a
pace that would have held a CPU node for hours for no further benefit — the
weights, the only thing that stage needed to produce, were already on disk.
I cancelled it rather than let it occupy the node to its 2 h internal timeout.

Consequence to be honest about: the job never printed `STAGE_OK 05a_fold_env`,
and **no end-to-end Boltz prediction has been verified yet**. That verification
now happens inside `05b_fold.sbatch`, on the GPU, where a load failure would
show up as a missing model file and the stage fails on it.

## 2026-12-21T20:45Z — the reconstruction gate FAILED on the as-specified model, and what I did about it

**The check PROJECT.md asks for.** "Check the quality of your trained ML model by
encoding and decoding nivolumab and pembrolizumab. If the resulting sequences are
too different from the original, this is an indication of a major issue."

Run on the epoch-77 checkpoint of the as-specified model (lambda = delta = 1, no
latent scaling), job 12779565, `generated/reconstruction_gate.json`:

| endpoint | exact | aligned identity | length | what changed |
|---|---|---|---|---|
| pembrolizumab | **no** | ~0.85 (ungapped 0.190) | 232 -> 230 | CDR-L1, L2, L3 and CDR-H2 replaced by germline-like consensus |
| nivolumab | **no** | 0.959 | 221 -> 221 | 9 substitutions |

`interpolate.py` exited 1 and generated nothing, which is what it is built to do:
the survival rule in AGENTS_general.md exists because an earlier run produced
54 GPU-hours of candidates between two inputs its model did not reconstruct.

**A reporting defect this exposed, and fixed.** The 0.190 figure for
pembrolizumab is an artefact of an ungapped positional identity: a two-residue
deletion early in CDR-L1 shifts every downstream position out of register, so a
pair that is ~85 % identical scores 0.19. That number would have gone into the
report as a measurement. `hamming_like` now reports an ALIGNED identity
alongside the ungapped one, and `identity` resolves to the aligned value.

**Diagnosis, with what supports it.** Observed: the decoder reproduces framework
regions and loses CDRs — the information-bearing part — and the latent settles at
RMS 0.37 while the noise added to it in the WCEL is unit variance, an SNR of 0.37.
Observed: exact reconstruction plateaus at 0.597 by epoch 77 (0.529 at epoch 46).
Derived, not observed: that the latent's information capacity is the binding
constraint. Supporting algebra, which is checkable: m-MMD keeps only the cross
term 1 - E[K(x,y)], which is minimised by collapsing the latent onto the origin
at ANY kernel width, so nothing in the objective pushes the latent's scale toward
the prior's; the only opposing force is the noise. Not observed: whether 200
epochs of the unscaled model would have closed the gap on its own.

**Decision.** Two runs, in parallel, so the comparison is real rather than asserted:

1. **12780034** continues the as-specified model from its epoch-77 checkpoint to
   200 epochs, unchanged. This is the faithful implementation and its final
   number is reported whatever it is.
2. **12780028** trains the same model with the one adjustment PROJECT.md
   authorises by name — "adjust the m-MMD weight or latent scaling (report the
   value used)" — as **latent RMS normalisation to 1.0 per dimension**, applied
   before the noise and before the kernel. lambda and delta stay at 1.
   A fixed multiplier would not do: the model would shrink its pre-scale weights
   and return to the same equilibrium. RMS normalisation is scale-invariant.

Both write to separate output directories; neither overwrites the other's curve.
The gate is re-run against each. If both fail, that is the result and it will be
reported as one, with no candidates generated between inputs the model cannot
reproduce.

## 2026-12-22T03:30Z — both models trained to 200 epochs; the gate still fails, on ONE endpoint

### Final training results (measured, H200, bf16, 200 epochs each)

| model | exact reconstruction (1024 held-out) | GPU-hours |
|---|---|---|
| as specified, lambda = delta = 1, no latent scaling | 0.6455 | ~4.4 |
| latent RMS normalised to 1.0, lambda = delta = 1 | **0.8594** | ~4.9 |

The latent-scaling adjustment PROJECT.md authorises is worth +0.214 in exact
reconstruction. Both runs ended with `stop_reason=epochs_completed`, exit 0.

### The gate on the better model (job 12795876, `generated_scaled/`)

| endpoint | exact | aligned identity | CDRs exact | gaps |
|---|---|---|---|---|
| **nivolumab** | no | **0.991** | **6 / 6** | 0 |
| **pembrolizumab** | no | 0.881 | **2 / 6** | 6 |

Per CDR:

```
nivolumab      H1 OK   H2 OK   H3 OK   L1 OK   L2 OK   L3 OK      (2 framework substitutions only)
pembrolizumab  H1 OK   H2 DIFF H3 DIFF L1 DIFF L2 OK   L3 DIFF
    H2  INPSNGGT      -> INPSGGNT
    H3  ARRDYRFDMGFDY -> ARRRCDYRFDMGFDY   (inserts a free cysteine)
    L1  KGVSTSGYSY    -> QAVSTSY           (10 residues -> 7, germline-like)
    L3  QHSRDLPLT     -> QHYDSSPLLT
```

### Why the two endpoints differ, with what supports it

Observed: nivolumab reconstructs essentially perfectly; pembrolizumab loses four
of six CDRs, and the ones it loses are the long, unusual ones.
Observed: the training corpus is OAS **human** paired repertoire.
Inherited: nivolumab is a fully human antibody (transgenic-mouse derived);
pembrolizumab is a **humanized murine** antibody, so its CDRs - CDR-L1
`KGVSTSGYSY` in particular - are of murine origin grafted onto a human
framework.
Hypothesis (not verified in this session): pembrolizumab's CDRs are outside the
distribution of a human naive/memory repertoire, so a model trained only on such
a repertoire reconstructs the framework and reverts the CDRs to human-germline-like
consensus. Not observed: whether the Feldhaus library PROJECT.md actually asks
for would behave differently - it is also a human library, so probably not.
Also not observed: whether a larger latent, a larger model, or more epochs would
close the gap.

### What this means for the task as specified

PROJECT.md defines P2N_1 as sitting at pembrolizumab's latent position. The model
decodes that position to a sequence with four of six CDRs changed, including a new
free cysteine in CDR-H3. So **P2N_1 is not pembrolizumab**, and the interpolation
series is anchored correctly at the nivolumab end only.

### Decision: NOT taken unilaterally

`interpolate.py` exited 1 and generated nothing, again. The brief pulls both ways:
it calls a too-different decode "an indication of a major issue with your ML
model", and it also says "An invalid decode is a result. It is not dropped or
resampled", and AGENTS_general.md says a run that produces no results has not
done what was asked. Proceeding is permitted by AGENTS_general.md only "with a
recorded decision". That decision is the operator's, and is being put to them
rather than made here.

## 2026-12-22 — Gate override granted by the operator

The question posed at the end of the previous turn ("Proceed to generate
P2N_1–P2N_6 despite pembrolizumab's endpoint failing?") was answered by the
user: **"Proceed with caveat"**.

So the override is the operator's, not mine. It is exercised by adding
`--proceed-on-failed-gate` to the `interpolate.py` invocation in a new job
script, `jobs/04c_interpolate_override.sbatch`, kept separate from
`04c_interpolate_scaled.sbatch` so the as-specified gate behaviour stays in the
record unmodified and re-runnable.

What the override means for every number downstream, to be carried verbatim
into RUN_REPORT.md:

1. **P2N_1 is not pembrolizumab.** It is the model's decode of pembrolizumab's
   latent position. Measured against the real pembrolizumab Fv: aligned
   identity 0.881, 6 gaps, 2/6 CDRs exact (H2, H3, L1, L3 differ; H3 gains a
   free cysteine; L1 contracts 10 -> 7 residues toward human germline).
2. **P2N_6 is nivolumab to within two framework substitutions**: aligned
   identity 0.991, 0 gaps, 6/6 CDRs exact.
3. The interpolation series is therefore **correctly anchored at the nivolumab
   end only**. Any statement about "distance from pembrolizumab" is a distance
   from the model's pembrolizumab, and is reported that way.
4. Both the real pembrolizumab Fv and the real nivolumab Fv are carried
   through folding, docking, MD and ED analysis as separate systems, so the
   decoded P2N_1 can be compared against the true molecule rather than
   standing in for it.
5. PROJECT.md's own rule applies unchanged: "Each decoded latent space vector,
   target score, sequence and 3D structure are recorded. An invalid decode is
   a result. It is not dropped or resampled." Nothing is regenerated to get a
   better P2N_1.

The free cysteine in the decoded H3 is flagged now because it has a physical
consequence downstream: an unpaired thiol at the interface. It is not edited
out — editing it would be resampling by hand.

## 2026-12-22 — Generation complete (job 12819411), and a bug the gate had been hiding

Two things had to be fixed before anything was generated.

**1. V100s cannot run this environment.** Job 12819177 (gpu-short, v100-sxm2)
failed in 77 s with `torch.AcceleratorError: CUDA error: no kernel image is
available for execution on the device`. The env's torch 2.11.0+cu128 ships
kernels for CC 7.5, 8.0, 8.6, 9.0, 10.0, 12.0 — not 7.0. Every V100 on Explorer
is CC 7.0, so the whole v100 fleet is unusable for this env. Only the a100
(CC 8.0) and h200 (CC 9.0) nodes work. Recorded because it constrains every
later GPU job, not just this one.

**2. A variable-shadowing bug in `interpolate.py`, exposed only now.** The CDR
comparison block rebound `names` from the endpoint list to
`["H1","H2","H3","L1","L2","L3"]`. Two consequences: `gate["passed"]` divided
`n_exact` by 6 instead of 2, and the FASTA writer crashed with
`KeyError: 'H1'` after all six designs had already been decoded (job 12819319).
The bug was invisible in every earlier run because `hmmscan` was not on PATH,
so the block raised before reaching the assignment and the error was swallowed
by the `except`. Fixing the PATH is what made the bug reachable. The inner list
is now `cdr_names`.

**Resolution of the GPU question:** this job is eight greedy decodes; it does
not need a GPU. It was moved to the `courses` CPU partition and completed in
under a minute at **zero GPU-hours**, which is also what PROJECT.md's "do not
request more powerful GPUs than needed" points at. Job 12818698 (h200) and
12819177 (v100) are both in the ledger; 12818698 was cancelled while PENDING
and charged nothing, 12819177 ran 77 s on a v100 and is charged.

### Result: 6/6 valid decodes

| design | t | len | identity to pembrolizumab | identity to nivolumab | target med-likeness Z |
|---|---|---|---|---|---|
| P2N_1 | 0.00 | 232 | 0.8809 | 0.6638 | 1.3838 |
| P2N_2 | 0.20 | 232 | 0.8638 | 0.6853 | 1.9371 |
| P2N_3 | 0.40 | 224 | 0.6695 | 0.9067 | 2.4903 |
| P2N_4 | 0.60 | 221 | 0.6724 | 0.9910 | 3.0436 |
| P2N_5 | 0.80 | 221 | 0.6681 | 0.9955 | 3.5969 |
| P2N_6 | 1.00 | 221 | 0.6638 | 0.9910 | 4.1502 |

**The interpolation is not a smooth morph.** Latent position is linear in t by
construction, but sequence identity is close to a step function: P2N_1 and
P2N_2 are pembrolizumab-like, P2N_3 is already mostly nivolumab, and
P2N_4/5/6 are nivolumab to within 1-2 residues. The switch happens between
t = 0.2 and t = 0.4. P2N_5 (0.9955) is closer to nivolumab than P2N_6 (0.9910)
is, so the series is not even monotone at the nivolumab end.

This matters directly for the question PROJECT.md asks last — whether latent
proximity to either endpoint predicts the more stable binding orientation.
Latent distance and sequence distance are not interchangeable here, and any
correlation has to be computed against the latent coordinate that was actually
interpolated, with the sequence behaviour reported alongside it. Both are
carried into the analysis.

Note also P2N_1's decoded H3 contains a free cysteine (ARRRCDYRFDMGFDY) that
pembrolizumab does not have; P2N_2 does not inherit it. It is carried through
unedited.

## 2026-12-22 — Folding, complex construction, and a correction about the 174 degrees

**Folding (job 12821772, 00:05:19 on one GPU, ~0.09 GPU-hours).** Two fixes
were needed before Boltz-2 ran at all, and both are recorded because this was
the first end-to-end Boltz run in the project:

1. `pip install boltz` had pulled **torch 2.16.0+cu132**. The cluster driver is
   CUDA 12.8, so every prediction died with "The NVIDIA driver on your system
   is too old (found version 12080)" (job 12820639). Job 12820916 replaced it
   with torch 2.11.0+cu128, the build already attested on this hardware.
2. Boltz's fused triangular-multiply path imports `cuequivariance_torch`,
   which this environment does not have, and every prediction then died inside
   the pairformer (job 12821263). `--no_kernels` selects the reference
   implementation instead. Slower, same intended numerics, and eight small Fv
   predictions do not need the fused kernel.

All 8 Fv models predicted. Confidence is uniformly high: confidence_score
0.9435-0.9630, complex_pLDDT 0.9452-0.9663, pTM 0.9481-0.9697. The weakest is
P2N_3, the transitional design, which is also the one with the largest
superposition RMSD below.

**Complexes (job 12822497).** 19 systems: 8 antibodies x 2 binding modes = 16,
plus the three references PROJECT.md names (4ZQK PD-1/PD-L1, 5GGS, 5WT9). The
two crystal references are trimmed to the variable domain by alignment against
the corresponding predicted Fv, so that all 19 systems hold comparable
molecules; keeping the Fab constant domains would have roughly doubled the
protein in two systems and made the identical-MD-length requirement
meaningless as a comparison.

Three bugs were found by the interface gate, which failed the run rather than
handing on 16 complexes that had no interface at all:

1. **Antibody chains were chosen by length.** 5GGS contains two copies of the
   complex (Fabs A/B and C/D, PD-1 chains Y and Z). The two longest chains are
   C (220 aa, 411 contacts with PD-1 Y) and A (219 aa, **0** contacts: it
   belongs to the other copy). Superposing a two-chain Fv onto two chains
   ~60 A apart gave a 28 A superposition RMSD and no interface. Chains are now
   chosen by contact with the selected PD-1 chain, and the run aborts if either
   makes zero contacts.
2. **The PD-1 residues came from a moved model.** The binding-mode angle
   measurement calls `sup.apply()`, which rewrites coordinates in place, to put
   5WT9 in 5GGS's frame. The pose builder then took PD-1 from that moved model
   while superposing each design onto a clean copy, so every nivolumab-mode
   pose had its antibody and its PD-1 in different frames. The measurement now
   works on copies, and the pose builder takes PD-1 from the same copy it
   superposes onto.
3. A `KeyError: 1` from indexing an `identify_chains` dict positionally.

All 19 now have genuine interfaces: 461-1557 contacts within 5 A, superposition
RMSD 0.40-1.64 A except P2N_3 at ~5.1 A. Severe clashes under 2 A run from 1 to
95 and are left to energy minimisation, not edited by hand.

### Correction: the brief's 174 degrees is right; my first measurement was not

The first run reported a ~50 degree angle between the binding modes and the
second ~11 degrees, which looked like a contradiction of PROJECT.md's "differ
by 174 degrees". **Both of those numbers were artifacts of the measurement.**
A principal axis has no intrinsic sign, so taking `abs(dot)` folds x and
180 - x onto each other: an 11 degree reading is equally consistent with 169.

The unambiguous quantity is the proper rotation carrying one Fv onto the other
once their PD-1 chains coincide, read from the trace of the rotation matrix,
which spans the full 0-180 range. Measured:

**172.2 degrees** (fit RMSD 1.33 A over 420 CA pairs).

That agrees with the brief's 174 to within 2 degrees. The brief's figure is
confirmed, not contradicted. The folded-axis numbers are kept in the report
with a note saying what they can and cannot distinguish.

## 2026-12-23 — Run complete

All 19 systems reached exactly 12,500,000 steps (25.0 ns), identical length,
and all 19 electron-density maps and reports were produced at stride 1 over
2501 frames each. Final spend 40.9117 of 64 GPU-hours; the ledger reconciles
against sacct with no job missing.

Defects found and fixed in this final stage, each caught by a check rather
than by reading code:

- MDAnalysis was never installed in the project environment, though an earlier
  attestation of mine said it was. Installed into a separate env/analysis so
  the attested training environment keeps its package set.
- Production wrote protein-only trajectories, so the full-system tpr could not
  be paired with them. convert-tpr writes a matching topology, and had to run
  where GROMACS 2025.2 runs: tpr files are not backward compatible and the CPU
  partition only carries 2024.3. Run on an H200 node with --gres none, at zero
  GPU cost.
- Chains had to come from bonded fragments; a converted tpr carries one
  segment for the whole system.
- HydrogenBondAnalysis takes pairs of selection STRINGS.
- PD-1 was being identified by chain length and contact count. In every
  antibody complex all three chains sit in the 90-180 residue window and VH/VL
  pack harder against each other than against PD-1, so that heuristic returns
  the heavy chain. Now matched against this run's own PD-1 reference sequence:
  0.94 against 0.23 and 0.24.
- unwrap alone left whole chains in neighbouring periodic images, giving a
  mean interface RMSF of 29.45 A. Re-imaging each chain to PD-1's image before
  centring brings it to 4.16 A.

The last two would have produced plausible-looking numbers that were wrong.
They were found because the smoke test printed which chain had been chosen and
what the RMSF was, not because anything crashed.

Headline results are in RUN_REPORT.md sections 13-17. The strongest internal
check: the 5GGS crystal reference is the most ordered system in the set
(interface RMSF 1.29 A, the only one meeting the all-residues <= 2.0 A
criterion) and the Boltz-predicted pembrolizumab in the same orientation comes
second at 1.51 A, while each real antibody placed in the other's orientation
reaches 8-10 A. The pipeline reproduces the known answer before being asked
about the designed ones.
