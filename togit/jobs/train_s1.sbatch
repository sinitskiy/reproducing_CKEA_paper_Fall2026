#!/bin/bash
#SBATCH --job-name=ckea_s1
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --time=08:00:00
#SBATCH --mem=120G
#SBATCH --cpus-per-task=8
#SBATCH --output=/home/yertayeva.s/ckea_s1_%j.out
R=/home/yertayeva.s/work/p2n_2026-11-26-065934
PY_ML=/scratch/yertayeva.s/envml/bin/python
OUT=/scratch/yertayeva.s/ckea_s1; mkdir -p $OUT
echo "PROGRESS ckea_s1 start host=$(hostname) job=${SLURM_JOB_ID:-} utc=$(date -u +%FT%TZ)"
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
$PY_ML -u -I $R/code/ckea/train.py --data_dir $R/data_v2_real --cond_dir $R/cond_v2_real --out_dir $OUT --epochs 80 --batch 256 --seed 52001 --amp bf16 \
    --latent_scale 0.25 --mmd_weight 100.0 --two_sigma2 0.64 --cond_clip 8.0 --lam 1.0 --delta 1.0 --lr 3e-4 --warmup_steps 1000 --dropout 0.1 --log_every 100 --recon_every 2 --n_recon 256
echo "train rc=$?"
echo "PROGRESS ckea_s1 done utc=$(date -u +%FT%TZ)"
