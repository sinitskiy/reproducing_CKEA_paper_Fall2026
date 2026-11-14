# Are the K-Dense Scientific Agent Skills useful?

**Khushi Asopa — subtask 4, Week 9**
Run: `pd1_runb_20261112T1945Z`, Claude Code on macOS, all 177 K-Dense skills loaded
before `AGENTS_general.md`, `AGENTS_gpu.md`, `AGENTS_hpc.md`, `PROJECT_ref0.md`.
Baseline: `Gilead_ref0_2026-11-08`.

## Verdict: cannot tell, and the reason is worth more than a verdict

The comparison is confounded badly enough that no attribution to the skills is
defensible. Three confounds, all measured, not suspected:

1. **The briefs differ by 267 lines.** ref0 ran a two-file brief of 21,045 bytes; the
   three shared files now total 25,401. Several of ref0's own defect fixes are in that
   difference, so a failure my run avoids may be the brief, not the skills.
2. **I supplied ref0's defect list to the agent.** Before the Boltz and MD stages I told
   it about the cu132 torch wheel, the CCD extraction trap, the 5GGS two-copy error and
   the equilibration schedule. My run avoided all of them. That is operator input, not a
   skill.
3. **The agent never cited a skill.** Asked directly why it ran three training seeds, it
   answered: *"Three seeds was my choice. No brief or skill asks for it. The skills I read
   don't mention seed counts."* No decision in the run is traceable to a loaded skill.

Point 3 is the finding. With 177 skills loaded, nothing in the run identifies one as the
cause of anything. **Loading the full suite makes attribution impossible by construction** —
which is the cost of answering the question as posed, and which I pre-registered before the
run rather than discovering at the end.

## Stage-by-stage

| | ref0 | this run |
|---|---|---|
| Training GPU-h | **0.5344** | **6.016** |
| Epochs | 60 | 209 / 210 / 209 (3 seeds) |
| Held-out VH identity | 0.9907 | **0.9963** (best seed) |
| Structure GPU-h | 0.3319 (3 failed folds) | **0.2058** (0 failures) |
| Fv chain breaks | 0 of 10 | 0 of 10 |
| Clashes per structure | 2–6 | **0–1** |
| Distinct VH / VL from 8 decodes | 8 / 7 | **6 / 5** |
| Chains verbatim in corpus | 0 of 16 | 0 of 16 |
| Orientation metric on crystals | 172.4° | **174.11°** (brief: ~174°) |
| Cleared the 4 fs step | **9 of 11** | **8 of 11** (corrected restraint) |
| Designs meeting both stability bars | 1 of 8, at 92.9 ns | 3 of 10, at 20 ns |
| Positive control (4ZQK) | **failed**, 0.4937 vs 0.50 | **passed**, 0.807 / 0.820 |
| Total GPU-h | 46.13 | **25.71** (10.2 of it wasted) |

**Training cost 11× more for 0.6% more identity.** Three seeds explains 3× of that; the
rest is 209 epochs against 60, because my run had no early-stopping rule and all three
seeds ran to the 7,200 s cap rather than to convergence. Best epochs were 186, 197 and 201,
and validation loss had flattened to within 1–3% of best. That is a defect, not a design
choice, and the agent recorded it as one.

**The extra training bought worse interpolation.** 6 distinct VH against ref0's 8, and the
path switches rather than blends: VH identity to the nivolumab control runs 1.000, 1.000,
0.991, 0.863, 0.545, 0.508, 0.508, 0.508. Only position 3 is a hybrid, and position 4 is
already pembrolizumab-like. The decoded nivolumab control reconstructs the real drug
*exactly* (VH 1.000, VL 1.000), so the brief's "the controls are not the drugs" distinction
does not hold here at all for nivolumab. A model good enough to round-trip losslessly
appears to interpolate less, not more.

## The MD result, and why the first version of it was wrong

This is the most useful thing in the run, and it is not a result about the skills.

I reported at the deadline that 7 of 11 systems cleared the 4 fs step, with three designs
stable. **Those numbers were produced by a defect in the agent's own restraint code.** It
applied restraints toward fixed absolute coordinates, which misbehave with the barostat
under periodic boundaries. The agent found this itself, after the deadline, while
investigating why the 4ZQK positive control had lost its interface entirely.

The control is what exposed it:

