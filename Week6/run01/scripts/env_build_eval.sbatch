#!/bin/bash
#SBATCH --job-name=pd1-evalenv
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2/5.3 + B.3: build the evaluation environments inside a CPU job.
# 0 GPU-seconds charged (6.3 charging basis = elapsed x GPUs allocated).
set -x
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME"
module load miniconda3

# ---- 5.2 structure prediction: Boltz-2 ----
BOLTZ=/scratch/$USER/envs/boltz
if [ ! -x "$BOLTZ/bin/python" ]; then
  conda create -y -p "$BOLTZ" --override-channels -c conda-forge python=3.11
fi
"$BOLTZ/bin/python" -m pip install --upgrade pip
"$BOLTZ/bin/python" -m pip install boltz
"$BOLTZ/bin/python" -c "import boltz, torch; print('BOLTZ_OK', boltz.__version__ if hasattr(boltz,'__version__') else 'ver?', 'torch', torch.__version__)"

# ---- 5.3 MD: OpenMM, cuda-version pinned to 12.8 per B.3 ----
MD=/scratch/$USER/envs/md
if [ ! -x "$MD/bin/python" ]; then
  conda create -y -p "$MD" --override-channels -c conda-forge python=3.11 \
       openmm cuda-version=12.8 mdtraj pdbfixer numpy
fi
"$MD/bin/python" -c "import openmm, mdtraj, pdbfixer; print('OPENMM_OK', openmm.version.version, 'mdtraj', mdtraj.version.version)"
"$MD/bin/python" -m openmm.testInstallation || true

# ---- 5.1 developability: BioPhi (OASis humanness), named published method ----
BP=/scratch/$USER/envs/biophi
if [ ! -x "$BP/bin/python" ]; then
  conda create -y -p "$BP" --override-channels -c conda-forge -c bioconda python=3.9 anarci
fi
"$BP/bin/python" -m pip install --upgrade pip
"$BP/bin/python" -m pip install biophi
"$BP/bin/python" -c "import biophi; print('BIOPHI_OK')" || echo "BIOPHI_IMPORT_FAILED"

df -h /scratch
echo EVALENV_DONE
