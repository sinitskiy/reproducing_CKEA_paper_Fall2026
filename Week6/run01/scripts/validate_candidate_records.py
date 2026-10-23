#!/usr/bin/env python3
"""AGENTS.md C.3.5: validate every candidate record against section 4.7 and C.3
BEFORE section 5 starts. Exits non-zero if any check fails."""
import json, os, re, sys, glob
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(RUN, "results", "candidates")
REQ = ["candidate_id", "fractional_position", "latent_vector", "target_conditioning_score",
       "vh_sequence", "vl_sequence", "identity_vs_nivolumab", "identity_vs_pembrolizumab",
       "novelty_check", "vh_novelty", "vl_novelty", "decode_status", "alignment_file"]
PAT = re.compile(r"^cand_(lin|slerp)_(0\.\d0|1\.00)$")
fails, n = [], 0
for p in sorted(glob.glob(os.path.join(CAND, "cand_*.json"))):
    n += 1
    r = json.load(open(p))
    cid = r.get("candidate_id", "?")
    for k in REQ:
        if k not in r:
            fails.append("%s: missing field %s" % (cid, k))
    if not PAT.match(cid):
        fails.append("%s: candidate_id does not match cand_<set>_<pos> (C.3.1)" % cid)
    if os.path.basename(p) != cid + ".json":
        fails.append("%s: filename not derived from candidate_id (C.3.1)" % cid)
    if not isinstance(r.get("novelty_check"), dict):
        fails.append("%s: novelty_check is not an object (C.3.2)" % cid)
    else:
        for k in ("novel", "identical_to_endpoint", "in_corpus"):
            if k not in r["novelty_check"]:
                fails.append("%s: novelty_check missing %s (C.3.2)" % (cid, k))
    if not isinstance(r.get("vl_novelty"), dict) or not isinstance(r.get("vh_novelty"), dict):
        fails.append("%s: vh_novelty/vl_novelty must both be objects (C.3.4)" % cid)
    ap = r.get("alignment_file", "")
    if r.get("decode_status") == "valid":
        if not os.path.exists(os.path.join(RUN, ap)):
            fails.append("%s: alignment_file %s does not resolve from the run directory (C.3.3)" % (cid, ap))
        if cid not in os.path.basename(ap):
            fails.append("%s: alignment filename not derived from candidate_id (C.3.1)" % cid)
        for key in ("identity_vs_nivolumab", "identity_vs_pembrolizumab"):
            for sub in ("vh_pct", "vl_pct"):
                if r[key].get(sub) is None:
                    fails.append("%s: %s.%s is null for a valid decode (4.7)" % (cid, key, sub))
    if not isinstance(r.get("latent_vector"), list) or not r["latent_vector"]:
        fails.append("%s: latent_vector missing or empty (1.3.3)" % cid)
print("records checked: %d" % n)
print("FAILURES: %d" % len(fails))
for f in fails: print("  -", f)
expected = 22
if n != expected:
    print("  - expected %d records (11 positions x 2 interpolations, C.1/C.2), found %d" % (expected, n))
sys.exit(1 if (fails or n != expected) else 0)
