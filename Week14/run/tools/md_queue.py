#!/usr/bin/env python3
"""Keep the MD array topped up without breaking the QOS submit limit.

Explorer's `gpu` QOS allows 8 submitted jobs per user and 4 running, so the
19-task array cannot be submitted in one go (sbatch rejects it with
QOSMaxSubmitJobPerUserLimit). This reports how many array indices are done,
running, queued and still unsubmitted, so the next chunk is sized from what is
actually in the queue rather than guessed.

It only reads. Submitting is left to an explicit call, so nothing here can
spend GPU-hours on its own.

Usage: md_queue.py            # report
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
N_TASKS = 19


def rexec(cmd, timeout=120):
    r = subprocess.run([sys.executable, str(HERE / "rexec.py"), cmd, str(timeout)],
                       capture_output=True, text=True)
    return r.stdout


def main() -> int:
    sysnames = [l.strip() for l in
                rexec("ls -1 /scratch/$USER/ckea-pd1-20261221/md/systems "
                      "| grep -v inventory.json | sort").splitlines()
                if l.strip() and not l.startswith("[rexec]")]
    done = [l.strip() for l in
            rexec("for d in /scratch/$USER/ckea-pd1-20261221/md/systems/*/; do "
                  "n=$(basename $d); "
                  "c=$(ls -1 $d/prod*.xtc 2>/dev/null | wc -l); "
                  # mdrun runs with -noappend, so the final structure is
                  # prod.part0001.gro, not prod.gro. Looking for prod.gro
                  # reported every finished system as unfinished.
                  "s=$(ls -1 $d/prod*.gro 2>/dev/null | wc -l); "
                  "echo \"$n $c $s\"; done").splitlines()
            if l.strip() and not l.startswith("[rexec]")]
    q = rexec('squeue -u $USER -h -o "%i %T"')
    queued = [l.split() for l in q.splitlines() if l.strip() and not l.startswith("[rexec]")]

    print(f"systems on disk: {len(sysnames)} (array indices 0-{len(sysnames)-1})")
    print("\nindex  system                                 xtc  finished")
    finished = set()
    for i, line in enumerate(done):
        parts = line.split()
        nm, nxtc, ngro = parts[0], parts[1], parts[2]
        if int(ngro) >= 1:
            finished.add(i)
        print(f"{i:5d}  {nm:38s} {nxtc:>3s}  {'yes' if int(ngro) >= 1 else 'no'}")
    print(f"\nfinished (prod*.gro present): {len(finished)} of {N_TASKS}")
    print(f"in the queue now: {len(queued)}")
    for jid, st in queued:
        print(f"  {jid} {st}")
    # A pending array counts once in squeue but once PER INDEX against the
    # QOS submit limit: "12844562_[13-15%4]" is three jobs, not one. Counting
    # rows said there was room for two when there was none, and the submit was
    # rejected with QOSMaxSubmitJobPerUserLimit.
    def n_jobs(jid: str) -> int:
        if "[" not in jid:
            return 1
        spec = jid[jid.index("[") + 1: jid.rindex("]")].split("%")[0]
        n = 0
        for part in spec.split(","):
            if "-" in part:
                a, b = part.split("-")
                n += int(b) - int(a) + 1
            else:
                n += 1
        return n

    submitted = sum(n_jobs(j) for j, _ in queued)
    room = 8 - submitted
    print(f"\nQOS counts {submitted} submitted job(s) across those rows; "
          f"limit 8, room for {max(room, 0)} more array tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
