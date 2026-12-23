#!/bin/bash -l
#SBATCH --job-name=ckea-data
#SBATCH --partition=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=%x_%j.out
# CPU-only: costs zero GPU-hours.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"   # source: RUN_ID from `connector.py start`
SRC="$RUN_ROOT/src"
PY="$RUN_ROOT/env/conda/bin/python"
# ANARCI shells out to hmmscan, which lives in the env's bin, not on the
# job's PATH (measured: the first attempt failed with FileNotFoundError:
# 'hmmscan'). Put the env's bin first so the binaries match the interpreter.
export PATH="$RUN_ROOT/env/conda/bin:$PATH"

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/3 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
[ -x "$PY" ] || fail "no project interpreter at $PY (run 02_build_env first)"
"$PY" -c "import torch,numpy,pandas,anarci,sys;print('interpreter',sys.executable)" || fail "project env incomplete"

echo "PROGRESS 1/3 inputs present"
for p in "$RUN_ROOT/data/oas_paired/files" "$RUN_ROOT/data/therasabdab/thera_sabdab.csv" "$RUN_ROOT/data/pdb/5GGS.cif" "$RUN_ROOT/data/pdb/5WT9.cif" "$RUN_ROOT/data/pdb/4ZQK.cif"; do
  [ -e "$p" ] || fail "missing input $p"
done
echo "oas units: $(ls -1 "$RUN_ROOT/data/oas_paired/files"/*.csv.gz | wc -l)"

echo "PROGRESS 2/3 build dataset"
mkdir -p "$RUN_ROOT/dataset" || fail mkdir
# -I: isolated, so nothing is imported from the data directory
"$PY" -I "$SRC/build_dataset.py" \
    --oas-dir "$RUN_ROOT/data/oas_paired/files" \
    --thera   "$RUN_ROOT/data/therasabdab/thera_sabdab.csv" \
    --pdb-dir "$RUN_ROOT/data/pdb" \
    --out     "$RUN_ROOT/dataset"
RC=$?
[ "$RC" -eq 0 ] || fail "build_dataset.py exited $RC"

echo "PROGRESS 3/3 artifacts the stage was meant to produce"
for f in antibodies.fasta antibodies.parquet medicine_likeness.json endpoints.json dataset_report.json; do
  p="$RUN_ROOT/dataset/$f"
  [ -s "$p" ] || fail "expected artifact missing or empty: $p"
  echo "  $f $(stat -c %s "$p") B"
done
echo "records in fasta: $(grep -c '^>' "$RUN_ROOT/dataset/antibodies.fasta")"
echo "STAGE_OK 03_build_dataset"
