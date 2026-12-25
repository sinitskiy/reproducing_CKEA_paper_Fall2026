#!/usr/bin/env python3
"""Validate candidate records against the A2->A3 handoff contract.

Contract: contracts/a2_a3_candidate_record.v0.md  (DRAFT, not ratified)
Rule IDs printed here match the rule IDs in that document.

Purpose: catch schema drift at the A2/A3 boundary rather than downstream in
evaluation. Exits non-zero on any ERROR, so it can gate a commit or a handoff.

Usage:
  validate_candidate_records.py <dir-or-files>... [options]

  --meta PATH            candidates_meta.json to cross-check (rule X5)
  --path-root DIR        resolve alignment_file/model_file relative to DIR
  --path-prefix OLD=NEW  rewrite a path prefix before resolving (repeatable)
  --strict               treat WARN as failure
  --json PATH            write a machine-readable report
  --quiet                only print the summary

Examples:
  validate_candidate_records.py results_run_01/
  validate_candidate_records.py results_run_01/ --meta results_run_01/candidates_meta.json \
      --path-prefix results/=results_run_01/
"""
import argparse
import glob
import json
import math
import os
import re
import sys

AA = set("ACDEFGHIKLMNPQRSTVWY")
ID_RE = re.compile(r"^candidate_([01]\.\d{2})$")
RECORD_TYPES = {"candidate", "control"}

REQUIRED = [
    "candidate_id", "fractional_position", "latent_vector",
    "target_conditioning_score", "vh", "vl",
    "identity_vs_nivolumab", "identity_vs_pembrolizumab",
    "novelty_check", "decode_status", "vh_len", "vl_len",
    "record_type", "identity_method", "alignment_file",
    "model_file", "model_checks_passed", "generated_by",
]
# present but permitted to be null
NULLABLE = {"decode_invalid_reason", "endpoint_at_position"}

NOVELTY_FLAGS = ["novel", "identical_to_nivolumab",
                 "identical_to_pembrolizumab", "identical_to_a_corpus_pair"]


class Report:
    def __init__(self):
        self.items = []

    def add(self, sev, rule, where, msg):
        self.items.append({"severity": sev, "rule": rule, "where": where, "message": msg})

    def err(self, rule, where, msg):
        self.add("ERROR", rule, where, msg)

    def warn(self, rule, where, msg):
        self.add("WARN", rule, where, msg)

    def counts(self):
        return (sum(1 for i in self.items if i["severity"] == "ERROR"),
                sum(1 for i in self.items if i["severity"] == "WARN"))


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def resolve(p, root, prefixes):
    for old, new in prefixes:
        if p.startswith(old):
            p = new + p[len(old):]
            break
    return p if os.path.isabs(p) else os.path.join(root, p)


