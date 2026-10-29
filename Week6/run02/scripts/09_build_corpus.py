#!/usr/bin/env python3
"""AGENTS.md 3.2 + C.11 - assemble the training corpus from the extracted OAS
paired units.

Steps, in order:
 1. Load all (VH, VL) pairs from data/oas_extracted/*.tsv.
 2. Length/alphabet sanity filter: 20 canonical aa only; VH 90-140 aa; VL 90-130 aa.
    (The endpoints are VH 113/120 and VL 107/111, so this keeps them in range.)
 3. Deduplicate. CRITERION: exact match on the concatenated string VH + '|' + VL.
    Stated explicitly per 3.2.4. No similarity threshold is used for dedup.
 4. Endpoint screen (C.11): drop a pair if EITHER chain exactly matches an endpoint
    chain, OR BOTH chains are >=95% identical to the SAME endpoint. A >=95% screen on
    a single chain is deliberately NOT used (nivolumab's VL is near-germline).
    Identity: Biopython Bio.Align.PairwiseAligner, global, BLOSUM62, open -11 extend -1,
    identity = matches / length of the shorter sequence.
 5. Seeded subsample to 100,000 if larger (C.11), seed 20251023.
 6. Compute the SLS conditioning score (4.3) for every retained entry.
 7. Train/validation split 95/5, seeded.
"""
import os, sys, json, glob, random, datetime, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import import_module
sls_mod = import_module("08_conditioning_score") if False else None
import importlib.util
spec = importlib.util.spec_from_file_location("sls",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "08_conditioning_score.py"))
sls = importlib.util.module_from_spec(spec); spec.loader.exec_module(sls)

from Bio import Align
from Bio.Align import substitution_matrices

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT  = os.path.join(ROOT, "data", "oas_extracted")
OUT  = os.path.join(ROOT, "data", "corpus"); os.makedirs(OUT, exist_ok=True)
SEED = 20251023
MAX_N = 100000
AA = set("ACDEFGHIKLMNPQRSTVWY")

aligner = Align.PairwiseAligner()
aligner.substitution_matrix = substitution_matrices.load("BLOSUM62")
aligner.open_gap_score = -11; aligner.extend_gap_score = -1; aligner.mode = "global"

def pct_id(a, b):
    aln = aligner.align(a, b)[0]
    m = sum(x == y for x, y in zip(*[str(r) for r in (aln[0], aln[1])]) if x != "-" and y != "-")
    return 100.0 * m / min(len(a), len(b))

def kmers(s, k=5): return {s[i:i+k] for i in range(len(s)-k+1)}

ep = json.load(open(os.path.join(ROOT, "data", "endpoints",
                                 "endpoints_variable_domains.json")))
ep_chains = {(n, c): ep[n][c] for n in ep for c in ("vh", "vl")}
ep_km = {k: kmers(v) for k, v in ep_chains.items()}

stats = {"files": 0, "raw": 0, "alphabet_or_length_rejected": 0}
seen, rows = set(), []
for p in sorted(glob.glob(os.path.join(EXT, "*.tsv"))):
    stats["files"] += 1
    for ln in open(p):
        f = ln.rstrip("\n").split("\t")
        if len(f) < 4: continue
        vh, vl, study, unit = f[0], f[1], f[2], f[3]
        stats["raw"] += 1
        if not (90 <= len(vh) <= 140 and 90 <= len(vl) <= 130) \
           or set(vh) - AA or set(vl) - AA:
            stats["alphabet_or_length_rejected"] += 1; continue
        key = vh + "|" + vl
        if key in seen: continue
        seen.add(key); rows.append((vh, vl, study, unit))
print(f"files={stats['files']} raw_pairs={stats['raw']} "
      f"rejected={stats['alphabet_or_length_rejected']} "
      f"after_exact_dedup={len(rows)}")
stats["after_exact_dedup"] = len(rows)
stats["dedup_criterion"] = "exact string match on VH + '|' + VL"

