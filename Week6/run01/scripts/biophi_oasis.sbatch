#!/bin/bash
#SBATCH --job-name=pd1-oasis
#SBATCH --partition=short
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.1 / C.6: developability check with a NAMED, PUBLISHED, PRE-EXISTING method.
# Method: BioPhi OASis humanness evaluation (Prihoda et al., mAbs 2022,
# doi:10.1080/19420862.2021.2020203), run fully offline against the OASis_9mers_v1
# reference database. CPU job: 0 GPU-seconds charged.
set -x
PY=/scratch/$USER/envs/biophi2/bin
DB=/scratch/$USER/oasis/OASis_9mers_v1.db
mkdir -p /scratch/$USER/oasis
cd $HOME/hpcjobs/pd1b
if [ ! -f "$DB" ]; then
  echo "FATAL: OASis database missing; it is fetched by scripts/oasis_db_download.sbatch"
  exit 3
fi
ls -la /scratch/$USER/oasis
df -h /scratch
mkdir -p results/developability
# hard precondition: ANARCI needs HMMER's hmmscan (job 11293141 and 11293336 both failed
# on every row with "No such file or directory: 'hmmscan'")
# ANARCI invokes `hmmscan` BY BARE NAME through PATH. B.3 says to call the environment's
# python by full path and never `source activate`, which leaves the env's bin/ off PATH,
# so hmmscan was present on disk but invisible to ANARCI (jobs 11293336, 11293417).
export PATH="$PY:$PATH"
command -v hmmscan >/dev/null || { echo "FATAL: hmmscan not on PATH"; exit 4; }
echo "hmmscan resolved to: $(command -v hmmscan)"
"$PY/python" -c "import anarci" || { echo "FATAL: anarci not importable"; exit 5; }
# Criteria recorded explicitly (5.1 requires the exact criteria per candidate):
#   --min-percent-subjects 10  : a 9-mer counts as human if it occurs in >=10% of the
#                                >500 OAS human subjects. 10 is BioPhi's own default
#                                and the value used in the BioPhi paper.
#   --scheme kabat --cdr-definition kabat : BioPhi defaults.
$PY/biophi oasis results/developability/all_rows.fa --oasis-db "$DB" \
    --min-percent-subjects 10 --scheme kabat --cdr-definition kabat \
    --output results/developability/oasis.xlsx > results/developability/oasis_run.log 2>&1
RC=$?
echo "OASIS_RC=$RC"
tail -40 results/developability/oasis_run.log
if [ ! -f results/developability/oasis.xlsx ]; then
  echo "OASIS_FAILED: no workbook produced"
fi
ls -la results/developability
echo OASIS_DONE
