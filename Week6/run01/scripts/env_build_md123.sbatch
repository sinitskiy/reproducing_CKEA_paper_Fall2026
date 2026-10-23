#!/bin/bash
#SBATCH --job-name=pd1-mdenv123
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.3 / B.3 -- DISCLOSED DEVIATION.
# B.3 says to pin cuda-version=12.8 for OpenMM. That build was made (env .../envs/md)
# and job 11292224 showed it fails on this cluster's V100 nodes with exactly the error
# B.3 warns about: "Error loading CUDA module: CUDA_ERROR_UNSUPPORTED_PTX_VERSION (222)".
# Cause measured on the nodes: V100 nodes run driver 545.23.08 (CUDA 12.3 max) while
# H200 nodes run 570.86.15 (CUDA 12.8). A 12.8 PTX image cannot load on the V100s.
# Original value: cuda-version=12.8.  Changed value: cuda-version=12.3.
# 12.3 loads on both driver generations, so MD can use whichever GPU the queue gives.
set -x
module load miniconda3
MD=/scratch/$USER/envs/md123
if [ ! -x "$MD/bin/python" ]; then
  conda create -y -p "$MD" --override-channels -c conda-forge python=3.11 \
       openmm cuda-version=12.3 mdtraj pdbfixer numpy
fi
"$MD/bin/python" -c "import openmm,mdtraj,pdbfixer;print('OPENMM',openmm.version.version,'MDTRAJ',mdtraj.__version__)"
echo MDENV123_DONE
