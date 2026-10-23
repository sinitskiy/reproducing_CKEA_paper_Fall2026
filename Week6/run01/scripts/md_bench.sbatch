#!/bin/bash
#SBATCH --job-name=pd1-mdbench
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --signal=B:USR1@300
#SBATCH --output=%x_%j.out
# AGENTS.md C.8 rule 1: measure ns/day on the real solvated system BEFORE scheduling MD.
set -x
PY=/scratch/$USER/envs/md123/bin/python
cd $HOME/hpcjobs/pd1b
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv
df -h /scratch
mkdir -p results/md
$PY -u scripts/md_run.py --pdb "$PDB" --outdir results/md --tag "$TAG" --ns 0 --bench_ns "${BENCH_NS:-1.0}"
echo MDBENCH_DONE
