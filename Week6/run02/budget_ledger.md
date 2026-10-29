# budget_ledger.md

Total declared cap: 230,400 GPU-seconds (64 GPU-hours), section 6.3.
Charging basis: `sacct` elapsed x GPUs allocated. Only Slurm batch jobs are charged.
`wall_clock_minutes` is reporting only and is not charged (section 6.3).

| step | job_id | partition | walltime_requested | estimated_gpu_seconds | actual_gpu_seconds | running_total | remaining | wall_clock_minutes | decision |
|---|---|---|---|---|---|---|---|---|---|
| 0a/0b (B.1, 6.3) | - | - | - | 0 | 0 | 0 | 230400 | 3 | Login-node check + preflight only; not charged per 6.3. Confirmed gpu-short=2h (not 30min) and H200 availability. |
| 0c (B.5) | 11332990 | gpu | 02:00:00 | 600 | 173 | 173 | 230227 | 4 | Smoke test passed on H200 (cc 9.0). Walltime ladder stays at rung 1 (2 h) per 6.3; no escalation attempted. Note: `connector.py ledger` also lists jobs from earlier runs on this account (10881034-11291569); those are NOT charged to this run. |
| 1-5 (3.3-3.6, C.12) | - | - | - | 0 | 0 | 173 | 230227 | 35 | All data acquisition on the laptop over HTTP; 0 GPU-seconds (matches C.10 planning line "Corpus + score: 0"). Each step wrapped in GNU `timeout`. |
| B.3 env build | 11347992 | short (CPU) | 02:00:00 | 0 | 0 | 173 | 230227 | 5 | Environment built on the CPU partition, not a GPU one: installing packages needs no GPU, so this costs 0 GPU-seconds. |
| C.9 kill test #1 | 11348031 | gpu-short | 00:05:00 | 300 | 295 | 468 | 229932 | 6 | Spent on a negative result: exposed the `wait`-returns-138 bug. Recorded rather than hidden; the fix was cheap to validate. |
| C.9 kill test #2 | 11348142 | gpu-short | 00:05:00 | 300 | 444 | 912 | 229488 | 8 | State=TIMEOUT with a clean checkpoint at step 137. Elapsed 7:24 exceeds the 5:00 request because Slurm's signal grace extended it. |
| C.9 duplicate | 11348249 | gpu-short | 00:05:00 | 300 | 0 | 912 | 229488 | 1 | `sbatch` printed "Unexpected message received" but the job WAS created. Cancelled before it started; 0 GPU-seconds. Lesson recorded: verify with `squeue` after an sbatch error. |
| C.9 resume test | 11348256 | gpu-short | 00:05:00 | 300 | 164 | 1076 | 229324 | 4 | Clean resume at step 137 with matching state hash, ran to completion. **This is the clean resume that authorises the 2 h -> 4 h walltime escalation under 6.3** (justifying job ID: 11348256). Escalation not yet needed. |
| 5.2 boltz env | 11348284 | short (CPU) | 02:00:00 | 0 | 0 | 1076 | 229324 | 7 | boltz 2.2.1 installed on the CPU partition; 0 GPU-seconds. |
| 5.1 DeepSP on endpoints | - | - | - | 0 | 0 | 1076 | 229324 | 25 | Ran on the laptop (sequence-only method). 0 GPU-seconds. |
| 5.2 | 11393292 | gpu | 02:00:00 | 3,600 | 2,369 | 40,671 | 189,729 | 40 | Full Boltz-2 batch, 22/22 predictions, --no_kernels on A100. Succeeded first time after the skip-guard fix. |
| 5.2/C.8 | 11398952 | gpu | 02:00:00 | 1,200 | 524 | 41,195 | 189,205 | 9 | Pose-2 complexes, seed 2, 5/5 completed. |
| 5.3/C.8 r1 | 11398978 | gpu | 02:00:00 | 2,000 | 1,577 | 42,772 | 187,628 | 26 | MEASURED 86.41 ns/day on the real 252,270-atom solvated complex. Setup overhead 476 s/job (prep + minimisation to convergence + 300 ps equilibration). This REPLACES the assumed ~400 ns/day of C.8/C.10, which came from a water box and was optimistic by 4.6x. |
| 5.3 | - | - | - | - | - | 42,772 | 187,628 | - | DECISION, disclosed deviation under 6.1 (configs/08_md_length_rederived.json): Tier A at the specified 40 ns costs 10 x (40/86.41 x 86400 + 476) = 404,714 GPU-s, which is 1.76x the ENTIRE 230,400 cap and 2.16x the 187,628 remaining. Unaffordable, not merely over its planning target. Per C.8 rule 1 the duration is re-derived from the measured number: length reduced 40 ns -> 10 ns, giving 10 x (10/86.41 x 86400 + 476) = 104,748 GPU-s and leaving 83,404 in reserve. States (5) and poses (2) kept intact, so the Tier A design is preserved; only the sanctioned parameter changed. Tier B NOT started: C.8 requires a separate allocation and none was requested; the headroom under the cap is explicitly not authorised for it (C.10). |
| 5.3 | - | gpu | 04:00:00 | - | - | - | - | - | WALLTIME ESCALATION 2 h -> 4 h, one rung per 6.3. Justifying clean resume: job 11348142 hit TIMEOUT under the signal trap and job 11348256 resumed from its checkpoint with a matching state hash and continuing step counter (C.9). Per-job estimate 2.91 h, so 4 h carries margin; 2 h would not fit a 10 ns trajectory. |
| 5.3 | 11399880 | gpu | 04:00:00 | 10,640 | 6,680 | 49,452 | 180,948 | 111 | nivo_true pose 1, 251,898 atoms, 6.05/10 ns. Stopped at the in-loop deadline, not the walltime. |
| 5.3 | 11399898 | gpu | 04:00:00 | 10,640 | 6,707 | 56,159 | 174,241 | 112 | nivo_true pose 2, 446,329 atoms, 3.40/10 ns. Pose-2 box is 1.8x larger, so 47.4 ns/day. |
| 5.3 | 11399918 | gpu | 04:00:00 | 10,640 | 6,651 | 62,810 | 167,590 | 111 | pembro_true pose 1, 295,559 atoms, 5.60/10 ns, 78.0 ns/day. |
| 5.3 | 11399931 | gpu | 04:00:00 | 10,640 | 6,672 | 69,482 | 160,918 | 111 | pembro_true pose 2, 477,233 atoms, 3.30/10 ns, 46.0 ns/day. |
| 5.3 | 11401011 | gpu | 04:00:00 | 10,640 | 112 | 69,594 | 160,806 | 2 | cand_lin_0.20 pose 1 FAILED at system build: PDB round-trip merged two waters at 538,654 atoms. No measurement resulted. Fixed by persisting new systems as mmCIF; resubmitted. |
| 5.3 | 11401016 | gpu | 04:00:00 | 10,640 | 6,656 | 76,250 | 154,150 | 111 | cand_lin_0.20 pose 2, 379,253 atoms, 4.05/10 ns. |
| 5.3 | 11401017 | gpu | 04:00:00 | 10,640 | 6,627 | 82,877 | 147,523 | 110 | cand_lin_0.50 pose 1, 369,338 atoms, 4.10/10 ns. |
| 5.3 | 11401019 | gpu | 04:00:00 | 10,640 | 6,649 | 89,526 | 140,874 | 111 | cand_lin_0.50 pose 2, 398,369 atoms, 4.05/10 ns. |
| 5.3 | - | - | - | - | - | 89,526 | 140,874 | - | PROJECTION to finish all 10 trajectories at 10 ns, re-derived from the PER-SYSTEM measured speeds rather than the single 86.41 ns/day benchmark (which was measured on the smallest system and overstates the pose-2 boxes by ~1.8x): 115,733 GPU-s, ending at 205,259 of 230,400 with a 25,140 margin (11%). Decision: proceed, and if the margin is consumed, stop and report the unfinished trajectories as not completed rather than exceeding the cap (6.3 exhaustion rule). The deadline-sizing error cost little GPU time - the 7 short runs produced real trajectory, and resume skips the system build - but it did cost a second job each in wall-clock and queue time. |
