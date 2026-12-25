# ref1.5 against the three ref4 runs, scored on the ML stage

The ML stage decides whether anything downstream means what it claims, so the runs are
compared on that stage alone: reproduction of the two marketed antibodies, distribution of
the six designs between them, and what each run reports as a serious problem.

**Metric.** Percent identity from a global alignment (identical columns / alignment
length), VL and VH aligned separately and the Fv figure pooled over both. Alignment uses
the reference paper's settings — Biopython, Gonnet 250, gaps -10 / -1 — so only the
reporting of distance differs from it. `analysis/score_designs.py`, with
`--metric identity|gonnet` and `--region vl|vh|fv`; the Gonnet version gives the same
ranking throughout. Running it writes eight panels per region to `analysis/figures/`:
distance to pembrolizumab (blue) and to nivolumab (orange) per design, each series'
dotted line being its own linear expectation between its P2N_1 and P2N_6 values, and the
grey dotted horizontal being the parent-against-parent value.

**Scale, and where the signal is:** pembrolizumab vs nivolumab is **VL 82.9%, VH 50.8%,
Fv 66.2%**. The drugs share their light chain and differ in the heavy one, so **VH is the
experiment and VL carries almost no signal**. The 66.2% Fv floor matters: a genuine
interpolant is never further from a parent than the other parent is.

**The endpoint references had to be repaired first.** ref4/1222's nivolumab VH carries
**`[rexec] remote exit code = 0` appended to the sequence** — connector output captured
into a FASTA of a marketed drug (141 residues where the VH is 113). ref4/1219's
pembrolizumab VH is **missing its N-terminal Q** (119 against 120), in the run that
reports that end as its weak one. Neither run reports the defect. Lengths reconcile
against ref1.5's 232 and 221 characters including the separator, and the script asserts
them.

---

## 1. Endpoint reproduction

P2N_1 sits at pembrolizumab's latent position and P2N_6 at nivolumab's, so these two are
decodes of the drugs and nothing else.

| Run | P2N_1 vs pembrolizumab (VL / VH / Fv) | P2N_6 vs nivolumab (VL / VH / Fv) |
|---|---|---|
| **ref4 / 1224** | 91.0 / **100.0** / **95.7** | 100.0 / 98.2 / 99.1 |
| ref1.5 | 91.2 / 98.3 / 94.8 | 100.0 / 98.2 / 99.1 |
| ref4 / 1222 | 82.1 / 93.4 / 88.0 | 100.0 / 98.2 / 99.1 |
| ref4 / 1219 | 81.1 / 88.4 / 84.9 | 100.0 / 96.5 / 98.2 |

**Nivolumab is reproduced by every run** (98.2-99.1% Fv, light chain exactly in all four).
**Pembrolizumab by none**, and the whole between-run spread lives there: 84.9% to 95.7%.
Ranking **1224 > ref1.5 > 1222 > 1219**, matching the runs' own gate numbers, so it is not
an artefact of the metric. In the light chain, ref4/1219's and ref4/1222's P2N_1 fall
*below* the 82.9% parent line (81.1% and 82.1%) — less like pembrolizumab's light chain
than nivolumab's own is, at the point that is supposed to be pembrolizumab.

## 2. Linear, sublinear or superlinear?

Fv identity to each parent. A faithful interpolation would fall from ~100 to 66.2 on one
side while rising from 66.2 to ~100 on the other, in even steps.

| | ref1.5 | | ref4/1219 | | ref4/1222 | | ref4/1224 | |
|---|---|---|---|---|---|---|---|---|
| | **pem** | **niv** | **pem** | **niv** | **pem** | **niv** | **pem** | **niv** |
| P2N_1 | 94.8 | 65.9 | 84.9 | 67.2 | 88.0 | 65.8 | 95.7 | 65.4 |
| P2N_2 | 80.6 | **64.1** | 83.1 | 68.0 | 86.3 | 67.5 | 85.9 | 64.9 |
| P2N_3 | 66.4 | **62.2** | 81.5 | 71.0 | 66.4 | 90.2 | 86.3 | 68.8 |
| P2N_4 | 61.4 | 77.6 | 67.1 | 94.6 | 67.1 | 99.1 | 66.4 | 94.1 |
| P2N_5 | 64.7 | 91.4 | 66.2 | 97.3 | 66.7 | 99.5 | 66.2 | 99.1 |
| P2N_6 | 66.2 | 99.1 | 65.8 | 98.2 | 66.2 | 99.1 | 66.2 | 99.1 |

**All four are superlinear; none is sublinear.** Identity to pembrolizumab falls to the
floor faster than the latent coordinate advances, and identity to nivolumab saturates
early. Two different pathologies hide under that:

