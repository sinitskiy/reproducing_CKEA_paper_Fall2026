#!/bin/bash
#SBATCH --job-name=pd1-oasisdb
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.1/C.6: reference database for the chosen developability method
# (BioPhi OASis, Prihoda et al. 2022). Zenodo record 5164685, OASis_9mers_v1.db.gz,
# 6.5 GB compressed / ~22 GB uncompressed. CPU job: 0 GPU-seconds.
# 6.3: data acquisition steps get a hard shell timeout, not a judgement call.
set -x
D=/scratch/$USER/oasis
mkdir -p "$D"
df -h /scratch
if [ ! -f "$D/OASis_9mers_v1.db" ]; then
  timeout 10800 curl -L --fail --retry 3 -o "$D/OASis_9mers_v1.db.gz" \
      https://zenodo.org/record/5164685/files/OASis_9mers_v1.db.gz
  echo "CURL_RC=$?"
  ls -la "$D"
  md5sum "$D/OASis_9mers_v1.db.gz"
  timeout 3600 gunzip -f "$D/OASis_9mers_v1.db.gz"
  echo "GUNZIP_RC=$?"
fi
ls -la "$D"
df -h /scratch
echo OASISDB_DONE
