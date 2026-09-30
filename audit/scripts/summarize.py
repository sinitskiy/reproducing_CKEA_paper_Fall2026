"""Print mean, median, stdev and count of rows above the mean for numeric columns in a CSV.

Usage: python summarize.py <csv_path> [column]
If column is omitted, every numeric column is summarized.
"""
import sys

import pandas as pd


def summarize(path, column=None):
    df = pd.read_csv(path)
    cols = [column] if column else df.select_dtypes("number").columns
    print(f"File: {path}")
    for col in cols:
        s = df[col]
        above = int((s > s.mean()).sum())
        print(f"[{col}] n={len(s)} mean={s.mean():.4f} median={s.median():.4f} "
              f"stdev={s.std():.4f} above_mean={above}")


if __name__ == "__main__":
    summarize(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
