#!/bin/bash -l
#SBATCH --job-name=ckea-probe
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:25:00
#SBATCH --output=%x_%j.out
# First GPU job of the run. Budget line 1+2 of BUDGET_PLAN.md: <= 1.0 GPU-hour.

set -uo pipefail
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false   # AGENTS_gpu.md, in case anything pulls in JAX

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
OUT="$RUN_ROOT/results/probe"
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "SLURM_JOB_PARTITION=${SLURM_JOB_PARTITION:-?} SLURM_JOB_GPUS=${SLURM_JOB_GPUS:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-?}"
scontrol show job "${SLURM_JOB_ID}" | grep -E "TimeLimit|TRES|Partition|NodeList" || true

echo "PROGRESS 1/4 modules and device"
module load cuda/12.8.0 || fail "module load cuda/12.8.0"
nvidia-smi || fail "nvidia-smi"
mkdir -p "$OUT" || fail mkdir
start_telemetry "$OUT/telemetry_${SLURM_JOB_ID}.csv" 10

echo "PROGRESS 2/4 max_len from the dataset this run built"
MAXLEN=$("$PY" -I -c "import json,sys;r=json.load(open('$RUN_ROOT/dataset/dataset_report.json'));print(int(r['token_length']['max'])+2)") \
  || fail "could not read max_len from dataset_report.json"
echo "max_len = $MAXLEN (measured from the dataset)"

echo "PROGRESS 3/4 attest and probe"
"$PY" -I "$RUN_ROOT/src/gpu_probe.py" --max-len "$MAXLEN" --out "$OUT"
RC=$?
[ "$RC" -eq 0 ] || fail "gpu_probe.py exited $RC"

echo "PROGRESS 4/4 artifacts"
[ -s "$OUT/env_attestation.json" ] || fail "env_attestation.json missing"
[ -s "$OUT/telemetry_${SLURM_JOB_ID}.csv" ] || fail "telemetry csv missing"
echo "telemetry rows: $(wc -l < "$OUT/telemetry_${SLURM_JOB_ID}.csv")"
echo "STAGE_OK 04_gpu_probe"
