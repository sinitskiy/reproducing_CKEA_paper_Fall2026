#!/bin/bash -l
# login shell: `module` is only defined by the login profile on Explorer (measured this session)
#SBATCH --job-name=ckea-stage
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%j.out
# CPU-only: costs zero GPU-hours (AGENTS_explorer.md).

set -uo pipefail
export PYTHONUNBUFFERED=1

# ---- constants -------------------------------------------------------------
RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"   # source: RUN_ID from `connector.py start`, this session
OAS_BASE="https://opig.stats.ox.ac.uk/webapps/ngsdb/paired"  # source: measured, directory index reachable from explorer-01 this session
# ----------------------------------------------------------------------------

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/7 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) user=$USER job=${SLURM_JOB_ID:-none}"

echo "PROGRESS 1/7 prior-state check at $RUN_ROOT"
if [ -e "$RUN_ROOT" ]; then
  echo "PRIOR_STATE: $RUN_ROOT already exists; contents follow"
  ls -la "$RUN_ROOT"
  du -sh "$RUN_ROOT"
else
  echo "PRIOR_STATE: none, $RUN_ROOT does not exist"
fi
mkdir -p "$RUN_ROOT"/{data/oas_paired,logs,env} || fail "mkdir $RUN_ROOT"

echo "PROGRESS 2/7 volume capacity evidence (quota is not readable here; record what is)"
for v in /home/$USER /scratch/$USER /tmp; do
  echo "--- df $v"; df -h "$v"; echo "df rc=$?"
done
echo "--- quota attempts"
for c in "quota -s" "lfs quota -h -u $USER /scratch" "xfs_quota -c 'quota' /scratch"; do
  echo "cmd: $c"; eval "$c" >/dev/null 2>&1; echo "rc=$?"
done

echo "PROGRESS 3/7 what the base environments already have"
module load miniconda3/25.9.1 2>&1 | head -3
echo "python3 = $(command -v python3)"
python3 -c "import sys; print('version', sys.version)" || fail "python3 broken"
python3 -m pip list --format=freeze 2>/dev/null | head -60
echo "pip list rc=$?"
module load python/3.13.5 2>&1 | head -3
echo "after python module, python3 = $(command -v python3)"

echo "PROGRESS 4/7 enumerate OAS paired study directories"
cd "$RUN_ROOT/data/oas_paired" || fail "cd"
curl -sS -m 120 "$OAS_BASE/" -o index.html || fail "fetch index"
grep -oE 'href="[A-Za-z0-9_]+/"' index.html | sed 's/href="//;s|/"||' | sort -u > studies.txt
NSTUDY=$(wc -l < studies.txt)
echo "studies found: $NSTUDY"
[ "$NSTUDY" -gt 0 ] || fail "no study directories parsed"
cat studies.txt

echo "PROGRESS 5/7 enumerate data units"
: > units.txt
while read -r s; do
  # each study directory holds csv/ and json/; the csv/ listing holds the data units
  curl -sS -m 120 "$OAS_BASE/$s/csv/" -o "idx_$s.html" || fail "fetch index $s"
  grep -oE 'href="[^"]+\.csv\.gz"' "idx_$s.html" | sed 's/href="//;s/"//' \
    | while read -r f; do echo "$OAS_BASE/$s/csv/$f"; done >> units.txt
done < studies.txt
NUNITS=$(wc -l < units.txt)
echo "data units found: $NUNITS"
[ "$NUNITS" -gt 0 ] || fail "no data units parsed"

echo "PROGRESS 6/7 download every unit (no truncation cap)"
mkdir -p files || fail "mkdir files"
i=0
while read -r url; do
  i=$((i+1))
  name=$(basename "$url")
  if [ -s "files/$name" ]; then echo "PROGRESS unit $i/$NUNITS $name cached"; continue; fi
  curl -sS -m 1800 --retry 3 --retry-delay 5 -o "files/$name.part" "$url" || fail "download $url"
  mv "files/$name.part" "files/$name" || fail "rename $name"
  echo "PROGRESS unit $i/$NUNITS $name $(stat -c %s "files/$name") B"
done < units.txt

NGOT=$(ls -1 files/*.csv.gz 2>/dev/null | wc -l)
echo "downloaded files: $NGOT of $NUNITS"
[ "$NGOT" -eq "$NUNITS" ] || fail "incomplete download: $NGOT of $NUNITS"

echo "PROGRESS 7/7 integrity: every file must gunzip cleanly"
bad=0
for f in files/*.csv.gz; do
  gzip -t "$f" || { echo "CORRUPT: $f"; bad=$((bad+1)); }
done
[ "$bad" -eq 0 ] || fail "$bad corrupt archives"
du -sh files
echo "PROGRESS 8/10 reference set: Thera-SAbDab therapeutic antibody sequences"
cd "$RUN_ROOT/data" || fail "cd data"
mkdir -p therasabdab pdb || fail "mkdir"
# source: OPIG Thera-SAbDab bulk download, URL measured against the live site this session
TSAB="https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv"
curl -sS -m 300 --retry 3 -o therasabdab/thera_sabdab.csv "$TSAB" || fail "download thera-sabdab"
TLINES=$(wc -l < therasabdab/thera_sabdab.csv)
echo "thera-sabdab rows (incl header): $TLINES"
[ "$TLINES" -gt 100 ] || fail "thera-sabdab too small: $TLINES rows"
head -1 therasabdab/thera_sabdab.csv

echo "PROGRESS 9/10 reference structures from RCSB"
for id in 5GGS 5WT9 4ZQK; do
  curl -sS -m 300 --retry 3 -o "pdb/${id}.cif" "https://files.rcsb.org/download/${id}.cif" || fail "download $id"
  sz=$(stat -c %s "pdb/${id}.cif")
  echo "pdb $id ${sz} B"
  [ "$sz" -gt 100000 ] || fail "$id looks truncated: $sz B"
  grep -c "^ATOM" "pdb/${id}.cif" || fail "no ATOM records in $id"
done

echo "PROGRESS 10/10 inventory"
find "$RUN_ROOT/data" -type f | wc -l
du -sh "$RUN_ROOT/data"/*
echo "STAGE_OK 01_stage_data"