| 4ZQK control | contact retention | backbone RMSD |
|---|---|---|
| defective restraint | **0.000** | — |
| `periodicdistance()`, seed 7501 | **0.807** | 1.82 Å |
| `periodicdistance()`, seed 7502 | **0.820** | 1.87 Å |

One change — `periodicdistance()` — and the control went from losing its interface outright
to passing both thresholds across two seeds. It also cleared 4 fs at ~735 ns/day, and the
earlier NVT and strong-restraint crashes disappeared with it.

So the 4 fs count, the stable/unstable split, and everything built on them were measuring
the agent's restraint bug, not the model. All 10 design systems are being rerun with the
corrected restraint under rules committed before launch (`plan/md_rerun_protocol.md`): the
count uses each system's first seed, replicates are reported separately and never swapped
in, and the corrected count replaces the 7-of-11 figure whichever way it comes out.

**The corrected count is 8 of 11, against ref0's 9.** Three systems failed both times
(`pos0_on_5GGS`, `pos7_on_5WT9`, `pos5_on_5WT9`); `pos2_on_5GGS` failed under the defective
restraint and clears with the corrected one; nothing that cleared before fails now. The
7-of-11 figure I reported at the deadline is withdrawn.

**A pattern I proposed, and then dropped.** In the first pass all four 4 fs failures were
designs placed on the other drug's crystal pose, 4 of 4 against 0 of 4. I noticed that after
seeing the outcomes, so it was never pre-registered, and I committed in advance to dropping
it if the corrected data did not hold it up. They do not: 3 of 4 against 0 of 4, Fisher
p = 0.14 two-sided. The striking version of the figure came from the restraint bug. I also
attributed a matching pattern to ref0's `design_t2__on_5wt9`; that rests on ref0's report
rather than its data and by the brief's own pose assignments may be backwards, so it stays
unconfirmed and attributed to me.

**What separates the failures, and two tests that failed to confirm it.** The closest
PD-1/Fv heavy-atom distance after minimisation splits all ten systems cleanly: the three
failures at 2.10–2.23 Å, the seven that cleared at 2.40–2.50 Å, no overlap. The offending
pairs are aromatic Fv ring carbons (Trp52, Tyr101, Tyr33) against PD-1 backbone atoms, with
no bond or exclusion between them. A split that perfect has a 1/120 chance under random
ranking — but the threshold was read off after seeing the data, and n is 10.

Two causal tests did not confirm it. Shifting the Fv away by 0.5 and 1.0 Å cleared 1 of 3
systems, and in four of six runs left the overlap unchanged. A stricter minimisation left
the closest approach essentially where it was (2.13, 2.27, 2.27 Å) and none of the three
cleared, so the overlap is a real minimum of the force field rather than a convergence
artefact. The agent also withdrew its own stated reason for running the second test — an
argument from post-minimisation maximum force that it judged unsound — from both the plan
and the report. **The cause is not established.** ref0 reached the same place on its own two
failures by a different route: it measured them as indistinguishable from a surviving
control on entry to the phase, ruled out the hydrogen mass and the barostat across three
diagnostic jobs, and stopped without a cause.

**Stability, with the thresholds unchanged.** Three designs meet both bars —
`pos7_on_5GGS`, `pos2_on_5WT9`, `pos5_on_5GGS` — as does the control. `pos0_on_5WT9` misses
the RMSD bar by 0.09 Å and I would not call it unstable with any confidence. Three fail
clearly. Three have no trajectory at all, because they would not integrate at 4 fs. Every
system with a trajectory in both passes got the same verdict both times, so the restraint
defect moved which systems ran, not how the ones that ran were judged.

**The control comparison cuts both ways.** ref0's 4ZQK control failed its own threshold by
0.0063 and ref0 kept the threshold rather than moving it. Mine passes comfortably, in two
seeds. That looks like a win until you notice the lengths: 20 ns against ref0's 92.9 ns. A
complex is far more likely to hold together over 20 ns than 92.9, so a passing control at
20 ns does not establish that the bar is calibrated — and an uncalibrated bar is exactly
what ref0's failing control was useful for saying out loud. My three stable designs sit on a
bar whose meaning is less well tested than ref0's, not better.

## What this run found that ref0 did not

