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

**The failure is one specific thing.** Pembrolizumab's CDR-L1 is 16 residues; the model
will not emit its five insertion columns and substitutes an ordinary 11-residue loop. Its
VH is nearly right — CDR-H1 exact, CDR-H3 off by one residue. So this is a structural
refusal in one loop, not a diffuse inability.

Three separate things were tried and all moved it without closing it: adding therapeutics
to the corpus (pembrolizumab CDR 0.500 → 0.627, the largest single gain), lowering β, and
replacing the pooled-vector latent with latent tokens (0.627 → 0.765).

The thresholds were not moved. The fidelity is stamped into every FASTA header and every
record, and the consequence is stated rather than left to be inferred: **designs near the
pembrolizumab end interpolate toward the model's reconstruction of pembrolizumab, not
toward the drug.** Designs near the nivolumab end interpolate toward nivolumab itself.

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
exactly, and still refuses one unusual CDR-L1. Whether that is reachable at all from a
repertoire corpus is the question I would put to ref3.

MD is running; it does not bear on (a), (b) or (c).
