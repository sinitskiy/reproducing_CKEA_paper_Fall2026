#!/bin/bash
#SBATCH --job-name=pd1-envbuild
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md B.3: environment is built INSIDE a job (conda is OOM-killed on the login
# node). This is a CPU job: 0 GPU-seconds charged against the 6.3 budget.
set -x
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME"
module load miniconda3
ENV=/scratch/$USER/envs/pd1
if [ ! -x "$ENV/bin/python" ]; then
  conda create -y -p "$ENV" --override-channels -c conda-forge python=3.11
fi
"$ENV/bin/python" -m pip install --upgrade pip
"$ENV/bin/python" -m pip install "torch==2.6.0" --index-url https://download.pytorch.org/whl/cu126
"$ENV/bin/python" -m pip install numpy biopython
"$ENV/bin/python" -c "import torch,numpy,Bio;print('torch',torch.__version__,'numpy',numpy.__version__)"
df -h /scratch
echo ENVBUILD_DONE
