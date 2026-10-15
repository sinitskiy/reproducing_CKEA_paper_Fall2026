# Run Setup — Agent Run #1 (VAE training on Explorer)

This documents the specific setup that produced our first successful agent
run, beyond what `compute/RUNBOOK_hpc.md` already covers for generic HPC access.

## Compute environment (measured, not assumed)
- Cluster: Northeastern Explorer (Slurm)
- GPU: NVIDIA H200, 143 GB VRAM, CUDA 12.8
- Request GPU type explicitly: `--gres=gpu:h200:1`
  (a plain `--gres=gpu:1` silently gives you a V100 instead)
- Find your Slurm account: `sacctmgr show assoc user=$USER format=account%40`

## Launching via the shared connector
Reused `compute/connector.py` (shared team tool) rather than raw `sbatch`:
```bash
cd compute
python connector.py check
python connector.py submit <our_job>.sbatch
python connector.py watch <id>
python connector.py fetch <id>
```

## Environment setup that actually worked
- No PyTorch pre-installed on compute nodes; Docker doesn't work (no root).
  Use `module load miniconda3` and build the env fresh per job.
- `conda` is OOM-killed on the login node — build/activate inside the job
  script, not interactively on login.
- `source activate` and `conda run` **hang** inside job scripts — call the
  env's Python by full path instead (e.g. `/path/to/envs/myenv/bin/python`).
- OpenMM needs `cuda-version=12.8` pinned explicitly, or it fails with
  `CUDA_ERROR_UNSUPPORTED_PTX_VERSION`.
- Always run with `python -u` — otherwise logs stay empty until the job ends.
- `srun --pty` does not work here.

## Verified tool versions (this run)
- GROMACS 2026.3 (conda-forge)
- OpenMM 8.6.1 (conda-forge)
- Training: Conditional Transformer VAE, 7.9M params — 60/60 epochs,
  one H200 job, 3,889 GPU-seconds actual (vs. 230,400 GPU-second budget —
  budget was derived from scheduler limits, not measured; re-derive before
  reusing it).

## Storage
- `/home`: 75 GB, fixed
- `/scratch`: purged monthly, not backed up — don't leave anything here
  you need later
- `/projects`: the only persistent option; requires a PI request

## Known gaps / not yet tested
- Checkpoint/resume under a real `TIMEOUT` never tested
- Network from compute nodes confirmed open to huggingface.co, github.com,
  pypi.org (verified via smoke test)
