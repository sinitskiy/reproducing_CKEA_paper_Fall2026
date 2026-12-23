# GPU-hour budget plan

Written before the first GPU job, as required by `AGENTS_gpu.md` ("Compute accounting").
Updated as jobs run; the authoritative spend is `ledger/` + `RUN_REPORT.md`.

**Ceiling: 64 GPU-hours of allocated GPU time.** source: PROJECT.md "Compute".
Counts: setup inside an allocation, failed attempts, cancelled jobs, retries.
Does not count: downloads and data preparation staged in CPU-only jobs.

GPU-hours are computed as `ElapsedRaw(s) x N_gpu / 3600` from `sacct`, never by hand.

## Allocation across stages

| # | Stage | Systems / units | Allocated GPU-h | Basis |
|---|---|---|---|---|
| 1 | GPU smoke + env attestation | 1 job | 0.5 | one short job on the card class used later |
| 2 | VRAM / throughput probe for CKEA at bf16 | 1 job | 0.5 | survival rule: measure smallest unit first |
| 3 | CKEA training | 1 model | 16.0 | 130k sequences, resumable from checkpoints |
| 4 | Reconstruction check + interpolation + decode | 1 job | 0.5 | inference only |
| 5 | Structure prediction (AF2 analogue) of 8 Fv + complexes | ~17 predictions | 4.0 | folding is minutes per target |
| 6 | MD production | 17 complexes | 38.0 | 2.23 GPU-h each, identical length for all |
| 7 | Reserve for failures and re-runs | - | 4.5 | failures are charged in full |
| | **Total** | | **64.0** | |

Arithmetic: 0.5 + 0.5 + 16.0 + 0.5 + 4.0 + 38.0 + 4.5 = 64.0 GPU-hours.
MD per system = 38.0 GPU-h / 17 systems = 2.235 GPU-h per system (inferred).

## The 17 MD systems

8 antibodies: P2N_1 ... P2N_6, nivolumab, pembrolizumab.
x 2 docking orientations: pembrolizumab-like (from PDB 5GGS) and nivolumab-like (from PDB 5WT9).
= 16 complexes, + 1 reference PD-1/PD-L1 complex (PDB 4ZQK) = 17.

Simulation length is set by the ceiling and is the SAME for all systems (PROJECT.md).
It will be fixed once stage 6's throughput is measured on the real system size, as
`floor(2.235 GPU-h x measured ns/GPU-h)`, and can never exceed 400 ns (PROJECT.md).

## Under-resourcing to declare

- The reference crystal structures (4ZQK, 5GGS, 5WT9 complexes) get the same
  per-system budget as the designs; no method or target is given a larger share.
- If measured throughput makes the common simulation length shorter than ~10 ns,
  the MD stage will be reported as under-resourced rather than silently shortened
  for some systems only.


---

## Revision 1 — 2026-12-21, after the measured throughput probe (job 12775775)

Measured on one NVIDIA H200 (cc 9.0, 143,167 MiB, CUDA 12.8, torch 2.11.0+cu128),
batch 256, max_len 261, 30 timed steps after 5 warm-up steps:

| precision | s/step | sequences/s | peak VRAM allocated |
|---|---|---|---|
| bf16 | 0.11815 | 2166.7 | 18,434 MiB |
| fp32 | 0.34877 | 734.0 | 33,296 MiB |

bf16 is 2.95x faster and uses 55 % of the memory (inferred: 0.34877 / 0.11815 =
2.952; 18434 / 33296 = 0.554). **Training runs at bf16**, and every training
figure in the report carries that precision and this device.

Training cost, re-estimated (inferred):
- train split = 130,000 - 2,600 validation = 127,400 sequences
- steps per epoch = floor(127,400 / 256) = 497
- compute per epoch = 497 x 0.11815 s = 58.7 s
- 200 epochs x 58.7 s = 11,740 s = 3.26 GPU-hours, plus per-epoch validation
  (1,000 greedy decodes), which the probe did not measure. Allowing for it
  generously: **7.0 GPU-hours allocated** instead of 16.0.

| # | Stage | Allocated GPU-h (rev 1) | Change |
|---|---|---|---|
| 1+2 | GPU smoke, attestation, probe | 0.02 | spent: 0.0122 measured |
| 3 | CKEA training | 7.0 | was 16.0 |
| 4 | Reconstruction gate + interpolation | 0.5 | unchanged |
| 5 | Structure prediction | 4.0 | unchanged |
| 6 | MD production, 17 complexes | 47.0 | was 38.0 |
| 7 | Reserve | 5.5 | was 4.5 |
| | **Total** | **64.0** | |

MD per system = 47.0 / 17 = 2.765 GPU-hours (inferred). The common simulation
length is still fixed only after the MD throughput is measured on the real
solvated system, and still cannot exceed 400 ns.

**Spent so far: 0.0122 GPU-hours of 64** (measured, `ledger/gpu_hours.csv`,
computed from sacct ElapsedRaw x allocated GPUs, never by hand).

## Revision 2 — 2026-12-22, production MD sized from measured throughput

Measured (job 12825663): **300.416 ns/day** with GROMACS 2025.2-gpu on one
**NVIDIA H200** for the largest prepared system, `P2N_3__nivolumab_mode`,
98,150 atoms. The largest system was chosen deliberately so the figure is a
floor for all 19, not an average.

Spent at this point: **9.7036 GPU-hours**. Remaining: **54.2964**.

| production length | GPU-h / system | total for 19 | margin |
|---|---|---|---|
| 20 ns | 1.68 | 31.88 | 22.42 |
| **25 ns** | **2.08** | **39.47** | **14.83** |
| 30 ns | 2.48 | 47.06 | 7.24 |
| 35 ns | 2.88 | 54.65 | **-0.35** |

**Chosen: 25 ns per complex, identical for all 19.** 30 ns would also fit on
paper, but this run has needed repeated retries (the Boltz torch build, the
PDB column layout, the barostat blow-up), and a restarted MD task costs real
GPU-hours where a cancelled queued job costs none. A 14.8 GPU-hour margin buys
roughly seven restarted tasks; a 7.2 margin buys three.

PROJECT.md caps MD at 400 ns and says the length is set by the compute ceiling.
The ceiling binds long before the cap, so 25 ns is that figure, and it is the
same for every complex as the brief requires.

Pinned to H200 nodes (d4052-d4055). The throughput above was measured there;
an A100 task would run slower than budgeted and, being walltime-limited, would
stop short of the others and break the equal-length requirement.

Remaining reserved work: ED maps and analysis (job 08) are numpy/MDAnalysis and
run on a CPU partition at zero GPU-hours.
