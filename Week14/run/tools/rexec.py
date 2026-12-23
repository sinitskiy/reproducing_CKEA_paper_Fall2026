#!/usr/bin/env python3
"""Run one read-only survey command on the cluster through the connector runner.

Why this exists: connector.py has no generic exec subcommand, and every remote
command must still land in compute/audit.log. SlurmSSHRunner._run() is the
single choke point that audits, so this goes through it rather than calling ssh.

This wrapper reports its own errors. It never lets an exception escape carrying
the subprocess argv, which would print the private-key path and login account
(AGENTS_general.md survival rule).

Usage: python3 rexec.py '<shell command>'   [timeout_seconds]
"""
import sys
import pathlib

CONNECTOR = pathlib.Path(
    "/Users/anjal/Desktop/NEU_CourseWork/Q5/run6/agenticAI_with_GPUs/compute"
)  # source: AGENTS_project.md, which names the connector directory
sys.path.insert(0, str(CONNECTOR))


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: rexec.py '<command>' [timeout_s]", file=sys.stderr)
        return 2
    command = sys.argv[1]
    timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 300  # source: chosen by me, no external source
    try:
        import connector
        be = connector.load_runner(None)
        be.connect()
        proc = be._run(command, check=False, timeout=timeout, action="survey")
    except Exception as exc:                       # noqa: BLE001 - see docstring
        print(f"rexec: remote call failed: {type(exc).__name__}: "
              f"{str(exc)[:400]}", file=sys.stderr)
        return 3
    sys.stdout.write(proc.stdout)
    if proc.stderr.strip():
        sys.stderr.write(proc.stderr)
    print(f"\n[rexec] remote exit code = {proc.returncode}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
