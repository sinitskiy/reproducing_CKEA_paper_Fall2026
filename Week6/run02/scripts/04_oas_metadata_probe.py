#!/usr/bin/env python3
"""AGENTS.md 3.5 - probe each OAS paired unit's metadata header without a full
download, using an HTTP Range request + partial gzip inflate. Filtering is on
repertoire metadata only (species, B-cell source/type, disease, isotype) - the
only filtering OAS permits (3.5)."""
import os, json, zlib, csv, io, datetime, urllib.request, urllib.error, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
units = json.load(open(os.path.join(ROOT, "data", "oas_paired_units.json")))["units"]
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

def head_bytes(url, n=65536, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "run2-agent/1.0",
                                               "Range": f"bytes=0-{n-1}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.status

out = []
for i, u in enumerate(units):
    rec = dict(u)
    try:
        raw, st = head_bytes(u["url"])
        d = zlib.decompressobj(zlib.MAX_WBITS | 16)
        try: text = d.decompress(raw).decode("utf-8", "replace")
        except zlib.error as e: text = ""
        first = text.split("\n", 1)[0]
        meta = {}
        try:
            cell = next(csv.reader(io.StringIO(first)))[0]
            meta = json.loads(cell.replace('""', '"'))
        except Exception as e:
            rec["meta_parse_error"] = repr(e)[:120]
        rec["meta"] = meta
        rec["http_status"] = st
    except Exception as e:
        rec["error"] = repr(e)[:200]
    out.append(rec)
    if (i + 1) % 50 == 0: print(f"probed {i+1}/{len(units)}", flush=True)

ok = [r for r in out if r.get("meta")]
print(f"probed {len(out)} units; metadata parsed for {len(ok)}")
from collections import Counter
for k in ("Species", "BSource", "BType", "Disease", "Isotype", "Chain", "Vaccine"):
    c = Counter(str(r["meta"].get(k)) for r in ok)
    print(f"  {k}: {dict(c.most_common(12))}")
json.dump({"probed_utc": NOW, "script": "scripts/04_oas_metadata_probe.py",
           "n": len(out), "units": out},
          open(os.path.join(ROOT, "data", "oas_unit_metadata.json"), "w"), indent=2)
print("-> data/oas_unit_metadata.json")
