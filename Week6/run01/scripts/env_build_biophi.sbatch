#!/bin/bash
#SBATCH --job-name=pd1-biophienv
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.1/C.6 retry: `pip install biophi` returned "No matching distribution"
# (job 11291774). BioPhi is distributed through bioconda, not PyPI, so the environment
# is rebuilt from the bioconda channel. CPU job: 0 GPU-seconds.
set -x
module load miniconda3
BP=/scratch/$USER/envs/biophi2
rm -rf /scratch/$USER/envs/biophi
if [ ! -x "$BP/bin/python" ]; then
  conda create -y -p "$BP" --override-channels -c conda-forge -c bioconda \
        python=3.9 biophi openpyxl pandas
fi
"$BP/bin/python" -c "import biophi, pandas, openpyxl; print('BIOPHI_OK')" || echo BIOPHI_IMPORT_FAILED
"$BP/bin/biophi" --help 2>&1 | head -20
"$BP/bin/biophi" oasis --help 2>&1 | head -40
echo BIOPHIENV_DONE
