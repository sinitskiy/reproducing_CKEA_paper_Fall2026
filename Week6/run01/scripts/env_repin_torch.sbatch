#!/bin/bash
#SBATCH --job-name=pd1-repin
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2: installing cuequivariance-torch (job 11293629) succeeded
# (CUEQ_OK 0.13.0) but its dependency resolution pulled torch back up to 2.14.1+cu130,
# undoing the cu128 pin and re-creating the "driver too old" failure (driver 570 = 12.8).
# Resolution: drop the cuequivariance kernels entirely and run Boltz with --no_kernels,
# which is a documented Boltz flag, and re-pin torch to the cu128 build.
# DISCLOSED DEVIATION: Boltz-2 is run WITHOUT its optional cuequivariance CUDA kernels.
# This affects speed, not the model or its weights.
set -x
B=/scratch/$USER/envs/boltz128
export PIP_CACHE_DIR=/scratch/$USER/pip
"$B/bin/python" -m pip uninstall -y cuequivariance-torch cuequivariance-ops-torch-cu12 cuequivariance
"$B/bin/python" -m pip install --force-reinstall --no-deps "torch==2.8.0" \
    --index-url https://download.pytorch.org/whl/cu128
"$B/bin/python" -c "import torch;print('TORCH',torch.__version__,'CUDA_BUILD',torch.version.cuda)"
echo REPIN_DONE
