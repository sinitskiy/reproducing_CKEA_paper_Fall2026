#!/bin/bash
# AGENTS.md 5.2 / B.3 - repair the Boltz env. Job 11374840 failed on every prediction
# with "The NVIDIA driver on your system is too old (found version 12080)": `pip
# install boltz` had pulled torch 2.14.1+cu130, but the Explorer GPU nodes run a
# CUDA 12.8 driver. Same root cause family as B.3's OpenMM cuda-version=12.8 pin.
# Reinstall torch from the cu128 wheel index. CPU partition: 0 GPU-seconds.
#SBATCH --job-name=pd1-boltzfix
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
export PIP_CACHE_DIR=/scratch/$USER/pip
echo "host=$(hostname -f) start=$(date -Is)"
"$ENVDIR/bin/python" -c "import torch;print('BEFORE torch',torch.__version__,'cuda',torch.version.cuda)"
echo "PROGRESS reinstalling torch for cu128"
"$ENVDIR/bin/pip" install -q --force-reinstall --no-cache-dir \
    torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128 \
  || { echo "TORCH_CU128_INSTALL_FAILED"; exit 1; }
"$ENVDIR/bin/python" -c "import torch;print('AFTER  torch',torch.__version__,'cuda',torch.version.cuda)"
echo "PROGRESS verifying boltz still imports"
"$ENVDIR/bin/python" -c "import boltz;print('boltz', getattr(boltz,'__version__','unknown'))"
"$ENVDIR/bin/boltz" predict --help >/dev/null 2>&1 && echo "boltz CLI OK"
echo "BOLTZ_FIX_COMPLETE"
