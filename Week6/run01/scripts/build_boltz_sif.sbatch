#!/bin/bash
#SBATCH --job-name=pd1-sif
#SBATCH --partition=short
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --output=%x_%j.out
# AGENTS.md 5.2 -- third approach to getting Boltz-2 to run, with the measured reasons:
#  (a) pip install boltz  -> torch 2.14.1+cu130, refuses to start (driver 570 = CUDA 12.8)
#  (b) pin torch cu128    -> cuequivariance install silently undid the pin
#  (c) reinstall cu128    -> ~1-7 files/s on /scratch, 10,153 of ~20,000 files in 64 min
#  (d) pin torch 2.6.0    -> pip ResolutionImpossible, Boltz needs a newer torch
# A container is ONE file, so the per-file latency of the VAST filesystem stops
# mattering. Build scratch goes to node-local /tmp, which is a real disk.
# Preflight recorded apptainer 1.4.5-3.el9 with fakeroot builds working.
# CPU job: 0 GPU-seconds.
set -x
export APPTAINER_TMPDIR=/tmp/$USER/aptmp
export APPTAINER_CACHEDIR=/tmp/$USER/apcache
mkdir -p "$APPTAINER_TMPDIR" "$APPTAINER_CACHEDIR"
df -h /tmp
cd $HOME/hpcjobs/pd1b
time apptainer build --fakeroot /scratch/$USER/boltz.sif scripts/boltz.def
echo "BUILD_RC=$?"
ls -la /scratch/$USER/boltz.sif
apptainer exec /scratch/$USER/boltz.sif python -c "import boltz,torch;print('SIF_OK torch',torch.__version__,torch.version.cuda)"
echo SIF_DONE
