#!/bin/bash
#SBATCH --job-name=pd1-boltzpin
#SBATCH --partition=short
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2 -- measured reason for a different approach.
# Reinstalling torch on /scratch is not viable: job 11293710 was writing ~1-7 files/s
# into torch/include (thousands of sub-kB ATen headers) and had placed only 10,153 of
# ~20,000 files after 64 minutes. It was cancelled before its 2 h walltime killed it
# mid-write. The bottleneck is per-file latency on the VAST network filesystem, not
# bandwidth or the budget (CPU partition, 0 GPU-seconds).
#
# Instead: install Boltz into the EXISTING, intact /scratch/$USER/envs/pd1 environment,
# which already carries torch 2.6.0+cu126 -- a build that runs on driver 570 (CUDA 12.8)
# on both the H200 and A100 nodes, and which this run has already used successfully for
# all CVAE training. A constraints file pins torch and numpy to exactly what is
# installed so pip CANNOT replace them.
set -x
P=/scratch/$USER/envs/pd1
export PIP_CACHE_DIR=/scratch/$USER/pip
cat > /scratch/$USER/boltz_constraints.txt <<CON
torch==2.6.0+cu126
numpy==2.4.6
CON
"$P/bin/python" -m pip install boltz -c /scratch/$USER/boltz_constraints.txt
echo "PIP_RC=$?"
"$P/bin/python" -c "import torch,numpy;print('TORCH',torch.__version__,'NUMPY',numpy.__version__)"
"$P/bin/python" -c "import boltz;print('BOLTZ_IMPORT_OK')" || echo BOLTZ_IMPORT_FAILED
ls -la "$P/bin/boltz" 2>&1
echo BOLTZPIN_DONE
