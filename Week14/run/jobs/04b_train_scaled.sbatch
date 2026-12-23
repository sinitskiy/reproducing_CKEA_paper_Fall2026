#!/bin/bash -l
#SBATCH --job-name=ckea-trsc
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
# Budget line 3 of BUDGET_PLAN.md: 16 GPU-hours for CKEA training.
# The gpu partition caps at 8 h, so this runs as repeated resumable segments;
# train_ckea.py checkpoints every epoch and reloads on the next submission.

set -uo pipefail
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
OUT="$RUN_ROOT/results/train_scaled"
# Baked in, not exported: the connector submits with --export=ALL, so the login
# node's environment would win over anything passed through the environment.
SEED=20261221                 # source: chosen by me; recorded, and the only seed used
EPOCHS=200                    # source: pgae168, "trained with the ZINC250K dataset for 200 epochs"
LATENT_RMS=1.0                # source: chosen by me, on the measured gate failure of
                              # the unscaled run. PROJECT.md: "adjust the m-MMD weight
                              # or latent scaling (report the value used)". 1.0 puts the
                              # latent at the prior's own per-dimension scale, so the
                              # latent-to-noise ratio is 1 instead of the measured 0.37.
MAX_SECONDS=6300              # source: inferred, 1.75 h of the 2 h walltime, leaving
                              # 15 min for the final checkpoint and validation.
                              # A 2 h request backfills on this queue; an 8 h one was
                              # estimated to wait 2.2 h (measured, squeue --start).
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "partition=${SLURM_JOB_PARTITION:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-?}"
scontrol show job "${SLURM_JOB_ID}" | grep -E "TimeLimit|TRES|Partition|NodeList" || true
module load cuda/12.8.0 || fail "module load cuda"
nvidia-smi || fail nvidia-smi
mkdir -p "$OUT" || fail mkdir
start_telemetry "$OUT/telemetry_${SLURM_JOB_ID}.csv" 30

echo "PROGRESS 1/4 inputs"
[ -s "$RUN_ROOT/dataset/antibodies.parquet" ] || fail "dataset missing"
[ -s "$RUN_ROOT/dataset/dataset_report.json" ] || fail "dataset report missing"
if [ -s "$OUT/checkpoint.pt" ]; then
  echo "RESUMING from $OUT/checkpoint.pt ($(stat -c %s "$OUT/checkpoint.pt") B)"
else
  echo "no checkpoint yet; starting from scratch"
fi

echo "PROGRESS 2/4 train"
"$PY" -I "$RUN_ROOT/src/train_ckea.py" \
    --dataset "$RUN_ROOT/dataset" --out "$OUT" \
    --seed "$SEED" --epochs "$EPOCHS" --max-seconds "$MAX_SECONDS" \
    --latent-rms "$LATENT_RMS"
RC=$?
echo "train_ckea.py exit code = $RC"

echo "PROGRESS 3/4 artifacts the stage was meant to produce"
for f in checkpoint.pt training_curve.csv validation.csv train_meta.json \
         mmd_bandwidth_calibration.json env_attestation_train.json; do
  [ -s "$OUT/$f" ] || fail "expected artifact missing: $OUT/$f (train rc=$RC)"
  echo "  $f $(stat -c %s "$OUT/$f") B"
done
echo "curve rows: $(wc -l < "$OUT/training_curve.csv")"
echo "validation rows: $(wc -l < "$OUT/validation.csv")"
tail -3 "$OUT/validation.csv"

echo "PROGRESS 4/4 telemetry"
echo "telemetry rows: $(wc -l < "$OUT/telemetry_${SLURM_JOB_ID}.csv")"
[ "$RC" -eq 0 ] || fail "training exited $RC"
echo "STAGE_OK 04b_train"
