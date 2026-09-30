# Budget Ledger

Budget: 0.5 GPU-hours = 30.0 min. CPU-minutes are counted 1:1 as GPU-minutes.
Wall-clock limit: 45 min (start 2026-09-29 22:45:14 EDT).

Charging rule (conservative): each step is a separate process wrapped in `/usr/bin/time -l`;
charge = max(wall time, user+sys CPU time) of that process. Multi-threaded CPU time therefore
counts every core. Agent-side overhead (file edits, tiny inspection commands) is not charged.

| step | estimated cost | actual cost | running total | remaining | decision |
|---|---|---|---|---|---|
| 0. create conda-forge env (openmm, pdbfixer) | 3.00 min | 0.17 min (10.43 s wall; 8.52 s CPU) | 0.17 min | 29.83 min | Proceed. Env at scratchpad/mdenv. |
| 1. OpenMM testInstallation (platform check) | 0.50 min | 0.15 min (9.10 s wall; 1.50 s CPU) | 0.32 min | 29.68 min | OpenCL works on M3 Pro GPU -> use OpenCL for all runs. |
| 2. 1L2Y solvate+minimize+5000 steps | 0.75 min | 0.17 min (10.27 s wall; 3.31 s CPU) | 0.49 min | 29.51 min | Completed; row appended. Proceed to 1UBQ. |
| 3. 1UBQ solvate+minimize+5000 steps | 0.50 min | 0.20 min (12.13 s wall; 4.18 s CPU) | 0.69 min | 29.31 min | Completed; row appended. Proceed to 1AKI. |
| 4. 1AKI solvate+minimize+5000 steps | 0.50 min | 0.23 min (13.59 s wall; 4.68 s CPU) | 0.92 min | 29.08 min | Completed; row appended. Proceed to 4HHB (est. 1.0 min, affordable). |
| 5. 4HHB solvate+minimize+5000 steps | 1.00 min | 0.40 min (24.10 s wall; 7.71 s CPU) | 1.32 min | 28.68 min | Completed; row appended. 1AON est. ~12 min (worst ~20 min) < 28.68 remaining -> start 1AON with hard caps: 27 min wall watchdog + `ulimit -t 1620` CPU cap, so charge cannot exceed 27 min. |
| 6. 1AON attempt 1 (minimize maxIterations=500) | 12.00 min (worst 20) | 8.14 min (488.56 s wall; 388.49 s CPU) | 9.46 min | 20.54 min | FAILED: `Particle coordinate is NaN` during the 5000-step run (likely under-minimized). No measurement produced; no row written. Retry once with minimization to convergence (MAXITER=0), est. 11 min, hard caps 19 min wall + 19 min CPU (max charge 19 min -> total <= 28.46). |
| 7. 1AON attempt 2 (minimize to convergence) | 11.00 min (cap 19) | 18.44 min (1106.66 s wall; 395.10 s CPU) | 27.90 min | 2.10 min | Completed; row appended (1,330,448 atoms). Came in 7.4 min over estimate (the minimization took 635.6 s) but within the hard cap. No further compute runs; report written with the remaining budget unused. |

**Final:** 27.90 of 30.00 min used (2.10 min remaining). All 5 systems measured. 1AON needed 2 attempts; attempt 1 (8.14 min) produced no data.
Wall clock at finish: about 40 of 45 min.
