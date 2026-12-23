#!/bin/bash -l
#SBATCH --job-name=ckea-gencpu
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
# CPU VARIANT. Costs ZERO GPU-hours.
#
# Measured reason (job 12819177, FAILED in 00:01:17): the env's
# torch 2.11.0+cu128 ships no compute-capability 7.0 kernels, so every V100 on
# this cluster raises
#   torch.AcceleratorError: CUDA error: no kernel image is available
# at the first embedding lookup. The A100/H200 nodes that do work were fully
# allocated. This job is eight greedy decodes of a 261-token sequence through a
# 6-layer decoder; it does not need a GPU at all, and interpolate.py already
# falls back to CPU when torch.cuda.is_available() is False. Running it here
# removes it from the GPU budget entirely rather than queueing for hardware it
# does not need (PROJECT.md: do not request more powerful GPUs than needed).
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
export CUDA_VISIBLE_DEVICES=""   # force the CPU path explicitly, do not rely on the absence of a gres
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "partition=${SLURM_JOB_PARTITION:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-unset}"
echo "CPU-only job: no cuda module, no GPU requested"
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
