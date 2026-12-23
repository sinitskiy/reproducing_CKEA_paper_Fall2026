#!/bin/bash -l
#SBATCH --job-name=ckea-foldenv
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%j.out
# CPU-only. Weights are staged HERE, outside any GPU allocation (AGENTS_gpu.md:
# "stage large downloads outside the GPU job").

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
ENV_DIR="$RUN_ROOT/env/fold"
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
export CONDA_PKGS_DIRS=/scratch/$USER/conda_pkgs
export BOLTZ_CACHE="$RUN_ROOT/env/boltz_cache"
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" "$CONDA_PKGS_DIRS" "$BOLTZ_CACHE" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/5 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
module load miniconda3/25.9.1 || fail "module load miniconda3"
module load cuda/12.8.0 || fail "module load cuda"

echo "PROGRESS 1/5 free space on every volume this stage writes to"
for v in /scratch/$USER /tmp; do df -h "$v"; done

echo "PROGRESS 2/5 create the folding environment, separate from the training one"
# A separate environment on purpose: boltz pins its own torch and transformer
# stack, and a resolver conflict must not be able to disturb the environment
# the CKEA was trained in.
if [ -x "$ENV_DIR/bin/python" ]; then
  echo "REUSE: $ENV_DIR exists"
else
  conda create -y -p "$ENV_DIR" --override-channels -c conda-forge python=3.11 \
    || fail "conda create"
fi
PY="$ENV_DIR/bin/python"
[ -x "$PY" ] || fail "no interpreter at $PY"
"$PY" -V

echo "PROGRESS 3/5 list what is present, install only what is missing"
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/fold_pip_before.txt"
wc -l < "$RUN_ROOT/env/fold_pip_before.txt"
if ! "$PY" -c "import boltz" >/dev/null 2>&1; then
  PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir boltz || fail "pip install boltz"
else
  echo "present: boltz"
fi
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/fold_pip_after.txt"
"$PY" -c "import boltz, torch, sys; print('boltz', boltz.__file__); print('torch', torch.__version__, torch.version.cuda); print('exe', sys.executable)" \
  || fail "folding env does not import"

echo "PROGRESS 4/5 stage the weights outside any GPU allocation"
# boltz downloads its checkpoint and CCD on first use; force that here.
cat > "$RUN_ROOT/env/_warm.fasta" <<'EOF'
>A|protein|empty
DIQMTQSPSSLSASVGDRVTITCRASQSISSYLNWYQQKPGKAPKLLIYAASSLQSGVPSRFSGSGSGTDFTLTISSLQPEDFATYYCQQSYSTPLTFGGGTKVEIK
EOF
timeout -k 120 7200 "$ENV_DIR/bin/boltz" predict "$RUN_ROOT/env/_warm.fasta" \
    --cache "$BOLTZ_CACHE" --accelerator cpu --output_format pdb \
    --out_dir "$RUN_ROOT/env/_warm_out" --num_workers 2 \
    > "$RUN_ROOT/env/boltz_warm.log" 2>&1
WRC=$?
echo "warm-up exit code = $WRC (a CPU-only prediction may be slow or fail; the point is the download)"
du -sh "$BOLTZ_CACHE"
ls -la "$BOLTZ_CACHE" | head -20

echo "PROGRESS 5/5 verify the weights landed"
NW=$(find "$BOLTZ_CACHE" -type f \( -name '*.ckpt' -o -name '*.pt' -o -name '*.pkl' \) | wc -l)
echo "weight-like files in cache: $NW"
[ "$NW" -ge 1 ] || fail "no model weights in $BOLTZ_CACHE after warm-up"
find "$BOLTZ_CACHE" -type f -size +1M -printf '%s  %p\n' | sort -rn | head -10
echo "STAGE_OK 05a_fold_env"
