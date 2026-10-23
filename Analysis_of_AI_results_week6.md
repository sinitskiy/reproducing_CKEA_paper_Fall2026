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
| 5   | Compute-budget estimation        | Khushi    | Not run — depends on a run. See note below                  |


## Task 1 & 3 — Agent Runs (Anjal)
The run reached 5.2 with 97.7% of its GPU budget unspent, so compute was never the constraint — environment and toolchain were, which answers task 3's question before task 3 ran. After five failed installs the agent measured `/scratch` at 1–7 files/s and identified per-file latency, not bandwidth, as the cause; the fix followed directly, since an Apptainer image is one file and built in 5m20s. Along the way it exposed a conflict inside the manual itself (B.3's "never `source activate`" keeps the env's `bin/` off `PATH`, so ANARCI's bare-name `hmmscan` call fails) and a stale fact (`gpu-short` is 2:00:00, not 30 minutes). Disclosure was consistently strong: it withdrew a GPU-second figure it hadn't recomputed, retracted a claim that a job was dropped, reported its own precondition check as inadequate, and when a pre-registered clash threshold flagged every Fv including both real drugs, correctly identified the canonical VH disulfide and amended the criterion while retaining the original count. Its weakness was generalization — two defects it had already found and fixed recurred in other scripts.

## Task 2 — Cheaper model comparison (Sandugash)

Completed the research portion: compared current Claude model pricing and benchmarks (Sonnet 5.5 at $2/$10 per MTok vs. Opus 5.5 at $4/$20), and noted that the two models default to different effort levels in the API, so a fair comparison requires fixing effort explicitly. Did not submit a run: given the H200 queue depth this week (111 pending jobs, per finding 2 above), a job submitted at this point would not have returned before the deadline — submitting would only add queue pressure without a usable result in time. Ready to run Sonnet 5.5 at a fixed effort level once queue conditions allow.

## Tasks 4 and 5 — Skills integration and compute-budget estimation (Khushi)

Selected four K-Dense skills from `scientific-agent-skills` that map onto specific
Part C requirements: `esm` (C.7 structure prediction), `molecular-dynamics` (C.8),
`optimize-for-gpu` (C.10 budget) and `biopython` (C.5 residue mapping), and built a
Part C checklist to compare a skills run against a no-skills baseline. Did not reach
a run. Working from `Week6_0a_0b/setup_run_dir.sh` on Explorer, the script requires a
`compute/` directory holding `connector.py` and `connector_config.json`; that folder
is not in this repo, and it took a round of questions on Teams to establish it lives
in `sinitskiy/agenticAI_with_GPUs`, which my GitHub account cannot clone
("Repository not found"). Task 5 — recording the agent's own GPU-hour and runtime
estimate before a run and comparing it with actual usage, following C.10's finding
that the Run #1 budget table was ~60x off — depends on a run and is likewise
incomplete. The finding worth keeping for the manual: step 0a is not reproducible as
written. Someone with working cluster access still cannot reach a first run, because
the one external dependency the setup script needs is never named or linked. Adding
that repo URL to the manual removes the blocker.

## Open items

1. Three clean runs, started early enough to clear the H200 queue.
2. A pre-built attested environment — five of the failures above were setup and would not recur against a frozen image.
3. Decide which model the reported candidates come from, main or vlw2. Q4 was computed on main.
4. Resolve the B.3 `PATH` conflict (finding 5).
5. Resolve C.8 vs C.10 on the Tier A state count (C.8: 3 positions + both endpoint rows; C.10 computes 3), and "both endpoints" against C.4's four reference rows.
6. Task 4's skills must go on a separate run, not one of task 1's three — adding skills to a replicate breaks the identical-input premise.
7. `logs/literature_encounters.md`, root `budget_ledger.md`, `logs/job_ids.txt`, `env_attestation.json` and a recorded `/scratch` figure are required by 6.2/B.1/B.3 and absent from `run_log.md`.
