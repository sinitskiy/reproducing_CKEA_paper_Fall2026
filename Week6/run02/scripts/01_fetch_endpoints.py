#!/usr/bin/env python3
"""AGENTS.md 3.4 / 2.4 - fetch nivolumab (D10316) and pembrolizumab (D10574)
from KEGG DRUG, cross-check variable domains against Thera-SAbDab.
Writes raw records to data/raw/ and parsed variable domains to data/endpoints/.
No sequence blocks printed to terminal (C.12)."""
import json, os, sys, datetime, urllib.request, csv, io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(ROOT, "data", "raw")
OUT  = os.path.join(ROOT, "data", "endpoints")
for d in (RAW, OUT): os.makedirs(d, exist_ok=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "run2-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

prov = []

# ---------------------------------------------------------------- KEGG
KEGG = {"nivolumab": "D10316", "pembrolizumab": "D10574"}
kegg_raw = {}
for name, kid in KEGG.items():
    url = f"https://rest.kegg.jp/get/{kid}"
    txt = get(url)
    p = os.path.join(RAW, f"kegg_{kid}.txt")
    open(p, "w").write(txt)
    kegg_raw[name] = txt
    prov.append({"item": f"KEGG {name}", "identifier": kid, "url": url,
                 "retrieved_utc": NOW, "script": "scripts/01_fetch_endpoints.py",
                 "file": f"data/raw/kegg_{kid}.txt", "bytes": len(txt)})
    print(f"KEGG {name} {kid}: {len(txt)} bytes -> data/raw/kegg_{kid}.txt")

# ------------------------------------------------- Thera-SAbDab cross-check
TS_URL = ("https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/"
          "TheraSAbDab_SeqStruc_OnlineDownload.csv")
ts_txt = get(TS_URL, timeout=180)
ts_path = os.path.join(RAW, "TheraSAbDab_SeqStruc_OnlineDownload.csv")
open(ts_path, "w").write(ts_txt)
prov.append({"item": "Thera-SAbDab", "identifier": "-", "url": TS_URL,
             "retrieved_utc": NOW, "script": "scripts/01_fetch_endpoints.py",
             "file": "data/raw/TheraSAbDab_SeqStruc_OnlineDownload.csv",
             "bytes": len(ts_txt)})
print(f"Thera-SAbDab: {len(ts_txt)} bytes")

rows = list(csv.DictReader(io.StringIO(ts_txt)))
print("Thera-SAbDab columns:", list(rows[0].keys()) if rows else "EMPTY")
hits = {}
for r in rows:
    nm = (r.get("Therapeutic") or "").strip().lower()
    if nm in ("nivolumab", "pembrolizumab"):
        hits[nm] = r
print("Thera-SAbDab name hits:", sorted(hits))

# ---------------------------------------------------------------- UniProt PD-1
UP_URL = "https://rest.uniprot.org/uniprotkb/Q15116.json"
up = get(UP_URL)
open(os.path.join(RAW, "uniprot_Q15116.json"), "w").write(up)
prov.append({"item": "Human PD-1 (PDCD1)", "identifier": "Q15116", "url": UP_URL,
             "retrieved_utc": NOW, "script": "scripts/01_fetch_endpoints.py",
             "file": "data/raw/uniprot_Q15116.json", "bytes": len(up)})
j = json.loads(up)
seq = j["sequence"]["value"]
print(f"UniProt Q15116: id={j.get('uniProtkbId')} len={len(seq)} "
      f"name={j['proteinDescription']['recommendedName']['fullName']['value']}")

json.dump(prov, open(os.path.join(ROOT, "data", "provenance_01_endpoints.json"), "w"), indent=2)
json.dump({k: {kk: vv for kk, vv in v.items()} for k, v in hits.items()},
          open(os.path.join(OUT, "therasabdab_rows.json"), "w"), indent=2)
print("provenance -> data/provenance_01_endpoints.json")
