#!/usr/bin/env python3
"""Copy locally-authored source files to the cluster through the connector.

AGENTS_gpu.md: code is authored on this machine and transferred; nothing is
edited directly on the remote machine. The connector's runner._put() is the
audited transfer path, so every push lands in compute/audit.log.

Reports its own errors; never lets a traceback carry the ssh argv.

Usage: push.py <remote_dir> <local_file> [local_file ...]
"""
import pathlib
import sys

CONNECTOR = pathlib.Path(
    "/Users/anjal/Desktop/NEU_CourseWork/Q5/run6/agenticAI_with_GPUs/compute"
)  # source: AGENTS_project.md names the connector directory
sys.path.insert(0, str(CONNECTOR))


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: push.py <remote_dir> <local_file> ...", file=sys.stderr)
        return 2
    remote_dir, locals_ = sys.argv[1], [pathlib.Path(p) for p in sys.argv[2:]]
    for p in locals_:
        if not p.is_file():
            print(f"push: not a file: {p}", file=sys.stderr)
            return 2
    try:
        import connector
        be = connector.load_runner(None)
        be.connect()
        for p in locals_:
            be._put(p, f"{remote_dir}/{p.name}")
            print(f"pushed {p.name} -> {remote_dir}/{p.name} ({p.stat().st_size} B)")
    except Exception as exc:                      # noqa: BLE001 - see docstring
        print(f"push: failed: {type(exc).__name__}: {str(exc)[:400]}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
