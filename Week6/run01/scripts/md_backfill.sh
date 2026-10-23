#!/bin/bash
# AGENTS.md 6.3: "Submitted jobs per user: 8 -> further submissions rejected".
# Three Tier A runs were rejected at submit time (two with the transient
# "Unexpected message received", one with QOSMaxSubmitJobPerUserLimit).
# This loop backfills them whenever a slot frees, so no state is silently dropped.
set -u
H=anjal.m@login.explorer.northeastern.edu
K=~/.ssh/id_neu_hpc_explorer
submit_one () { # tag posedir state pose
  local TAG=$1 D=$2 s=$3
  local P="$D/boltz_results_${s}_complex/predictions/${s}_complex/${s}_complex_model_0.pdb"
  ssh -i $K -o BatchMode=yes $H "cd \$HOME/hpcjobs/pd1b && sbatch --export=ALL,PDB=$P,TAG=$TAG,NS=20,DEADLINE=6300 --account=aly6980.202710 --partition=gpu --gres=gpu:a100:1 --time=02:00:00 md_prod.sbatch" 2>&1 | tail -1
}
declare -a TAGS=("md_cand_lin_0.30_pose2:results/boltz_out_pose2:cand_lin_0.30"
                 "md_cand_lin_0.50_pose1:results/boltz_out:cand_lin_0.50"
                 "md_cand_lin_0.70_pose2:results/boltz_out_pose2:cand_lin_0.70")
for entry in "${TAGS[@]}"; do
  IFS=':' read -r TAG D S <<< "$entry"
  while true; do
    done_file=$(ssh -i $K -o BatchMode=yes $H "test -f \$HOME/hpcjobs/pd1b/results/md/${TAG}.dcd && echo yes || echo no" 2>/dev/null)
    [ "$done_file" = "yes" ] && { echo "$TAG already has a trajectory"; break; }
    n=$(ssh -i $K -o BatchMode=yes $H 'squeue -h -u $USER -o "%i" | wc -l' 2>/dev/null)
    inq=$(ssh -i $K -o BatchMode=yes $H "sacct -S today -X --format=JobName%30 2>/dev/null | grep -c '$TAG'" 2>/dev/null)
    if [ "${n:-9}" -lt 8 ]; then
      out=$(submit_one "$TAG" "$D" "$S")
      echo "$(date -u +%H:%M:%S) $TAG -> $out"
      case "$out" in *"Submitted batch job"*) break;; esac
      sleep 120
    else
      sleep 120
    fi
  done
done
echo BACKFILL_DONE
