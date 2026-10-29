#!/bin/bash
# AGENTS.md 5.2 - job 11378999 left a dependency conflict: boltz 2.2.1 requires
# numpy<2.0 but the env carried numpy 2.4.6. Pin numpy. CPU partition: 0 GPU-seconds.
#SBATCH --job-name=pd1-boltzfix2
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
export PIP_CACHE_DIR=/scratch/$USER/pip
echo "host=$(hostname -f) start=$(date -Is)"
"$ENVDIR/bin/pip" install -q "numpy<2.0" || { echo "NUMPY_PIN_FAILED"; exit 1; }
"$ENVDIR/bin/pip" check 2>&1 | head -10
"$ENVDIR/bin/python" -c "
import json,numpy,torch,boltz
print(json.dumps({'numpy':numpy.__version__,'torch':torch.__version__,
                  'torch_cuda':torch.version.cuda,'boltz':boltz.__version__}))"
echo "BOLTZ_FIX2_COMPLETE"
