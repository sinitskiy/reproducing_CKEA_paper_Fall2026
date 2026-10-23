#!/bin/bash
#SBATCH --job-name=pd1-md
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --signal=B:USR1@300
#SBATCH --output=%x_%j.out
# AGENTS.md 5.3 / C.8: production MD, chained checkpointed jobs.
set -x
PY=/scratch/$USER/envs/md123/bin/python
cd $HOME/hpcjobs/pd1b
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv
mkdir -p results/md
$PY -u scripts/md_run.py --pdb "$PDB" --outdir results/md --tag "$TAG" \
    --ns "$NS" --deadline_s "${DEADLINE:-6300}" &
TRAINER=$!
trap 'echo "USR1 -> forwarding"; kill -USR1 $TRAINER' USR1
wait $TRAINER; RC=$?
while [ $RC -gt 128 ] && kill -0 $TRAINER 2>/dev/null; do wait $TRAINER; RC=$?; done
echo "MD_EXIT=$RC"
df -h /scratch
exit $RC
