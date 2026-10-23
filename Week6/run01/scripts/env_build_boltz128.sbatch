#!/bin/bash
#SBATCH --job-name=pd1-boltzenv128
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2 / C.7 -- DISCLOSED DEVIATION, with the measurement behind it.
# `pip install boltz` pulled torch 2.14.1+cu130, which refuses to initialise on this
# cluster: "The NVIDIA driver on your system is too old (found version 12030)"
# (job 11292490, V100 node, driver 545.23.08). The H200 nodes carry driver 570.86.15,
# which is CUDA 12.8, not 13.0, so the cu130 build cannot run there either.
# Fix: pin torch to a cu128 build. Boltz then runs on H200 (driver 570) and A100,
# which is what C.7 specifies anyway. It will NOT run on the V100 nodes (driver 545).
set -x
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
module load miniconda3
B=/scratch/$USER/envs/boltz128
if [ ! -x "$B/bin/python" ]; then
  conda create -y -p "$B" --override-channels -c conda-forge python=3.11
fi
"$B/bin/python" -m pip install --upgrade pip
"$B/bin/python" -m pip install "torch==2.8.0" --index-url https://download.pytorch.org/whl/cu128
"$B/bin/python" -m pip install boltz
# boltz's own resolution may have replaced torch; force the cu128 build back without
# disturbing the rest of the dependency set.
"$B/bin/python" -m pip install --force-reinstall --no-deps "torch==2.8.0" \
    --index-url https://download.pytorch.org/whl/cu128
"$B/bin/python" -c "import torch;print('TORCH',torch.__version__,'CUDA_BUILD',torch.version.cuda)"
"$B/bin/boltz" --help 2>&1 | head -12
echo BOLTZENV128_DONE
