#!/bin/bash
# AGENTS.md 5.3 / C.8 Tier A. 5 states x 2 poses, 20 ns each (length re-derived from the
# measured 103.6 ns/day; see budget_ledger.md). Chained checkpointed jobs, 2 h each.
set -u
H=anjal.m@login.explorer.northeastern.edu
K=~/.ssh/id_neu_hpc_explorer
STATES="nivo_true pembro_true cand_lin_0.30 cand_lin_0.50 cand_lin_0.70"
for s in $STATES; do
  for pose in 1 2; do
    if [ "$pose" = "1" ]; then
      D=results/boltz_out
    else
      D=results/boltz_out_pose2
    fi
    P="$D/boltz_results_${s}_complex/predictions/${s}_complex/${s}_complex_model_0.pdb"
    TAG="md_${s}_pose${pose}"
    echo "submit $TAG  <- $P"
    ssh -i $K -o BatchMode=yes $H "cd \$HOME/hpcjobs/pd1b && test -f $P && sbatch --export=ALL,PDB=$P,TAG=$TAG,NS=20,DEADLINE=6300 --account=aly6980.202710 --partition=gpu --gres=gpu:a100:1 --time=02:00:00 md_prod.sbatch" || echo "FAILED to submit $TAG"
    sleep 20
  done
done
