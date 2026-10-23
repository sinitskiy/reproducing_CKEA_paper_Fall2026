#!/bin/bash
# AGENTS.md B.2: connector.py submit pushes ONLY the sbatch file, so code and corpus
# must be rsynced first. Login-node transfer costs 0 GPU-seconds.
set -eu
RUN="$(cd "$(dirname "$0")/.." && pwd)"
HOST=anjal.m@login.explorer.northeastern.edu
KEY=~/.ssh/id_neu_hpc_explorer
REMOTE='$HOME/hpcjobs/pd1b'
ssh -i $KEY -o BatchMode=yes $HOST "mkdir -p \$HOME/hpcjobs/pd1b/{scripts,data,results,configs}"
rsync -az -e "ssh -i $KEY -o BatchMode=yes" \
  "$RUN/scripts/cvae.py" "$RUN/scripts/conditioning_score.py" "$RUN/scripts/generate_candidates.py" \
  $HOST:hpcjobs/pd1b/scripts/ 2>/dev/null || \
rsync -az -e "ssh -i $KEY -o BatchMode=yes" \
  "$RUN/scripts/cvae.py" "$RUN/scripts/conditioning_score.py" \
  $HOST:hpcjobs/pd1b/scripts/
rsync -az -e "ssh -i $KEY -o BatchMode=yes" \
  "$RUN/data/corpus_paired_human.tsv" "$RUN/data/endpoints_variable_domains.json" \
  "$RUN/data/pd1_ecd.fasta" \
  $HOST:hpcjobs/pd1b/data/
echo "staged to $HOST:hpcjobs/pd1b"
