#!/bin/bash
# AGENTS.md 4.4 / 6.3 - CVAE training, rung 1 of the walltime ladder (2 h).
# Resumable: re-submitting this script continues from results/ckpt_main.pt.
#SBATCH --job-name=pd1-mitig
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --signal=B:USR1@300
set -o pipefail
ENVDIR=/scratch/$USER/envs/pd1
PY=$ENVDIR/bin/python
R=/home/$USER/hpcjobs/pd1
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
mkdir -p $R/results $R/logs
echo "host=$(hostname -f) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader

TEL=$R/logs/telemetry_train_${SLURM_JOB_ID}.csv
echo "timestamp,util_gpu_pct,mem_used_mib,temp_c,power_w" > $TEL
( while true; do
    nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu,power.draw \
      --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> $TEL 2>/dev/null
    sleep 15
  done ) &
SAMPLER=$!
cleanup() { kill $SAMPLER 2>/dev/null; }
trap cleanup EXIT TERM INT
trap 'echo "BATCH TRAP USR1 -> forwarding"; kill -USR1 $PYPID 2>/dev/null' USR1

$PY -u $R/scripts/model/train.py \
  --corpus $R/data/corpus/corpus.tsv \
  --outdir $R/results \
  --epochs ${EPOCHS:-150} --batch 256 --lr 3e-4 \
  --latent 64 --d_model 256 --nlayers 4 --nhead 8 --dff 1024 --dropout 0.1 \
  --beta_max 0.3 --beta_warmup_epochs 30 --free_bits 0.05 \
  --w_vh 1.0 --w_vl 3.0 --seed 20251023 \
  --walltime_s 7200 --shutdown_margin_s 420 --tag mitig &
PYPID=$!
# See job 11348031: `wait` returns 128+signum as soon as the USR1 trap fires,
# while the child is still writing its checkpoint. Re-wait until it is gone.
wait $PYPID; RC=$?
while kill -0 $PYPID 2>/dev/null; do sleep 2; done
wait $PYPID 2>/dev/null; RC=$?
echo "rc=$RC finished=$(date -Is)"
echo "TELEMETRY rows: $(wc -l < $TEL)"
