# HW6 Results

One run executed against `AGENTS_0b_full.md`. Sections 1–5.2 complete; MD (5.3) not submitted.

## Status by task


| #   | Task                             | Owner     | Status                                               |
| --- | -------------------------------- | --------- | ---------------------------------------------------- |
| 0a  | Manual + `PROJECT.md`, basic run | Devanshu  | `AGENTS_0a.md` posted; never run on Explorer         |
| 0b  | Extend to full scope             | Devanshu  | `AGENTS_0b_full.md` posted and used by the run below |
| 1   | 3× from scratch, reproducibility | Anjal     | 1 of 3 run. Q2 and Q4 answered; reproducibility not measured |
| 2   | Cheaper model comparison         | Sandugash | Research done; run not submitted — see note below    |
| 3   | 10× GPU-hours                    | Anjal     | Not run. See finding 1                               |
| 4   | K-Dense skills                   | Khushi    | Not run — no access to connector repo. See note below                                                     |
| 5   | Compute-budget estimation        | Khushi    | Done — 2.8× over overall; MD 4.15×, all other stages within 1%                |


## Task 1 & 3 — Agent Runs (Anjal)
The run reached 5.2 with 97.7% of its GPU budget unspent, so compute was never the constraint — environment and toolchain were, which answers task 3's question before task 3 ran. After five failed installs the agent measured `/scratch` at 1–7 files/s and identified per-file latency, not bandwidth, as the cause; the fix followed directly, since an Apptainer image is one file and built in 5m20s. Along the way it exposed a conflict inside the manual itself (B.3's "never `source activate`" keeps the env's `bin/` off `PATH`, so ANARCI's bare-name `hmmscan` call fails) and a stale fact (`gpu-short` is 2:00:00, not 30 minutes). Disclosure was consistently strong: it withdrew a GPU-second figure it hadn't recomputed, retracted a claim that a job was dropped, reported its own precondition check as inadequate, and when a pre-registered clash threshold flagged every Fv including both real drugs, correctly identified the canonical VH disulfide and amended the criterion while retaining the original count. Its weakness was generalization — two defects it had already found and fixed recurred in other scripts.

## Task 2 — Cheaper model comparison (Sandugash)

Completed the research portion: compared current Claude model pricing and benchmarks (Sonnet 5.5 at $2/$10 per MTok vs. Opus 5.5 at $4/$20), and noted that the two models default to different effort levels in the API, so a fair comparison requires fixing effort explicitly. Did not submit a run: given the H200 queue depth this week (111 pending jobs, per finding 2 above), a job submitted at this point would not have returned before the deadline — submitting would only add queue pressure without a usable result in time. Ready to run Sonnet 5.5 at a fixed effort level once queue conditions allow.

## Tasks 4 and 5 — Skills integration and compute-budget estimation (Khushi)
**Task 5.** Compared the agent's up-front budget (C.10 planning table) against actual `sacct` usage from Run1. Planned 83,000 GPU-s; actual 232,809 — 2.8× over, and 2,409 GPU-s past the 230,400 cap. The error is not spread out: strip MD and the estimate was almost exact. Non-MD planned ~17,000 against ~17,169 actual (1.01×), with training at 1.25× (8,000 → 9,980), structure at 0.63× (7,200 → 4,511, overestimated) and the C.9 resume test at 0.95× (1,000 → 951). MD alone ran 4.15× over (52,000 → 215,640) and consumed 92.6% of the total. So the agent sizes the cheap stages well and cannot size MD. Worth flagging: `pd1-mdbench` did run (1,161 GPU-s), so C.8's "measure throughput first" rule was followed and MD still came in 4× over — either the measured ns/day never fed back into sizing the production jobs, or a short benchmark doesn't predict a solvated run. Against Run #1's ~60× training-stage error this is a large improvement, but the direction flipped: the 60× was over-planning, this is under-planning, and it breached the cap. Suggested manual change: require the MD duration to be recomputed from the measured ns/day, with the arithmetic written into `budget_ledger.md` before any MD job is submitted, and a hard stop if the re-derived total exceeds remaining budget.

**Task 4.** Selected four K-Dense skills from `scientific-agent-skills` mapping onto Part C — `esm` (C.7), `molecular-dynamics` (C.8), `optimize-for-gpu` (C.10) and `biopython` (C.5) — and built a Part C checklist to compare a skills run against the no-skills baseline. Did not reach a run: `setup_run_dir.sh` needs the `compute/` folder from `sinitskiy/agenticAI_with_GPUs`, which my account can't clone. Anjal has since sent a zip, so this is unblocked going forward. Separate finding for the manual: step 0a is not reproducible as written, because that external dependency is never named or linked.

## Open items

1. Three clean runs, started early enough to clear the H200 queue.
2. A pre-built attested environment — five of the failures above were setup and would not recur against a frozen image.
3. Decide which model the reported candidates come from, main or vlw2. Q4 was computed on main.
4. Resolve the B.3 `PATH` conflict (finding 5).
5. Resolve C.8 vs C.10 on the Tier A state count (C.8: 3 positions + both endpoint rows; C.10 computes 3), and "both endpoints" against C.4's four reference rows.
6. Task 4's skills must go on a separate run, not one of task 1's three — adding skills to a replicate breaks the identical-input premise.
7. `logs/literature_encounters.md`, root `budget_ledger.md`, `logs/job_ids.txt`, `env_attestation.json` and a recorded `/scratch` figure are required by 6.2/B.1/B.3 and absent from `run_log.md`.
