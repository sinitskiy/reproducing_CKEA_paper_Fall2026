#!/bin/bash -l
#SBATCH --job-name=ckea-edenv
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#
# CPU-only. Zero GPU-hours.
#
# Measured (job 12849395): the project environment has no MDAnalysis. It was
# listed as present in an earlier attestation of mine; that was wrong, and
# `python -c "import MDAnalysis"` raises ModuleNotFoundError. The error was
# only reached now because this is the first stage that needs it.
#
# It goes in a SEPARATE environment rather than into env/conda. The training
# environment is the one the CKEA results were produced in and its package
# set is attested in env_attestation_train.json; MDAnalysis pins numpy, and
# letting a resolver move numpy there would invalidate that attestation for
# no benefit. The same reasoning kept the folding environment separate.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
ENV_DIR="$RUN_ROOT/env/analysis"
export PIP_CACHE_DIR=/scratch/$USER/pip
export CONDA_PKGS_DIRS=/scratch/$USER/conda_pkgs
mkdir -p "$PIP_CACHE_DIR" "$CONDA_PKGS_DIRS" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
module load miniconda3/25.9.1 || fail "module load miniconda3"

echo "PROGRESS 1/4 create the analysis environment"
if [ -x "$ENV_DIR/bin/python" ]; then
  echo "REUSE: $ENV_DIR exists"
else
  conda create -y -p "$ENV_DIR" --override-channels -c conda-forge python=3.11 \
    || fail "conda create"
fi
PY="$ENV_DIR/bin/python"
[ -x "$PY" ] || fail "no interpreter at $PY"
"$PY" -V

echo "PROGRESS 2/4 install what the analysis needs"
for pkg in MDAnalysis biopython; do
  mod=$pkg; [ "$pkg" = "biopython" ] && mod=Bio
  if "$PY" -c "import $mod" >/dev/null 2>&1; then
    echo "present: $pkg"
  else
    PYTHONNOUSERSITE=1 "$PY" -m pip install --no-cache-dir "$pkg" \
      || fail "pip install $pkg"
  fi
done

echo "PROGRESS 3/4 attest"
"$PY" -m pip list --format=freeze 2>/dev/null | sort > "$RUN_ROOT/env/analysis_pip.txt"
grep -iE "^(mdanalysis|numpy|scipy|biopython|griddataformats)" "$RUN_ROOT/env/analysis_pip.txt"
"$PY" -c "
import MDAnalysis, numpy, Bio, sys, json, platform
print('MDAnalysis', MDAnalysis.__version__)
print('numpy', numpy.__version__)
print('biopython', Bio.__version__)
print('exe', sys.executable)
json.dump({'python': platform.python_version(),
           'MDAnalysis': MDAnalysis.__version__,
           'numpy': numpy.__version__,
           'biopython': Bio.__version__,
           'executable': sys.executable},
          open('$RUN_ROOT/env/env_attestation_analysis.json','w'), indent=2)
" || fail "analysis env does not import"

echo "PROGRESS 4/4 check it can open one of this run's trajectories"
# An import is not proof it can read what we produced. Open a real one.
D=$(ls -d "$RUN_ROOT"/md/systems/*/ | head -1)
"$PY" -c "
import MDAnalysis as mda
u = mda.Universe('$D/prod.tpr', '$D/prod.part0001.xtc')
print('universe:', len(u.atoms), 'atoms,', len(u.trajectory), 'frames from $D')
assert len(u.trajectory) > 10
" || fail "analysis env cannot open this run's trajectories"
echo "STAGE_OK 08a_analysis_env"
