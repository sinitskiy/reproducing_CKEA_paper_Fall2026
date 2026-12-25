# OpenMM MD Scaling Benchmark

**Hardware:** Apple M3 Pro (11 CPU cores, integrated GPU), 18 GB RAM, macOS (Darwin 25.2.0).
**Software:** OpenMM + PDBFixer from conda-forge in an isolated env (`scratchpad/mdenv`, Python 3.11). Platform: **OpenCL** (GPU).
**Protocol (identical for every system):** PDBFixer (`removeHeterogens(keepWater=False)`; model internal missing residues only; add missing atoms; H at pH 7).
Force field: Amber14 + TIP3P-FB. Solvation: 1.0 nm padding, cubic box, 0.15 M NaCl. PME with a 1.0 nm cutoff, HBond constraints.
LangevinMiddle integrator at 300 K, 1/ps, 2 fs. Energy minimization, then **5,000 steps (10 ps)**.
ns/day comes only from the wall time of `sim.step(5000)`, followed by a `getState` GPU sync. Setup and minimization are timed separately.

## Results (measured)

| PDB | residues | atoms | ns/day | MD wall (5000 steps) | total wall (incl. setup) |
|---|---|---|---|---|---|
| 1L2Y | 20 | 4,810 | 470.27 | 1.837 s | 9.01 s |
| 1UBQ | 76 | 17,153 | 216.94 | 3.983 s | 11.86 s |
| 1AKI | 129 | 23,303 | 167.73 | 5.151 s | 13.39 s |
| 4HHB | 574 | 54,794 | 76.14 | 11.348 s | 23.70 s |
| 1AON | 8,015 | 1,330,448 | 2.65 | 326.508 s | 1103.36 s |

1AON setup alone took 141.25 s (fix+solvate) + 635.6 s (createSystem + context + minimization to convergence). The first 1AON attempt (500 minimizer iterations) hit a NaN during dynamics and produced no measurement; see Command_Log step 6. Raw rows are in `bench.csv`.

## Scaling curve

```mermaid
xychart-beta
    title "OpenMM OpenCL throughput vs system size (M3 Pro)"
    x-axis "atoms" ["4,810", "17,153", "23,303", "54,794", "1,330,448"]
    y-axis "ns/day" 0 --> 500
    line [470.27, 216.94, 167.73, 76.14, 2.65]
```

| PDB | atoms | ns/day | atoms × ns/day (throughput, 10^6) |
|---|---|---|---|
| 1L2Y | 4,810 | 470.27 | 2.26 |
| 1UBQ | 17,153 | 216.94 | 3.72 |
| 1AKI | 23,303 | 167.73 | 3.91 |
| 4HHB | 54,794 | 76.14 | 4.17 |
| 1AON | 1,330,448 | 2.65 | 3.53 |

(The x-axis is categorical, not to scale. The last column is computed from measured values.)

## Interpretation

Performance falls roughly as 1/N with atom count. Across a 277× range in size (4.8k to 1.33M atoms), ns/day drops by 177×. The size-normalized throughput (atoms × ns/day) stays within a narrow 3.5–4.2 × 10^6 band for every system of 17k atoms or more, so per-step cost on this GPU is close to linear in N, as expected for PME with a fixed cutoff. The smallest system, 1L2Y (4.8k atoms), reaches only ~55% of that throughput because fixed per-step overheads (kernel launches, host–GPU sync) are not amortized over so few atoms. At the other end, 1AON (1.33M atoms) is ~15% below the 4HHB peak, which is consistent with growing memory-bandwidth and FFT costs at that size. In practice, for the largest system the one-off work dominated: prep, system creation and minimization took 777 s against 327 s of dynamics. And a 500-iteration minimization that was fine for the small proteins was not enough for GroEL/GroES and caused a NaN blow-up. Caveats: every figure comes from a single 10 ps run with no repeats, on one machine using the OpenCL platform, so run-to-run variance was not measured.

## Command_Log

All commands were run from the repo root unless noted. `S` = `/private/tmp/claude-501/-Users-<user>-Desktop-NEU-CourseWork-Q5-reproducing-CKEA-paper-Fall2026/79553c4c-eb20-48e4-bed3-7ac5d6f51644/scratchpad`.
The benchmark script is `$S/bench_one.py` (the only edit during the task was adding the `MAXITER` env var and an atom-count print line before the 1AON retry).

### Step 0: environment
```
$ cd $S && /usr/bin/time -l ~/miniforge3/bin/conda create -y -q -p ./mdenv -c conda-forge --override-channels python=3.11 openmm pdbfixer > env.log 2> env.time
exit=0
Preparing transaction: ...working... done
Verifying transaction: ...working... done
Executing transaction: ...working... done
       10.43 real         3.51 user         5.01 sys
```

### Step 1: platform check
```
$ cd $S && /usr/bin/time ./mdenv/bin/python -m openmm.testInstallation 2>&1 | tail -15
There are 3 Platforms available:

1 Reference - Successfully computed forces
2 CPU - Successfully computed forces
3 OpenCL - Successfully computed forces

Median difference in forces between platforms:

Reference vs. CPU: 6.27862e-06
Reference vs. OpenCL: 6.72236e-06
CPU vs. OpenCL: 7.4074e-07

All differences are within tolerance.
        9.10 real         1.38 user         0.12 sys
```

