#!/usr/bin/env python3
"""Reconcile every numeric claim in a run's final report against the file it cites.

This is the direct automation of PROJECT.md section 6.1: "every number, score, or
claim in the final report must be traceable to a specific file that was actually
produced during this run."

The reports in Week6/run01 and Week6/run02 are already written as claim->source
tables, so the check is mechanical:

  1. Pull every (quantity, value, source-file) triple out of the report.
  2. Resolve the cited path.
  3. Confirm the claimed number actually occurs in that file.

Source attribution comes from one of three places, in order:
  explicit   a `file` / `source` / `evidence` column in the table
  inherited  every backticked path in the prose block immediately above the table
             or bullet list (run01's style: "`results/model/train_summary_main.json`:"
             then a table). If that block names more than one path the attribution is
             AMBIGUOUS: the checker searches all of them and says which one matched,
             rather than guessing. Ambiguity is itself reported (RC7).
  none       no file named -> a section 6.1 violation in its own right

Finding codes:
  RC1  cited file does not exist                            ERROR
  RC2  claimed value does not occur in the cited file       ERROR
  RC3  no source file named for a numeric claim             WARN
  RC4  value matched only after a percent/fraction rescale  WARN
  RC5  weak match: small bare integer, matched but ambiguous INFO
  RC6  claim carries no number (prose) - expert review       INFO
  RC7  inherited source was ambiguous (>1 candidate file)    INFO
  RC8  derived count "N/M" - recount needed, expert review   INFO
  RC0  report unreadable / no claims found                  ERROR

LIMIT OF THE METHOD, stated plainly: a confirmed match means the number occurs
somewhere in the cited file. It does not verify that it occurs under the right
key. Narrowing that needs a per-artifact schema, which is expert-review work.
RC5 marks the cases where coincidence is most likely.

Usage:
  reconcile_claims.py <report.md> [--root DIR] [--json OUT] [--strict] [--quiet]
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (Report, col_index, emit, find_tables, numbers_in,  # noqa: E402
                    parse_num)

MAX_FILE_BYTES = 20 * 1024 * 1024

# Spec/section references are not claims: "C.3a", "section 6.1", "4.4", "§5.2".
SECTION_REF = re.compile(r"(?:§\s*|\b[Ss]ections?\s+|\b[A-Z]\.)\d+(?:\.\d+)*[a-z]?"
                         r"|\b[A-Z]\.\d+[a-z]?\b")
# An em-dash (U+2014) or "--" introduces commentary; an en-dash (U+2013) is a range.
ANNOTATION = re.compile(r"\s(?:\u2014|--)\s")


# "N/M" is a derived count (14/22, 10/11): it is computed from a file, not stored
# in it, so string matching cannot confirm it. Flagged for expert review, not failed.
DERIVED_RATIO = re.compile(r"\d+\s*/\s*\d+")
LEADING_SECTION = re.compile(r"^\s*\**\d+\.\d+\**\s+(?=[A-Za-z])")


def _part_of_identifier(head, start):
    """True if the literal at `start` is inside a token like PD-1, C.3a, Q15116."""
    if start == 0:
        return False
    prev = head[start - 1]
    if prev.isalpha():
        return True
    if prev in "-._" and start >= 2 and head[start - 2].isalpha():
        return True
    return False


def claim_numbers(value_text):
    """Numeric literals that are actually claimed, with commentary stripped."""
    head = ANNOTATION.split(value_text, maxsplit=1)[0]
    head = LEADING_SECTION.sub("", head)
    head = SECTION_REF.sub(" ", head)
    head = head.replace("*", " ").replace("`", " ")
    return [n for n in numbers_in(head) if not _part_of_identifier(head, n[3][0])]

QUANTITY_COLS = {"quantity", "metric", "item", "field", "check", "stage", "what"}
VALUE_COLS = {"value", "result", "measured", "score"}
FILE_COLS = {"file", "source", "evidence", "output file", "artifact", "path"}

# A backticked token that looks like a relative path to a run artifact.
ARTIFACT_EXT = ("json", "jsonl", "csv", "tsv", "md", "txt", "py", "sh", "sbatch",
                "pt", "pdb", "cif", "mmcif", "fasta", "fa", "log", "yaml", "yml",
                "xtc", "dcd", "npz", "tsv", "def", "sif")
PATH_IN_TICKS = re.compile(
    r"`([A-Za-z0-9_][A-Za-z0-9_./-]*\.(?:" + "|".join(ARTIFACT_EXT) + r"))`")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s")


class Claim:
    def __init__(self, line_no, quantity, value_text, sources, attribution):
        self.line_no = line_no
        self.quantity = quantity
        self.value_text = value_text
        self.sources = list(sources)          # candidate files, in document order
        self.attribution = attribution        # explicit | inherited | none

    @property
    def where(self):
        return f"L{self.line_no}"


def preamble_sources(lines, table_line):
    """Every backticked path in the prose block immediately above `table_line`.

    Walks up from the table, through at most one blank line, stopping at a heading,
    another table, or a second blank line. Returns paths in document order.
    """
    out, blanks, i = [], 0, table_line - 1
    while i >= 0:
        raw = lines[i]
        s = raw.strip()
        if not s:
            blanks += 1
            if blanks > 1:
                break
            i -= 1
            continue
        if HEADING.match(raw) or s.startswith("|"):
            break
        out = PATH_IN_TICKS.findall(s) + out
        i -= 1
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def extract_claims(lines):
    """Walk the report once, collecting claims from tables and from bullet lists."""
    claims = []
    table_rows = {}
    for header, rows, hdr_line in find_tables(lines):
        qi = col_index(header, QUANTITY_COLS)
        vi = col_index(header, VALUE_COLS)
        fi = col_index(header, FILE_COLS)
        if vi is None:
            continue  # not a claim table
        if qi is None:
            qi = 0 if vi != 0 else None
        inherited = preamble_sources(lines, hdr_line)
        for line_no, cells in rows:
            table_rows[line_no] = (cells, qi, vi, fi, inherited)

    current_sources = []
    for idx, raw in enumerate(lines):
        line_no = idx + 1

        if line_no in table_rows:
            cells, qi, vi, fi, inherited = table_rows[line_no]
            if vi >= len(cells):
                continue
            quantity = cells[qi].strip() if (qi is not None and qi < len(cells)) else ""
            value_text = cells[vi]
            sources, attribution = [], "none"
            if fi is not None and fi < len(cells):
                found = PATH_IN_TICKS.findall(cells[fi])
                if found:
                    sources, attribution = found, "explicit"
                elif cells[fi].strip().lower().rstrip(".") in ("same", "same file", "as above"):
                    prev = next((c for c in reversed(claims) if c.sources), None)
                    if prev:
                        sources, attribution = prev.sources, "explicit"
            if not sources and inherited:
                sources, attribution = inherited, "inherited"
            claims.append(Claim(line_no, quantity, value_text, sources, attribution))
            continue

        stripped = raw.strip()

        if HEADING.match(raw):
            current_sources = []
            continue

        # A bullet under an active source line is a claim too (run01's §3.3 style).
        if current_sources and re.match(r"^\s*[-*]\s+\S", raw) and claim_numbers(stripped):
            label = re.sub(r"^\s*[-*]\s+", "", stripped)
            label = re.split(r"\s+[-\u2014\u2013]\s+", label, maxsplit=1)[0][:60]
            claims.append(Claim(line_no, label.strip("* "), stripped,
                                current_sources, "inherited"))
            continue

        if stripped.startswith("|"):
            continue
        if not stripped:
            continue
        found = PATH_IN_TICKS.findall(stripped)
        # Only a line that announces a list ("`<file>`:") hands its source to bullets.
        # Narrative prose that happens to cite a file does not.
        current_sources = found if (found and stripped.endswith(":")) else []

    return claims


def pick_root(claims, report_path, explicit_root):
    """Cited paths are relative to the run root, which is not the report's dir."""
    if explicit_root:
        return explicit_root, "given on the command line"
    d = os.path.dirname(os.path.abspath(report_path))
    candidates = [d, os.path.dirname(d), os.path.dirname(os.path.dirname(d))]
    cited = {s for c in claims for s in c.sources}
    best, best_hits = candidates[0], -1
    for cand in candidates:
        hits = sum(1 for p in cited if os.path.exists(os.path.join(cand, p)))
        if hits > best_hits:
            best, best_hits = cand, hits
    return best, f"auto-detected: resolves {best_hits} of {len(cited)} cited path(s)"


