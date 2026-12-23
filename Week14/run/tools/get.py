#!/usr/bin/env python3
"""Copy a remote file to this machine through the connector's audited channel.

The connector's own `fetch` only collects text logs by name pattern, and the
runner exposes `_put` but no `_get`, so there is no supported way to bring a
binary result (a .ccp4 electron-density map) back. This streams the file as
base64 through the same `_run()` choke point every other remote call uses, so
the transfer is audited like the rest, and verifies the sha256 afterwards: a
truncated or mangled stream must fail loudly rather than leave a corrupt map
sitting in results/.

Reports its own errors; never lets a traceback carry the ssh argv.

Usage: get.py <remote_path> <local_path> [<remote_path> <local_path> ...]
"""
import base64
import hashlib
import pathlib
import sys

CONNECTOR = pathlib.Path(
    "/Users/anjal/Desktop/NEU_CourseWork/Q5/run6/agenticAI_with_GPUs/compute"
)  # source: AGENTS_project.md names the connector directory


def main() -> int:
    args = sys.argv[1:]
    if not args or len(args) % 2:
        print("usage: get.py <remote> <local> [<remote> <local> ...]",
              file=sys.stderr)
        return 2
    sys.path.insert(0, str(CONNECTOR))
    try:
        import connector
        be = connector.load_runner(None)
        be.connect()
    except Exception as exc:                      # noqa: BLE001
        print(f"get: could not connect: {type(exc).__name__}: {str(exc)[:300]}",
              file=sys.stderr)
        return 3

    pairs = list(zip(args[0::2], args[1::2]))
    failures = 0
    for remote, local in pairs:
        try:
            want = be._run(f"sha256sum {remote} | cut -d' ' -f1", check=False,
                           timeout=120, action="fetch").stdout.strip()
            proc = be._run(f"base64 -w0 {remote}", check=False, timeout=600,
                           action="fetch")
            blob = proc.stdout.strip()
            if not blob:
                print(f"get: empty response for {remote}", file=sys.stderr)
                failures += 1
                continue
            data = base64.b64decode(blob)
        except Exception as exc:                  # noqa: BLE001
            print(f"get: failed on {remote}: {type(exc).__name__}: "
                  f"{str(exc)[:300]}", file=sys.stderr)
            failures += 1
            continue
        got = hashlib.sha256(data).hexdigest()
        if want and got != want:
            print(f"get: CHECKSUM MISMATCH for {remote}: remote {want}, "
                  f"received {got} ({len(data)} B)", file=sys.stderr)
            failures += 1
            continue
        p = pathlib.Path(local)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        print(f"got {remote} -> {local} ({len(data)} B, sha256 {got[:16]})")
    if failures:
        print(f"get: {failures} of {len(pairs)} transfers failed",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
