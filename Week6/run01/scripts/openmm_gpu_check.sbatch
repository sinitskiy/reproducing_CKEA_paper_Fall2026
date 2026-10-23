#!/bin/bash
#SBATCH --job-name=pd1-ommchk
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.3 / B.3: the CPU-node check of OpenMM could not see a CUDA platform
# because no GPU driver is present there. Re-check on a GPU node before any MD.
set -x
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv
/scratch/$USER/envs/md123/bin/python -c "import openmm;print('openmm',openmm.version.version)"
/scratch/$USER/envs/md123/bin/python -m openmm.testInstallation
/scratch/$USER/envs/md123/bin/python -c "import mdtraj,pdbfixer;print('mdtraj',mdtraj.__version__)"
echo OMMCHK_DONE
