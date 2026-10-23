#!/usr/bin/env python3
"""AGENTS.md 3.3 / C.5: verify the retrieved UniProt record is human PD-1 and take the
extracellular-domain range from UniProt's own feature annotation (retrieved, not remembered)."""
import json, os, datetime
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
j = json.load(open(os.path.join(RUN, "data", "raw", "uniprot_Q15116.json")))
seq = j["sequence"]["value"]
names = j["proteinDescription"]["recommendedName"]["fullName"]["value"]
genes = [g["geneName"]["value"] for g in j.get("genes", [])]
org = j["organism"]["scientificName"]
feats = [{"type": f["type"], "start": f["location"]["start"]["value"],
          "end": f["location"]["end"]["value"], "desc": f.get("description", "")}
         for f in j.get("features", [])
         if f["type"] in ("Chain", "Signal", "Topological domain", "Transmembrane", "Domain")]
ecd = [f for f in feats if f["type"] == "Topological domain" and "xtracellular" in f["desc"]]
sig = [f for f in feats if f["type"] == "Signal"]
tm  = [f for f in feats if f["type"] == "Transmembrane"]
checks = {
    "accession_is_Q15116": j["primaryAccession"] == "Q15116",
    "id_is_PDCD1_HUMAN": j["uniProtkbId"] == "PDCD1_HUMAN",
    "organism_is_human": org == "Homo sapiens",
    "length_is_288": len(seq) == 288,
    "gene_PDCD1": "PDCD1" in genes,
}
out = {"retrieved_from": "https://rest.uniprot.org/uniprotkb/Q15116.json",
       "retrieved_utc": datetime.datetime.utcnow().isoformat() + "Z",
       "accession": j["primaryAccession"], "uniprot_id": j["uniProtkbId"],
       "protein_name": names, "genes": genes, "organism": org,
       "length": len(seq), "sequence": seq,
       "verification_checks": checks, "all_checks_pass": all(checks.values()),
       "features_used": feats,
       "signal_peptide": sig, "transmembrane": tm, "extracellular_topological_domain": ecd}
if ecd:
    s, e = ecd[0]["start"], ecd[0]["end"]
    out["ecd_range_used"] = [s, e]
    out["ecd_sequence"] = seq[s-1:e]
    out["ecd_length"] = e - s + 1
dest = os.path.join(RUN, "data", "pd1_Q15116_verified.json")
json.dump(out, open(dest, "w"), indent=2)
with open(os.path.join(RUN, "data", "pd1_ecd.fasta"), "w") as fh:
    fh.write(">PD1_Q15116_ECD_%d-%d\n%s\n" % (out["ecd_range_used"][0], out["ecd_range_used"][1], out["ecd_sequence"]))
print(json.dumps({k: out[k] for k in ("accession","uniprot_id","protein_name","genes","organism","length","verification_checks","all_checks_pass","ecd_range_used","ecd_length")}, indent=2))
print("signal:", sig, "\nTM:", tm)
print("wrote", dest)
