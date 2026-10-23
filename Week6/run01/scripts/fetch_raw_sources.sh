#!/bin/bash
# Fetches primary raw sources (AGENTS.md 3.3, 3.4, 3.6). All URLs inline per 3.1.
set -u
RUN="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$RUN/data/raw"
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)
fetch () { # url outfile label
  echo "[$TS] GET $1 -> $2"
  gtimeout 300 curl -sSL --fail --retry 2 -o "$2" "$1" && echo "OK $3" || echo "FAIL $3"
}
fetch "https://rest.kegg.jp/get/D10316" "$RUN/data/raw/kegg_D10316_nivolumab.txt" kegg_nivo
fetch "https://rest.kegg.jp/get/D10574" "$RUN/data/raw/kegg_D10574_pembrolizumab.txt" kegg_pembro
fetch "https://rest.uniprot.org/uniprotkb/Q15116.txt" "$RUN/data/raw/uniprot_Q15116.txt" uniprot_txt
fetch "https://rest.uniprot.org/uniprotkb/Q15116.fasta" "$RUN/data/raw/uniprot_Q15116.fasta" uniprot_fasta
fetch "https://rest.uniprot.org/uniprotkb/Q15116.json" "$RUN/data/raw/uniprot_Q15116.json" uniprot_json
fetch "https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv" "$RUN/data/raw/TheraSAbDab_SeqStruc.csv" therasabdab
for p in 5GGS 5JXE 5WT9; do
  fetch "https://files.rcsb.org/download/${p}.cif" "$RUN/data/raw/${p}.cif" "pdb_$p"
  fetch "https://www.ebi.ac.uk/pdbe/api/mappings/uniprot/$(echo $p | tr A-Z a-z)" "$RUN/data/raw/sifts_${p}.json" "sifts_$p"
done
