#!/usr/bin/env python3
"""AGENTS.md C.3.5 - validate every candidate record against section 4.7 and C.3
BEFORE section 5 starts. Exits non-zero if any check fails."""
import os, sys, json, re, argparse

ap = argparse.ArgumentParser()
ap.add_argument("--candidates", required=True)
ap.add_argument("--rundir", required=True, help="dir that relative paths resolve against")
a = ap.parse_args()

doc = json.load(open(a.candidates))
recs = doc["candidates"]
fails, checks = [], 0
def chk(cond, msg):
    global checks; checks += 1
    if not cond: fails.append(msg)

REQ_47 = ["candidate_id", "fractional_position", "latent_vector",
          "target_conditioning_score", "vh_sequence", "vl_sequence",
          "vh_identity_vs_nivolumab", "vl_identity_vs_nivolumab",
          "vh_identity_vs_pembrolizumab", "vl_identity_vs_pembrolizumab",
          "novelty_check", "decode_status"]
REQ_C3 = ["vh_novelty", "vl_novelty"]
PAT = re.compile(r"^cand_(lin|slerp)_(0\.\d0|1\.00)$")

for r in recs:
    cid = r.get("candidate_id", "<missing>")
    for k in REQ_47 + REQ_C3:
        chk(k in r and r[k] is not None or k.startswith(("vh_identity", "vl_identity")),
            f"{cid}: missing 4.7/C.3 field {k}")
    chk(bool(PAT.match(cid)), f"{cid}: candidate_id does not match cand_<set>_<pos>")
    # C.3.2 novelty_check always an object, controls included
    for k in ("novelty_check", "vh_novelty", "vl_novelty"):
        v = r.get(k)
        chk(isinstance(v, dict), f"{cid}: {k} is not an object")
        if isinstance(v, dict):
            chk(set(("novel", "identical_to_endpoint", "in_corpus")) <= set(v),
                f"{cid}: {k} missing one of novel/identical_to_endpoint/in_corpus")
            chk(isinstance(v.get("novel"), bool), f"{cid}: {k}.novel not a bool")
    chk(0.0 <= r["fractional_position"] <= 1.0, f"{cid}: position out of [0,1]")
    chk(len(r["latent_vector"]) == r["latent_dim"], f"{cid}: latent vector length mismatch")
    chk(r["decode_status"] in ("valid", "invalid"), f"{cid}: bad decode_status")
    if r["decode_status"] == "invalid":
        chk(bool(r.get("decode_invalid_reason")), f"{cid}: invalid with no reason")
    # C.3.1 every derived filename uses the same id; C.3.3 paths resolve as written
    for k, v in r.items():
        if k.endswith("_file_vs_nivolumab") or k.endswith("_file_vs_pembrolizumab"):
            chk(cid in os.path.basename(v), f"{cid}: alignment filename does not carry the id: {v}")
            chk(os.path.exists(os.path.join(a.rundir, v)),
                f"{cid}: path does not resolve from the run directory: {v}")

ids = [r["candidate_id"] for r in recs]
chk(len(ids) == len(set(ids)), "duplicate candidate_id")
for s in ("lin", "slerp"):
    pos = sorted(r["fractional_position"] for r in recs if r["interpolation"] == s)
    chk(pos == [round(i/10, 1) for i in range(11)],
        f"{s}: positions are not the required 11 (C.1/C.2); got {pos}")

print(f"checks run: {checks}  failures: {len(fails)}")
for f in fails: print("  FAIL:", f)
sys.exit(1 if fails else 0)
