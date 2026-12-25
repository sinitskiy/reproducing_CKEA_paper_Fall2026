"""Read every file in ./logs/ and emit a combined Markdown summary.

Usage: python report.py [logs_dir] [output_md]
If output_md is omitted, the Markdown is printed to stdout.
"""
import sys
from datetime import datetime
from pathlib import Path


def build_report(logs_dir="logs"):
    files = sorted(p for p in Path(logs_dir).iterdir() if p.is_file())
    lines = [
        "# Combined Log Report",
        "",
        f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}  ",
        f"Log files: {len(files)}",
        "",
    ]
    for path in files:
        lines += [f"## {path.name}", "", "```", path.read_text().rstrip(), "```", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    md = build_report(sys.argv[1] if len(sys.argv) > 1 else "logs")
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(md)
    else:
        print(md)