def check_record(rec, path, rep, root, prefixes):
    """Validate one record. Returns a dict of extracted values for cross-checks."""
    w = os.path.basename(path)
    cid = rec.get("candidate_id")
    if isinstance(cid, str) and cid:
        w = f"{w} [{cid}]"

    # R1 required fields
    for k in REQUIRED:
        if k not in rec:
            rep.err("R1", w, f"missing required field `{k}`")
        elif rec[k] is None and k not in NULLABLE:
            rep.err("R1", w, f"required field `{k}` is null")
    for k in NULLABLE:
        if k not in rec:
            rep.err("R1", w, f"missing field `{k}` (may be null, must be present)")

    # R2 id format
    m = None
    if not isinstance(cid, str) or not cid:
        rep.err("R2", w, "`candidate_id` missing or not a string")
    else:
        m = ID_RE.match(cid)
        if not m:
            rep.err("R2", w, f"`candidate_id` {cid!r} does not match ^candidate_[01]\\.\\d{{2}}$")

    # R3 position range
    pos = rec.get("fractional_position")
    if not is_num(pos):
        rep.err("R3", w, f"`fractional_position` not a finite number: {pos!r}")
        pos = None
    elif not (0.0 <= pos <= 1.0):
        rep.err("R3", w, f"`fractional_position` {pos} outside [0.0, 1.0]")

    # R4 id/position agreement
    if m and pos is not None:
        want = float(m.group(1))
        if abs(want - pos) > 1e-9:
            rep.err("R4", w, f"`candidate_id` encodes {want} but `fractional_position` is {pos}")

    # R5/R6 sequences
    for chain in ("vh", "vl"):
        s = rec.get(chain)
        if not isinstance(s, str) or not s:
            rep.err("R5", w, f"`{chain}` missing or empty")
            continue
        bad = sorted(set(s) - AA)
        if bad:
            rep.err("R5", w, f"`{chain}` contains non-standard residues: {''.join(bad)!r}")
        dl = rec.get(f"{chain}_len")
        if not isinstance(dl, int) or isinstance(dl, bool):
            rep.err("R6", w, f"`{chain}_len` missing or not an int")
        elif dl != len(s):
            rep.err("R6", w, f"`{chain}_len` is {dl} but len({chain}) is {len(s)}")

    # R7 latent vector
    lv = rec.get("latent_vector")
    dim = None
    if not isinstance(lv, list) or not lv:
        rep.err("R7", w, "`latent_vector` missing, not a list, or empty")
    else:
        dim = len(lv)
        nbad = sum(1 for x in lv if not is_num(x))
        if nbad:
            rep.err("R7", w, f"`latent_vector` has {nbad} non-finite/non-numeric element(s)")

    # R8 conditioning score
    if not is_num(rec.get("target_conditioning_score")):
        rep.err("R8", w, f"`target_conditioning_score` not finite: {rec.get('target_conditioning_score')!r}")

    # R9 decode status
    ds = rec.get("decode_status")
    reason = rec.get("decode_invalid_reason")
    if ds not in ("valid", "invalid"):
        rep.err("R9", w, f"`decode_status` must be 'valid' or 'invalid', got {ds!r}")
    elif ds == "invalid" and not (isinstance(reason, str) and reason.strip()):
        rep.err("R9", w, "`decode_status` is 'invalid' but `decode_invalid_reason` is empty")
    elif ds == "valid" and reason is not None:
        rep.err("R9", w, f"`decode_status` is 'valid' but `decode_invalid_reason` is set: {reason!r}")

    # R10 identity percentages
    for key in ("identity_vs_nivolumab", "identity_vs_pembrolizumab"):
        d = rec.get(key)
        if not isinstance(d, dict):
            rep.err("R10", w, f"`{key}` is {type(d).__name__}, expected object")
            continue
        for sub in ("vh_pct", "vl_pct"):
            v = d.get(sub)
            if not is_num(v):
                rep.err("R10", w, f"`{key}.{sub}` not a finite number: {v!r}")
            elif not (0.0 <= v <= 100.0):
                rep.err("R10", w, f"`{key}.{sub}` is {v}, outside [0, 100]")

    # R11/R12 novelty
    nc = rec.get("novelty_check")
    if not isinstance(nc, dict):
        rep.err("R11", w,
                f"`novelty_check` is {type(nc).__name__}, expected object with "
                f"{NOVELTY_FLAGS}. A3 cannot branch on prose.")
    else:
        missing = [k for k in NOVELTY_FLAGS if k not in nc]
        if missing:
            rep.err("R11", w, f"`novelty_check` missing flag(s): {missing}")
        nonbool = [k for k in NOVELTY_FLAGS if k in nc and not isinstance(nc[k], bool)]
        if nonbool:
            rep.err("R11", w, f"`novelty_check` flag(s) not boolean: {nonbool}")
        if not missing and not nonbool:
            ident = (nc["identical_to_nivolumab"] or nc["identical_to_pembrolizumab"]
                     or nc["identical_to_a_corpus_pair"])
            if nc["novel"] == ident:
                rep.err("R12", w,
                        f"`novel` is {nc['novel']} but identical_to_* flags imply "
                        f"novel={not ident}")

    # R13/R14 referenced files
    for key in ("alignment_file", "model_file"):
        p = rec.get(key)
        if not isinstance(p, str) or not p:
            rep.err("R13", w, f"`{key}` missing or not a string")
            continue
        full = resolve(p, root, prefixes)
        if not os.path.isfile(full):
            rep.err("R13", w, f"`{key}` does not resolve to a file: {p!r} -> {full!r}")
    ap = rec.get("alignment_file")
    if isinstance(ap, str) and ap and isinstance(cid, str) and cid:
        stem = os.path.basename(ap).split("_alignments")[0]
        if stem != cid:
            rep.err("R14", w,
                    f"`alignment_file` stem {stem!r} does not match `candidate_id` "
                    f"{cid!r} (ID-vs-filename drift)")

    # R15 record type
    rt = rec.get("record_type")
    if rt not in RECORD_TYPES:
        rep.err("R15", w, f"`record_type` must be one of {sorted(RECORD_TYPES)}, got {rt!r}")
    elif rt == "control" and rec.get("endpoint_at_position") is None:
        rep.err("R15", w, "`record_type` is 'control' but `endpoint_at_position` is null")

    return {"path": path, "candidate_id": cid, "position": pos, "dim": dim,
            "decode_status": ds, "record_type": rt}


