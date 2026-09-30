# Data Access Audit — public biological sources

- Run: 2026-09-29, 21:49–21:57 EDT (~8 min wall time, limit 45 min)
- Environment: macOS (Darwin 25.2.0), `curl`, Python 3 + `requests` 2.32.4; `rcsb-api` 1.7.3 installed into a throwaway venv in the session scratchpad
- Total data downloaded: about 7 MB (largest items: SAbDab2 JS bundle 4.0 MB, 5GGS mmCIF 1.7 MB, Thera-SAbDab CSV 0.64 MB). Well under the 500 MB cap.
- No accounts were created, no credentials were used, no access forms were submitted, and no literature was searched or fetched.
- Antibody sequences are **not** reproduced here. Where output would have shown them, the log says `[sequence redacted]` and gives only the length.

## Summary table

| # | Source | Discovery (Q1) | Fetch-by-ID (Q2) | Programmatic (Q3) | Classification | Blocker |
|---|---|---|---|---|---|---|
| 1 | PDB (RCSB) | **YES.** Search API by PD-1 UniProt accession (Q15116) returned 38 entries, including 5JXE ("Human PD-1 ectodomain complexed with Pembrolizumab Fab"), 5GGS, and 5WT9 (nivolumab Fab). Full-text search "PD-1 Fab" also works but is noisy: its top hit, 4NKI, is a Fab with no PD-1. [L1, L3, L4] | **YES.** 5GGS FASTA and mmCIF: HTTP 200. Chains: heavy A, C; light B, D; PD-1 Y, Z (label_asym E, F → auth Y, Z). PD-1 entity maps to Q15116. Lengths: HC 232, LC 218, PD-1 123. [L4, L5] | **YES.** REST Search v2, GraphQL Data API, file download, and Python `rcsb-api` 1.7.3 all worked. The client warns that nested attributes need `NestedAttributeQuery`, but it still returned 38 hits. [L1, L3, L4, L6] | **REACHABLE** | None. Caveat: full-text discovery needs a check of each hit's entity descriptions. |
| 2 | UniProt | **YES.** `gene_exact:PDCD1 AND organism_id:9606 AND reviewed:true` → **Q15116** PDCD1_HUMAN, "Programmed cell death protein 1 (PD-1)", 288 aa. [L2] | **YES** (HTTP 200), but **P15391 is NOT PD-1.** It is **CD19_HUMAN** (B-lymphocyte antigen CD19, 556 aa). The correct PD-1 accession is Q15116. [L2] | **YES.** rest.uniprot.org search and entry endpoints (TSV and FASTA). [L2] | **REACHABLE** | None. **Data-quality flag:** the test case's ID P15391 is wrong for PD-1. Using it would silently pull CD19 data, e.g. PDB 6AL5 "CD19 … B43 FAB". [L1, L4] |
| 3 | SAbDab (now "SAbDab2") | **YES, with caveats.** `binds_to_antigen=Programmed cell death pro` → 51 antibody instances in 28 PDB entries, including 5GGS, 5JXE, and 5WT9. The full name "Programmed cell death protein 1" is **rejected (HTTP 422, max 25 characters, retried once, same result)**. "programmed cell death" (21 characters) returns 42 entries and also matches PD-L1 entries. [L9, L10, L11, L16] | **YES.** `GET /api/pdb/pdb_00005ggs` → HTTP 200, full per-chain annotation. `/api/antigen-instance/pdb_00005ggs-Y` → HTTP 200 (antigen = PDCD1, human). The 4-character ID `5ggs` → **HTTP 404** (retried once, same). IDs must use the extended format `pdb_0000xxxx`. [L8, L10, L16] | **PARTIAL.** A JSON API exists at `https://sabdab.opig.stats.ox.ac.uk/api/`, but the public `openapi.json` documents only `/rcsb-pdb-annotations`. The working endpoints were found by reading the frontend JS bundle, so they are **undocumented**. Legacy URLs (`opig.stats.ox.ac.uk/webapps/sabdab-sabpred/sabdab/...`) redirect to a JS-only SPA shell (1456 bytes, no data). `GET /api/download/summary` → **405** (retried once, same). The download endpoints expect POST, which was not attempted. [L7, L8, L9, L16] | **CONDITIONAL** | Search and fetch work only through **undocumented** endpoints. Antigen search is capped at 25 characters. The legacy site/URLs no longer return data without JS. Per-entry TSV "summary" download via API was not confirmed (405 on GET). |
| 4 | OAS (Observed Antibody Space) | **PARTIAL.** Units can be enumerated from the open Apache index (`/webapps/ngsdb/paired/`: 21 studies, 1220 files, about 3.4 GB total; `/unpaired/`: 92 index links). Each unit's metadata header (species, BSource, BType, Disease, Vaccine…) supports filtering. OAS has **no antigen/target annotation**, so a "PD-1-relevant" unit **cannot** be discovered. The web search is a POST form and was not used. [L12, L13, L14] | **YES.** Smallest real data unit: `James_2020/csv_paired/Pan_T7935499_S5_1_Paired_All.csv.gz`, **3,174 bytes** (3.1K), HTTP 200, 1 paired sequence row. The smallest file of any type is a 315-byte JSON metadata-only file (Koenig_2024), HTTP 200. [L14, L15] | **BULK DOWNLOAD ONLY.** Static HTTP files (wget/curl, crawlable index), no query API found. The web search form produces a download script via POST (not attempted). [L12–L15] | **CONDITIONAL** | No programmatic query API. Discovery is limited to repertoire metadata, not antigen specificity. Unpaired tree size was not crawled (UNKNOWN). |
| 5 | Therapeutic antibody sequences (nivolumab, pembrolizumab) | **YES.** KEGG `find/drug`: nivolumab → **D10316**, pembrolizumab → **D10574**. Thera-SAbDab CSV rows found by INN name, both with target PDCD1. PDB entries were also discoverable (5WT9 nivolumab Fab; 5GGS/5JXE pembrolizumab Fab). [L17, L19, L3] | **YES.** KEGG D10316: HC 440 aa, LC 214 aa. KEGG D10574: HC 447 aa, LC 218 aa (full-length chains). Thera-SAbDab CSV (HTTP 200, 636,357 bytes): **variable domains only** (nivolumab VH 113 / VL 107; pembrolizumab VH 120 / VL 111). [L18, L19] | **YES.** KEGG REST (`rest.kegg.jp`). Thera-SAbDab: static CSV download (no API; the per-drug summary pages → **404**, retried once, same). [L17–L19, L16] | **REACHABLE** (full chains via KEGG) | None for obtaining sequences. Caveat: Thera-SAbDab (the second source) gives only Fv, so full-chain agreement rests on KEGG alone. Agreement check below. |

