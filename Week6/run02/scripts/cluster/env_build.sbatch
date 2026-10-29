#!/bin/bash
# AGENTS.md B.3 - build the project conda environment INSIDE a job (conda is
# OOM-killed on the login node). Run on the CPU partition: no GPU is needed to
# install packages, so this costs 0 GPU-seconds against the 6.3 budget.
#SBATCH --job-name=pd1-envbuild
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
set -o pipefail
ENVDIR=/scratch/$USER/envs/pd1
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" /scratch/$USER/envs
echo "host=$(hostname -f) start=$(date -Is)"
df -h /scratch | tail -1

module load miniconda3
echo "PROGRESS step=1/4 creating env"
if [ ! -x "$ENVDIR/bin/python" ]; then
  conda create -y -p "$ENVDIR" python=3.11 || exit 1
fi
PY="$ENVDIR/bin/python"
echo "PROGRESS step=2/4 python=$($PY -V 2>&1)"

echo "PROGRESS step=3/4 pip installing torch + deps"
"$ENVDIR/bin/pip" install -q --upgrade pip
"$ENVDIR/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cu126 || \
  "$ENVDIR/bin/pip" install -q torch
"$ENVDIR/bin/pip" install -q numpy biopython

echo "PROGRESS step=4/4 attestation"
$PY -u -c "
import json,sys,platform
import torch, numpy, Bio
d={'python':sys.version,'platform':platform.platform(),
   'torch':torch.__version__,'torch_cuda_build':torch.version.cuda,
   'numpy':numpy.__version__,'biopython':Bio.__version__,
   'cuda_available_on_this_node':torch.cuda.is_available()}
print(json.dumps(d,indent=2))
open('/scratch/'+__import__('os').environ['USER']+'/envs/pd1_env_attestation.json','w').write(json.dumps(d,indent=2))
"
echo "finished=$(date -Is)"
echo "ENV_BUILD_COMPLETE"
