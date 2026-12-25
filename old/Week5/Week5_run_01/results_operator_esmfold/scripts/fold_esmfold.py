#!/usr/bin/env python3
"""Fold 18 antibody variable domains with the public ESMFold API.

Usage: fold_esmfold.py <run01_dir> <crosscheck_json> <out_dir>
"""
import csv
import datetime
import glob
import hashlib
import json
import os
import sys
import time
import urllib.request
import urllib.error

RUN01, XCHECK, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
URL = "https://api.esmatlas.com/foldSequence/v1/pdb/"
MAX_LEN = 400
SLEEP = 3.0
TIMEOUT = 300


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


# ---------------- build the request list ----------------
reqs = []

for f in sorted(glob.glob(f"{RUN01}/candidate_*.json")):
    d = json.load(open(f))
    rt = d.get("record_type")
    # per operator brief: fold all 7 regardless of record_type; controls are
    # decoded reconstructions, not the drugs -> label decoded_control
    label = "decoded_control" if rt == "control" else rt
    for chain in ("vh", "vl"):
        reqs.append({
            "id": d["candidate_id"], "chain": chain.upper(),
            "sequence": d[chain], "source": "candidate_file",
            "record_type": label, "origin_file": f,
        })

xc = json.load(open(XCHECK))
for name, doms in xc["kegg_variable_domains"].items():
    kegg_id = xc["variable_domain_boundary_determination"][name]["kegg_id"]
    for chain in ("VH", "VL"):
        reqs.append({
            "id": name, "chain": chain, "sequence": doms[chain],
            "source": "kegg", "record_type": "true_endpoint",
            "origin_file": f"https://rest.kegg.jp/get/{kegg_id}",
        })

print(f"{len(reqs)} fold requests queued "
      f"({sum(1 for r in reqs if r['source']=='candidate_file')} candidate chains, "
      f"{sum(1 for r in reqs if r['source']=='kegg')} endpoint chains)\n")


def post_once(seq):
    """Return (http_status, body_bytes, error_str)."""
    req = urllib.request.Request(
        URL, data=seq.encode(), method="POST",
        headers={"Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(), None
    except urllib.error.HTTPError as e:
        return e.code, e.read(), f"HTTPError {e.code}"
    except Exception as e:
        return None, b"", f"{type(e).__name__}: {e}"


manifest = []
for i, r in enumerate(reqs, 1):
    n = len(r["sequence"])
    rec = {
        "id": r["id"], "chain": r["chain"], "source": r["source"],
        "record_type": r["record_type"], "origin": r["origin_file"],
        "length": n, "sha256_sequence": sha(r["sequence"]),
        "endpoint_url": URL, "timestamp_utc": utc(),
    }

    if n > MAX_LEN:
        rec.update({"source": "skipped", "http_status": None,
                    "output_file": None, "status": "skipped",
                    "reason": f"length {n} > {MAX_LEN} residue limit"})
        manifest.append(rec)
        print(f"[{i:2d}/{len(reqs)}] {r['id']}_{r['chain']}  SKIPPED (len {n})")
        continue

    status, body, err = post_once(r["sequence"])
    attempts = 1
    # one retry only, per brief
    if not (status == 200 and body.lstrip().startswith((b"ATOM", b"HEADER", b"PARENT", b"MODEL"))):
        time.sleep(SLEEP)
        status, body, err = post_once(r["sequence"])
        attempts = 2

    rec["attempts"] = attempts
    rec["http_status"] = status
    rec["timestamp_utc"] = utc()

    ok = status == 200 and body.lstrip().startswith((b"ATOM", b"HEADER", b"PARENT", b"MODEL"))
    if ok:
        path = f"{OUT}/{r['id']}_{r['chain']}.pdb"
        open(path, "wb").write(body)
        rec.update({"output_file": path, "status": "ok", "reason": None,
                    "bytes": len(body)})
        print(f"[{i:2d}/{len(reqs)}] {r['id']}_{r['chain']}  len {n:3d}  HTTP {status}  -> {os.path.basename(path)} ({len(body)} B)")
    else:
        snippet = body[:300].decode("utf-8", "replace") if body else ""
        rec.update({"output_file": None, "status": "failed",
                    "reason": err or f"HTTP {status}; body did not start with a PDB record",
                    "response_snippet": snippet})
        print(f"[{i:2d}/{len(reqs)}] {r['id']}_{r['chain']}  len {n:3d}  FAILED  HTTP {status}  {rec['reason']}")

    manifest.append(rec)
    time.sleep(SLEEP)

json.dump({"generated_utc": utc(), "generated_by": "scripts/fold_esmfold.py",
           "endpoint_url": URL, "max_length_filter": MAX_LEN,
           "seconds_between_calls": SLEEP, "retry_policy": "one retry, then recorded as failed",
           "requests": manifest},
          open(f"{OUT}/fold_manifest.json", "w"), indent=2)

# ---------------- pLDDT from CA B-factors ----------------
rows = []
for rec in manifest:
    if rec["status"] != "ok":
        continue
    b = []
    for line in open(rec["output_file"]):
        if line.startswith("ATOM") and line[12:16].strip() == "CA":
            b.append(float(line[60:66]))
    if not b:
        continue
    # ESMFold API returns pLDDT on a 0-100 scale in the B-factor column
    rows.append({
        "file": rec["output_file"], "id": rec["id"], "chain": rec["chain"],
        "source": rec["source"], "n_residues": len(b),
        "mean_plddt": round(sum(b) / len(b), 3),
        "min_plddt": round(min(b), 3),
        "pct_residues_above_70": round(100.0 * sum(1 for x in b if x > 70) / len(b), 3),
    })

with open(f"{OUT}/plddt_summary.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file", "id", "chain", "source", "n_residues",
                                       "mean_plddt", "min_plddt", "pct_residues_above_70"])
    w.writeheader()
    w.writerows(rows)

print(f"\nwrote {OUT}/fold_manifest.json  ({len(manifest)} requests)")
print(f"wrote {OUT}/plddt_summary.csv   ({len(rows)} structures)")
