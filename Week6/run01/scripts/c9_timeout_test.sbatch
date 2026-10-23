#!/bin/bash
#SBATCH --job-name=pd1-c9test
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --signal=B:USR1@60
#SBATCH --output=%x_%j.out
# AGENTS.md 6.3 shutdown margin: Slurm sends SIGUSR1 to the batch shell 300 s before the
# walltime cap; the trap forwards it to the trainer, which finishes the current epoch,
# writes a checkpoint and exits cleanly. A self-imposed deadline inside the loop
# (--deadline_s) is the belt-and-braces second mechanism.
# partition / gres / account / time are supplied on the sbatch command line.
set -x
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
PY=/scratch/$USER/envs/pd1/bin/python
cd $HOME/hpcjobs/pd1b

TAG=${TAG:-main}
EPOCHS=${EPOCHS:-60}
DEADLINE=${DEADLINE:-0}
EXTRA=${EXTRA:-}

nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
TELEMETRY=$HOME/hpcjobs/pd1b/results/telemetry_${SLURM_JOB_ID}.csv
mkdir -p $HOME/hpcjobs/pd1b/results
echo "timestamp,gpu_idx,util_gpu_pct,util_mem_pct,mem_used_mib,mem_total_mib,temp_c,power_w" > "$TELEMETRY"
( while true; do
    nvidia-smi --query-gpu=index,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw \
      --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> "$TELEMETRY" 2>/dev/null
    sleep 10
  done ) &
SAMPLER=$!
cleanup () { kill $SAMPLER 2>/dev/null; }
trap cleanup EXIT TERM INT

$PY -u scripts/cvae.py --corpus data/corpus_paired_human.tsv --outdir results \
    --tag "$TAG" --epochs "$EPOCHS" --deadline_s "$DEADLINE" $EXTRA &
TRAINER=$!
trap 'echo "USR1 -> forwarding to trainer $TRAINER"; kill -USR1 $TRAINER' USR1
# bash `wait` RETURNS when a trapped signal arrives (exit status 128+signo) even though
# the child is still alive. Job 11292022 exited at that point and killed the trainer
# before it could checkpoint. Re-wait until the trainer has actually exited.
wait $TRAINER
RC=$?
while [ $RC -gt 128 ] && kill -0 $TRAINER 2>/dev/null; do
  echo "wait interrupted by signal (rc=$RC), trainer $TRAINER still running - waiting again"
  wait $TRAINER
  RC=$?
done
echo "TRAINER_EXIT=$RC"
exit $RC
