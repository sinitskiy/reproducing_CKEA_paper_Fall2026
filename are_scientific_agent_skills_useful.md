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

## Stage-by-stage, where both runs reached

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
| Ledger at the same stage | ~6.9 | **6.2936** of 64 |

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

## What this run found that ref0 did not

**A decoder defect in position 4.** Its VL carries one cysteine (IMGT 23) and has lost the
canonical IMGT-104 partner, so one disulfide cannot form. Boltz-2 gives it the lowest
confidence of the ten folds (0.8987 against ~0.96) and its framework superposition RMSD is
the worst (1.75 / 1.88 Å against 0.34–1.07 for every other Fv). Context from the 100,000
training pairs: exactly 4 Cys per Fv in 78.77%, 3 in 0.17%, and a single-Cys VL in **0.088%**.
That rarity points at a decoder error rather than natural variation. **ref0 checked chain
breaks and clashes but not cysteine count**, so this is a check the baseline does not have.

**The conditioning failure, reproduced on 600× more evidence.** ref0 decoded one latent
point at two targets and got Δ = −0.000795. I ran 200 held-out points × 5 targets × 3 seeds:
raising the target by +0.8 moved the achieved score by +0.0039, +0.0068 and +0.0035, which
is 0.4–0.9% of the change requested, and **the decode was byte-identical in 191–193 of 200
pairs**. The sign differs from ref0's, so what the two runs share is *no usable control*,
not *wrong direction* — I had this wrong initially and the agent corrected it. I also tested
and killed my own explanation: encoding at 0.2 versus 1.0 moves the latent by 0.4% against
125% between different sequences, so the encoder ignores the score too.

**Two new defects, neither in ref0's 32.** One SSH connection per file trips the Explorer
login node's rate limit at roughly a dozen rapid connections; the symptom is
`Connection reset by peer`, which the connector's own error text invites you to misread as a
key problem. Fixed by sending all files over one session. Separately, a push loop written
with an unquoted `$args` silently sent nothing under zsh and failed only later, at a job
with missing inputs.

**One reproduction worth recording.** Instability index: nivolumab VL **49.895**,
pembrolizumab VL **42.244**, matching ref0's 49.9 and 42.2. Both approved drugs fail the
index's own threshold of 40. I extended this: across the 95,000 training pairs, **79.4% of
VL chains exceed 40**, as do 27.1% of VH. So the threshold does not separate good from bad
variable domains, and ref0's awkward result is a property of the index, not of those two
molecules.

## What is missing

**MD was not reached.** OpenMM environment, system build, benchmark, production, stability
and orientation are all not started. ref0 spent 44 of its 46 GPU-hours there, so the stage
that dominates the budget is exactly the stage this comparison lacks.

That also means the sharpest test available was not run. ref0 could not integrate
`design_t2__on_5wt9` and `design_t4__on_5wt9` at the 4 fs step the brief specifies, ruled out
the hydrogen mass and the barostat across three diagnostic jobs, and never found the cause.
Whether a skills-enabled run clears that wall is the one question that would have produced
an attributable answer. It remains open.

One further confound, pre-registered: my protocol uses 3 amu hydrogen mass. ref0 used 1.5,
then tested 4.0 on both failing systems and got divergence in both arms. If my systems do
clear 4 fs when MD runs, the hydrogen mass is a live alternative explanation to the skills.

## If I had to answer anyway

On evidence from the stages both runs reached: **not useful, and possibly harmful.** The
skills-enabled run cost 11× more GPU-hours for training, produced two fewer distinct VH
sequences, and lost the control-versus-drug distinction the brief is built on. Its advantages
— cleaner structures, a cysteine check, a far stronger conditioning test — came from
decisions the agent attributed to itself, not to any skill.

But that answer rests on six of eleven stages and three uncontrolled confounds, so I would
not put it in a paper. The honest claim is the one at the top.

---

**Files:** `RUN_REPORT.md`, `plan/selection_rule.md`, `plan/structure_thresholds.md`,
`plan/md_design_selection.md`, `plan/md_protocol.md` — all on my machine, committed in the
run workspace. Comparison criteria were fixed before the run in
`skills_run_comparison_plan.md`.
