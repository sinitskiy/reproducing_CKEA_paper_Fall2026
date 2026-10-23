#!/usr/bin/env python3
"""Cumulative ns simulated per MD tag, read from the DCD itself.

Needed because md_run.py's production_ns_completed is PER JOB: each chained job
restarts its own step counter from zero after resuming from the checkpoint. The
trajectory file is the only cumulative record. DCD frames are written every 5000
steps at 4 fs = 20 ps per frame.
"""
import glob, os, sys, struct

PS_PER_FRAME = 20.0

def nframes(path):
    with open(path, "rb") as fh:
        head = fh.read(16)
        if len(head) < 16:
            return 0
        # DCD: int32 size(84), 'CORD', int32 nframes ...
        n = struct.unpack("<i", head[8:12])[0]
        return max(0, n)

root = sys.argv[1] if len(sys.argv) > 1 else "results/md"
for p in sorted(glob.glob(os.path.join(root, "md_*.dcd"))):
    tag = os.path.basename(p)[:-4]
    n = nframes(p)
    print("%s %.3f %d" % (tag, n * PS_PER_FRAME / 1000.0, n))
