#!/bin/bash
#SBATCH --job-name=gen_s2
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --mem=32G
#SBATCH --cpus-per-task=8
#SBATCH --output=/home/yertayeva.s/gen_s2_%j.out
R=/home/yertayeva.s/work/p2n_2026-11-26-065934
PY_ML=/scratch/yertayeva.s/envml/bin/python
CK=/scratch/yertayeva.s/ckea_s2
OUT=/scratch/yertayeva.s/gen_s2; mkdir -p $OUT
echo "PROGRESS gen_s2 start utc=$(date -u +%FT%TZ)"
ls -lt $CK | head
$PY_ML -u -I $R/code/ckea/generate.py interpolate --ckpt $CK/last.pt \
  --parents $R/data/parents.fasta --parent_scores $R/results/parent_scores.tsv \
  --out_dir $OUT --seed 52001
echo "generate rc=$?"
