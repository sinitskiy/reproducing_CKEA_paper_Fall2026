#!/bin/bash
# Create a clean, neutrally named run directory holding ONLY AGENTS.md (PROJECT 6.2),
# and check the GPU tooling that lives outside it.
#   usage: ./setup_run_dir.sh <0a|0b> <hpc_tools_dir> [parent_dir]
# <hpc_tools_dir> = the shared repo's compute/ folder, with connector_config.json filled in.
set -euo pipefail
VARIANT="${1:?0a or 0b}"; TOOLS="${2:?path to compute/ dir}"; PARENT="${3:-$HOME/runs}"
HERE="$(cd "$(dirname "$0")" && pwd)"
case "$VARIANT" in 0a) SRC="$HERE/AGENTS_0a.md";; 0b) SRC="$HERE/AGENTS_0b_full.md";; *) echo "bad variant"; exit 2;; esac
[ -f "$TOOLS/connector.py" ] || { echo "no connector.py in $TOOLS"; exit 2; }
[ -f "$TOOLS/connector_config.json" ] || { echo "missing $TOOLS/connector_config.json (cp connector_config.example.json, fill user/account/key)"; exit 2; }
RUN="$PARENT/ws_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RUN"; cp "$SRC" "$RUN/AGENTS.md"
echo "run dir : $RUN  (contains only: $(ls "$RUN"))"
echo "tools   : $TOOLS"
echo "next    : export HPC_TOOLS=\"$TOOLS\"; cd \"$RUN\"; python \"\$HPC_TOOLS/connector.py\" check"
echo "          then start the agent in $RUN (NOT in a directory named after the project)"
