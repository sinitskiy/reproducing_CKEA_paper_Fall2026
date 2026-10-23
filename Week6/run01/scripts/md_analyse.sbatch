#!/bin/bash
#SBATCH --job-name=pd1-mdanalyse
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.3 analysis. CPU job: 0 GPU-seconds, which matters because the GPU budget
# is already exhausted (budget_ledger.md).
set -x
cd $HOME/hpcjobs/pd1b
/scratch/$USER/envs/md123/bin/python -u scripts/md_analyse.py results/md 243
/scratch/$USER/envs/md123/bin/python -u scripts/md_analyse.py results/md
echo MDANALYSE_DONE