# ---------------------------------------------------------- C.11 endpoint screen
exact_hits, near_hits, kept = [], [], []
for vh, vl, study, unit in rows:
    drop, why = False, None
    for (n, c), s in ep_chains.items():
        if (c == "vh" and vh == s) or (c == "vl" and vl == s):
            drop, why = True, f"exact match to {n} {c.upper()}"; break
    if drop:
        exact_hits.append({"study": study, "unit": unit, "reason": why}); continue
    # both chains >=95% to the SAME endpoint; k-mer prefilter first
    for n in ep:
        jh = len(kmers(vh) & ep_km[(n, "vh")]) / max(1, len(kmers(vh) | ep_km[(n, "vh")]))
        jl = len(kmers(vl) & ep_km[(n, "vl")]) / max(1, len(kmers(vl) | ep_km[(n, "vl")]))
        if jh < 0.45 or jl < 0.45: continue           # cannot reach 95% on both
        ih = pct_id(vh, ep[n]["vh"]); il = pct_id(vl, ep[n]["vl"])
        if ih >= 95.0 and il >= 95.0:
            drop = True
            near_hits.append({"study": study, "unit": unit, "endpoint": n,
                              "vh_identity": round(ih, 2), "vl_identity": round(il, 2)})
            break
    if not drop: kept.append((vh, vl, study, unit))

print(f"endpoint screen: exact-chain removals={len(exact_hits)} "
      f"both-chain>=95% removals={len(near_hits)} kept={len(kept)}")
stats["endpoint_screen_exact_removed"] = len(exact_hits)
stats["endpoint_screen_near95_removed"] = len(near_hits)
stats["after_endpoint_screen"] = len(kept)
stats["endpoint_present_before_removal"] = bool(exact_hits or near_hits)

# --------------------------------------------------------------- C.11 subsample
subsampled = False
if len(kept) > MAX_N:
    random.Random(SEED).shuffle(kept)
    kept = kept[:MAX_N]; subsampled = True
    print(f"DEVIATION (C.11): corpus exceeded {MAX_N}; seeded random subsample "
          f"to {MAX_N}, seed={SEED}")
stats["subsampled_to_100k"] = subsampled
stats["final_size"] = len(kept)

# ------------------------------------------------------------------- SLS + split
rng = random.Random(SEED + 1)
idx = list(range(len(kept))); rng.shuffle(idx)
nval = int(round(0.05 * len(kept)))
val = set(idx[:nval])
p = os.path.join(OUT, "corpus.tsv")
import statistics
scores = []
with open(p, "w") as o:
    o.write("id\tvh\tvl\tsls\tpenalty\tstudy\tunit\tsplit\n")
    for i, (vh, vl, study, unit) in enumerate(kept):
        s, P, _ = sls.sls(vh, vl); scores.append(s)
        o.write(f"c{i:06d}\t{vh}\t{vl}\t{s:.6f}\t{P:.2f}\t{study}\t{unit}\t"
                f"{'val' if i in val else 'train'}\n")
stats["split"] = {"fraction_val": 0.05, "n_val": nval,
                  "n_train": len(kept) - nval, "seed": SEED + 1,
                  "method": "seeded uniform random shuffle of row indices"}
stats["sls"] = {"mean": round(statistics.mean(scores), 5),
                "sd": round(statistics.pstdev(scores), 5),
                "min": round(min(scores), 5), "max": round(max(scores), 5),
                "p5": round(sorted(scores)[int(0.05*len(scores))], 5),
                "p95": round(sorted(scores)[int(0.95*len(scores))], 5)}
stats["seed"] = SEED
stats["built_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
stats["script"] = "scripts/09_build_corpus.py"
stats["source"] = "OAS paired, human units; see data/oas_download_state.json"
json.dump(stats, open(os.path.join(OUT, "corpus_stats.json"), "w"), indent=2)
json.dump({"exact": exact_hits, "near95_both_chains": near_hits},
          open(os.path.join(OUT, "endpoint_screen_removals.json"), "w"), indent=2)
print(json.dumps(stats["sls"], indent=2))
print(f"-> {p}  ({len(kept)} entries, {nval} validation)")
