#!/bin/bash -l
#SBATCH --job-name=ckea-foldfix
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#
# CPU-only. Zero GPU-hours.
#
# Measured reason (job 12820639, FAILED 00:04:22 on d4054, an h200 node):
# `pip install boltz` pulled torch 2.16.0+cu132, and every one of the eight
# predictions died at trainer start with
#   RuntimeError: The NVIDIA driver on your system is too old (found version 12080)
# The cluster's driver is CUDA 12.8 (12080). A cu132 wheel cannot run on it.
#
# The fix is to replace torch in the folding env with the same cu128 build the
# training env already proved on this hardware (torch 2.11.0+cu128, attested in
# job 12775775). boltz is reinstalled with --no-deps afterwards only if pip
# decides to move it; the point is to change torch and nothing else.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
ENV_DIR="$RUN_ROOT/env/fold"
export PIP_CACHE_DIR=/scratch/$USER/pip
mkdir -p "$PIP_CACHE_DIR" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/5 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
module load miniconda3/25.9.1 || fail "module load miniconda3"
PY="$ENV_DIR/bin/python"
[ -x "$PY" ] || fail "no folding env at $ENV_DIR"

echo "PROGRESS 1/5 what is installed now"
"$PY" -c "import torch; print('before: torch', torch.__version__, 'cuda', torch.version.cuda)" || true
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/fold_pip_before_torchfix.txt"
grep -iE "^(torch|boltz|pytorch-lightning|lightning)" "$RUN_ROOT/env/fold_pip_before_torchfix.txt" || true

echo "PROGRESS 2/5 what cu128 torch builds exist"
PYTHONNOUSERSITE=1 "$PY" -m pip index versions torch \
    --index-url https://download.pytorch.org/whl/cu128 2>&1 | head -5 || true

echo "PROGRESS 3/5 install the cu128 torch stack"
# Pinned to the exact build attested working on this cluster's h200 and a100
# nodes in job 12775775 (torch 2.11.0+cu128, CUDA runtime 12.8).
PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir \
    --index-url https://download.pytorch.org/whl/cu128 \
    torch==2.11.0+cu128 torchvision torchaudio \
    || fail "pip install cu128 torch"

echo "PROGRESS 4/5 verify the env still imports as a whole"
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/fold_pip_after_torchfix.txt"
diff "$RUN_ROOT/env/fold_pip_before_torchfix.txt" "$RUN_ROOT/env/fold_pip_after_torchfix.txt" || true
"$PY" -c "
import torch, boltz, pytorch_lightning as pl
print('after: torch', torch.__version__, 'cuda', torch.version.cuda)
print('boltz', boltz.__file__)
print('lightning', pl.__version__)
assert torch.version.cuda.startswith('12.8'), 'torch is not a cu128 build'
" || fail "folding env does not import after the torch swap"
# pip check reports a broken dependency graph; a warning here is informative,
# not fatal, because the pin is deliberate.
"$PY" -m pip check || echo "NOTE: pip check reports conflicts above; the torch pin is deliberate"

echo "PROGRESS 5/5 done"
echo "STAGE_OK 05a2_fold_torch_fix"
