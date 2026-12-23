#!/bin/bash -l
#SBATCH --job-name=ckea-genov
#SBATCH --partition=gpu-short
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:30:00
#SBATCH --output=%x_%j.out
# Budget line 4 of BUDGET_PLAN.md: <= 0.5 GPU-hours.
#
# OVERRIDE VARIANT. jobs/04c_interpolate_scaled.sbatch is the as-specified job
# and stays unmodified; it ran as job 12795876 and failed the gate on
# pembrolizumab (aligned identity 0.881, 2/6 CDRs exact) while passing on
# nivolumab (0.991, 6/6 CDRs exact).
#
# This variant passes --proceed-on-failed-gate. That override was granted by
# the operator on 2026-12-22 ("Proceed with caveat"); see the entry of that
# date in ledger/decisions.md. The gate verdict is still computed and written
# to reconstruction_gate.json, so the failure stays in the record; it no longer
# stops generation. P2N_1 is the model's decode of pembrolizumab's latent
# position, not pembrolizumab.

set -uo pipefail
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
# ANARCI shells out to hmmscan, which lives in the env bin and not on the
# job PATH. Measured: without this the CDR comparison in the gate dies with
# FileNotFoundError: 'hmmscan' and reports cdrs_exact=None.
export PATH="$RUN_ROOT/env/conda/bin:$PATH"
CKPT="$RUN_ROOT/results/train_scaled/checkpoint.pt"
OUT="$RUN_ROOT/generated_override"
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "partition=${SLURM_JOB_PARTITION:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-?}"
module load cuda/12.8.0 || fail "module load cuda"
nvidia-smi || fail nvidia-smi
mkdir -p "$OUT" || fail mkdir
start_telemetry "$OUT/telemetry_${SLURM_JOB_ID}.csv" 10

echo "PROGRESS 1/4 inputs"
[ -s "$CKPT" ] || fail "no trained checkpoint at $CKPT"
echo "checkpoint $(stat -c %s "$CKPT") B, modified $(stat -c %y "$CKPT")"
[ -s "$RUN_ROOT/dataset/endpoints.json" ] || fail "endpoints.json missing"

echo "PROGRESS 2/4 reconstruction gate and interpolation"
"$PY" -I "$RUN_ROOT/src/interpolate.py" \
    --checkpoint "$CKPT" --dataset "$RUN_ROOT/dataset" --out "$OUT" \
    --proceed-on-failed-gate
RC=$?
echo "interpolate.py exit code = $RC"

echo "PROGRESS 3/4 artifacts"
[ -s "$OUT/reconstruction_gate.json" ] || fail "no gate verdict written (rc=$RC)"
cat "$OUT/reconstruction_gate.json"
if [ "$RC" -ne 0 ]; then
  echo "FAIL: interpolate.py exited $RC even with the override; see above." >&2
  exit "$RC"
fi
echo "NOTE: gate verdict above is advisory here; override recorded in ledger/decisions.md"
for f in designs.json designs.fasta; do
  [ -s "$OUT/$f" ] || fail "expected artifact missing: $OUT/$f"
done
echo "latent vectors written: $(ls -1 "$OUT"/latent_P2N_*.npy 2>/dev/null | wc -l)"
[ "$(ls -1 "$OUT"/latent_P2N_*.npy 2>/dev/null | wc -l)" -eq 6 ] || fail "expected 6 latent vectors"
cat "$OUT/designs.json"

echo "PROGRESS 4/4 telemetry"
echo "telemetry rows: $(wc -l < "$OUT/telemetry_${SLURM_JOB_ID}.csv")"
echo "STAGE_OK 04c_interpolate"
