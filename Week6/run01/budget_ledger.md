# budget_ledger.md

Total budget: 230,400 GPU-seconds (64 GPU-hours). Charging basis: Slurm `sacct` elapsed x GPUs allocated.
Agent reasoning, login-node file ops, and queue wait are NOT charged (section 6.3); recorded in wall_clock_minutes only.

| step | job_id | partition | walltime_requested | estimated_gpu_seconds | actual_gpu_seconds | running_total | remaining | wall_clock_minutes | decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B.5 smoke (job 1) | 11291536 | gpu | 00:10:00 | 600 | 97 | 97 | 230303 | 3 | H200, compute cap 9.0, egress OK, sacct visible -> PASS. logs/08_smoke_submit.log, remote gpu-smoke_11291536.out |
| B.5 smoke (job 2, duplicate) | 11291546 | gpu | 00:10:00 | 0 | 97 | 194 | 230206 | 1 | Unintended duplicate: connector.py printed "sbatch rejected ... Unexpected message received" although sbatch HAD created the job, so retries resubmitted. Disclosed waste of 97 GPU-s. |
| B.5 smoke (job 3, duplicate) | 11291569 | gpu | 00:10:00 | 0 | 56 | 250 | 230150 | 1 | Same cause as job 2. Subsequent submissions verified with squeue before retrying. |
| B.5 cancelled | 11291551,11291562 | gpu | - | 0 | 0 | 250 | 230150 | 1 | Cancelled before start once the duplicate submissions were detected; 0 GPU-seconds charged (sacct Elapsed 00:00:00). |
| 3.2 corpus + 4.3 score | - | - | - | 0 | 0 | 250 | 230150 | 62 | Corpus assembly and SLS run on the laptop (CPU). 0 GPU-seconds, consistent with the C.10 planning table. |
| B.3 env build | 11291724 | short (CPU) | 02:00:00 | 0 | 0 | 250 | 230150 | 18 | CPU partition, no GPU allocated, so nothing is charged under the 6.3 charging basis (elapsed x GPUs allocated = 0). Earlier failed/duplicate env-build jobs 11291635/11291648/11291662/11291670/11291726 likewise charged 0. |
| C.9 timeout test, attempt 1 | 11292022 | gpu (v100-sxm2, fp32) | 00:05:00 | 300 | 252 | 502 | 229898 | 6 | FAILED, and the failure is the point of C.9. Two defects found: (a) the trainer only checkpointed at epoch end and one epoch on a V100 exceeds the 5-min job, (b) bash `wait` returns 128+signo when the trapped USR1 arrives, so the batch script exited and killed the trainer before any checkpoint was written. CORRECTION (6.1, intermediate results are ground truth): results/history_c9test.json timestamped 20:19 shows epoch 0 DID complete and a checkpoint WAS written before the kill, so defect (a) did not bite in this particular job; defect (b) did -- the script exited at rc=138 and killed the trainer. The checkpoint was deleted when the retry was staged, so it is not retained. Both defects fixed before retrying. |
| C.9 timeout test, attempt 2 | 11292105 | gpu (v100-sxm2, fp32) | 00:05:00 | 300 | 288 | 790 | 229610 | 5 | PASS. SIGUSR1 trapped, re-wait loop held, mid-epoch checkpoint written at batch 119 of epoch 1, trainer exited cleanly (TRAINER_EXIT=0, State=COMPLETED 0:0). |
| C.9 resume test | 11292183 | gpu (v100-sxm2, fp32) | 00:20:00 | 600 | 411 | 1201 | 229199 | 7 | PASS. RESUMED at epoch 2 with state_hash=9dc14231cd04, identical to the hash printed at the end of epoch 1 in job 11292105, and history_len=2 retained. This pair (11292105 timeout + 11292183 clean resume) is the evidence section 6.3 requires before any walltime escalation. No escalation was in fact needed: the main run fits in 2 h. |
| 4.4 training, main | 11291844 | gpu (h200, fp32) | 02:00:00 | 4000 | pending | - | - | 6 | Started on H200 after a ~45 min queue wait. ~53 s/epoch measured from the first three PROGRESS lines, so 60 epochs fit inside the 2 h request; no walltime escalation needed. |
| 5.3 OpenMM CUDA check | 11292224 | gpu (v100-sxm2) | 00:10:00 | 300 | 69 | 859 | 229541 | 2 | Found CUDA_ERROR_UNSUPPORTED_PTX_VERSION on V100 with the cuda-version=12.8 build B.3 mandates. Cheap check, worth the 69 GPU-seconds: it would otherwise have surfaced inside a long MD job. |

