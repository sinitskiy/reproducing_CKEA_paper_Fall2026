#!/bin/bash -l
# login shell: `module` is only defined by the login profile on Explorer (measured this session)
#SBATCH --job-name=ckea-env
#SBATCH --partition=courses
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
# CPU-only: environment builds cost zero GPU-hours (AGENTS_explorer.md, gpu-env-build skill).

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"   # source: RUN_ID from `connector.py start`, this session
ENV_DIR="$RUN_ROOT/env/conda"
# Caches off /home, per AGENTS_explorer.md "Quota"
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
export CONDA_PKGS_DIRS=/scratch/$USER/conda_pkgs
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$TORCH_HOME" "$CONDA_PKGS_DIRS" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/6 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"

echo "PROGRESS 1/6 modules"
module load miniconda3/25.9.1 || fail "module load miniconda3"
module load cuda/12.8.0 || fail "module load cuda/12.8.0"   # H200 nodes carry the 12.8 driver (AGENTS_explorer / gpu-env-build skill)
module list 2>&1
echo "conda = $(command -v conda)"
nvcc --version 2>&1 | tail -2

echo "PROGRESS 2/6 what the base environment already has (do not reinstall it)"
BASEPY="$(command -v python3)"
echo "base python = $BASEPY"
"$BASEPY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/base_pip_freeze.txt"
echo "base packages: $(wc -l < "$RUN_ROOT/env/base_pip_freeze.txt")"
grep -iE '^(torch|numpy|pandas|biopython|scipy)==' "$RUN_ROOT/env/base_pip_freeze.txt" || echo "(none of torch/numpy/pandas/biopython/scipy in base)"

echo "PROGRESS 3/6 create or reuse the project environment"
if [ -x "$ENV_DIR/bin/python" ]; then
  echo "REUSE: $ENV_DIR already exists"
else
  # --override-channels -c conda-forge: the Anaconda defaults channels require
  # accepting their Terms of Service, which is the operator's decision, not mine.
  # conda-forge needs no acceptance and carries everything this run installs.
  conda create -y -p "$ENV_DIR" --override-channels -c conda-forge python=3.11 \
    || fail "conda create"
fi
PY="$ENV_DIR/bin/python"
[ -x "$PY" ] || fail "no interpreter at $PY"
echo "project python = $PY"
"$PY" -V || fail "project python broken"
echo "pip destination check:"
"$PY" -m pip --version || fail "pip missing in project env"

echo "PROGRESS 4/6 list what the project env already has, then install only what is missing"
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/project_pip_freeze_before.txt"
wc -l < "$RUN_ROOT/env/project_pip_freeze_before.txt"

need() { "$PY" -c "import $1" >/dev/null 2>&1 && echo "present: $1" && return 1 || { echo "missing: $1"; return 0; }; }

# torch for H200 (compute capability 9.0) needs a cu12.8 build.
# source: torch cu128 wheel index, matched to the cuda/12.8.0 module above
if need torch; then
  PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir \
    --index-url https://download.pytorch.org/whl/cu128 torch || fail "pip install torch"
fi
# pyarrow: pandas 3.x has no built-in parquet writer (measured: the env resolved to pandas 3.1.2)
# MDAnalysis: trajectory analysis for the ED maps (PBC reconstruction, alignment)
for pkg in numpy pandas scipy pyarrow MDAnalysis; do
  if need "$pkg"; then PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir "$pkg" || fail "pip install $pkg"; fi
done
if need Bio; then PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir biopython || fail "pip install biopython"; fi
if need anarci; then
  conda install -y -p "$ENV_DIR" --override-channels -c conda-forge -c bioconda anarci hmmer \
    || echo "WARN: conda anarci install failed; the dataset builder will say so and stop"
fi

"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/project_pip_freeze_after.txt"
echo "project packages after: $(wc -l < "$RUN_ROOT/env/project_pip_freeze_after.txt")"
diff "$RUN_ROOT/env/project_pip_freeze_before.txt" "$RUN_ROOT/env/project_pip_freeze_after.txt" | head -40

echo "PROGRESS 5/6 verify the interpreter that installs is the interpreter that runs"
"$PY" - <<'EOF' || exit 1
import sys, importlib
print("executable:", sys.executable)
print("version:", sys.version)
ok = True
for mod in ("torch", "numpy", "pandas", "scipy", "Bio"):
    try:
        m = importlib.import_module(mod)
        print(f"  {mod:10s} {getattr(m, '__version__', '?'):20s} {getattr(m, '__file__', '?')}")
    except Exception as e:
        print(f"  {mod:10s} IMPORT FAILED: {e}")
        ok = False
try:
    import anarci
    print("  anarci     present", anarci.__file__)
except Exception as e:
    print("  anarci     IMPORT FAILED:", e)
    ok = False
import torch
print("torch built for CUDA:", torch.version.cuda)
print("torch.cuda.is_available() on this CPU node:", torch.cuda.is_available(), "(False is expected here)")
sys.exit(0 if ok else 1)
EOF
RC=$?
[ "$RC" -eq 0 ] || fail "environment verification failed with rc=$RC"

echo "PROGRESS 6/6 record the resolved environment beside the results"
cp "$RUN_ROOT/env/project_pip_freeze_after.txt" "$RUN_ROOT/env/resolved_environment.txt" || fail "copy freeze"
echo "STAGE_OK 02_build_env"
