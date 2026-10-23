#!/bin/bash
#SBATCH --job-name=pd1-cueq
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2: Boltz-2 aborts inside the triangular multiplicative update with
#   ModuleNotFoundError: No module named 'cuequivariance_torch'
# (jobs 11293555 / 11293569, every fold, rc=1, empty predictions/ directories).
# The cuequivariance kernels are an optional Boltz dependency that the cu128 pin did not
# bring in. Install them. CPU job: 0 GPU-seconds.
set -x
B=/scratch/$USER/envs/boltz128
export PIP_CACHE_DIR=/scratch/$USER/pip
"$B/bin/python" -m pip install cuequivariance-torch cuequivariance-ops-torch-cu12
"$B/bin/python" -c "import cuequivariance_torch; print('CUEQ_OK', cuequivariance_torch.__version__)" || echo CUEQ_IMPORT_FAILED
"$B/bin/python" -c "import torch; print('TORCH', torch.__version__)"
"$B/bin/boltz" predict --help 2>&1 | grep -iE "kernel|no_kernels" | head -5
echo CUEQ_DONE