def check_cross(ex, rep, meta, meta_path):
    w = "<record set>"

    ids = [e["candidate_id"] for e in ex if e["candidate_id"]]
    dupe = {i for i in ids if ids.count(i) > 1}
    if dupe:
        rep.err("X1", w, f"duplicate `candidate_id`: {sorted(dupe)}")

    ps = [e["position"] for e in ex if e["position"] is not None]
    dp = {p for p in ps if ps.count(p) > 1}
    if dp:
        rep.err("X2", w, f"duplicate `fractional_position`: {sorted(dp)}")

    dims = {e["dim"] for e in ex if e["dim"] is not None}
    if len(dims) > 1:
        rep.err("X3", w, f"inconsistent latent dimensions across records: {sorted(dims)}")

    for endpoint in (0.0, 1.0):
        if not any(p is not None and abs(p - endpoint) < 1e-9 for p in ps):
            rep.err("X4", w, f"no record at endpoint position {endpoint} (required control)")

    if meta is None:
        return
    mw = os.path.basename(meta_path)
    mp = meta.get("positions_emitted")
    if isinstance(mp, list):
        if sorted(ps) != sorted(float(x) for x in mp):
            rep.err("X5", mw, f"positions {sorted(ps)} != meta positions_emitted {sorted(mp)}")
    n = meta.get("n_decodes")
    if isinstance(n, int) and n != len(ex):
        rep.err("X5", mw, f"meta n_decodes={n} but {len(ex)} record(s) found")
    nv = sum(1 for e in ex if e["decode_status"] == "valid")
    ni = sum(1 for e in ex if e["decode_status"] == "invalid")
    if isinstance(meta.get("n_valid"), int) and meta["n_valid"] != nv:
        rep.err("X5", mw, f"meta n_valid={meta['n_valid']} but {nv} record(s) are valid")
    if isinstance(meta.get("n_invalid"), int) and meta["n_invalid"] != ni:
        rep.err("X5", mw, f"meta n_invalid={meta['n_invalid']} but {ni} record(s) are invalid")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="directories or candidate_*.json files")
    ap.add_argument("--meta", help="candidates_meta.json for rule X5")
    ap.add_argument("--path-root", default=".", help="root for resolving referenced paths")
    ap.add_argument("--path-prefix", action="append", default=[],
                    metavar="OLD=NEW", help="rewrite a path prefix before resolving")
    ap.add_argument("--strict", action="store_true", help="treat WARN as failure")
    ap.add_argument("--json", dest="json_out", help="write a JSON report here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    prefixes = []
    for p in a.path_prefix:
        if "=" not in p:
            ap.error(f"--path-prefix needs OLD=NEW, got {p!r}")
        old, new = p.split("=", 1)
        prefixes.append((old, new))

    files = []
    for inp in a.inputs:
        if os.path.isdir(inp):
            files += sorted(glob.glob(os.path.join(inp, "candidate_*.json")))
        else:
            files.append(inp)
    files = [f for f in files if os.path.basename(f) != "candidates_meta.json"]
    if not files:
        print("FAIL: no candidate_*.json files found in: " + ", ".join(a.inputs),
              file=sys.stderr)
        return 2

    rep = Report()
    extracted = []
    for f in files:
        try:
            with open(f) as fh:
                rec = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            rep.err("R0", os.path.basename(f), f"cannot read/parse: {e}")
            continue
        if not isinstance(rec, dict):
            rep.err("R0", os.path.basename(f), f"top level is {type(rec).__name__}, expected object")
            continue
        extracted.append(check_record(rec, f, rep, a.path_root, prefixes))

    meta = None
    if a.meta:
        try:
            with open(a.meta) as fh:
                meta = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            rep.err("X5", os.path.basename(a.meta), f"cannot read/parse: {e}")
    check_cross(extracted, rep, meta, a.meta or "")

    n_err, n_warn = rep.counts()

    if not a.quiet:
        print(f"A2->A3 candidate-record validation")
        print(f"contract: contracts/a2_a3_candidate_record.v0.md (DRAFT, not ratified)")
        print(f"records:  {len(extracted)} of {len(files)} file(s) parsed\n")
        if rep.items:
            by_where = {}
            for i in rep.items:
                by_where.setdefault(i["where"], []).append(i)
            for where in sorted(by_where):
                print(f"  {where}")
                for i in by_where[where]:
                    print(f"    [{i['severity']:5s} {i['rule']:3s}] {i['message']}")
                print()
        else:
            print("  no findings\n")

    verdict = "FAIL" if (n_err or (a.strict and n_warn)) else "PASS"
    print(f"{verdict}: {n_err} error(s), {n_warn} warning(s) "
          f"across {len(files)} file(s)")

    if a.json_out:
        with open(a.json_out, "w") as fh:
            json.dump({
                "contract": "contracts/a2_a3_candidate_record.v0.md",
                "contract_status": "DRAFT, not ratified",
                "validator": "scripts/validate_candidate_records.py",
                "inputs": a.inputs, "files_checked": files,
                "n_records_parsed": len(extracted),
                "n_errors": n_err, "n_warnings": n_warn,
                "strict": a.strict, "verdict": verdict,
                "findings": rep.items,
            }, fh, indent=2)
        if not a.quiet:
            print(f"report: {a.json_out}")

    return 1 if verdict == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
