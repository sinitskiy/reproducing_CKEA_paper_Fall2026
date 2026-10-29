#!/usr/bin/env python3
"""Shared machinery for the Week 7 automated-check suite (subtask 2).

Severity / rule-ID / JSON-report conventions match
scripts/validate_candidate_records.py so the suite reads as one tool.

Severities:
  ERROR  a defect the checker is confident about; fails the run
  WARN   a defect under --strict, or a confident finding of lower impact
  INFO   recorded for the coverage table; never fails
"""
import json
import os
import re
import sys

SEVERITIES = ("ERROR", "WARN", "INFO")

# A numeric literal as written in prose: optional sign, thousands commas, decimals.
NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def load_config(path=None):
    """Spec constants. Never hardcode these in a checker."""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    with open(path) as fh:
        return json.load(fh)


class Report:
    def __init__(self):
        self.items = []

    def add(self, sev, rule, where, msg, **extra):
        assert sev in SEVERITIES, sev
        item = {"severity": sev, "rule": rule, "where": where, "message": msg}
        item.update(extra)
        self.items.append(item)

    def err(self, rule, where, msg, **extra):
        self.add("ERROR", rule, where, msg, **extra)

    def warn(self, rule, where, msg, **extra):
        self.add("WARN", rule, where, msg, **extra)

    def info(self, rule, where, msg, **extra):
        self.add("INFO", rule, where, msg, **extra)

    def counts(self):
        return tuple(sum(1 for i in self.items if i["severity"] == s) for s in SEVERITIES)


def parse_num(literal):
    """'40,671' -> (40671.0, 0);  '94.83' -> (94.83, 2).  Returns (value, decimals)."""
    cleaned = literal.replace(",", "")
    try:
        value = float(cleaned)
    except ValueError:
        return None, 0
    decimals = len(cleaned.split(".")[1]) if "." in cleaned else 0
    return value, decimals


def numbers_in(text):
    """All numeric literals in text as [(literal, value, decimals, span)]."""
    out = []
    for m in NUM_RE.finditer(text):
        value, decimals = parse_num(m.group())
        if value is not None:
            out.append((m.group(), value, decimals, m.span()))
    return out


def is_number_cell(text):
    return bool(NUM_RE.search(text))


def emit(rep, header_lines, summary, json_out, args, payload=None, quiet=False):
    """Shared stdout + JSON reporting. Returns a process exit code."""
    n_err, n_warn, n_info = rep.counts()

    if not quiet:
        for line in header_lines:
            print(line)
        print()
        if rep.items:
            by_where = {}
            for i in rep.items:
                by_where.setdefault(i["where"], []).append(i)
            for where in sorted(by_where):
                print(f"  {where}")
                for i in by_where[where]:
                    print(f"    [{i['severity']:5s} {i['rule']:4s}] {i['message']}")
                print()
        else:
            print("  no findings\n")

    strict = getattr(args, "strict", False)
    verdict = "FAIL" if (n_err or (strict and n_warn)) else "PASS"
    print(f"{verdict}: {n_err} error(s), {n_warn} warning(s), {n_info} info — {summary}")

    if json_out:
        doc = {
            "checker": os.path.basename(sys.argv[0]),
            "verdict": verdict,
            "n_errors": n_err, "n_warnings": n_warn, "n_info": n_info,
            "strict": strict,
            "findings": rep.items,
        }
        if payload:
            doc.update(payload)
        with open(json_out, "w") as fh:
            json.dump(doc, fh, indent=2)
        if not quiet:
            print(f"report: {json_out}")

    return 1 if verdict == "FAIL" else 0


# ---------------------------------------------------------------- markdown ---

def split_row(line):
    """'| a | b |' -> ['a','b'].  Tolerates missing outer pipes."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def is_separator(line):
    cells = split_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c != "")


def find_tables(lines):
    """Yield (header_cells, [row_cells...], header_line_no) for every markdown table."""
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and is_separator(lines[i + 1]):
            header = split_row(lines[i])
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                if not is_separator(lines[j]):
                    rows.append((j, split_row(lines[j])))
                j += 1
            yield header, rows, i
            i = j
        else:
            i += 1


def col_index(header, names):
    """Index of the first header cell whose stripped lowercase text is in names."""
    for idx, h in enumerate(header):
        if h.strip().strip("*").lower() in names:
            return idx
    return None
