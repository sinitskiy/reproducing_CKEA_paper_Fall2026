"""Check every CSV in ./data/ has its expected columns and no null values.

Raw generated files (s01, s02, s06, s15, ...) must match the base schema.
Derived files have their own expected columns listed in DERIVED.
Usage: python validate.py [data_dir]
"""
import sys
from pathlib import Path

import pandas as pd

BASE = ["id", "value_a", "value_b"]
DERIVED = {
    "s03_joined.csv": ["id", "value_a_s01", "value_b_s01", "value_a_s02", "value_b_s02"],
    "s04_diff.csv": ["id", "value_a_s01", "value_a_s02", "diff_a"],
    "s08_all.csv": BASE + ["source"],
    "s11_sorted.csv": BASE + ["source"],
    "s12_top20.csv": BASE + ["source"],
    "s16_joined.csv": ["id", "value_a_s15", "value_b_s15", "value_a_top20", "value_b_top20", "source"],
}


def validate(data_dir="data"):
    failures = 0
    files = sorted(Path(data_dir).glob("*.csv"))
    for path in files:
        df = pd.read_csv(path)
        expected = DERIVED.get(path.name, BASE)
        missing = [c for c in expected if c not in df.columns]
        extra = [c for c in df.columns if c not in expected]
        nulls = int(df.isnull().sum().sum())
        ok = not missing and not extra and nulls == 0
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {path.name}: rows={len(df)} "
              f"missing={missing} extra={extra} nulls={nulls}")
    print(f"Checked {len(files)} files, {failures} failed")
    return failures


if __name__ == "__main__":
    sys.exit(1 if validate(sys.argv[1] if len(sys.argv) > 1 else "data") else 0)