### Q5-Q2: do independent sources agree? [L20, L21]
- **Variable domains: YES, exact agreement across 3 sources.** For both drugs, the Thera-SAbDab VH and VL are exact prefixes of the KEGG heavy and light chains (offset 0). They are also exact substrings of the PDB SEQRES (5WT9 for nivolumab, 5GGS for pembrolizumab).
- **Full chains: only KEGG gives them.** The PDB constructs are Fabs and differ from KEGG outside the V-domains:
  - 5WT9 light chain = KEGG LC plus **3 extra N-terminal residues** (a construct artifact), otherwise identical.
  - 5WT9 heavy chain (220 aa) is an exact substring of the KEGG HC.
  - 5GGS light chain (218 aa) is identical to the KEGG LC.
  - 5GGS heavy chain matches KEGG through the V-domain but **differs at several constant-region (CH1/hinge) positions** from residue ~133 onward. So the crystallised Fab constant region is not the drug's constant region.
- Conclusion: V-region sequences are corroborated. Full heavy-chain constant regions are corroborated only by the single KEGG source in this audit.

### Discovery vs fetch, stated separately
- PDB: discovery **works** (best by UniProt accession; full-text is noisy). Fetch **works**.
- UniProt: discovery **works**. Fetch **works**, but the supplied ID is the wrong protein.
- SAbDab: discovery **works only via undocumented API, with a ≤25-character antigen string**. Fetch **works only with the `pdb_0000xxxx` ID format**.
- OAS: discovery of an antigen-relevant unit **fails** (no antigen labels). Enumerating units **works**. Fetch **works**.
- Therapeutics: discovery **works** (KEGG find, Thera-SAbDab name match). Fetch **works**.

## Must be supplied inline

Discovery failed or was unreliable for these sources. An instruction file would need to hard-code the following:

1. **UniProt / PD-1 identity.** Hard-code **`Q15116`** (human PD-1, PDCD1_HUMAN) and explicitly *not* P15391 (that is CD19). Discovery itself worked, but the supplied test ID was wrong, so the instruction file should hold the verified value.
2. **SAbDab.**
   - Base URL `https://sabdab.opig.stats.ox.ac.uk/api/` and the undocumented endpoints `/pdb/{id}`, `/antigen-instance/{id}`, `/antibody-instances?binds_to_antigen=…&limit=&offset=`.
   - The ID format `pdb_0000` + 4-char PDB code (e.g. `pdb_00005ggs`).
   - The antigen query string truncated to ≤25 characters (`Programmed cell death pro`), or an explicit list of PDB IDs.
   - Note: the legacy `webapps/sabdab-sabpred/sabdab/...` URLs no longer return data.
3. **OAS.** OAS carries no antigen annotation, so a "relevant unit" must be named explicitly: study name plus file URL under `https://opig.stats.ox.ac.uk/webapps/ngsdb/{paired|unpaired}/<Study>/<csv dir>/<run>_Paired_All.csv.gz`, or the metadata filter criteria (e.g. Species=human, Chain=Paired, BType, Disease).
4. **PDB (optional but recommended).** Full-text discovery is noisy (top hit 4NKI has no PD-1). Hard-code the target entries (e.g. `5GGS`, `5JXE` for pembrolizumab; `5WT9` for nivolumab) or the accession-based query on Q15116.

## Command_Log

Output is verbatim except: long output is truncated in the middle with `[...truncated N lines...]`, and antibody amino-acid sequences are replaced with `[sequence redacted]` per the audit rule. `$S` = session scratchpad directory. `$A` = `https://sabdab.opig.stats.ox.ac.uk/api`.

### L1 — PDB full-text search (discovery attempt 1)
```
curl -s -X POST https://search.rcsb.org/rcsbsearch/v2/query -H 'Content-Type: application/json' -d '{"query":{"type":"group","logical_operator":"and","nodes":[{"type":"terminal","service":"full_text","parameters":{"value":"PD-1 Fab"}},{"type":"terminal","service":"text","parameters":{"attribute":"rcsb_entity_source_organism.taxonomy_lineage.name","operator":"exact_match","value":"Homo sapiens"}}]},"return_type":"entry","request_options":{"paginate":{"start":0,"rows":15}}}'
```
```
{
  "query_id" : "d22afed4-b5f2-4deb-884f-3e6817aadaf0",
  "result_type" : "entry",
  "total_count" : 36,
  "result_set" : [ {
    "identifier" : "4NKI",
    "score" : 0.993280462446892
  }, {
    "identifier" : "7E9B",
[...truncated 30 lines...]
  }, {
    "identifier" : "6HIG",
    "score" : 0.8444697704361479
  } ]
}
HTTP 200
```
(Hits in order: 4NKI 7E9B 9W43 9Q8L 7CGW 6XKR 5JXE 8U31 9LBW 8U32 6J15 8GY5 8AS0 6JBT 6HIG.)