### Step 2: 1L2Y
```
$ /usr/bin/time $S/mdenv/bin/python $S/bench_one.py 1L2Y bench.csv 2>&1 | tail -5
{'pdb_id': '1L2Y', 'residues_after_fix': 20, 'atoms': 4810, 'platform': 'OpenCL', 'steps': 5000, 'dt_fs': 2.0, 'md_wall_s': 1.837, 'ns_per_day': 470.27, 'prep_solvate_s': 1.49, 'create_minimize_s': 5.68, 'total_wall_s': 9.01, 'final_PE_kJmol': -77984.3}
       10.27 real         2.24 user         1.07 sys
```

### Steps 3–4: 1UBQ, 1AKI
```
$ for p in 1UBQ 1AKI; do echo "== $p"; /usr/bin/time $S/mdenv/bin/python $S/bench_one.py $p bench.csv 2>&1 | tail -5; done
== 1UBQ
{'pdb_id': '1UBQ', 'residues_after_fix': 76, 'atoms': 17153, 'platform': 'OpenCL', 'steps': 5000, 'dt_fs': 2.0, 'md_wall_s': 3.983, 'ns_per_day': 216.94, 'prep_solvate_s': 1.92, 'create_minimize_s': 5.95, 'total_wall_s': 11.86, 'final_PE_kJmol': -279727.3}
       12.13 real         3.01 user         1.17 sys
== 1AKI
{'pdb_id': '1AKI', 'residues_after_fix': 129, 'atoms': 23303, 'platform': 'OpenCL', 'steps': 5000, 'dt_fs': 2.0, 'md_wall_s': 5.151, 'ns_per_day': 167.73, 'prep_solvate_s': 2.05, 'create_minimize_s': 6.19, 'total_wall_s': 13.39, 'final_PE_kJmol': -381882.8}
       13.59 real         3.44 user         1.24 sys
```

### Step 5: 4HHB
```
$ /usr/bin/time $S/mdenv/bin/python $S/bench_one.py 4HHB bench.csv 2>&1 | tail -5
{'pdb_id': '4HHB', 'residues_after_fix': 574, 'atoms': 54794, 'platform': 'OpenCL', 'steps': 5000, 'dt_fs': 2.0, 'md_wall_s': 11.348, 'ns_per_day': 76.14, 'prep_solvate_s': 4.53, 'create_minimize_s': 7.82, 'total_wall_s': 23.7, 'final_PE_kJmol': -818079.1}
       24.10 real         6.22 user         1.49 sys
```

### Step 6: 1AON attempt 1 (minimize maxIterations=500), FAILED
```
$ (ulimit -t 1620; /usr/bin/time perl -e 'alarm 1620; exec @ARGV' $S/mdenv/bin/python -u $S/bench_one.py 1AON bench.csv) > $S/1aon.log 2>&1; echo "exit=$?" >> $S/1aon.log; tail -8 $S/1aon.log
Traceback (most recent call last):
  File ".../scratchpad/bench_one.py", line 41, in <module>
    sim.step(NSTEPS)
  File ".../scratchpad/mdenv/lib/python3.11/site-packages/openmm/app/simulation.py", line 149, in step
    self._simulate(endStep=self.currentStep+steps)
  File ".../scratchpad/mdenv/lib/python3.11/site-packages/openmm/app/simulation.py", line 228, in _simulate
    self.integrator.step(10) # Only take 10 steps at a time, to give Python more chances to respond to a control-c.
    ^^^^^^^^^^^^^^^^^^^^^^^^
  File ".../scratchpad/mdenv/lib/python3.11/site-packages/openmm/openmm.py", line 16351, in step
    return _openmm.LangevinMiddleIntegrator_step(self, steps)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
openmm.OpenMMException: Particle coordinate is NaN.  For more information, see https://github.com/openmm/openmm/wiki/Frequently-Asked-Questions#nan
      488.56 real       366.86 user        21.63 sys
exit=1
```
(The full 14-line log is shown. The only change is that the absolute scratchpad path prefix is shortened to `...`.)

### Step 7: 1AON attempt 2 (minimize to convergence), succeeded
```
$ (ulimit -t 1140; MAXITER=0 /usr/bin/time perl -e 'alarm 1140; exec @ARGV' $S/mdenv/bin/python -u $S/bench_one.py 1AON bench.csv) > $S/1aon_retry.log 2>&1; echo "exit=$?" >> $S/1aon_retry.log; tail -8 $S/1aon_retry.log
atoms=1330448 residues=8015 prep_s=141.2
{'pdb_id': '1AON', 'residues_after_fix': 8015, 'atoms': 1330448, 'platform': 'OpenCL', 'steps': 5000, 'dt_fs': 2.0, 'md_wall_s': 326.508, 'ns_per_day': 2.65, 'prep_solvate_s': 141.25, 'create_minimize_s': 635.6, 'total_wall_s': 1103.36, 'final_PE_kJmol': -21482447.6}
     1106.66 real       365.61 user        29.49 sys
exit=0
```

## Budget summary
27.90 of 30.00 min used (see `budget_ledger.md`). All five systems were measured, and no step was declined for budget. The failed 1AON attempt 1 used 8.14 min and produced no data.