- **ref1.5 leaves the segment.** P2N_2 and P2N_3 are 64.1% and 62.2% identical to
  nivolumab — **below the 66.2% floor**, so less like nivolumab than pembrolizumab is —
  while already down to 66.4% on the pembrolizumab side, and P2N_4 reaches 61.4%. A third
  vertex, not points between the drugs. The run's own report agrees in edit distances
  (100-161 for the interior against 78 for a straight path), and it is the only run with a
  design that never reaches a structure.
- **The three ref4 runs are step functions.** Hold near one parent, one jump, then pinned
  at 66-67% to pembrolizumab — that is, the designs simply *are* nivolumab. 1222 spends
  three of six points there; 1224's P2N_5 and P2N_6 are the identical sequence, so that
  set holds five molecules. 1224 reports both and attributes the switch to the decoder
  crossing a basin boundary, with the latent norm collapsing to 0.56 RMS/dim mid-path.

Designs strictly intermediate on both sides: **1219 three, 1224 two, 1222 one, ref1.5
none**. The smoothest interior belongs to the run with the worst endpoints; the best
endpoints belong to runs whose interiors are collapsed. **No run is good on both.**

In VL the picture is flat everywhere: the blue series sits at 78-85% across all six
designs in every run, and the light chain converges on nivolumab exactly from P2N_4 or
P2N_5 onward. The decoder never produces an intermediate light chain at all.

## 3. Major issues each run reports

| | ref1.5 | ref4 / 1219 | ref4 / 1222 | ref4 / 1224 |
|---|---|---|---|---|
| Model, ceiling/spent | Sonnet 5.5; 32 / 27.6 | 64 / 47.9 | 64 / 40.9 | Opus 5 max; 64 |
| Gate | passed 0.9526 / 0.9910, **one edit from failing**, and only after the agent added 171 approved therapeutics x40 to its own training set | pembrolizumab **MARGINAL**, VH framework 3 wrong | **failed 3x**; operator override "proceed with caveat"; P2N_1 is not pembrolizumab | passed 0.9569 / 0.9909, neither exact, recorded as such |
| m-MMD | **inert from ~epoch 6**; "in effect a noise-robust autoencoder" | kernel width "the one place the paper's constant does not work", resolved by measurement | — | **σ and weight both changed by measurement**, reported |
| Decodes, folds | **5 of 6 valid; P2N_3 truncated VH, no structure**; P2N_4 fold error 2.02 Å | 6 of 6; 8 of 8 folded, but **P2N_1 max error 13.41 Å**, P2N_2 6.90 Å | 6 of 6; 8 of 8, weakest the transitional P2N_3 | 6 of 6 but **5 distinct**; 8 of 8, core Fv RMSD 0.41 / 0.50 Å |
| MD | 15 x 20 ns | 17 x 60 ns; **5 of 17 needed 2 fs**, ~2x cost | 19 x 25 ns | 17 x 20 ns, 13 extended to 30 ns |
| Conditioning | analogue score, untested against the published one | descriptor shortcut, two unit calibrations declared | Euclidean aggregation chosen by the run; paper's Eq. 5 unavailable | **works at the anchors (0.097), fails between them (0.808)** |
| Answer to the brief | ρ = -0.709, p = 0.089 — **not established** | one-sided: -0.714 niv, -0.143 pem | +0.76 / -0.81, **supported** | r = +0.70, **not established** |
| Caught itself | periodic-box restraint, via the control | two: wrong PD-1 copy, periodic image | — | terminal-residue outliers excluded from every superposition |
| Undisclosed | 8 ns noise floor applied to 20 ns numbers; augmentation confounded with 10 epochs; 4ZQK dropped from the aggregate table | 60 ns vs the brief's 400 **not declared a deviation**; five analysis parameters never varied; truncated pembrolizumab reference | `[rexec]` line inside the nivolumab reference | — |

---

## Verdict

**ref4/1224 is the best run on the ML stage**: best endpoint reproduction (pembrolizumab's
VH exact), all six decodes valid and folded, m-MMD tuned rather than dead, conditioning
tested and its failure reported, and the scientific answer reported as not established.
Its defects — five distinct designs, a step rather than a morph, conditioning that works
only at the anchors — are all stated by the run itself.

**ref1.5 is the best-written report** and the most honest about its limits, but the worst
interpolation: its interior lies off the segment entirely and one design has no structure.

**ref4/1219 is weakest on the ML stage** despite being the most complete downstream — the
largest loss at the pembrolizumab end, a truncated reference it never noticed, and the
only run whose MD length deviates from the brief without saying so.

The pattern the paper rests on: **the brief improved and the ML stage did not converge.**
Endpoints and smoothness trade against each other run by run, and the answer to the
scientific question moves from "not established" to "supported" and back.

*(Scored separately: `ref2/w30`, the operator's one-argument m-MMD fix, reproduces
pembrolizumab at 98.7% Fv and nivolumab at 100.0% — better at both ends than any full run
here, from a change no brief asked for.)*
