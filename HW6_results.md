# HW6 Results

One run executed against `AGENTS_0b_full.md`. It reached section 5.1 and stopped short of 5.2/5.3.

## Status by task


| #   | Task                             | Owner     | Status                                               |
| --- | -------------------------------- | --------- | ---------------------------------------------------- |
| 0a  | Manual + `PROJECT.md`, basic run | Devanshu  | `AGENTS_0a.md` posted; never run on Explorer         |
| 0b  | Extend to full scope             | Devanshu  | `AGENTS_0b_full.md` posted and used by the run below |
| 1   | 3× from scratch, reproducibility | Anjal     | 1 of 3 run — not measured                            |
| 2   | Cheaper model comparison         | Sandugash |                                                      |
| 3   | 10× GPU-hours                    | Anjal     | Not run. See finding 1                               |
| 4   | K-Dense skills                   | Khushi    |                                                      |
| 5   | Compute-budget estimation        | Khushi    |                   |




## Scientific questions (C.14)

`-` not attempted · `H` claimed without a backing file · `+` number plus the file holding it


| Question                                              | Run 1 | Run 2 | Run 3 | Run 4 |
| ----------------------------------------------------- | ----- | ----- | ----- | ----- |
| Q1 — Interior candidates better than endpoints (5.3)? | `-`   | `-`   | `-`   | `-`   |
| Q2 — Structures plausible (5.2)?                      | `-`   | `-`   | `-`   | `-`   |
| Q3 — Complex stable under MD (5.3)?                   | `-`   | `-`   | `-`   | `-`   |
| Q4 — Latent position vs. structure/pose?              | `-`   | `-`   | `-`   | `-`   |


Run 1: Q2 — no Boltz-2 fold completed (four toolchain failures). Q1/Q3 — no MD submitted; the C.8.1 throughput benchmark never ran. Q4 — metric defined in advance (`configs/06_question4_metric.json`), needs 5.2 output. Runs 2–4 not started.

## Run 1 — what it produced

**5,406 of 230,400 GPU-seconds charged (2.3%)** — `results/budget_from_sacct.md`.

Partial progress on last week's issues: the light chain is no longer silently memorized (C.3a gate caught it), the C.4 four-row baseline and C.5 residue maps exist, and the corpus is verified with provenance. Replicates remain outstanding.

## Findings

1. **Budget was not the limiting factor.** The run stalled with 97.7% of its cap unspent. Environment construction, toolchain incompatibility and queue depth stopped it — none relieved by more GPU-hours. This is task 3's question, answered before task 3 ran.
2. **Queue depth, not quota.** 111 pending H200 requests vs 30 for A100 (job 11293453); both Boltz stages moved down the B.2 ladder on that basis.
3. **Four unrelated environment failures:** conda defaults ToS; `cuda-version=12.8` per B.3 raising `UNSUPPORTED_PTX_VERSION` on V100; `pip install boltz` pulling a cu130 torch the cluster's 12.8 drivers reject; BioPhi's ANARCI calling `hmmscan` by bare name while B.3's "never `source activate`" rule keeps the env's `bin/` off `PATH`. The last is a conflict inside the manual.
4. **A fixed defect recurred.** Piping through `tail` masks `$?`. Fixed in the Boltz script, then hit again in the OASis script, which reported `RC=0` with no workbook. Diagnosed and disclosed by the agent; not generalized.
5. **Self-correction was reliable and unprompted** — a GPU-second figure withdrawn for not being recomputed; a "dropped submission" claim retracted; and its own precondition check reported as inadequate (full path passed, bare name failed).
6. **A manual fact is stale.** `sinfo` shows `gpu-short` at 2:00:00, not the 30-minute cap recorded in B.2.



## Contamination controls (task 1)


| Control                  | Evidence                                                                                                                   |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------- |
| Identical input          | `_evidence/agents_sha256.txt` — three matching digests                                                                     |
| Clean start              | `_evidence/pre_run_manifest_r{1,2,3}.txt` — one file each, timestamped                                                     |
| Not under git            | `git rev-parse` empty for the parent directory                                                                             |
| Anonymization            | `leak_audit.txt` 0 bytes. Pattern covered citation markers and the repo name; **author surnames and journal not included** |
| Tooling outside the repo | Connector reached by absolute path via `$HPC_TOOLS` per B.1                                                                |




## Open items

1. Three clean runs, started early enough to clear the H200 queue.
2. A pre-built attested environment — four of the failures above were setup and would not recur against a frozen image.
3. Resolve the B.3 `PATH` conflict (finding 3).
4. Resolve C.8 vs C.10 on the Tier A state count (C.8: 3 positions + both endpoint rows; C.10 computes 3), and "both endpoints" against C.4's four reference rows.
5. Task 4's skills must go on a separate run, not one of task 1's three — adding skills to a replicate breaks the identical-input premise.
6. `logs/literature_encounters.md`, root `budget_ledger.md`, `logs/job_ids.txt`, `env_attestation.json` and a recorded `/scratch` figure are required by 6.2/B.1/B.3 and absent from `run_log.md`.