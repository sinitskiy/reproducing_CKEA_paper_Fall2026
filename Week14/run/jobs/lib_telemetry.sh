# Telemetry sampler for GPU jobs, sourced by every GPU job script.
#
# AGENTS_hpc.md: sample telemetry to CSV alongside a heartbeat so a stalled job
# is distinguishable from a CPU-bound one; capture the sampler's OWN stderr
# rather than discarding it; and clean up with a trap that kills the sampler's
# CHILDREN before the sampler, or orphaned sleep/nvidia-smi processes keep the
# job cgroup alive and Slurm bills for minutes after the last line of work.
# `telemetry_demo.sbatch` in the connector has the orphaned-child bug; this is
# the fixed version, not a copy of it.

TELEM_PID=""

start_telemetry() {
  local csv="$1" interval="${2:-15}"
  echo "utc,gpu_index,name,util_gpu_pct,util_mem_pct,mem_used_MiB,mem_total_MiB,temp_C,power_W" > "$csv"
  (
    while true; do
      ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      nvidia-smi --query-gpu=index,name,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw \
                 --format=csv,noheader,nounits \
        | sed "s/^/${ts}, /"
      sleep "$interval"
    done
  ) >> "$csv" 2>> "${csv%.csv}.sampler.stderr" &
  TELEM_PID=$!
  echo "telemetry sampler pid=$TELEM_PID -> $csv (stderr -> ${csv%.csv}.sampler.stderr)"
}

cleanup_telemetry() {
  if [ -n "$TELEM_PID" ]; then
    # children first: an orphaned `sleep` keeps the cgroup alive and Slurm bills it
    pkill -P "$TELEM_PID" 2>/dev/null
    kill "$TELEM_PID" 2>/dev/null
    wait "$TELEM_PID" 2>/dev/null
    echo "telemetry sampler stopped (pid=$TELEM_PID)"
    TELEM_PID=""
  fi
}