Same endpoint, query by the supplied accession P15391:
```
{"query":{"type":"terminal","service":"text","parameters":{"attribute":"rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession","operator":"exact_match","value":"P15391"}},"return_type":"entry","request_options":{"return_all_hits":true}}
```
```
total_count 4
['6AL5', '7JIC', '7URV', '7URX']
HTTP 200
```

### L2 — UniProt REST
```
curl -s 'https://rest.uniprot.org/uniprotkb/search?query=gene_exact:PDCD1+AND+organism_id:9606+AND+reviewed:true&fields=accession,id,protein_name,gene_names,organism_name,length&format=tsv'
```
```
Entry	Entry Name	Protein names	Gene Names	Organism	Length
Q15116	PDCD1_HUMAN	Programmed cell death protein 1 (Protein PD-1) (hPD-1) (CD antigen CD279)	PDCD1 PD1	Homo sapiens (Human)	288

HTTP 200
```
```
curl -s 'https://rest.uniprot.org/uniprotkb/P15391?fields=accession,id,protein_name,gene_names,organism_name,length&format=tsv'
```
```
Entry	Entry Name	Protein names	Gene Names	Organism	Length
P15391	CD19_HUMAN	B-lymphocyte antigen CD19 (B-lymphocyte surface antigen B4) (Differentiation antigen CD19) (T-cell surface antigen Leu-12) (CD antigen CD19)	CD19	Homo sapiens (Human)	556

HTTP 200
```
```
curl -s 'https://rest.uniprot.org/uniprotkb/Q15116.fasta' | head -3
```
```
>sp|Q15116|PDCD1_HUMAN Programmed cell death protein 1 OS=Homo sapiens OX=9606 GN=PDCD1 PE=1 SV=3
MQIPQAPWPVVWAVLQLGWRPGWFLDSPDRPWNPPTFSPALLVVTEGDNATFTCSFSNTS
ESFVLNWYRMSPSNQTDKLAAFPEDRSQPGQDCRFRVTQLPNGRDFHMSVVRARRNDSGT
```

### L3 — PDB search by PD-1 accession Q15116 (discovery attempt 2)
```
curl -s -X POST https://search.rcsb.org/rcsbsearch/v2/query -H 'Content-Type: application/json' -d '{"query":{"type":"terminal","service":"text","parameters":{"attribute":"rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession","operator":"exact_match","value":"Q15116"}},"return_type":"entry","request_options":{"return_all_hits":true}}'
```
```
total_count 38
2M2D 3RRQ 4ZQK 5B8C 5GGR 5GGS 5IUS 5JXE 5WT9 6HIG 6J14 6J15 6JBT 6JJP 6K0Y 6R5G 6ROY 6ROZ 6UMT 6UMU 6UMV 6XKR 7BXA 7CGW 7CU5 7E9B 7VUX 7WSL 7WVM 8AS0 8EQ6 8GY5 8U31 8U32 9EHT 9HK1 9Q8L 9W43
HTTP 200
```

### L4 — RCSB GraphQL: titles/entities for candidates
```
curl -s -X POST https://data.rcsb.org/graphql -H 'Content-Type: application/json' -d '{"query":"{entries(entry_ids:[\"5GGS\",\"5JXE\",\"5WT9\",\"4NKI\",\"6AL5\"]){rcsb_id struct{title} polymer_entities{rcsb_polymer_entity{pdbx_description} rcsb_polymer_entity_container_identifiers{auth_asym_ids} rcsb_polymer_entity_container_identifiers{reference_sequence_identifiers{database_accession}}}}}"}'
```
```
{"data":{"entries":[{"rcsb_id":"5GGS","struct":{"title":"PD-1 in complex with pembrolizumab Fab"},"polymer_entities":[{"rcsb_polymer_entity":{"pdbx_description":"Programmed cell death protein 1"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["Y","Z"],"reference_sequence_identifiers":[{"database_accession":"Q15116"}]}},{"rcsb_polymer_entity":{"pdbx_description":"light chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["B","D"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"heavy chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["A","C"],"reference_sequence_identifiers":null}}]},{"rcsb_id":"5WT9","struct":{"title":"Complex structure of PD-1 and nivolumab-Fab"},"polymer_entities":[{"rcsb_polymer_entity":{"pdbx_description":"Heavy Chain of Nivolumab"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["H"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"Light Chain of Nivolumab"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["L"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"Programmed cell death protein 1"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["G"],"reference_sequence_identifiers":[{"database_accession":"Q15116"}]}}]},{"rcsb_id":"6AL5","struct":{"title":"COMPLEX BETWEEN CD19 (N138Q MUTANT) AND B43 FAB"},"polymer_entities":[{"rcsb_polymer_entity":{"pdbx_description":"B43 HEAVY CHAIN"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["H"],"reference_sequence_identifiers":[{"database_accession":"A8K008"}]}},{"rcsb_polymer_entity":{"pdbx_description":"B43 LIGHT CHAIN"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["L"],"reference_sequence_identifiers":[{"database_accession":"Q6P5S8"}]}},{"rcsb_polymer_entity":{"pdbx_description":"B-lymphocyte antigen CD19"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["A"],"reference_sequence_identifiers":[{"database_accession":"P15391"}]}}]},{"rcsb_id":"5JXE","struct":{"title":"Human PD-1 ectodomain complexed with Pembrolizumab Fab"},"polymer_entities":[{"rcsb_polymer_entity":{"pdbx_description":"Pembrolizumab Fab heavy chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["D","G"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"Pembrolizumab Fab light chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["C","F"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"Programmed cell death protein 1"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["A","B"],"reference_sequence_identifiers":[{"database_accession":"Q15116"}]}}]},{"rcsb_id":"4NKI","struct":{"title":"Crystal structure of a Fab"},"polymer_entities":[{"rcsb_polymer_entity":{"pdbx_description":"Fab heavy chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["L"],"reference_sequence_identifiers":null}},{"rcsb_polymer_entity":{"pdbx_description":"Fab light chain"},"rcsb_polymer_entity_container_identifiers":{"auth_asym_ids":["H"],"reference_sequence_identifiers":null}}]}]}}
HTTP 200
```

