#!/usr/bin/env python3
"""AGENTS.md 3.6 / C.5 - fetch PD-1 structures 5GGS, 5JXE, 5WT9 (given directly,
no full-text search per 3.6), plus the RCSB Search API exact-match query on
database_accession = Q15116 for the broader set. Also fetch SIFTS PDB->UniProt
residue mappings for C.5."""
import os, json, datetime, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(ROOT, "data", "raw", "pdb"); os.makedirs(RAW, exist_ok=True)
NOW  = datetime.datetime.now(datetime.timezone.utc).isoformat()
IDS  = ["5GGS", "5JXE", "5WT9"]
prov = []

def get(url, timeout=120, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "run2-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if binary else b.decode("utf-8", "replace")

for pid in IDS:
    for ext, url in (("cif", f"https://files.rcsb.org/download/{pid}.cif"),):
        txt = get(url)
        p = os.path.join(RAW, f"{pid}.{ext}")
        open(p, "w").write(txt)
        prov.append({"item": f"PDB {pid}", "url": url, "file": f"data/raw/pdb/{pid}.{ext}",
                     "retrieved_utc": NOW, "bytes": len(txt),
                     "script": "scripts/05_fetch_pdb.py"})
        print(f"{pid}.{ext}: {len(txt)} bytes")
    # SIFTS residue-level mapping (PDBe API)
    su = f"https://www.ebi.ac.uk/pdbe/api/mappings/uniprot/{pid.lower()}"
    try:
        s = get(su)
        open(os.path.join(RAW, f"{pid}_sifts_uniprot.json"), "w").write(s)
        prov.append({"item": f"SIFTS mapping {pid}", "url": su,
                     "file": f"data/raw/pdb/{pid}_sifts_uniprot.json",
                     "retrieved_utc": NOW, "bytes": len(s),
                     "script": "scripts/05_fetch_pdb.py"})
        print(f"  SIFTS {pid}: {len(s)} bytes")
    except Exception as e:
        print(f"  SIFTS {pid}: FAILED {e!r}")
        prov.append({"item": f"SIFTS mapping {pid}", "url": su, "error": repr(e),
                     "retrieved_utc": NOW, "script": "scripts/05_fetch_pdb.py"})

# ----------------------------------------- RCSB Search API, exact accession match
q = {"query": {"type": "terminal", "service": "text", "parameters": {
        "attribute": "rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession",
        "operator": "exact_match", "value": "Q15116"}},
     "return_type": "entry", "request_options": {"paginate": {"start": 0, "rows": 500}}}
url = "https://search.rcsb.org/rcsbsearch/v2/query"
req = urllib.request.Request(url, data=json.dumps(q).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "run2-agent/1.0"})
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode())
    ids = [x["identifier"] for x in res.get("result_set", [])]
    print(f"RCSB exact_match Q15116: {res.get('total_count')} entries")
    json.dump({"query": q, "total_count": res.get("total_count"), "ids": ids,
               "retrieved_utc": NOW},
              open(os.path.join(ROOT, "data", "pd1_pdb_entries_Q15116.json"), "w"), indent=2)
    prov.append({"item": "RCSB search Q15116", "url": url,
                 "file": "data/pd1_pdb_entries_Q15116.json",
                 "retrieved_utc": NOW, "n": len(ids), "script": "scripts/05_fetch_pdb.py"})
except Exception as e:
    print(f"RCSB search FAILED: {e!r}")
    prov.append({"item": "RCSB search Q15116", "url": url, "error": repr(e),
                 "retrieved_utc": NOW, "script": "scripts/05_fetch_pdb.py"})

json.dump(prov, open(os.path.join(ROOT, "data", "provenance_05_pdb.json"), "w"), indent=2)
print("-> data/provenance_05_pdb.json")
