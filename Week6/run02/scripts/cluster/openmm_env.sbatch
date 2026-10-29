#!/bin/bash
# AGENTS.md 5.3 / B.3 - build the OpenMM environment with cuda-version=12.8 pinned.
# CPU partition: 0 GPU-seconds.
#SBATCH --job-name=pd1-ommenv
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
set -o pipefail
ENVDIR=/scratch/$USER/envs/openmm
export PIP_CACHE_DIR=/scratch/$USER/pip
mkdir -p "$PIP_CACHE_DIR" /scratch/$USER/envs
echo "host=$(hostname -f) start=$(date -Is)"; df -h /scratch | tail -1
module load miniconda3
if [ ! -x "$ENVDIR/bin/python" ]; then
  conda create -y -p "$ENVDIR" --override-channels -c conda-forge \
      python=3.11 openmm "cuda-version=12.8" pdbfixer mdtraj numpy || exit 1
fi
"$ENVDIR/bin/python" -u -m openmm.testInstallation 2>&1 | head -30
"$ENVDIR/bin/python" -u -c "
import json,openmm,mdtraj,pdbfixer
print(json.dumps({'openmm':openmm.__version__,'mdtraj':mdtraj.version.version,
                  'pdbfixer':getattr(pdbfixer,'__version__','unknown')}))
"
echo "OPENMM_ENV_COMPLETE"