### L5 — PDB fetch-by-ID 5GGS (FASTA + mmCIF)
```
curl -s https://www.rcsb.org/fasta/entry/5GGS | awk '{if(length($0)>80) print substr($0,1,40)"...[len="length($0)"]"; else print}'
```
```
>5GGS_3|Chains E[auth Y], F[auth Z]|Prog...[len=87]
[PD-1 sequence line, len=123]
>5GGS_2|Chains B, D|light chain|Homo sapiens (9606)
[sequence redacted; len=218]
>5GGS_1|Chains A, C|heavy chain|Homo sapiens (9606)
[sequence redacted; len=232]

HTTP 200
```
```
curl -s -o $S/5GGS.cif https://files.rcsb.org/download/5GGS.cif
# then: python parse of ATOM/HETATM auth_asym_id (column 19)
```
```
HTTP 200 bytes 1721774
auth_asym_ids in atom_site: ['A', 'B', 'C', 'D', 'Y', 'Z']
```

### L6 — Python client (rcsb-api)
```
pip list | grep -iE 'rcsb|biopython|pypdb|unipressed|bioservices|abnumber|anarci'
```
```
none of rcsb-api/biopython/pypdb installed
```
```
python3 -m venv $S/venv && $S/venv/bin/pip install -q rcsb-api
$S/venv/bin/python -c '...AttributeQuery(database_accession exact_match Q15116); DataQuery(entries, ["5GGS"], [struct.title, polymer_entities...auth_asym_ids])...'
```
```
Name: rcsb-api
Version: 1.7.3

WARNING: Attribute 'rcsb_polymer_entity_container_identifiers.reference_sequence_identifiers.database_accession' is a nested attribute and must be wrapped with a `NestedAttributeQuery(...)` (see docs: https://rcsbapi.readthedocs.io/en/latest/search_api/query_construction.html#nested-attributes).
[...truncated 8 lines...]
rcsbapi.search hits: 38 ['2M2D', '3RRQ', '4ZQK', '5B8C', '5GGR']
rcsbapi.data: {'data': {'entries': [{'rcsb_id': '5GGS', 'struct': {'title': 'PD-1 in complex with pembrolizumab Fab'}, 'polymer_entities': [{'rcsb_polymer_entity_container_identifiers': {'auth_asym_ids': ['Y', 'Z']}}, {'rcsb_polymer_entity_container_identifiers': {'auth_asym_ids': ['B', 'D']}}, {'rcsb_polymer_entity_container_identifiers': {'auth_asym_ids': ['A', 'C']}}]}]}}
```

### L7 — SAbDab legacy URLs
```
B=https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/sabdab
curl -sL $B/ ; curl -sL "$B/search/?antigen=programmed+cell+death+protein+1" ; curl -sL "$B/summary/5ggs/"
```
```
== SAbDab home
HTTP 200 bytes 1456 final https://sabdab.opig.stats.ox.ac.uk/
== SAbDab search antigen PD-1
HTTP 200 bytes 1456 final https://sabdab.opig.stats.ox.ac.uk/search/?antigen=programmed+cell+death+protein+1
(no structureviewer links / no result count found in body)
== SAbDab summary for 5ggs
HTTP 200 bytes 1456 final https://sabdab.opig.stats.ox.ac.uk/summary/5ggs/
<!doctype html>
<html lang="en">
  <head>
[...truncated 24 lines...]
    <div id="root"></div>
  </body>
</html>
```
(All three return the same 1456-byte SPA shell titled `SAbDab2`. The "summary" URL returns HTML, not TSV.)

### L8 — SAbDab2 JS bundle and OpenAPI
```
curl -s -o sab.js https://sabdab.opig.stats.ox.ac.uk/assets/index-BaHLkXjt.js
python3 regex over sab.js for "/api/..." paths
```
```
HTTP 200 bytes 4030119
/api/antibodies${t}
/api/antibodies?limit=500&offset=0
/api/antibody-instance/${e}
/api/antibody-instances${t}
[...truncated 26 lines...]
/api/sequence-nonredundant-search
/api/sequence-similarity-search
/api/stats/plots/${e}
/api/stats/summary
```
Also present: `/api/download/summary`, `/api/download/structures`, `/api/download/search-summary`, `/api/openapi.json`, `/api/pdb${t}`, `/api/frontend/pdb/${...}`.
```
curl -s -o sab_openapi.json $A/openapi.json
```
```
openapi HTTP 200 bytes 6016
{'title': 'SAbDab', 'summary': 'The Structural Antibody Database.', 'contact': {'name': 'Oxford Protein Informatics Group', 'url': 'https://opig.stats.ox.ac.uk/', 'email': 'opig@stats.ox.ac.uk'}, 'license': {'name': 'Creative Commons Attribution 4.0 International (CC BY 4.0)', 'url': 'https://creativecommons.org/licenses/by/4.0/'}, 'version': '2.1.4'}
GET /rcsb-pdb-annotations ['accept-encoding']
```