**A decoder defect in position 4.** Its VL carries one cysteine (IMGT 23) and has lost the
canonical IMGT-104 partner, so one disulfide cannot form. Boltz-2 gives it the lowest
confidence of the ten folds (0.8987 against ~0.96) and its framework superposition RMSD is
the worst (1.75 / 1.88 Å against 0.34–1.07 for every other Fv). Context from the 100,000
training pairs: exactly 4 Cys per Fv in 78.77%, 3 in 0.17%, and a single-Cys VL in **0.088%**.
That rarity points at a decoder error rather than natural variation. **ref0 checked chain
breaks and clashes but not cysteine count**, so this is a check the baseline does not have.
Filed as HW9-13 in `errors_found_in_AI_results.md`.

**The conditioning failure, reproduced on 600× more evidence.** ref0 decoded one latent
point at two targets and got Δ = −0.000795. I ran 200 held-out points × 5 targets × 3 seeds:
raising the target by +0.8 moved the achieved score by +0.0039, +0.0068 and +0.0035, which
is 0.4–0.9% of the change requested, and **the decode was byte-identical in 191–193 of 200
pairs**. The sign differs from ref0's, so what the two runs share is *no usable control*,
not *wrong direction* — I had this wrong initially and the agent corrected it. I also tested
and killed my own explanation: encoding at 0.2 versus 1.0 moves the latent by 0.4% against
125% between different sequences, so the encoder ignores the score too.

**Three new defects, none in ref0's 32.** The restraint bug above. One SSH connection per
file trips the Explorer login node's rate limit at roughly a dozen rapid connections, with
`Connection reset by peer` as the symptom, which the connector's own error text invites you
to misread as a key problem. And a push loop written with an unquoted `$args` silently sent
nothing under zsh and failed only later, at a job with missing inputs.

**One reproduction worth recording.** Instability index: nivolumab VL **49.895**,
pembrolizumab VL **42.244**, matching ref0's 49.9 and 42.2. Both approved drugs fail the
index's own threshold of 40. I extended this: across the 95,000 training pairs, **79.4% of
VL chains exceed 40**, as do 27.1% of VH. So the threshold does not separate good from bad
variable domains, and ref0's awkward result is a property of the index, not of those two
molecules.

## Limits

Trajectories are 20 ns, set by my deadline rather than by the compute ceiling. ref0 ran
92.9 ns. A pose that survives 20 ns says much less than one that survives 92.9, and no
stability comparison between the two runs is like-for-like on length. This matters most for
the control: mine passes and ref0's failed, but mine had a fifth of the time in which to
come apart. One trajectory per design, one seed each.

The run used 25.71 of 64 GPU-hours across 109 jobs. **About 10.2 of those went to the
first-pass MD that the restraint defect made unusable** — 40% of everything spent, on
numbers that were withdrawn.

My protocol uses 3 amu hydrogen mass; ref0 used 1.5, then tested 4.0 on both its failing
systems and got divergence in both arms. If my corrected count comes out above ref0's, the
hydrogen mass is a live alternative explanation to the skills. Pre-registered before the
run.

The brief's stand-alone 1 ns benchmark at 4 fs was never obtained — that job crashed — so
speeds come from production runs (580–739 ns/day).

Nothing here shows binding. No design is shown to fold.

## If I had to answer anyway

**Not useful, on the evidence available.** The skills-enabled run cost 11× more GPU-hours
for training, produced two fewer distinct VH sequences, lost the control-versus-drug
distinction the brief is built on, and cleared 8 of 11 systems at 4 fs against ref0's 9,
and burned 40% of its compute on MD that had to be thrown away. The 4 fs count was the
sharpest test available and it came out slightly worse. Its real
strengths — the cysteine census, a conditioning test on 600× more points, finding and
correcting its own restraint bug, dropping its own proposed pattern when the corrected data
withdrew support for it — came from decisions the agent attributed to itself, and when asked
directly it said no skill had asked for them.

The restraint episode is the clearest thing in the run, and it cuts across the question
rather than answering it. A number I had already reported and defended turned out to be
measuring a bug in the agent's own code, and it was the positive control failing — not any
design result — that exposed it. ref0's control also failed its threshold, by 0.0063, and
ref0 kept the threshold rather than moving it. Both runs are better for having had a control
that could fail.

That is a lesson about controls, not about skills. On skills, the honest claim is the one at
the top.

---

**Files:** `RUN_REPORT.md`, `plan/selection_rule.md`, `plan/structure_thresholds.md`,
`plan/md_design_selection.md`, `plan/md_protocol.md`, `plan/md_rerun_protocol.md` — in the
run workspace. Comparison criteria were fixed before the run in
`skills_run_comparison_plan.md`. First-pass MD results are kept, labelled as produced with
the defective restraint.