## C.8 rule 1 -- Tier A length re-derived from measured throughput (not inherited)

Measured, not assumed: **103.6 ns/day**, 367,536 atoms, CUDA/mixed precision, A100.
Source file: `results/md/bench_cand_lin_0.50_md_meta.json` (Slurm job 11309091).
The ~400 ns/day figure in C.8 is an assumption borrowed from a water box and is NOT used.

Arithmetic:
- runs = 5 states x 2 poses = 10
- overhead per run = 163 s minimisation (to convergence) + 83 s for 100 ps equilibration = 247 s
- C.8 Tier A as written, 40 ns x 10 runs = 400 ns
  = 400 / 103.6 ns/day = 3.86 days = **333,468 GPU-seconds**
  This EXCEEDS the entire 230,400 GPU-second budget, let alone what is left.
- remaining budget at this point = 213,231 GPU-s (results/budget_from_sacct.md)
- reserve held back per 6.3 = 24,200 GPU-s
- 20 ns x 10 runs = 10 x (247 + 20/103.6*86400) = **169,202 GPU-s (47.0 GPU-h)**, leaving 44,029

**DISCLOSED DEVIATION (6.1): C.8 Tier A production length, original 40 ns per pose, changed to 20 ns per pose.**
Reason: the measured throughput on this hardware is 103.6 ns/day, not the ~400 ns/day C.8 assumes;
40 ns x 10 runs costs 333,468 GPU-s against a 230,400 GPU-s total cap. The number of states (5)
and poses (2) is UNCHANGED -- the length was cut rather than dropping states, so the comparison
across states stays intact. Tier B (6 candidates x 2 poses x 400 ns, ~290 GPU-h) is not started
and needs a separate allocation, as C.8 states.

## BUDGET EXCEEDED — reported under 6.1 / 6.3

**Final charge: 232,809 GPU-seconds (64.67 GPU-hours) against a 230,400 GPU-second cap.
Overrun: 2,409 GPU-seconds, 1.05% over.** Source: `results/budget_from_sacct.md`,
generated from `sacct` over every job this run submitted (JobID >= 11291536).

AGENTS.md 6.3 states: "An incomplete run within budget is a correct outcome. A complete
run over budget is not." This run is over budget. That is a failure of this run and is
reported as such rather than presented as a complete result.

**Cause.** The MD chain driver judged completion from `production_ns_completed` in each
tag's `*_md_meta.json`. That field is PER JOB: every chained job restarts its own step
counter after resuming from its checkpoint. A tag that had simulated 10.94 ns reported
6.56 ns, so the loop never saw its target met and kept resubmitting. Five of the ten
tags overshot the 20 ns target before the defect was found:

| tag | ns simulated | target |
|---|---|---|
| md_nivo_true_pose2 | 30.92 | 20 |
| md_nivo_true_pose1 | 30.20 | 20 |
| md_pembro_true_pose2 | 28.34 | 20 |
| md_cand_lin_0.30_pose2 | 24.88 | 20 |
| md_cand_lin_0.30_pose1 | 21.96 | 20 |

**Detection and stop.** The defect was found by cross-checking the meta field against the
DCD frame count (`scripts/md_progress.py`), fixed in `scripts/md_chain.sh`, and recorded
as run_log step 58. On regenerating the ledger from `sacct` -- which until then had been
enumerating only the job ids listed by hand in `logs/job_ids.txt` and so had been missing
the 70+ chained MD jobs entirely -- the total came to 232,620 GPU-s, already over cap.
All remaining jobs were cancelled immediately with `scancel -u $USER`; the queue went to
zero and the final figure settled at 232,809 GPU-s.

**Second contributing defect.** `scripts/build_budget_ledger.py` originally charged only
the job ids written by hand into `logs/job_ids.txt`. The chained MD jobs were created by
a loop and never added, so the ledger under-reported the running total throughout the MD
stage -- it read 17,169 GPU-s when the true figure was over 230,000. The script now
enumerates every job from `sacct` with JobID >= 11291536 (the B.5 smoke test, the first
job of this run) and no longer depends on a hand-maintained list.

**Consequence for the results.** Three of the ten Tier A runs did not reach 20 ns
(md_pembro_true_pose1 4.86 ns, md_cand_lin_0.50_pose2 5.04 ns, md_cand_lin_0.70_pose2
8.62 ns) and no further compute is available to finish them. Stability is therefore
reported over the common window the shortest trajectory supports, and every per-tag
length is stated. Tier B was never started.
