#!/bin/bash
# AGENTS.md B.2 - connector.py submit pushes only the sbatch file, so code and
# corpus must be rsynced first. Login-node transfer costs 0 GPU-seconds.
set -euo pipefail
HOST=login.explorer.northeastern.edu
USER_=anjal.m
KEY=~/.ssh/id_neu_hpc_explorer
REMOTE=/home/$USER_/hpcjobs/pd1
LOCAL="$(cd "$(dirname "$0")/.." && pwd)"
ssh -i $KEY $USER_@$HOST "mkdir -p $REMOTE/scripts $REMOTE/data/corpus $REMOTE/data/endpoints $REMOTE/results"
rsync -av -e "ssh -i $KEY" "$LOCAL/scripts/model/"   $USER_@$HOST:$REMOTE/scripts/model/
rsync -av -e "ssh -i $KEY" "$LOCAL/scripts/cluster/" $USER_@$HOST:$REMOTE/scripts/cluster/
rsync -av -e "ssh -i $KEY" "$LOCAL/data/corpus/corpus.tsv" $USER_@$HOST:$REMOTE/data/corpus/
rsync -av -e "ssh -i $KEY" "$LOCAL/data/endpoints/" $USER_@$HOST:$REMOTE/data/endpoints/
echo "STAGED to $HOST:$REMOTE"