_file_cache = {}


def read_file(path):
    if path not in _file_cache:
        try:
            with open(path, "rb") as fh:
                raw = fh.read(MAX_FILE_BYTES)
            _file_cache[path] = raw.decode("utf-8", errors="replace")
        except OSError:
            _file_cache[path] = None
    return _file_cache[path]


def find_value(text, value, decimals):
    """Does `value` occur in `text`? Returns (mode, literal, context) or None."""
    best = None
    modes_for = (lambda c: (("exact", c),)) if value == 0 else (
        lambda c: (("exact", c), ("x100", c * 100.0), ("/100", c / 100.0)))
    for literal, cand, _cdec, span in numbers_in(text):
        for mode, scaled in modes_for(cand):
            if round(scaled, decimals) == round(value, decimals):
                lo = max(0, span[0] - 45)
                ctx = text[lo:span[1] + 25].replace("\n", " ").replace("\r", " ")
                hit = (mode, literal, " ".join(ctx.split()))
                if mode == "exact":
                    return hit
                best = best or hit
    return best


def check_claim(claim, root, rep, cfg):
    nums = claim_numbers(claim.value_text)
    label = f"{claim.quantity or '(unlabelled)'} = {claim.value_text.strip()[:70]}"

    if not nums:
        rep.info("RC6", claim.where, f"non-numeric claim, expert review: {label}")
        return {"status": "prose", "quantity": claim.quantity, "line": claim.line_no}

    if not claim.sources:
        rep.warn("RC3", claim.where,
                 f"section 6.1: numeric claim names no source file — {label}")
        return {"status": "no_source", "quantity": claim.quantity,
                "line": claim.line_no, "value_text": claim.value_text}

    present = [(s, read_file(os.path.join(root, s))) for s in claim.sources]
    missing = [s for s, t in present if t is None]
    readable = [(s, t) for s, t in present if t is not None]

    if not readable:
        rep.err("RC1", claim.where,
                f"cited file does not exist: {', '.join(missing)} — {label}")
        return {"status": "file_missing", "quantity": claim.quantity,
                "line": claim.line_no, "sources": claim.sources, "missing": missing}

    if DERIVED_RATIO.search(ANNOTATION.split(claim.value_text, maxsplit=1)[0]):
        rep.info("RC8", claim.where,
                 f"derived count, not a stored literal — string matching cannot "
                 f"confirm it; recount from {', '.join(claim.sources)} — {label}")
        return {"status": "derived_count", "quantity": claim.quantity,
                "line": claim.line_no, "sources": claim.sources,
                "value_text": claim.value_text}

    if claim.attribution == "inherited" and len(claim.sources) > 1:
        rep.info("RC7", claim.where,
                 f"source inherited from prose naming {len(claim.sources)} files "
                 f"({', '.join(claim.sources)}); searched all — {label}")

    results = []
    for literal, value, decimals, _span in nums:
        hit, where_hit = None, None
        for s, text in readable:
            found = find_value(text, value, decimals)
            if found:
                hit, where_hit = found, s
                if found[0] == "exact":
                    break
        if hit is None:
            rep.err("RC2", claim.where,
                    f"value {literal} not found in "
                    f"{' or '.join(s for s, _ in readable)} — {label}")
            results.append({"literal": literal, "status": "not_found"})
            continue
        mode, matched, ctx = hit
        base = {"literal": literal, "matched_in": where_hit,
                "matched": matched, "context": ctx}
        if mode != "exact":
            rep.warn("RC4", claim.where,
                     f"value {literal} matched in {where_hit} only after {mode} "
                     f"rescale (file literal {matched}) — {label}")
            results.append(dict(base, status="rescaled", mode=mode))
        elif decimals == 0 and abs(value) < 1000:
            rep.info("RC5", claim.where,
                     f"weak match: bare integer {literal} occurs in {where_hit} "
                     f"but could be coincidental — {label}")
            results.append(dict(base, status="weak_match"))
        else:
            results.append(dict(base, status="confirmed"))

    strong = {"confirmed", "weak_match", "rescaled"}
    status = ("confirmed" if all(r["status"] == "confirmed" for r in results)
              else "mixed" if any(r["status"] in strong for r in results)
              else "not_found")
    return {"status": status, "quantity": claim.quantity, "sources": claim.sources,
            "attribution": claim.attribution, "line": claim.line_no,
            "missing_sources": missing, "numbers": results}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", help="final_report.md to reconcile")
    ap.add_argument("--root", help="run root that cited paths are relative to "
                                   "(default: auto-detect)")
    ap.add_argument("--config", help="checks/config.json")
    ap.add_argument("--strict", action="store_true", help="treat WARN as failure")
    ap.add_argument("--json", dest="json_out", help="write a JSON report here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    from common import load_config
    cfg = load_config(a.config)

    rep = Report()
    try:
        with open(a.report, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        rep.err("RC0", os.path.basename(a.report), f"cannot read report: {e}")
        return emit(rep, [f"claim reconciliation: {a.report}"], "report unreadable",
                    a.json_out, a, quiet=a.quiet)

    claims = extract_claims(lines)
    if not claims:
        rep.err("RC0", os.path.basename(a.report),
                "no claim tables or sourced bullet lists found — nothing to reconcile")
        return emit(rep, [f"claim reconciliation: {a.report}"], "no claims found",
                    a.json_out, a, quiet=a.quiet)

    root, how = pick_root(claims, a.report, a.root)
    records = [check_claim(c, root, rep, cfg) for c in claims]

    n_numeric = sum(1 for r in records if r["status"] != "prose")
    n_conf = sum(1 for r in records if r["status"] == "confirmed")
    n_nosrc = sum(1 for r in records if r["status"] == "no_source")
    n_missing = sum(1 for r in records if r["status"] == "file_missing")
    by_attr = {}
    for r in records:
        by_attr[r.get("attribution", "-")] = by_attr.get(r.get("attribution", "-"), 0) + 1

    header = [
        f"claim reconciliation (PROJECT.md 6.1): {a.report}",
        f"run root: {root}  [{how}]",
        f"claims: {len(claims)} total, {n_numeric} numeric, {n_conf} fully confirmed, "
        f"{n_nosrc} with no source named, {n_missing} citing a missing file",
        f"attribution: " + ", ".join(f"{k}={v}" for k, v in sorted(by_attr.items())),
    ]
    summary = f"{n_conf}/{n_numeric} numeric claims confirmed against their cited file"
    return emit(rep, header, summary, a.json_out, a,
                payload={"report": a.report, "run_root": root, "root_detection": how,
                         "n_claims": len(claims), "n_numeric": n_numeric,
                         "n_confirmed": n_conf, "claims": records},
                quiet=a.quiet)


if __name__ == "__main__":
    sys.exit(main())
