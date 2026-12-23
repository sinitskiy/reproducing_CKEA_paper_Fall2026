#!/bin/bash -l
#SBATCH --job-name=ckea-cplx
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
# CPU-only. Zero GPU-hours. Superposition and contact counting only.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
export PATH="$RUN_ROOT/env/conda/bin:$PATH"
OUT="$RUN_ROOT/complexes"

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/3 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
NM=$(ls -1 "$RUN_ROOT/fold/models"/*.pdb 2>/dev/null | wc -l)
echo "folded models available: $NM"
[ "$NM" -eq 8 ] || fail "expected 8 folded Fv models, found $NM"
for f in 5GGS 5WT9 4ZQK; do
  [ -s "$RUN_ROOT/data/pdb/$f.cif" ] || fail "missing template $f.cif"
done

echo "PROGRESS 1/3 build both docking poses for every antibody"
"$PY" -I "$RUN_ROOT/src/build_complexes.py" \
    --templates "$RUN_ROOT/data/pdb" \
    --folded "$RUN_ROOT/fold/models" \
    --out "$OUT"
RC=$?
echo "build_complexes.py exit code = $RC"

echo "PROGRESS 2/3 artifacts"
ls -la "$OUT" | head -40
N=$(ls -1 "$OUT"/*.pdb 2>/dev/null | wc -l)
echo "complexes written: $N"
[ -s "$OUT/complexes_report.json" ] || echo "NOTE: no complexes_report.json"
[ "$RC" -eq 0 ] || fail "build_complexes.py failed (rc=$RC)"
# 8 antibodies x 2 binding modes = 16, plus the three reference complexes
# PROJECT.md names (4ZQK PD-1/PD-L1, 5GGS pembrolizumab, 5WT9 nivolumab) = 19
[ "$N" -eq 19 ] || fail "expected 19 complexes (16 modelled + 3 references), got $N"

echo "PROGRESS 3/3 done"
echo "STAGE_OK 05c_build_complexes"
