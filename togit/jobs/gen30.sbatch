#!/bin/bash
#SBATCH --job-name=gen30
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --mem=32G
#SBATCH --cpus-per-task=8
#SBATCH --output=/home/yertayeva.s/gen30_%j.out
R=/home/yertayeva.s/work/p2n_2026-11-26-065934
PY_ML=/scratch/yertayeva.s/envml/bin/python
CK=/scratch/yertayeva.s/ckea_s2
OUT=/scratch/yertayeva.s/gen30; mkdir -p $OUT
echo "PROGRESS gen30 start utc=$(date -u +%FT%TZ)"
$PY_ML -u -I /home/yertayeva.s/diag/generate30.py interpolate --ckpt $CK/last.pt \
  --parents $R/data/parents.fasta --parent_scores $R/results/parent_scores.tsv \
  --out_dir $OUT --seed 52001
echo "generate rc=$?"
