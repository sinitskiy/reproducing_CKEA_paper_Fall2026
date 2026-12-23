#!/bin/bash -l
#SBATCH --job-name=ckea-fold
#SBATCH --partition=gpu-short
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#SBATCH --exclude=c2204,c2205,c2206,c2207,d1002,d1007,d1009,d1010,d1011,d1012,d1013,d1015,d1017,d1019,d1020,d1022,d1025,d1027
# The exclude list is every v100 and t4 node in the gpu/gpu-short partitions.
# Measured (job 12819177): this project's torch builds carry no compute
# capability 7.0 kernels, so a v100 raises cudaErrorNoKernelImageForDevice at
# the first kernel launch. Excluding them by name lets the job ask for a plain
# `gpu:1` and take whichever a100 (d1026/d1028/d1029) or h200 (d4052-d4055)
# frees first, instead of queueing behind one GPU type while the other is idle.
# Budget line 5 of BUDGET_PLAN.md: <= 4.0 GPU-hours for structure prediction.
# Weights were staged in 05a, a CPU job, so no GPU time is spent on bandwidth.

set -uo pipefail
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
FOLDPY="$RUN_ROOT/env/fold/bin/boltz"
export BOLTZ_CACHE="$RUN_ROOT/env/boltz_cache"
IN="$RUN_ROOT/fold/inputs"
OUTD="$RUN_ROOT/fold/out"
FOLDED="$RUN_ROOT/fold/models"
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/5 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
echo "partition=${SLURM_JOB_PARTITION:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-?}"
scontrol show job "${SLURM_JOB_ID}" | grep -E "TimeLimit|TRES|Partition|NodeList" || true
module load cuda/12.8.0 || fail "module load cuda"
nvidia-smi || fail nvidia-smi
[ -x "$FOLDPY" ] || fail "no boltz at $FOLDPY (run 05a first)"
mkdir -p "$IN" "$OUTD" "$FOLDED" || fail mkdir
start_telemetry "$OUTD/telemetry_${SLURM_JOB_ID}.csv" 15

echo "PROGRESS 1/5 write one FASTA per antibody from designs.fasta"
"$RUN_ROOT/env/conda/bin/python" -I - <<'EOF' || fail "could not write boltz inputs"
import pathlib, sys
root = pathlib.Path("/scratch/" + __import__("os").environ["USER"] + "/ckea-pd1-20261221")
src = root / "generated_override" / "designs.fasta"   # gate-override run; see ledger/decisions.md 2026-12-22
dst = root / "fold" / "inputs"
dst.mkdir(parents=True, exist_ok=True)
name = None; n = 0
for line in src.read_text().splitlines():
    if line.startswith(">"):
        name = line[1:].split()[0]
        continue
    if not line.strip() or name is None:
        continue
    vl, vh = line.strip().split(">")
    # Boltz single-sequence mode: '|empty' means no MSA is supplied
    (dst / f"{name}.fasta").write_text(
        f">H|protein|empty\n{vh}\n>L|protein|empty\n{vl}\n")
    n += 1
    name = None
print(f"wrote {n} boltz inputs")
sys.exit(0 if n > 0 else 1)
EOF
NIN=$(ls -1 "$IN"/*.fasta 2>/dev/null | wc -l)
echo "inputs: $NIN"
[ "$NIN" -gt 0 ] || fail "no boltz inputs written"

echo "PROGRESS 2/5 predict"
# --no_kernels: measured (job 12821263) that boltz's fused triangular-multiply
# path imports cuequivariance_torch, which this env does not have, and every
# prediction died with ModuleNotFoundError inside the pairformer. The flag
# selects the reference implementation instead. It is slower but numerically
# the intended path, and eight small Fv predictions do not need the fused one.
i=0
for f in "$IN"/*.fasta; do
  nm=$(basename "$f" .fasta); i=$((i+1))
  if [ -s "$FOLDED/$nm.pdb" ]; then echo "PROGRESS fold $i/$NIN $nm cached"; continue; fi
  echo "PROGRESS fold $i/$NIN $nm"
  timeout -k 120 2400 "$FOLDPY" predict "$f" --cache "$BOLTZ_CACHE" \
      --out_dir "$OUTD" --output_format pdb --accelerator gpu --devices 1 \
      --num_workers 4 --override --no_kernels > "$OUTD/${nm}.log" 2>&1
  RC=$?
  echo "  boltz exit code = $RC"
  # judge by the artifact, not the exit code alone (AGENTS_gpu.md)
  M=$(find "$OUTD" -name "*${nm}*model_0.pdb" -o -name "${nm}_model_0.pdb" | head -1)
  if [ -z "$M" ]; then
    M=$(find "$OUTD/boltz_results_${nm}" -name "*.pdb" 2>/dev/null | head -1)
  fi
  if [ -n "$M" ] && [ -s "$M" ]; then
    cp "$M" "$FOLDED/$nm.pdb"
    echo "  model -> $FOLDED/$nm.pdb ($(grep -c '^ATOM' "$FOLDED/$nm.pdb") atoms)"
  else
    echo "  WARN: no model produced for $nm (rc=$RC); see $OUTD/${nm}.log"
  fi
done

echo "PROGRESS 3/5 keep the geometries, and the confidence files beside them"
find "$OUTD" -name "confidence*.json" -exec cp {} "$FOLDED/" \; 2>/dev/null
ls -la "$FOLDED" | head -40

echo "PROGRESS 4/5 completeness"
NOUT=$(ls -1 "$FOLDED"/*.pdb 2>/dev/null | wc -l)
echo "models produced: $NOUT of $NIN"
[ "$NOUT" -eq "$NIN" ] || fail "only $NOUT of $NIN models produced"

echo "PROGRESS 5/5 telemetry"
echo "telemetry rows: $(wc -l < "$OUTD/telemetry_${SLURM_JOB_ID}.csv")"
echo "STAGE_OK 05b_fold"
