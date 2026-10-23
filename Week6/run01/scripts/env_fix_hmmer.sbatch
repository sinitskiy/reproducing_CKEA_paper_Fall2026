#!/bin/bash
#SBATCH --job-name=pd1-hmmer
#SBATCH --partition=short
#SBATCH --time=02:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.1/C.6: BioPhi OASis run 11293141 failed on every row with
# "[Errno 2] No such file or directory: 'hmmscan'". ANARCI, which BioPhi uses to number
# the chains, calls HMMER's hmmscan binary; bioconda's biophi package did not pull it in.
# Install HMMER into the same environment. CPU job: 0 GPU-seconds.
set -x
module load miniconda3
BP=/scratch/$USER/envs/biophi2
conda install -y -p "$BP" --override-channels -c conda-forge -c bioconda hmmer
"$BP/bin/hmmscan" -h | head -3
"$BP/bin/python" -c "import anarci, biophi; print('ANARCI_OK')"
echo HMMER_DONE
