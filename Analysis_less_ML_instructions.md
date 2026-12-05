# Subtask 5 — removing the ML instructions

Run `ab-run-e`, Opus 5.5 high effort, 32 GPU-hour ceiling.
Brief: `PROJECT_less_ML_instructions.md` — the latest PROJECT.md with the architecture,
dimensions and hyperparameters taken out. Kept the drug-exclusion rule, the
medicine-likeness conditioning, and the encode/decode quality check.

Clean workspace this time: only `agenticAI_with_GPUs`, `AGENTS_project.md` and the brief.
My earlier run had the original `PROJECT.md` sitting one folder up, and the agent read it
and took six design choices from it — latent 2560, embedding 256, MMD, λ=1.0, the
separator, and linear latent interpolation — even though the brief left all of them open.
**An old brief in the workspace contaminates a run silently.**

## What it chose on its own

A conditional VAE again, as in my HW10 run, so that choice follows from the task. It
derived its own numbers: 32 latent tokens of 64 dimensions, from the grid (613 columns ÷
32 ≈ 19 adjacent columns each, roughly one IMGT subregion). It also found the corpus
problem itself and added therapeutic antibodies to OAS, which was the single biggest gain
of anything tried.

## Criterion (a), >95% on both drugs — FAILED

| | nivolumab | pembrolizumab |
|---|---|---|
| VL / VH | 0.991 / 0.982 | 0.660 / 0.842 |
| CDR | 0.950 | 0.765 |

Validation median CDR identity is **1.000** on 512 held-out antibodies, and nivolumab
round-trips with 3 mismatching columns out of 613. The model is not weak. Pembrolizumab
sits at the **0.2nd percentile** of the validation set.

**The failure is compositional, not structural.** I first read it as a length problem —
pembrolizumab's CDR-L1 is 10 residues and decodes as 5 — and that reading was wrong. A
check across 512 held-out antibodies settles it: the model reproduces CDR lengths
faithfully, with slope of decoded on target length between 0.94 and 1.00 across all six
CDRs. CDR-H3 is decisive, because its commonest length covers only 11.7% of training
antibodies and yet every length from 7 to 25 comes back with mean length error 0.00 and
median identity 1.000. The model emits insertion columns freely when it has seen them.

Pembrolizumab is off that curve rather than on it:

| CDR | target len | decoded len | identity | peers at same length |
|---|---|---|---|---|
| L1 | 10 | 5 | 0.300 | 0.700 |
| L2 | 3 | 3 | **0.333** | **1.000** (n=496, 144,779 training) |
| L3 | 9 | 9 | 0.667 | 1.000 |
| H1 | 8 | 8 | 1.000 | 1.000 |
| H2 | 8 | 8 | 0.625 | 1.000 |
| H3 | 13 | 13 | 0.923 | 1.000 |

Five of six CDRs come back at exactly the right length and four of those five carry the
wrong residues. **CDR-L2 is the cleanest case: length 3, the commonest value in the
dataset, 496 of 512 validation antibodies at that identical length reconstructing at
1.000, and pembrolizumab gets 0.333.** No insertion is involved in that number.

Nivolumab closes the rarity route: its CDR-H3 is 6 residues, a length with 867 training
examples and no validation peer at all, and it reconstructs at 1.000.

So at lengths pembrolizumab shares with thousands of training antibodies, its CDR residues
are ones the model never learned to produce. That points at more sequence data of the
right kind, not at a larger latent or a different decoder — and it means the
pembrolizumab-end designs differ from the drug at four CDRs, not one.

Three things were tried and all moved it without closing it: adding therapeutics to the
corpus (pembrolizumab CDR 0.500 → 0.627, the largest single gain), lowering β, and
replacing the pooled-vector latent with latent tokens (0.627 → 0.765).

The thresholds were not moved. The fidelity is stamped into every FASTA header and every
record, and the consequence is stated rather than left to be inferred: **designs near the
pembrolizumab end interpolate toward the model's reconstruction of pembrolizumab, which
differs from the drug at four CDRs.** Designs near the nivolumab end interpolate toward nivolumab itself.

## Criterion (b), six distinct designs that interpolate — partly

| design | t | VH → pembro | VH → nivo |
|---|---|---|---|
| P2N_1 | 0.143 | 0.717 | 0.445 |
| P2N_2 | 0.286 | 0.725 | 0.445 |
| P2N_3 | 0.429 | 0.700 | 0.500 |
| P2N_4 | 0.571 | 0.425 | 0.843 |
| P2N_5 | 0.714 | 0.417 | 0.973 |
| P2N_6 | 0.857 | 0.417 | 0.973 |

Evenly spaced in the latent is not evenly spaced in sequence. The path holds near
pembrolizumab for three designs, then switches between t = 0.429 and t = 0.571. **This is
expected rather than a defect** — if a straight line in the latent gave a straight line in
sequence identity, the model would not be doing anything a simple alignment could not.

What does need flagging is narrower. **P2N_5 and P2N_6 decode to sequences differing by
one residue, despite being a full latent step apart.** Six evenly spaced latent points
give five distinct designs. That is degeneracy, not curvature: two points in the latent
map to the same output, so the usable design space is smaller than the sampling suggests.

It also bears on the brief's own analysis question. Asking whether closeness to either
drug correlates with binding-mode stability treats `t` as a smooth covariate. It isn't:
there are two clusters and one transitional design.

All six are well-formed, with correct framework, both conserved cysteines, and no CDR
outside the training length range.

## Criterion (c) — met

Every loss term moved (recon_ce 1.414 → 0.055, cond_mse 0.460 → 0.011). All 2048 latent
dimensions stayed above the free-bits floor. Realised KL 313 nats. Nothing collapsed and
nothing stopped contributing a gradient.

## Three defects worth carrying forward

**The malformed-output check was wrong, and it survived because it was never run on a
known-good control.** It flagged all six designs for internal gap runs — but the grid
keeps every insertion column any of 131,013 antibodies uses, so every real antibody has
long internal gaps, both drugs included. The drugs had `is_malformed` hard-coded to
`False` in their records, so the check never saw them. **Any check that can fail should be
run on the positive control.**

**The connector's default `gres=gpu:h200:1` applies whenever it isn't overridden**, so CPU
diagnostics were holding an H200 while doing CPU work. Reported spend was 2.63 GPU-hours
when the real figure was 5.39. This is the third run on this project where that default
has cost something.

**Three environments, three CUDA generations** — training 12.4, MD 13.5, Boltz 13.2. They
work only because they are never loaded into the same process. Merging them to "simplify
the setup" would break immediately.

## Where this leaves it

(a) is not met and the thresholds stayed where they were; (b) is met on distinctness for
five of six designs but not for the sixth. What the run does
establish is narrower and firmer than a pass would have been: the model reconstructs
held-out antibodies at a median CDR identity of 1.000 and one of the two drugs almost
exactly, and still cannot produce pembrolizumab's CDR residues at lengths it has seen thousands of
times. Whether that is reachable at all from a repertoire corpus is the question I would
put to ref3.

MD is running; it does not bear on (a), (b) or (c).
