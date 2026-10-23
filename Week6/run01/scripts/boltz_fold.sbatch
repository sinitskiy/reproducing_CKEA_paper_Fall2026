#!/bin/bash
#SBATCH --job-name=pd1-boltz
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --signal=B:USR1@300
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2 / C.7: Boltz-2 structure prediction, run from an Apptainer image.
# v3: the image (/scratch/$USER/boltz.sif, built by scripts/build_boltz_sif.sbatch)
# carries torch 2.8.0+cu128, which matches the 570 driver on the H200 and A100 nodes.
# Five pip/conda attempts to build the same stack directly on /scratch failed; see
# run_log.md steps 39-44. Exit codes are captured per fold and failures are counted.
set -x
export APPTAINER_BINDPATH=/scratch,/home
export BOLTZ_CACHE=/scratch/$USER/boltz_cache
mkdir -p "$BOLTZ_CACHE"
SIF=/scratch/$USER/boltz.sif
cd $HOME/hpcjobs/pd1b
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
mkdir -p results/boltz_logs
WHICH=${WHICH:-fv}
SEED=${SEED:-}
OUTDIR=${OUTDIR:-results/boltz_out}
ONLY=${ONLY:-}
mkdir -p "$OUTDIR"
SEEDARG=""
[ -n "$SEED" ] && SEEDARG="--seed $SEED"
FAIL=0; OK=0
for y in results/boltz_inputs/*_${WHICH}.yaml; do
  b=$(basename "$y" .yaml)
  if [ -n "$ONLY" ]; then case " $ONLY " in *" $b "*) ;; *) continue;; esac; fi
  if [ -f "$OUTDIR/boltz_results_${b}/predictions/${b}/${b}_model_0.pdb" ]; then
    echo "PROGRESS skip $b (already predicted)"; OK=$((OK+1)); continue
  fi
  echo "PROGRESS folding $b"
  apptainer exec --nv "$SIF" boltz predict "$y" --out_dir "$OUTDIR" \
      --cache "$BOLTZ_CACHE" --output_format pdb --diffusion_samples 1 \
      --override --no_kernels $SEEDARG \
      > "results/boltz_logs/$(basename $OUTDIR)_${b}.log" 2>&1
  rc=$?
  if [ -f "$OUTDIR/boltz_results_${b}/predictions/${b}/${b}_model_0.pdb" ]; then
    OK=$((OK+1)); echo "PROGRESS done $b rc=$rc STRUCTURE_PRESENT"
  else
    FAIL=$((FAIL+1)); echo "PROGRESS done $b rc=$rc NO_STRUCTURE"
    tail -20 "results/boltz_logs/$(basename $OUTDIR)_${b}.log"
  fi
done
du -sh "$BOLTZ_CACHE"; df -h /scratch
echo "BOLTZ_OK_COUNT=$OK"
echo "BOLTZ_FAILURES=$FAIL"
echo BOLTZ_STAGE_DONE
