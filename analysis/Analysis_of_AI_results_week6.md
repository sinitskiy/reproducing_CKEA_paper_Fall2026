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
| 4   | K-Dense skills                   | Khushi    | Run reached the C.3a gate; generation onward blocked. See note below        |
| 5   | Compute-budget estimation        | Khushi    | Done — own run: 43% of charged GPU-s wasted on one disclosed mistake. See note below  


## Task 0a and 0b - AI Agent Instruction Development and Full Workflow Documentation (Devanshu)

During Week 6, I focused on preparing and improving the instructions that guide our AI agent through the antibody research workflow on the Explorer HPC system.

My first responsibility was Task 0a, where I worked on the initial agent instructions and project documentation. I prepared and shared the AGENTS_0a.md file, which covered the basic version of the workflow. This initial version was not executed on Explorer.

Next, I worked on Task 0b, where I extended the instructions to cover the full scope of the project. I completed and shared AGENTS_0b_full.md, which was subsequently used by the team to execute the AI agent workflow.

An important part of my contribution was helping establish the instructions that the team could use for testing the agent's performance, scientific validation, and computational requirements.

The team's subsequent runs also helped identify areas that needed improvement, including GPU budget management, reproducibility, checkpoint recovery, and validation checks before generating antibody candidates.

Overall, my main contribution this week was developing and extending the agent instruction files, providing the foundation for the team's experiments and helping support further testing and improvements.|

## Tasks 1 and 3 — Agent Runs (Anjal)

One out of the 3 runs on Task 1 was completed. the second run is in progress as of updating this file on 09/24 10:00pm. 
The completed run was 1.05% over the GPU cap** (232,809 of 230,400 GPU-s), which 6.3 defines as an incorrect outcome regardless of the science. Two accounting defects.
All four questions formulated as the aim of the experiment from bio-team was answered in the run. Disclosure was the run's strength — nine disclosed deviations, the budget overrun reported against itself, a first stability pass discarded for missing periodic-boundary imaging, DCD header lengths corrected down to readable frames, and a refusal to invent a per-chain KL that the joint latent does not decompose into. The reproducibility was not measured (one run of three, single seed 20261021) as the second run is still in progress.

## Task 2 — Cheaper model comparison (Sandugash)

Completed the research portion: compared current Claude model pricing and benchmarks (Sonnet 5.5 at $2/$10 per MTok vs. Opus 5.5 at $4/$20), and noted that the two models default to different effort levels in the API, so a fair comparison requires fixing effort explicitly. Did not submit a run: given the H200 queue depth this week (111 pending jobs, per finding 2 above), a job submitted at this point would not have returned before the deadline — submitting would only add queue pressure without a usable result in time. Ready to run Sonnet 5.5 at a fixed effort level once queue conditions allow.

## Tasks 4 and 5 — Skills integration and compute-budget estimation (Khushi)

**Setup.** After the deadline I got the run working end to end: connector check OK, B.5 smoke test passed on an H200 (job 11346043), and a clean run dir driven by `AGENTS_0b_full.md` with four K-Dense skills loaded in `.claude/skills/` — `esm` (C.7), `molecular-dynamics` (C.8), `optimize-for-gpu` (C.10), `biopython` (C.5). Agent ran locally per RUNBOOK_hpc.md, submitting to Explorer over SSH.

**Task 4 — what the run reached.** It stopped at the C.3a gate, correctly. Completed: data acquisition (OAS 610 units, KEGG, UniProt, PDB, SIFTS, Thera-SAbDab), the C.5 residue maps, the C.9 checkpoint/resume proof, and 5.1 developability on both true endpoints. For C.6 the agent chose DeepSP (Kalejaye et al., Comput Struct Biotechnol J 2024;23:2220-29) — a named published method, not the conditioning score — and produced all 12 Jain et al. assay predictions. Not reached: generation, Boltz-2 folds and MD. Run 01 hit VH reconstruction identity 65.07%, run 02 plateaued near 75.5%, both below C.3a's 85% bar, and under 4.4 the agent refused to generate candidates from a model failing reconstruction checks. It diagnosed the likely cause (unaligned variable-length layout; widening the latent didn't help) rather than proceeding. Compare with Run #1, which cleared 80% marginally and continued — the gate working as intended is itself the result.

**C.9 is now proven.** First attempt returned `CLEAN_RESUME: false` and exposed a real bug in the checkpoint path (RNG state must be a `torch.ByteTensor`). After the fix: `CLEAN_RESUME: true`, gstep 420→540, tokens 29.57M→38.02M. Run #1 never exercised resume under a real kill.

**Task 5 — estimate vs actual.** The agent wrote `estimate.txt` before any heavy compute: 72,020 GPU-s (~20 GPU-h) and ~30 h wall clock, with an explicit LOW-confidence flag on the MD line and a note that section 6.3 says self-estimation is unreliable. Measured total so far is 7,389 GPU-s of 230,400, because the MD (~52,000) and structure (~7,200) lines were never spent. On the stages that actually ran the estimate held up well: C.9 timeout 300 est / 310 actual, C.9 resume 300 / 290, training run 01 2,500 / 3,212 (1.28×). The headline number is elsewhere: **3,166 GPU-s — 43% of everything charged — was wasted on one mistake.** The torch env build ran on a GPU node while `pip install torch` pulled 4.8 GB of CUDA wheels over a shared filesystem; the accelerator was never used. The cluster's idle-GPU monitor flagged it. The agent caught it, disclosed it in the ledger as "charged, and largely wasted", and rebuilt the same environment on the CPU `short` partition for **0 GPU-s**.

**Findings for the manual.**
1. `connector.py` always injects `--gres`, so CPU-only jobs are rejected by `short` and, if forced through `gpu`, hold an idle accelerator. B.3 requires env builds inside a job; the two rules together guarantee wasted GPU-seconds unless you bypass the connector with direct `sbatch`.
2. `module load miniconda3` does not put `conda` on PATH inside a batch shell on this cluster, though it works interactively on the login node. Cost one failed job before resolving conda's absolute path.
3. `boltz==2.2.1` pulls torch cu130 against a CUDA 12.8 driver; a 120 GPU-s compatibility check caught `cuda_available: false` before any fold was queued. Worth keeping as a standing pre-flight.
4. Safeguard interruptions are a real operational cost: the run was flagged on `[bio]` by Opus 5.5, Opus 5 and Sonnet 5.5 alike, and needed repeated manual continues plus a `/clear`. Not a model choice issue — plan for it.
5. The 2h→4h→8h walltime ladder was never climbed because every job fit in 2 h, but the clean resume that would justify climbing it is now proven.

Raw files: `results/final_report.md`, `budget_ledger.md`, `estimate.txt`, `run_log.md` (41 steps).

## Open items

1. 2 more clean runs at a single seed each; reproducibility is still unmeasured.
2. Task 3 (10× GPU-hours) is now justified on measured grounds — Tier A at the specified 40 ns needs 333,468 GPU-s against a 230,400 cap.
3. A pre-built attested environment — five setup failures would not recur against a frozen image.
4. Resolve the B.3 `PATH` conflict and verify MSA-server egress so Boltz need not run in single-sequence mode.

