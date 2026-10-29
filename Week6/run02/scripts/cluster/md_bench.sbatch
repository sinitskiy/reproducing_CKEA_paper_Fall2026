#!/bin/bash
# AGENTS.md C.8 rule 1 - measure throughput FIRST on the real solvated system.
# The 400 ns/day figure in the group notes is an assumption from a water box and is
# not used; every duration is re-derived from the number this job prints.
#SBATCH --job-name=pd1-mdbench
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
set -o pipefail
ENVDIR=/scratch/$USER/envs/openmm
PY=$ENVDIR/bin/python
R=/home/$USER/hpcjobs/pd1
mkdir -p $R/results/md $R/logs
echo "host=$(hostname -f) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv,noheader
df -h /scratch | tail -1
$PY -u -c "from openmm import Platform; print('platforms:', [Platform.getPlatform(i).getName() for i in range(Platform.getNumPlatforms())])"

TEL=$R/logs/telemetry_mdbench_${SLURM_JOB_ID}.csv
echo "timestamp,util_gpu_pct,mem_used_mib,temp_c,power_w" > $TEL
( while true; do nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu,power.draw \
    --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> $TEL 2>/dev/null; sleep 15; done ) &
SAMPLER=$!
cleanup(){ kill $SAMPLER 2>/dev/null; }
trap cleanup EXIT TERM INT

CIF=$(ls $R/results/structures/boltz_results_nivo_true__complex/predictions/*/*_model_0.cif 2>/dev/null | head -1)
if [ -z "$CIF" ]; then echo "NOT_COMPLETED: no nivo_true complex prediction to benchmark on"; exit 3; fi
echo "benchmark system: $CIF"
$PY -u $R/scripts/model/md_run.py --cif "$CIF" --outdir $R/results/md/bench_nivo_true \
    --benchmark_ns 1.0 --deadline_s 6600 --label bench
echo "MD_BENCH_DONE $(date -Is)"
