#!/bin/bash
#SBATCH --job-name=gen_s1b
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --mem=32G
#SBATCH --cpus-per-task=8
#SBATCH --output=/home/yertayeva.s/gen_s1b_%j.out
R=/home/yertayeva.s/work/p2n_2026-11-26-065934
PY_ML=/scratch/yertayeva.s/envml/bin/python
CK=/scratch/yertayeva.s/ckea_s1
OUT=/scratch/yertayeva.s/gen_s1b; mkdir -p $OUT
echo "PROGRESS gen_s1b start utc=$(date -u +%FT%TZ)"
$PY_ML -u -I $R/code/ckea/generate.py interpolate --ckpt $CK/last.pt \
  --parents $R/data/parents.fasta --parent_scores $R/results/parent_scores.tsv \
  --out_dir $OUT --seed 52001 \
  --ack_gate_failure "Diagnostic run only. Gate failed on pembrolizumab VL (0.784 vs 0.97 threshold) under mmd_weight=100. Designs are NOT candidates and will not be simulated; the interpolation is decoded solely to test whether a live m-MMD term changes the path-collapse behaviour seen in ref2. Recorded by Sandugash Yertayeva, 2026-12-02."
echo "generate rc=$?"
