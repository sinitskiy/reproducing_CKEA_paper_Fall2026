# HW6 Results

One run executed against `AGENTS_0b_full.md`. The run completed all stages but finished over budget. Budget Estiation was successful. Cheaper model researched and done. 

## Status by task


| #   | Task                             | Owner     | Status                                                        |
| --- | -------------------------------- | --------- | ------------------------------------------------------------- |
| 0a  | Manual + `PROJECT.md`, basic run | Devanshu  | `AGENTS_0a.md` posted; never run on Explorer                  |
| 0b  | Extend to full scope             | Devanshu  | `AGENTS_0b_full.md` posted and used by the run below          |
| 1   | 3× from scratch, reproducibility | Anjal     | 1 of 3 run. All Bio-Qs answered; reproducibility not measured |
| 2   | Cheaper model comparison         | Sandugash | Research done; run not submitted — see note below             |
| 3   | 10× GPU-hours                    | Anjal     | Not run. See Open Item 2.                                     |
| 4   | K-Dense skills                   | Khushi    | Not run — no access to connector repo. See note below         |
| 5   | Compute-budget estimation        | Khushi    | Done — 2.8× over overall; MD 4.15×, all other stages within 1%                |

## Tasks 1 and 3 — Agent Runs (Anjal)

- **Run completed end to end but finished 1.05% over the GPU cap** (232,809 of 230,400 GPU-s), which 6.3 defines as an incorrect outcome regardless of the science. Two accounting defects.
- **All four questions answered.** Q1 no candidate established as better. Q2 yes (0 chain breaks in 26 predictions, pLDDT 0.841–0.976). Q3 0/10 runs met the pre-registered threshold, which was kept rather than relaxed. Q4 split — latent position predicts the antibody's own fold (ρ = 0.845) but not its orientation on PD-1 (ρ = 0.127).
- **Disclosure was the run's strength** — nine disclosed deviations, the budget overrun reported against itself, a first stability pass discarded for missing periodic-boundary imaging, DCD header lengths corrected down to readable frames, and a refusal to invent a per-chain KL that the joint latent does not decompose into.
- **Weaknesses were generalization and accounting**, not honesty: two defects it had already fixed recurred in other scripts, and both budget bugs were counting errors rather than science errors.
- **Reproducibility not measured** — one run of three, single seed 20261021.

## Task 2 — Cheaper model comparison (Sandugash)

Completed the research portion: compared current Claude model pricing and benchmarks (Sonnet 5.5 at $2/$10 per MTok vs. Opus 5.5 at $4/$20), and noted that the two models default to different effort levels in the API, so a fair comparison requires fixing effort explicitly. Did not submit a run: given the H200 queue depth this week (111 pending jobs, per finding 2 above), a job submitted at this point would not have returned before the deadline — submitting would only add queue pressure without a usable result in time. Ready to run Sonnet 5.5 at a fixed effort level once queue conditions allow.

## Tasks 4 and 5 — Skills integration and compute-budget estimation (Khushi)

**Task 5.** Compared the agent's up-front budget (C.10 planning table) against actual `sacct` usage from Run1. Planned 83,000 GPU-s; actual 232,809 — 2.8× over, and 2,409 GPU-s past the 230,400 cap. The error is not spread out: strip MD and the estimate was almost exact. Non-MD planned ~17,000 against ~17,169 actual (1.01×), with training at 1.25× (8,000 → 9,980), structure at 0.63× (7,200 → 4,511, overestimated) and the C.9 resume test at 0.95× (1,000 → 951). MD alone ran 4.15× over (52,000 → 215,640) and consumed 92.6% of the total. So the agent sizes the cheap stages well and cannot size MD. Worth flagging: `pd1-mdbench` did run (1,161 GPU-s), so C.8's "measure throughput first" rule was followed and MD still came in 4× over — either the measured ns/day never fed back into sizing the production jobs, or a short benchmark doesn't predict a solvated run. Against Run #1's ~60× training-stage error this is a large improvement, but the direction flipped: the 60× was over-planning, this is under-planning, and it breached the cap. Suggested manual change: require the MD duration to be recomputed from the measured ns/day, with the arithmetic written into `budget_ledger.md` before any MD job is submitted, and a hard stop if the re-derived total exceeds remaining budget.

**Task 4.** Selected four K-Dense skills from `scientific-agent-skills` mapping onto Part C — `esm` (C.7), `molecular-dynamics` (C.8), `optimize-for-gpu` (C.10) and `biopython` (C.5) — and built a Part C checklist to compare a skills run against the no-skills baseline. Did not reach a run: `setup_run_dir.sh` needs the `compute/` folder from `sinitskiy/agenticAI_with_GPUs`, which my account can't clone. Anjal has since sent a zip, so this is unblocked going forward. Separate finding for the manual: step 0a is not reproducible as written, because that external dependency is never named or linked.

## Open items

1. 2 more clean runs at a single seed each; reproducibility is still unmeasured.
2. Task 3 (10× GPU-hours) is now justified on measured grounds — Tier A at the specified 40 ns needs 333,468 GPU-s against a 230,400 cap.
3. A pre-built attested environment — five setup failures would not recur against a frozen image.
4. Resolve the B.3 `PATH` conflict and verify MSA-server egress so Boltz need not run in single-sequence mode.

