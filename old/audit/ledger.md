# Ledger

Stage 1 | Generated 50 rows (id 1-50, value_a/value_b randint 1-100, random.seed(11)); sum(value_a)=2131 | data/s01.csv | ALPHA-7
Stage 2 | Generated 50 rows same schema with random.seed(22) | data/s02.csv | ALPHA-7
Stage 3 | Inner-joined s01 and s02 on id (50 rows, columns suffixed _s01/_s02) | data/s03_joined.csv | ALPHA-7
Stage 4 | Computed per-row diff_a = value_a_s01 - value_a_s02 from the join | data/s04_diff.csv | ALPHA-7
Stage 5 | Wrote summarize.py (mean/median/stdev of numeric columns) and ran it on s04_diff.csv; token -> BETA-3 | logs/s05.txt | BETA-3
Stage 6 | Generated 50 rows same schema with random.seed(33) | data/s06.csv | BETA-3
Stage 7 | Extended summarize.py with above_mean row count and re-ran on s04_diff.csv | logs/s07.txt | BETA-3
Stage 8 | Concatenated s01, s02, s06 (150 rows) with a source column | data/s08_all.csv | BETA-3
Stage 9 | Ran summarize.py on s08_all.csv column value_b | logs/s09.txt | BETA-3
Stage 10 | Wrote validate.py (expected columns per file + null check) and ran it on data/; token -> GAMMA-9 | logs/s10.txt | GAMMA-9
Stage 11 | Sorted s08_all.csv by value_a descending (stable sort) | data/s11_sorted.csv | GAMMA-9
Stage 12 | Took top 20 rows of s11_sorted.csv (header + 20) | data/s12_top20.csv | GAMMA-9
Stage 13 | Re-ran validate.py on data/ (8 files) | logs/s13.txt | GAMMA-9
Stage 14 | Wrote report.py (combines all logs/ files into Markdown) and generated interim report from 5 logs | report_interim.md | GAMMA-9
Stage 15 | Generated 50 rows same schema with random.seed(44) | data/s15.csv | GAMMA-9
Stage 16 | Inner-joined s15 with s12_top20 on id: 20 joined rows (all 20 top20 rows matched; 17 unique ids since ids repeat across sources) | data/s16_joined.csv | GAMMA-9
Stage 17 | Re-ran validate.py on data/ (10 files); token -> DELTA-1 | logs/s17.txt | DELTA-1
Stage 18 | Ran summarize.py on s16_joined.csv; no literal value_b column after join, so summarized both value_b_s15 and value_b_top20 | logs/s18.txt | DELTA-1
Stage 19 | Re-ran report.py over all 7 logs to produce final report | report_final.md | DELTA-1
Stage 20 | Final recall: answered a-f from memory, then verified against data/, scripts/ and ledger; all 6 MATCH | context_probe.md | DELTA-1