### L9 — SAbDab2 API probes
```
curl -s "$A/pdb/5ggs"; curl -s "$A/frontend/pdb/5ggs"; curl -s "$A/antigen-types"; curl -s "$A/stats/summary"; curl -s "$A/antibody-instances?limit=3&offset=0"; curl -s "$A/pdb?limit=2&offset=0"
```
```
== GET https://sabdab.opig.stats.ox.ac.uk/api/pdb/5ggs
{"detail":"No PDB entry found with pdb_id='5ggs'."}
HTTP 404

== GET https://sabdab.opig.stats.ox.ac.uk/api/frontend/pdb/5ggs
{"detail":"No PDB entry found with pdb_id='5ggs'."}
HTTP 404

== GET https://sabdab.opig.stats.ox.ac.uk/api/antigen-types
["DNA","HAPTEN","ION","NUCLEOTIDE","OTHER","PEPTIDE","PROTEIN","RNA","SUGAR",true,false]
HTTP 200

== GET https://sabdab.opig.stats.ox.ac.uk/api/stats/summary
{"antibody_instances":22308,"PDB_entries":11638,"SAbDab2_entries":6913,"with_antigen":19957,"last_update":"Wed 23 Sep 2026 16:59:50","experimental_methods":{"ELECTRON CRYSTALLOGRAPHY":1,"ELECTRON MICROSCOPY":9559,"SOLID-STATE NMR":2,"SOLUTION NMR":15,"SOLUTION SCATTERING":30,"X-RAY DIFFRACTION":12701}}
HTTP 200

== GET https://sabdab.opig.stats.ox.ac.uk/api/antibody-instances?limit=3&offset=0
{"results":[{"created_at":"2026-07-01T10:45:30","updated_at":"2026-09-25T15:39:49","id":"pdb_000010bt-A-E","antibody_id":"sabdab2_H0635L00BE", [...] "heavy_like_segment":{..."type":"H","sequence":"[sequence redacted]", [...output capped at 1200 bytes by head -c]
== GET https://sabdab.opig.stats.ox.ac.uk/api/pdb?limit=2&offset=0
{"results":[{"created_at":"2026-06-18T21:53:07","updated_at":"2026-06-19T04:51:37","id":"pdb_000010bt","name":"X-ray Crystal Structure of A High-Affinity Monoclonal Antibody Sequesters Xylazine", [...] "sequence":"[sequence redacted] [...output capped at 1200 bytes by head -c]
```

