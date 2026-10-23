#!/bin/bash
#SBATCH --job-name=pd1-a100probe
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --output=%x_%j.out
# B.2 ladder check: the h200 queue is 111 jobs deep vs 30 for a100. Before moving the
# Boltz stage down the ladder, confirm the a100 nodes carry a driver new enough for the
# cu128 torch build (the V100 nodes do not: driver 545 = CUDA 12.3).
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv
/scratch/$USER/envs/boltz128/bin/python -c "import torch;print('CUDA_AVAILABLE',torch.cuda.is_available());print('DEVICE',torch.cuda.get_device_name(0));print('CAP',torch.cuda.get_device_capability(0))"
echo A100PROBE_DONE
