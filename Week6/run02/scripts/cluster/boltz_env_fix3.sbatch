#!/bin/bash
# AGENTS.md 5.2 - the smoke test (11390351) reached the model forward pass and failed
# on "No module named 'cuequivariance_torch'": Boltz-2's triangular-multiplication
# layer imports an optional accelerated-kernel package. Install it. CPU: 0 GPU-seconds.
#SBATCH --job-name=pd1-boltzfix3
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
export PIP_CACHE_DIR=/scratch/$USER/pip
echo "host=$(hostname -f) start=$(date -Is)"
"$ENVDIR/bin/pip" install -q cuequivariance-torch cuequivariance-ops-torch-cu12 \
  || "$ENVDIR/bin/pip" install -q cuequivariance-torch \
  || { echo "CUEQ_INSTALL_FAILED - will fall back to --no_kernels"; exit 1; }
"$ENVDIR/bin/pip" check 2>&1 | head -5
"$ENVDIR/bin/python" -c "
import json
try:
    import cuequivariance_torch as ct
    from cuequivariance_torch.primitives.triangle import triangle_multiplicative_update
    print(json.dumps({'cuequivariance_torch': getattr(ct,'__version__','unknown'),
                      'triangle_import':'OK'}))
except Exception as e:
    print('CUEQ_IMPORT_FAILED', repr(e))
"
echo "BOLTZ_FIX3_COMPLETE"