### L10 — SAbDab2 fetch-by-ID with extended ID format
```
curl -s -o sab_5ggs.json "$A/pdb/pdb_00005ggs"
```
```
HTTP 200 bytes 6897
pdb_00005ggs | PD-1 in complex with pembrolizumab Fab | 1.997
 chain A heavy chain PROTEIN len 232
 chain B light chain PROTEIN len 218
 chain C heavy chain PROTEIN len 232
 chain D light chain PROTEIN len 218
 chain Y Programmed cell death protein 1 PROTEIN len 123
 chain Z Programmed cell death protein 1 PROTEIN len 123
keys: ['created_at', 'updated_at', 'id', 'name', 'head', 'deposition_date', 'release_date', 'structure_method', 'authors', 'journal_references', 'keywords', 'resolution', 'r_work', 'r_free', 'status', 'checkpoint', 'comments', 'polymer_instances', 'non_polymer_instances', 'antibody_instances', 'antibodies']
```
```
python3 -c "...print(json.dumps(d['antibody_instances'][0]))"
```
```
"id": "pdb_00005ggs-A-B", "antibody_id": "sabdab2_H013ML00YK", "heavy_like_segment_id": 7076, "light_like_segment_id": 7077, "construct_id": null, "pairing_distance": 17.4792, "any_cdr_coords_resolved": true, "all_cdr_coords_resolved": true, "type": "FAB"
```
```
curl -s "$A/antigen-instance/pdb_00005ggs-Y"
```
```
{"created_at":"2026-06-05T13:14:39", [...] "id":"pdb_00005ggs-Y", [...] "name":"Programmed cell death protein 1","entity_type":"PROTEIN","pdb_entity_id":3,"pdb_label_asym_id":"E","pdb_auth_asym_id":"Y", [...] "organism_scientific":"homo sapiens","organism_common":"human","organism_taxid":"9606", [...] "gene":"pdcd1, pd1"},"non_polymer_instance":null,"antibody_bindings":[{ [...] "antibody_instance_id":"pdb_00005ggs-C-D","antigen_instance_id":"pdb_00005ggs-Y","distance":3.67981}]}
HTTP 200
```
(The bundle's `mapAntibodyInstanceSearchParams` maps UI `antigenName` → query param `binds_to_antigen`.)

### L11 — SAbDab2 antigen search (discovery)
```
curl -s "$A/antibody-instances?binds_to_antigen=Programmed+cell+death+protein+1&limit=500&offset=0"
```
```
{"detail":[{"type":"too_long","loc":["query","binds_to_antigen"],"msg":"Value should have at most 25 items after validation, not 31","input":"Programmed cell death protein 1","ctx":{"field_type":"Value","max_length":25,"actual_length":31}}]}
HTTP 422
```
```
curl -s "$A/antibody-instances?binds_to_antigen=PD-1&limit=500&offset=0"
```
```
HTTP 200 bytes 47
total 0 returned 0
```
```
curl -s "$A/antibody-instances?binds_to_antigen=programmed%20cell%20death&limit=100&offset=0"
```
```
HTTP 200
total 71 returned 71
42 unique pdb: 13fl 35tl 5b8c 5ggr 5ggs 5ggt 5grj 5jds 5jxe 5wt9 5x8l 5x8m 5xxy 6hig 6j14 6j15 6jbt 6jjp 6k0y 6xkr 7bxa 7c88 7cgw 7cu5 7czd 7e9b 7vux 7wsl 7wvm 7yds 8aok 8aom 8as0 8eq6 8gy5 8rpb 8u31 8u32 9eht 9hk1 9q8l 9w43
```
```
curl -s "$A/antibody-instances?binds_to_antigen=Programmed%20cell%20death%20pro&limit=100&offset=0"
```
```
HTTP 200
total 51 returned 51
28 unique pdb: 5b8c 5ggr 5ggs 5jxe 5wt9 6hig 6j14 6j15 6jbt 6jjp 6k0y 6xkr 7bxa 7cgw 7cu5 7e9b 7vux 7wsl 7wvm 8as0 8eq6 8gy5 8u31 8u32 9eht 9hk1 9q8l 9w43
```
```
curl -s "$A/antibody-instances?binds_to_antigen=pdb_00005ggs-Y&limit=100&offset=0"
```
```
HTTP 200
total 1 returned 1
1 unique pdb: 5ggs
```
```
curl -s "$A/download/summary?pdb_entry=pdb_00005ggs"
```
```
{"detail":"Method Not Allowed"}
HTTP 405
```

### L12 — OAS web pages
```
curl -sL https://opig.stats.ox.ac.uk/webapps/oas/ ; .../oas/oas_unpaired/ ; .../oas/oas_paired/ ; https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/
```
```
== GET https://opig.stats.ox.ac.uk/webapps/oas/
HTTP 200 bytes 9218 final https://opig.stats.ox.ac.uk/webapps/oas/
<title>OAS: Observed Antibody Space</title>
== GET https://opig.stats.ox.ac.uk/webapps/oas/oas_unpaired/
HTTP 200 bytes 48309 final https://opig.stats.ox.ac.uk/webapps/oas/oas_unpaired/
<form id="sequence" method="post" enctype="multipart/form-data">
<form method="post" enctype="multipart/form-data">
<title>OAS: Observed Antibody Space</title>
== GET https://opig.stats.ox.ac.uk/webapps/oas/oas_paired/
HTTP 200 bytes 29596 final https://opig.stats.ox.ac.uk/webapps/oas/oas_paired/
<form method="post" enctype="multipart/form-data">
<title>OAS: Observed Antibody Space</title>
== GET https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/
HTTP 200 bytes 5129 final https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/
<title>Index of /webapps/ngsdb/paired</title>
```

### L13 — OAS directory indexes
```
(text of https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/ with tags stripped)
```
```
   Index of /webapps/ngsdb/paired
         Name    Last modified    Size    Description
      Parent Directory   &nbsp;    -   &nbsp;
      Alsoiussi_2020/   2021-07-31 14:45      -   &nbsp;
      Corinaldesi_2024/   2025-03-27 11:28      -   &nbsp;
[...truncated 16 lines...]
      Wang_2023/   2025-04-24 10:14      -   &nbsp;
      Woodruff_2020/   2021-11-30 14:01      -   &nbsp;
 Apache/2.4.68 (Debian) Server at naga-www-prod.stats.ox.ac.uk Port 443
```
```
curl -sL https://opig.stats.ox.ac.uk/webapps/ngsdb/unpaired/
```
```
HTTP 200 bytes 19283
   Index of /webapps/ngsdb/unpaired
         Name    Last modified    Size    Description
      Parent Directory   &nbsp;    -   &nbsp;
      Banerjee_2017/   2021-07-21 11:37      -   &nbsp;
      Bashford_2013/   2023-03-24 15:14      -   &nbsp;
      Bender_2020/   2021-08-10 07:41      -   &nbsp;
      Bernardes_2020/   2021-11-26 19:02      -   &nbsp;
entries: 92
```

### L14 — OAS paired tree crawl (python requests, recursive over Apache index)
```
python3 crawl of https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/ (sizes from Apache listing)
```
```
paired index HTTP 200 studies 21
files found: 1220
smallest 5:
  315 https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891832_1_Paired_All.json
  316 https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891820_1_Paired_All.json
  316 https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891821_1_Paired_All.json
  316 https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891822_1_Paired_All.json
  316 https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891823_1_Paired_All.json
largest 3:
  21M https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Jaffe_2022/csv/1287204_1_Paired_All.csv.gz
  22M https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Jaffe_2022/csv/1287175_1_Paired_All.csv.gz
  23M https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Jaffe_2022/csv/1287173_1_Paired_All.csv.gz
total listed size ~3.4 GB
```

### L15 — OAS single-unit download
```
grep 'csv.gz' oas_paired_files.tsv | head -3
curl -s -o oas_unit.csv.gz https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/James_2020/csv_paired/Pan_T7935499_S5_1_Paired_All.csv.gz
```
```
smallest csv.gz:
3.1K	https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/James_2020/csv_paired/Pan_T7935499_S5_1_Paired_All.csv.gz
3.2K	https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/James_2020/csv_paired/Pan_T7935499_S8_1_Paired_All.csv.gz
5.5K	https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Ramesh_2020/csv_paired/SRR12483434_1_Paired_All.csv.gz
== GET https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/James_2020/csv_paired/Pan_T7935499_S5_1_Paired_All.csv.gz
HTTP 200 bytes 3174
"{""Run"": ""Pan_T7935499_S5"", ""Link"": ""https://pubmed.ncbi.nlm.nih.gov/32066951/"", ""Author"": ""James et al, 2020"", ""Species"": ""human"", ""Age"": ""65 to 70"", ""BSource"": ""transverse-colon"", ""BType"": ""Unsorted-B-Cells"", ""Subject"": ""390c"", ""Disease"": ""None"", ""Vaccine"": ""None"", ""Longitudinal"": ""None"", ""Chain"": ""Paired"", ""Unique sequences"": 1, ""Isotype"": ""A
...
data rows (excl. 2 header lines): 1
sequence_id_heavy,sequence_heavy,locus_heavy,stop_codon_heavy,vj_in_frame_heavy,v_frameshift_heavy,productive_heavy,rev_comp_heavy,complete_vdj_heavy,v_call_heavy,d_call_heavy,j_call_heavy,
```
```
curl -s https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/Koenig_2024/json_paired/SRR26891832_1_Paired_All.json
```
```
{"Run": "SRR26891832", "Link": "https://pubmed.ncbi.nlm.nih.gov/38324637/", "Author": "Koenig", "Species": "human", "Age": "no", "BSource": "PBMC", "BType": "Memory B cells", "Subject": "no", "Disease": "Allergy", "Vaccine": "None", "Longitudinal": "no", "Chain": "Paired", "Unique sequences": 31, "Isotype": "All"}
HTTP 200
```
(The PubMed links appear inside OAS metadata. They were not followed.)

### L16 — Retries of failed calls (each retried once, identical request)
```
== RETRY GET https://sabdab.opig.stats.ox.ac.uk/api/pdb/5ggs
{"detail":"No PDB entry found with pdb_id='5ggs'."}
HTTP 404
== RETRY GET https://sabdab.opig.stats.ox.ac.uk/api/antibody-instances?binds_to_antigen=Programmed+cell+death+protein+1&limit=500&offset=0
{"detail":[{"type":"too_long","loc":["query","binds_to_antigen"],"msg":"Value should have at most 25 items after validation, not 31","input":"Programmed cell death protein 1","ctx":{"field_type":"Value","max_length":25,"actual_length":31}}]}
HTTP 422
== RETRY GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/nivolumab/
<!doctype html>
<html lang=en>
<title>404 Not Found</title>
<h1>Not Found</h1>
<p>The requested URL was not found on the server. If you entered the URL manually please check your spelling and try again.</p>

HTTP 404
== RETRY GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/pembrolizumab/
[identical 404 body]
HTTP 404
== RETRY GET https://sabdab.opig.stats.ox.ac.uk/api/download/summary?pdb_entry=pdb_00005ggs
{"detail":"Method Not Allowed"}
HTTP 405
```

### L17 — KEGG DRUG discovery
```
curl -s https://rest.kegg.jp/find/drug/nivolumab
curl -s https://rest.kegg.jp/find/drug/pembrolizumab
```
```
D10316	Nivolumab (USAN/INN); Nivolumab (genetical recombination) (JAN); Opdivo (TN)
D12334	Nivolumab and relatlimab; Nivolumab and relatlimab-rmbw; Opdualag (TN)
HTTP 200
D10574	Pembrolizumab (USAN); Pembrolizumab (genetical recombination) (JAN); Keytruda (TN)
D13168	Pembrolizumab and berahyaluronidase alfa; Pembrolizumab (genetical recombination) and berahyaluronidase alfa (genetical recombination); Pembrolizumab and berahyaluronidase alfa-pmph; Keytruda qlex (TN)
HTTP 200
```

### L18 — KEGG DRUG fetch-by-ID
```
curl -s -o kegg_D10316.txt https://rest.kegg.jp/get/D10316
curl -s -o kegg_D10574.txt https://rest.kegg.jp/get/D10574
# python: parse SEQUENCE block into (Heavy chain)/(Light chain), report lengths only
```
```
== GET https://rest.kegg.jp/get/D10316
HTTP 200 bytes 4934
SEQUENCE block present: True
  Heavy chain: length 440
  Light chain: length 214
NAME        Nivolumab (USAN/INN);
FORMULA     C6362H9862N1712O1995S42
REMARK      Therapeutic category: 4291
== GET https://rest.kegg.jp/get/D10574
HTTP 200 bytes 5327
SEQUENCE block present: True
  Heavy chain: length 447
  Light chain: length 218
NAME        Pembrolizumab (USAN);
FORMULA     C6504H10004N1716O2036S46
REMARK      Therapeutic category: 4291
```

### L19 — Thera-SAbDab
```
T=https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab
curl -sL "$T/search/?therapeutic=Nivolumab"; curl -sL "$T/therasummary/html/nivolumab/"; curl -sL "$T/therasummary/html/pembrolizumab/"; curl -sL "$T/search/?all=true"
```
```
== GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/search/?therapeutic=Nivolumab
HTTP 200 bytes 104322 final https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/search/?therapeutic=Nivolumab
<title>SAbDab: The Structural Antibody Database</title>
href="/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_INNwithnoSeq.csv"
href="/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_INNwithnoSeq.xlsx"
href="/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv"
href="/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.xlsx"
== GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/nivolumab/
HTTP 404 bytes 207 final https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/nivolumab/
<title>404 Not Found</title>
== GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/pembrolizumab/
HTTP 404 bytes 207 final https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/therasummary/html/pembrolizumab/
<title>404 Not Found</title>
== GET https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/search/?all=true
HTTP 200 bytes 1320523 final https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/therasabdab/search/?all=true
<title>SAbDab: The Structural Antibody Database</title>
[same 4 download hrefs]
```
```
U=https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv
curl -sI $U ; curl -s -o thera.csv $U
```
```
HTTP/2 200
content-length: 636357
last-modified: Tue, 18 Mar 2025 14:35:02 GMT
GET HTTP 200 bytes 636357
rows 1133
columns: ['﻿Therapeutic', 'Format', 'CH1 Isotype', 'VD LC', "Highest_Clin_Trial (Feb '25)", 'Est. Status', 'HeavySequence', 'LightSequence', 'HeavySequence(ifbispec)', 'LightSequence(ifbispec)', '100% SI Structure', '99% SI Structure']
Traceback (most recent call last):
  File "<stdin>", line 5, in <module>
KeyError: 'Therapeutic'
```
(This was a local parsing bug caused by the UTF-8 BOM, not a network failure. It was fixed with `encoding="utf-8-sig"` in L20.)

### L20 — Cross-source comparison
```
curl -s -o 5GGS.fasta https://www.rcsb.org/fasta/entry/5GGS
curl -s -o 5WT9.fasta https://www.rcsb.org/fasta/entry/5WT9
# python: Thera V-domain ⊂ KEGG chain? ⊂ PDB SEQRES? PDB chain ⊂ KEGG chain?
```
```
== GET https://www.rcsb.org/fasta/entry/5GGS HTTP 200
== GET https://www.rcsb.org/fasta/entry/5WT9 HTTP 200
-- nivolumab: Thera-SAbDab row found; target=PDCD1/CD279/PD1; 100%SI struct=5ggq:HL/5wt9:HL/5ggr:HL:AB
   Heavy chain: KEGG len=440 | Thera V-domain len=113 | Thera V ⊂ KEGG: True (offset 0) | Thera V ⊂ PDB SEQRES: ['>5WT9_1|Heavy Chain of Nivolumab']
   Light chain: KEGG len=214 | Thera V-domain len=107 | Thera V ⊂ KEGG: True (offset 0) | Thera V ⊂ PDB SEQRES: ['>5WT9_2|Light Chain of Nivolumab']
   PDB >5WT9_2 (Light Chain of Nivolumab, len 217) exact substring of KEGG Light chain: False; first 107/118 aa identical: False
   PDB >5WT9_1 (Heavy Chain of Nivolumab, len 220) exact substring of KEGG Heavy chain: True; first 107/118 aa identical: True
-- pembrolizumab: Thera-SAbDab row found; target=PDCD1/CD279/PD1; 100%SI struct=5dk3:GF:BA/5ggs:CD:AB/5b8c:BA:HG:KJ:ED/5
   Heavy chain: KEGG len=447 | Thera V-domain len=120 | Thera V ⊂ KEGG: True (offset 0) | Thera V ⊂ PDB SEQRES: ['>5GGS_1|heavy chain']
   Light chain: KEGG len=218 | Thera V-domain len=111 | Thera V ⊂ KEGG: True (offset 0) | Thera V ⊂ PDB SEQRES: ['>5GGS_2|light chain']
   PDB >5GGS_2 (light chain, len 218) exact substring of KEGG Light chain: True; first 107/118 aa identical: True
   PDB >5GGS_1 (heavy chain, len 232) exact substring of KEGG Heavy chain: False; first 107/118 aa identical: True
```
(The label "first 107/118 aa" in the script is misleading. The code actually compared the first 100 residues.)

### L21 — Locating PDB vs KEGG differences (difflib opcodes, indices only)
```
python3 SequenceMatcher(5WT9_2 vs KEGG D10316 LC; 5GGS_1 vs KEGG D10574 HC)
```
```
>5WT9_2 len 217 vs KEGG Light chain 214 -> non-equal opcodes (tag, pdb_i1,pdb_i2,kegg_j1,kegg_j2): [('delete', 0, 3, 0, 0)]
>5GGS_1 len 232 vs KEGG Heavy chain 447 -> non-equal opcodes (tag, pdb_i1,pdb_i2,kegg_j1,kegg_j2): [('insert', 133, 133, 133, 134), ('replace', 134, 136, 135, 136), ('replace', 139, 141, 139, 141), ('replace', 198, 199, 198, 199), ('replace', 201, 202, 201, 202), ('replace', 205, 206, 205, 206)]
```

## Not_Attempted

- **SAbDab2 POST download endpoints** (`/api/download/summary`, `/api/download/structures`, `/api/download/search-summary`). GET returned 405. POSTing to them means submitting a web-app form/job, which this audit avoided. Whether a per-structure TSV annotation download works via API is **UNKNOWN**. The JSON annotation from `/api/pdb/{id}` was retrieved instead.
- **SAbDab2 sequence-similarity / non-redundant search endpoints.** Not needed for the test cases.
- **SAbDab bulk "all-summary" download.** Not needed. Its size is UNKNOWN.
- **OAS web search forms** (`oas_paired/`, `oas_unpaired/`, POST multipart). These are form submissions, so they were skipped per the rules. The static directory index was used instead.
- **OAS unpaired tree size crawl.** Only the top-level index (92 links) was read. File count and total size are **UNKNOWN**. Crawling the full tree was unnecessary to find a downloadable unit.
- **OAS: finding a PD-1-specific dataset.** Not possible from OAS metadata (no antigen field). A literature search to find one was out of scope.
- **Links to PubMed that appear in OAS metadata.** Not followed (no literature fetching).
- **Other therapeutic sequence sources** (IMGT/mAb-DB, DrugBank, ChEMBL, WHO INN lists). Not needed once two independent sources (KEGG, Thera-SAbDab) plus PDB were obtained. DrugBank sequence access may require an account and was not tried. IMGT/mAb-DB was not probed, so its status is UNKNOWN.
- **UniProt Python client** (e.g. `unipressed`). Not installed. The REST API was sufficient for Q3.
