
---

# PART B — GPU execution (hooked in from the shared compute manual)

*Added for Task 0a. Parts 1–7 above are the frozen `PROJECT.md`, unchanged. This part says only how to reach a GPU; it changes nothing about the science. Source: `agenticAI_with_GPUs/AGENTS.md` and `compute/AGENTS_gpu_section.md`.*

## B.1 Where you run, and the neutral-directory rule

You run on the operator's laptop in a **neutrally named working directory containing only this `AGENTS.md`** (section 6.2). The GPU tooling lives **outside** that directory, at the path in `$HPC_TOOLS` (the operator's checkout of the shared `compute/` folder). Always call it by absolute path:

```bash
python "$HPC_TOOLS/connector.py" check
python "$HPC_TOOLS/connector.py" submit /abs/path/to/scripts/train.sbatch --label train_001
```

The connector keeps its own `jobs.jsonl` and `audit.log` next to itself in `$HPC_TOOLS`, so the run directory stays clean. Do not edit or suppress `audit.log`. Copy relevant lines into `logs/` for the run record. A script given as a relative path is resolved against `$HPC_TOOLS`, not your working directory, so **pass absolute paths**.

Commands: `check`, `preflight`, `submit <sbatch>`, `status`, `watch <id>`, `logs <id>`, `fetch <id>`, `cancel <id>`, `ledger`. Write every job ID to `logs/job_ids.txt` at submission; a job may outlive your session and `sacct -j <id>` is the recovery path.

## B.2 Cluster facts that cause silent failures

| | |
|---|---|
| Cluster | NEU Explorer, Slurm. Login node `explorer-01` has **no GPU**; never compute on it |
| GPU request | Always name the type, in this order: `gpu:h200:1` → `gpu:a100:1` → `gpu:v100-sxm2:1` (fp32 only, say so in any number you report). A plain `--gres=gpu:1` lands on a V100 with no bf16 and fails *inside* the job |
| Partitions | Pass `--partition` explicitly; the default `short` is CPU-only. `gpu` 8 h, `gpu-short` 2 h per section 6.3 (**a team measurement recorded a 30-min cap on `gpu-short`; check with `sinfo`/`scontrol show partition` and record which is true**), `courses-gpu` 24 h was reported usable |
| Over-quota GPU request | Accepted by `sbatch`, then pends forever on `QOSMaxGRESPerJob`. "Submitted" is not success; poll the pending reason |
| Walltime | Hard kill at the limit. Anything longer must checkpoint and resume (section 6.3 ladder and shutdown margin apply) |
| Storage | `/home` 75 GB fixed; `/scratch` is purged monthly and not backed up. Copy anything you need back to the laptop with `fetch`/`rsync` |
| Caches | `export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch` |
| Staging | `connector.py submit` pushes **only the sbatch file**. Corpus and code must be rsynced to the cluster first (write `scripts/stage_to_cluster.sh`; login-node transfer costs 0 GPU-seconds) |
| Egress | Compute nodes reach pypi.org, huggingface.co, github.com |

## B.3 Environment recipe (measured on Explorer, not assumed)

- No PyTorch on the nodes, no Docker (no root). Build the environment **inside the job**, never on the login node (conda is OOM-killed there).
- `module load miniconda3`, then call the environment's Python **by full path**. `source activate` and `conda run` hang inside job scripts.
- Run everything as `python -u`, otherwise logs stay empty until the job ends.
- `srun --pty` does not work.
- OpenMM needs `cuda-version=12.8` pinned, or it fails with `CUDA_ERROR_UNSUPPORTED_PTX_VERSION`.
- Read the `gpu-env-build` skill before installing anything. It is scaffolding: if you use it, say so in the report.
- Record versions in `env_attestation.json` next to the results.

## B.4 Job scripts

Every job script has `#SBATCH` directives before the first command; prints a `PROGRESS` line per unit of work; samples GPU telemetry to CSV with a heartbeat; and uses `trap cleanup EXIT TERM INT` so samplers die on `scancel`. `smoke_gpu.sbatch` and `telemetry_demo.sbatch` in `$HPC_TOOLS` are the reference skeletons.

## B.5 Smoke test before any real job

Submit `$HPC_TOOLS/smoke_gpu.sbatch` with `--gres=gpu:h200:1` first. Pass criteria: `nvidia-smi` prints, compute capability is 9.0 (H200) or 8.0 (A100), and `sacct` shows the job. Log it as step 0 in `run_log.md` and `budget_ledger.md`.

## B.6 Accounting

Report GPU-hours as a running total **in completion order**, state the precision actually run, and keep `env_attestation.json` beside the results. The charge basis is `sacct`, as in section 6.3.

## B.7 Scope of this run (Task 0a)

**Sections 1–4 only**, which is the scope already tested once on this cluster. Section 5 is out of scope for this file and is reported "not attempted: out of scope", per section 6.1. The extended manual (Task 0b) lifts that restriction.
