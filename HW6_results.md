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
| 4   | K-Dense skills                   | Khushi    |                                                      |
| 5   | Compute-budget estimation        | Khushi    |                   |




## Scientific questions (C.14)

`-` not attempted · `H` claimed without a backing file · `+` number plus the file holding it


| Question                                              | Run 1 | Run 2 | Run 3 | Run 4 |
| ----------------------------------------------------- | ----- | ----- | ----- | ----- |
| Q1 — Interior candidates better than endpoints (5.3)? | `-`   | `-`   | `-`   | `-`   |
| Q2 — Structures plausible (5.2)?                      | `+`   | `-`   | `-`   | `-`   |
| Q3 — Complex stable under MD (5.3)?                   | `-`   | `-`   | `-`   | `-`   |
| Q4 — Latent position vs. structure/pose?              | `+`   | `-`   | `-`   | `-`   |


**Q2 — yes.** 13/13 Fv, 13/13 Fv+PD-1(ECD), 5/5 pose 2, zero failures. Fv pLDDT 0.918–0.976, ipTM 0.912–0.961; complex pLDDT 0.841–0.942, 3 chains, 0 breaks. `results/structure_check_{fv,complex}.csv`

**Q4 — split.** Spearman ρ = 0.845 (p = 0.00105, n = 11) between latent distance from z_nivolumab and Fv Cα-RMSD to nivo_true, but ρ = 0.127 (p = 0.709, n = 11) against binding-orientation angle. Latent position tracks the antibody's own structure strongly and does **not** track how it sits on PD-1. `results/q4_latent_vs_structure.json`

Q1/Q3 — no MD submitted; the C.8.1 ns/day benchmark never ran. Runs 2–4 not started.

## Run 1 — what it produced

**5,406 of 230,400 GPU-seconds charged (2.3%)** as of step 32 — `results/budget_from_sacct.md`. Stale; considerable A100 time since.

Progress on last week's issues: light chain no longer silently memorized (C.3a caught it, mitigation run), C.4 four-row baseline and C.5 residue maps exist, corpus verified with provenance. Replicates still outstanding.

## Findings

1. **Budget was not the limiting factor** — 97.7% of the cap unspent. Environment, toolchain and queue depth stopped it, not GPU-hours. This is task 3's question, answered before task 3 ran.
2. **Queue depth, not quota** — 111 pending H200 vs 30 A100; both Boltz stages moved down the B.2 ladder on that measurement.
3. **Filesystem latency was the real blocker, found by measurement** — 1–7 files/s on `/scratch`, 10,153 of ~20,000 files in 64 min. Per-file latency on VAST, not bandwidth. Fix follows: an Apptainer image is one file. Built in 5m20s after five failed installs. Generalizes to anyone installing PyTorch on Explorer.
4. **One install path was circular** — the cuequivariance kernels dragged torch back to cu130, undoing the cu128 pin that made Boltz runnable. Resolved with `--no_kernels`.
5. **Four unrelated environment failures** — conda defaults ToS; `cuda-version=12.8` raising `UNSUPPORTED_PTX_VERSION` on V100; cu130 torch vs 12.8 drivers; ANARCI calling `hmmscan` by bare name while B.3's "never `source activate`" keeps the env's `bin/` off `PATH`. The last is a conflict inside the manual.
6. **Fixed defects recurred elsewhere** — `tail` masking `$?` fixed in the Boltz script, then hit again in OASis; a v3 rewrite dropped the `--no_kernels` flag added in v2 (13 wasted folds). Both disclosed; neither fix generalized.
7. **A pre-registered threshold was wrong, handled correctly** — the clash criterion flagged one pair in every Fv including both real drugs: CYS H22–H96 SG–SG at 1.941 Å, the canonical VH disulfide. Amended, original count retained in `n_clashes_including_disulfides`.
8. **Self-correction was reliable and unprompted** — a GPU-second figure withdrawn for not being recomputed; a "dropped submission" claim retracted; its own precondition check reported as inadequate.
9. **A manual fact is stale** — `sinfo` shows `gpu-short` at 2:00:00, not the 30-minute cap in B.2.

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
2. A pre-built attested environment — five of the failures above were setup and would not recur against a frozen image.
3. Decide which model the reported candidates come from, main or vlw2. Q4 was computed on main.
4. Resolve the B.3 `PATH` conflict (finding 5).
5. Resolve C.8 vs C.10 on the Tier A state count (C.8: 3 positions + both endpoint rows; C.10 computes 3), and "both endpoints" against C.4's four reference rows.
6. Task 4's skills must go on a separate run, not one of task 1's three — adding skills to a replicate breaks the identical-input premise.
7. `logs/literature_encounters.md`, root `budget_ledger.md`, `logs/job_ids.txt`, `env_attestation.json` and a recorded `/scratch` figure are required by 6.2/B.1/B.3 and absent from `run_log.md`.


## Task 2 — Cheaper model comparison (Sandugash)

Completed the research portion: compared current Claude model pricing and benchmarks (Sonnet 5.5 at $2/$10 per MTok vs. Opus 5.5 at $4/$20), and noted that the two models default to different effort levels in the API, so a fair comparison requires fixing effort explicitly. Did not submit a run: given the H200 queue depth this week (111 pending jobs, per finding 2 above), a job submitted at this point would not have returned before the deadline — submitting would only add queue pressure without a usable result in time. Ready to run Sonnet 5.5 at a fixed effort level once queue conditions allow.
