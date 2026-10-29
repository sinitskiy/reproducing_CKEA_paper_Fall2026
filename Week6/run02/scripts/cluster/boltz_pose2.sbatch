#!/bin/bash
# AGENTS.md 5.2 / C.7 - Boltz-2 structure prediction, on GPU.
# Reference rows first (C.7), then the interior linear candidates.
#SBATCH --job-name=pd1-boltz-p2
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --signal=B:USR1@300
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
PY=$ENVDIR/bin/python
R=/home/$USER/hpcjobs/pd1
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export BOLTZ_CACHE=/scratch/$USER/boltz_cache
mkdir -p $BOLTZ_CACHE $R/results/structures $R/results/structures_pose2 $R/logs
echo "host=$(hostname -f) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader
df -h /scratch | tail -1

TEL=$R/logs/telemetry_boltz_${SLURM_JOB_ID}.csv
echo "timestamp,util_gpu_pct,mem_used_mib,temp_c,power_w" > $TEL
( while true; do nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu,power.draw \
    --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> $TEL 2>/dev/null; sleep 15; done ) &
SAMPLER=$!
cleanup(){ kill $SAMPLER 2>/dev/null; }
trap cleanup EXIT TERM INT

IN=$R/results/boltz_inputs
OUT=${BOLTZ_OUT:-$R/results/structures_pose2}
ORDER=$(ls $IN/nivo_true__complex.yaml $IN/pembro_true__complex.yaml $IN/cand_lin_0.20__complex.yaml $IN/cand_lin_0.50__complex.yaml $IN/cand_lin_0.80__complex.yaml 2>/dev/null)
echo "to predict: $(echo "$ORDER" | wc -l) yaml files"
i=0
for f in $ORDER; do
  i=$((i+1)); b=$(basename $f .yaml)
  # Guard on the actual OUTPUT, not on the directory: boltz creates
  # boltz_results_<name>/ before it can fail, so a directory test skips inputs that
  # produced nothing. Measured in job 11393207, which skipped all 22 on empty dirs.
  if ls "$OUT/boltz_results_${b}"/predictions/*/*_model_0.cif >/dev/null 2>&1; then
    echo "PROGRESS skip=$b (model_0.cif already present)"; continue
  fi
  echo "PROGRESS predict=$i name=$b t=$(date -Is)"
  for attempt in 1 2; do          # C.7: one retry, then record not completed
    # `python -m boltz` does not work: the package has no __main__ (measured in job
    # 11364183, "No module named boltz.__main__"). Use the console entry point.
    PYTHONUNBUFFERED=1 $ENVDIR/bin/boltz predict "$f" --out_dir "$OUT" --cache "$BOLTZ_CACHE" \
        --use_msa_server --output_format mmcif --override \
        --seed ${BOLTZ_SEED:-2} --devices 1 --accelerator gpu --no_kernels \
        > $R/logs/boltz_p2_${b}_try${attempt}.log 2>&1
    rc=$?
    if [ $rc -eq 0 ]; then echo "PROGRESS ok=$b attempt=$attempt"; break; fi
    echo "PROGRESS FAIL=$b attempt=$attempt rc=$rc"
    tail -5 $R/logs/boltz_p2_${b}_try${attempt}.log
  done
  [ $rc -ne 0 ] && echo "NOT_COMPLETED name=$b rc=$rc (see logs/boltz_p2_${b}_try2.log)"
done
echo "BOLTZ_BATCH_DONE $(date -Is)"
