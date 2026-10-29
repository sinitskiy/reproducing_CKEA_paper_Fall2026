#!/bin/bash
# AGENTS.md 5.3 / C.8 Tier A production MD. One state+pose per job, chained and
# checkpointed. Set STATE and POSE in the environment at submit time.
#SBATCH --job-name=md-cand_lin_0.50-p2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
set -o pipefail
ENVDIR=/scratch/$USER/envs/openmm
PY=$ENVDIR/bin/python
R=/home/$USER/hpcjobs/pd1
STATE=${STATE:-cand_lin_0.50}
POSE=${POSE:-2}
NS=${NS:-10}
# The in-loop deadline MUST track the --time actually requested. It was hardcoded at
# 6600 s (sized for a 2 h walltime) while the jobs were submitted with --time=04:00:00,
# so jobs 11399880/11399898/11399918/11399931/11401016/11401017/11401019 all
# self-terminated cleanly at ~1h50m short of their 10 ns target. 14100 s = 4 h minus the
# 5 min shutdown margin required by AGENTS.md 6.3.
DEADLINE_S=${DEADLINE_S:-14100}
# --mem raised 48G -> 96G after job 11413070 was SIGKILLed (ExitCode 0:9) during
# minimisation of the 541,346-atom cand_lin_0.20 pose-1 system. Disclosed under 6.1:
# scheduler resource request only; no protocol parameter in configs/03_md_5_3.json changed.
mkdir -p $R/results/md $R/logs
echo "host=$(hostname -f) job=$SLURM_JOB_ID state=$STATE pose=$POSE ns=$NS start=$(date -Is)"
nvidia-smi --query-gpu=name,compute_cap --format=csv,noheader
df -h /scratch | tail -1

TEL=$R/logs/telemetry_md_${STATE}_p${POSE}_${SLURM_JOB_ID}.csv
echo "timestamp,util_gpu_pct,mem_used_mib,temp_c,power_w" > $TEL
( while true; do nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu,power.draw \
    --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> $TEL 2>/dev/null; sleep 15; done ) &
SAMPLER=$!
cleanup(){ kill $SAMPLER 2>/dev/null; }
trap cleanup EXIT TERM INT

SUB=$R/results/structures/boltz_results_${STATE}__complex
if [ "$POSE" = "2" ]; then SUB=$R/results/structures_pose2/boltz_results_${STATE}__complex; fi
CIF=$(ls $SUB/predictions/*/*_model_0.cif 2>/dev/null | head -1)
if [ -z "$CIF" ]; then echo "NOT_COMPLETED: no complex prediction for $STATE pose $POSE"; exit 3; fi
echo "structure: $CIF"
$PY -u $R/scripts/model/md_run.py --cif "$CIF" \
    --outdir $R/results/md/${STATE}__pose${POSE} --ns $NS \
    --deadline_s ${DEADLINE_S:-14100} --ckpt_min 15 --label ${STATE}_p${POSE}
echo "MD_PROD_DONE $(date -Is)"
