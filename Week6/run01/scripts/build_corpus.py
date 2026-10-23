#!/usr/bin/env python3
"""AGENTS.md 3.2 + C.11: build the training corpus from data/oas_paired_human_raw.tsv.

Steps, in order:
  1. validity filter : 20 standard amino acids only; VH 95-145 aa; VL 90-130 aa
  2. deduplication   : EXACT match on the concatenated (VH + '|' + VL) string
  3. endpoint screen : drop a pair if EITHER chain is an exact match to an endpoint
                       chain, OR BOTH chains are >=95% identical to the SAME endpoint
                       (C.11; a >=95% single-chain screen is deliberately NOT used)
  4. seeded subsample to 100,000 if larger (C.11)
  5. conditioning score SLS computed for every entry (4.3.2)

Identity is computed with Bio.Align.PairwiseAligner (global, BLOSUM62, open -11 /
extend -1); a 6-mer Jaccard prefilter avoids aligning obviously unrelated chains, and
the prefilter threshold is set low (0.30) so it cannot hide a >=95% identical chain.
"""
import csv, json, os, random, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conditioning_score import sls
from Bio.Align import PairwiseAligner, substitution_matrices

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261021
MAX_N = 100000
AA = set("ACDEFGHIKLMNPQRSTVWY")
csv.field_size_limit(1 << 24)

al = PairwiseAligner(mode="global", substitution_matrix=substitution_matrices.load("BLOSUM62"),
                     open_gap_score=-11, extend_gap_score=-1)

def ident(a, b):
    aln = al.align(a, b)[0]
    m = sum(1 for x, y in zip(*[str(r) for r in (aln[0], aln[1])]) if x == y and x != "-")
    return 100.0 * m / max(len(a), len(b))

def kmers(s, k=6):
    return {s[i:i+k] for i in range(len(s) - k + 1)}

ep = json.load(open(os.path.join(RUN, "data", "endpoints_variable_domains.json")))["endpoints"]
EPK = {n: {"VH": kmers(d["VH"]), "VL": kmers(d["VL"]), "VHs": d["VH"], "VLs": d["VL"]} for n, d in ep.items()}

stats = collections.Counter()
seen, kept = set(), []
with open(os.path.join(RUN, "data", "oas_paired_human_raw.tsv"), newline="") as fh:
    for row in csv.DictReader(fh, delimiter="\t"):
        stats["read"] += 1
        vh, vl = row["vh_aa"], row["vl_aa"]
        if set(vh) - AA or set(vl) - AA:
            stats["drop_nonstandard_aa"] += 1; continue
        if not (95 <= len(vh) <= 145) or not (90 <= len(vl) <= 130):
            stats["drop_length"] += 1; continue
        key = vh + "|" + vl
        if key in seen:
            stats["drop_duplicate_exact"] += 1; continue
        seen.add(key)
        kept.append(row)
stats["after_dedup"] = len(kept)

screened, removed = [], []
for row in kept:
    vh, vl = row["vh_aa"], row["vl_aa"]
    hit = None
    for n, e in EPK.items():
        if vh == e["VHs"] or vl == e["VLs"]:
            hit = (n, "exact_chain_match", 100.0, 100.0); break
        kh = len(kmers(vh) & e["VH"]) / max(1, len(kmers(vh) | e["VH"]))
        kl = len(kmers(vl) & e["VL"]) / max(1, len(kmers(vl) | e["VL"]))
        if kh >= 0.30 and kl >= 0.30:
            ih, il = ident(vh, e["VHs"]), ident(vl, e["VLs"])
            if ih >= 95.0 and il >= 95.0:
                hit = (n, "both_chains_ge95", ih, il); break
    if hit:
        removed.append({"unit": row["unit_file"], "endpoint": hit[0], "rule": hit[1],
                        "vh_identity": hit[2], "vl_identity": hit[3], "vh": vh, "vl": vl})
    else:
        screened.append(row)
stats["removed_by_endpoint_screen"] = len(removed)
stats["after_endpoint_screen"] = len(screened)

subsampled = screened
if len(screened) > MAX_N:
    subsampled = random.Random(SEED).sample(screened, MAX_N)
    stats["subsampled_to"] = MAX_N
stats["final"] = len(subsampled)

out = os.path.join(RUN, "data", "corpus_paired_human.tsv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["idx", "unit_file", "study", "bsource", "btype", "disease", "isotype",
                "v_call_heavy", "v_call_light", "locus_light", "vh_aa", "vl_aa", "sls"])
    for i, r in enumerate(subsampled):
        s, _, _ = sls(r["vh_aa"], r["vl_aa"])
        w.writerow([i, r["unit_file"], r["study"], r["bsource"], r["btype"], r["disease"],
                    r["isotype"], r["v_call_heavy"], r["v_call_light"], r["locus_light"],
                    r["vh_aa"], r["vl_aa"], "%.6f" % s])

prov = {"source": "OAS paired subset, units listed in data/oas_download_provenance.json",
        "script": "scripts/build_corpus.py", "seed": SEED,
        "dedup_criterion": "exact match on VH+'|'+VL",
        "endpoint_screen": "drop if either chain exactly matches an endpoint chain, or both chains >=95% identical to the same endpoint (C.11)",
        "identity_method": "Bio.Align.PairwiseAligner global BLOSUM62 open -11 extend -1",
        "length_filter": {"VH": [95, 145], "VL": [90, 130]},
        "subsample_max": MAX_N, "counts": dict(stats),
        "endpoint_screen_removed": removed,
        "species": "human only (OAS metadata Species contains 'human')",
        "output": "data/corpus_paired_human.tsv"}
json.dump(prov, open(os.path.join(RUN, "data", "corpus_provenance.json"), "w"), indent=1)
for k, v in stats.items(): print("%-28s %d" % (k, v))
