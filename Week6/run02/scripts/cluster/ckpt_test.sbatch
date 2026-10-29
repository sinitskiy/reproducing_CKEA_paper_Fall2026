#!/bin/bash
# AGENTS.md C.9 - deliberate-timeout test. --time=00:05:00 with a workload that
# outlives it; --signal=B:USR1@60 trapped so the python process checkpoints.
# Syntax --signal=[{R|B}:]<sig_num>[@sig_time] verified against `man sbatch` on
# Explorer (6.3 requires this verification before relying on it).
#SBATCH --job-name=pd1-ckpttest
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --signal=B:USR1@60
set -o pipefail
ENVDIR=/scratch/$USER/envs/pd1
PY=$ENVDIR/bin/python
R=/home/$USER/hpcjobs/pd1
mkdir -p $R/results
echo "host=$(hostname -f) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name,compute_cap --format=csv,noheader
trap 'echo "BATCH TRAP: forwarding USR1"; kill -USR1 $PYPID 2>/dev/null' USR1
# 200 steps x ~2s = ~400s of work in a 300s walltime -> guaranteed to be cut short.
$PY -u $R/scripts/cluster/ckpt_resume_test.py $R/results/ckpt_test.pt 200 10000 &
PYPID=$!
# `wait` returns 128+signum the moment a trap fires, WITHOUT the child having
# exited. Measured in job 11348031: rc=138 (128+SIGUSR1) and the child's
# checkpoint never completed. Re-wait until the child is actually gone.
wait $PYPID; RC=$?
while kill -0 $PYPID 2>/dev/null; do sleep 2; done
wait $PYPID 2>/dev/null; RC=$?
echo "rc=$RC finished=$(date -Is)"
