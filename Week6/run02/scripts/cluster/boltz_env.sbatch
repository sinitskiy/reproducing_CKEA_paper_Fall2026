#!/bin/bash
# AGENTS.md 5.2 / C.7 - build the Boltz-2 environment. CPU partition: 0 GPU-seconds.
#SBATCH --job-name=pd1-boltzenv
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export BOLTZ_CACHE=/scratch/$USER/boltz_cache
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" "$BOLTZ_CACHE" /scratch/$USER/envs
echo "host=$(hostname -f) start=$(date -Is)"; df -h /scratch | tail -1
module load miniconda3
[ -x "$ENVDIR/bin/python" ] || conda create -y -p "$ENVDIR" python=3.11 || exit 1
echo "PROGRESS step=1/3 pip install boltz"
"$ENVDIR/bin/pip" install -q --upgrade pip
"$ENVDIR/bin/pip" install -q boltz || { echo "BOLTZ_INSTALL_FAILED"; exit 1; }
echo "PROGRESS step=2/3 versions"
"$ENVDIR/bin/python" -u -c "
import json,sys,torch,boltz
print(json.dumps({'python':sys.version.split()[0],'torch':torch.__version__,
 'torch_cuda_build':torch.version.cuda,'boltz':getattr(boltz,'__version__','unknown')}))
"
"$ENVDIR/bin/boltz" --help 2>&1 | head -20
echo "PROGRESS step=3/3 done"
echo "BOLTZ_ENV_COMPLETE"
