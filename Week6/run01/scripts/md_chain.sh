#!/bin/bash
# AGENTS.md 6.3 / C.8 rule 4: "Every simulation is a chain of checkpointed jobs."
# 20 ns at the measured 103.6 ns/day is ~4.6 h, which exceeds the 2 h walltime, so each
# run needs ~3 chained jobs. md_run.py checkpoints every 15 min and resumes from the
# checkpoint, so this loop simply resubmits any tag that has not yet reached its target.
set -u
H=anjal.m@login.explorer.northeastern.edu
K=~/.ssh/id_neu_hpc_explorer
TARGET_NS=20
TAGS="md_nivo_true_pose1 md_nivo_true_pose2 md_pembro_true_pose1 md_pembro_true_pose2 \
md_cand_lin_0.30_pose1 md_cand_lin_0.30_pose2 md_cand_lin_0.50_pose1 md_cand_lin_0.50_pose2 \
md_cand_lin_0.70_pose1 md_cand_lin_0.70_pose2"
pdb_for () {
  case "$1" in
    *_pose1) D=results/boltz_out;; *) D=results/boltz_out_pose2;;
  esac
  s=$(echo "$1" | sed 's/^md_//; s/_pose[12]$//')
  echo "$D/boltz_results_${s}_complex/predictions/${s}_complex/${s}_complex_model_0.pdb"
}
for round in $(seq 1 200); do
  # Progress MUST come from the trajectory, not from *_md_meta.json: that field is
  # PER JOB (each chained job restarts its own step counter after resuming), so using
  # it would resubmit for ever. scripts/md_progress.py counts DCD frames instead.
  state=$(ssh -i $K -o BatchMode=yes $H 'cd $HOME/hpcjobs/pd1b; n=$(squeue -h -u $USER -o "%i" | wc -l); echo "QUEUE=$n"; python3 scripts/md_progress.py results/md 2>/dev/null' 2>/dev/null)
  echo "$(date -u +%H:%M:%S) round $round"; echo "$state"
  nq=$(echo "$state" | sed -n 's/^QUEUE=//p')
  alldone=1
  for t in $TAGS; do
    ns=$(echo "$state" | awk -v t="$t" '$1==t{print $2}')
    ns=${ns:-0}
    if awk -v a="$ns" -v b="$TARGET_NS" 'BEGIN{exit !(a+0 >= b-0.05)}'; then continue; fi
    alldone=0
  done
  [ "$alldone" = "1" ] && { echo "ALL MD TAGS REACHED ${TARGET_NS}ns"; break; }
  if [ "${nq:-9}" -lt 8 ]; then
    for t in $TAGS; do
      ns=$(echo "$state" | awk -v t="$t" '$1==t{print $2}'); ns=${ns:-0}
      awk -v a="$ns" -v b="$TARGET_NS" 'BEGIN{exit !(a+0 >= b-0.05)}' && continue
      running=$(ssh -i $K -o BatchMode=yes $H "scontrol show job \$(squeue -h -u \$USER -o %i | tr '\n' ',' | sed 's/,$//') 2>/dev/null | grep -c 'TAG=$t,'" 2>/dev/null)
      [ "${running:-0}" -gt 0 ] && continue
      P=$(pdb_for "$t")
      out=$(ssh -i $K -o BatchMode=yes $H "cd \$HOME/hpcjobs/pd1b && sbatch --export=ALL,PDB=$P,TAG=$t,NS=$TARGET_NS,DEADLINE=6300 --account=aly6980.202710 --partition=gpu --gres=gpu:a100:1 --time=02:00:00 md_prod.sbatch" 2>&1 | tail -1)
      echo "  resubmit $t -> $out"
      case "$out" in *"Submitted batch job"*) ;; *) break;; esac
      sleep 15
      nq=$((nq+1)); [ "$nq" -ge 8 ] && break
    done
  fi
  sleep 420
done
echo MD_CHAIN_DONE
