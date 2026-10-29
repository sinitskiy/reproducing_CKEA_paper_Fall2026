#!/bin/bash
# AGENTS.md 5.2 - ONE input on GPU before the full batch. Job 11374840 burned 3,758
# GPU-seconds retrying 22 inputs that could never have worked; a single-input smoke
# test costs ~2 minutes and catches the same class of failure.
#SBATCH --job-name=pd1-bsmokenk
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
R=/home/$USER/hpcjobs/pd1
export BOLTZ_CACHE=/scratch/$USER/boltz_cache HF_HOME=/scratch/$USER/hf
echo "host=$(hostname -f) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name,compute_cap,driver_version --format=csv,noheader
"$ENVDIR/bin/python" -c "import torch;print('torch',torch.__version__,'cuda_avail',torch.cuda.is_available(),'dev',torch.cuda.get_device_name(0))"
mkdir -p $R/results/structures_smoke_nk
PYTHONUNBUFFERED=1 $ENVDIR/bin/boltz predict $R/results/boltz_inputs/nivo_true__fv.yaml \
  --out_dir $R/results/structures_smoke_nk --cache $BOLTZ_CACHE \
  --use_msa_server --output_format mmcif --override --seed 1 \
  --devices 1 --accelerator gpu --no_kernels
rc=$?
echo "rc=$rc"
find $R/results/structures_smoke_nk -name "*.cif" -o -name "confidence*.json" | head
echo "BOLTZ_SMOKE_DONE $(date -Is)"
