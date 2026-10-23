#!/usr/bin/env python3
"""Extract variable domains from KEGG DRUG records and cross-check against the
Run #1 alignment reference rows. Writes endpoint_crosscheck.json.

Usage: extract_and_crosscheck.py <kegg_dir> <run01_dir> <out_dir>
"""
import json
import re
import sys
import hashlib
import datetime

KEGG_DIR, RUN01, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

# V/C junction motifs, read directly from the KEGG SEQUENCE block text.
# IgG4 CH1 begins ASTKGPSVFPLAP ; kappa CL begins RTVAAPSVFIFPP.
CH1_START = "ASTKGPSVFPLAP"
CL_START = "RTVAAPSVFIFPP"

DRUGS = {"D10316": "nivolumab", "D10574": "pembrolizumab"}


def parse_kegg_chains(path):
    """Return {'Heavy chain': seq, 'Light chain': seq} from a KEGG DRUG record."""
    txt = open(path).read()
    lines = txt.splitlines()
    # SEQUENCE section runs from the SEQUENCE keyword to the next top-level keyword
    start = next(i for i, l in enumerate(lines) if l.startswith("SEQUENCE"))
    end = start + 1
    while end < len(lines) and (lines[end].startswith(" ") or lines[end].startswith("\t")):
        # a top-level keyword starts in col 0; two-space-indented sub-keys like
        # "  TYPE" terminate the sequence block too
        if re.match(r"^  [A-Z]", lines[end]):
            break
        end += 1
    block = lines[start:end]
    block[0] = block[0][len("SEQUENCE"):]

    chains, cur = {}, None
    for l in block:
        s = l.strip()
        m = re.match(r"^\((Heavy chain|Light chain)\)$", s)
        if m:
            cur = m.group(1)
            chains[cur] = []
            continue
        if s.startswith("(Disulfide"):
            cur = None
            continue
        if cur and s:
            chains[cur].append(re.sub(r"[^A-Z]", "", s))
    return {k: "".join(v) for k, v in chains.items()}


def split_variable(seq, const_motif, chain_label):
    idx = seq.find(const_motif)
    if idx < 0:
        raise SystemExit(f"FATAL: constant-region motif {const_motif} not found in {chain_label}")
    return seq[:idx], idx


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ---------- Step A: KEGG-derived variable domains ----------
kegg = {}
boundary_notes = {}
for did, name in DRUGS.items():
    chains = parse_kegg_chains(f"{KEGG_DIR}/{did}.txt")
    vh, hidx = split_variable(chains["Heavy chain"], CH1_START, f"{name} H")
    vl, lidx = split_variable(chains["Light chain"], CL_START, f"{name} L")
    kegg[name] = {"VH": vh, "VL": vl}
    boundary_notes[name] = {
        "kegg_id": did,
        "kegg_record_section": "SEQUENCE  (Heavy chain) / (Light chain)",
        "full_heavy_len": len(chains["Heavy chain"]),
        "full_light_len": len(chains["Light chain"]),
        "VH_boundary_rule": f"VH = heavy chain residues 1..{hidx} ; truncated immediately "
                            f"before the IgG4 CH1 start motif '{CH1_START}' at 1-based position {hidx+1}",
        "VL_boundary_rule": f"VL = light chain residues 1..{lidx} ; truncated immediately "
                            f"before the kappa CL start motif '{CL_START}' at 1-based position {lidx+1}",
        "VH_len": len(vh),
        "VL_len": len(vl),
        "VH_sha256": sha(vh),
        "VL_sha256": sha(vl),
    }

# ---------- Step B: alignment-derived rows ----------
BLOCK_RE = re.compile(r"^## (VH|VL) vs (nivolumab|pembrolizumab) (VH|VL)\b")


def parse_alignment_rows(path):
    """Return {(endpoint, chain): {'target': seq, 'query': seq}} with gaps stripped."""
    out = {}
    cur = None
    for line in open(path):
        m = BLOCK_RE.match(line)
        if m:
            cur = (m.group(2), m.group(1))
            out.setdefault(cur, {"target": [], "query": []})
            continue
        if cur is None:
            continue
        m2 = re.match(r"^(target|query)\s+\d+\s+(\S+)", line)
        if m2:
            out[cur][m2.group(1)].append(m2.group(2))
    return {k: {r: "".join(v).replace("-", "") for r, v in d.items()} for k, d in out.items()}


align = {}
for frac, fn in [("0.00", "cand_0.00_alignments.txt"), ("1.00", "cand_1.00_alignments.txt")]:
    align[frac] = parse_alignment_rows(f"{RUN01}/alignments/{fn}")


def diff_positions(a, b, limit=60):
    """1-based positions where a and b differ, compared without realignment."""
    d = [{"pos": i + 1, "kegg": a[i], "alignment": b[i]}
         for i in range(min(len(a), len(b))) if a[i] != b[i]]
    trunc = len(d) > limit
    return d[:limit], trunc


results = []
for frac in ("0.00", "1.00"):
    for (endpoint, chain), rows in sorted(align[frac].items()):
        ref = kegg[endpoint][chain]
        for rowname in ("target", "query"):
            obs = rows[rowname]
            exact = (obs == ref)
            dp, trunc = diff_positions(ref, obs)
            results.append({
                "alignment_file": f"{RUN01}/alignments/cand_{frac}_alignments.txt",
                "alignment_block": f"{chain} vs {endpoint} {chain}",
                "alignment_row_compared": rowname,
                "endpoint": endpoint,
                "chain": chain,
                "kegg_len": len(ref),
                "alignment_row_len": len(obs),
                "lengths_equal": len(ref) == len(obs),
                "exact_match": exact,
                "n_differing_positions_over_common_length": len(
                    [1 for i in range(min(len(ref), len(obs))) if ref[i] != obs[i]]),
                "differing_positions": [] if exact else dp,
                "differing_positions_truncated": trunc,
                "kegg_sha256": sha(ref),
                "alignment_row_sha256": sha(obs),
            })

payload = {
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "generated_by": "scripts/extract_and_crosscheck.py",
    "kegg_source_urls": {d: f"https://rest.kegg.jp/get/{d}" for d in DRUGS},
    "kegg_raw_files": {d: f"{KEGG_DIR}/{d}.txt" for d in DRUGS},
    "variable_domain_boundary_determination": boundary_notes,
    "row_label_note": (
        "Operator brief stated the 'query' rows are the endpoint sequences. Inspection "
        "shows the opposite: the 'target' row changes with the named endpoint across "
        "blocks while the 'query' row is byte-identical across both blocks of a file "
        "(i.e. query = decoded candidate). Both rows are cross-checked below; neither "
        "was silently selected."),
    "crosscheck": results,
    "kegg_variable_domains": kegg,
}
json.dump(payload, open(f"{OUT}/endpoint_crosscheck.json", "w"), indent=2)

for name in DRUGS.values():
    b = boundary_notes[name]
    print(f"{name}: VH {b['VH_len']}aa (H1..{b['VH_len']} of {b['full_heavy_len']}), "
          f"VL {b['VL_len']}aa (L1..{b['VL_len']} of {b['full_light_len']})")
print()
for r in results:
    tag = "EXACT MATCH" if r["exact_match"] else f"MISMATCH ({r['n_differing_positions_over_common_length']} diffs, len {r['kegg_len']} vs {r['alignment_row_len']})"
    print(f"  cand_{r['alignment_file'][-20:-15]} {r['endpoint']:14s} {r['chain']} row={r['alignment_row_compared']:6s} -> {tag}")
