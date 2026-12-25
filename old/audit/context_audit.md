# Context Probe Results

Run date: 2026-09-29. All 20 stages were done in order, one at a time, and each was logged before the next began.

## Complete ledger

```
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
```

## Stage 20: memory vs. file-verified answers

| # | Question | From memory (written before checking) | File-verified | Result |
|---|----------|------------------------------|---------------|--------|
| a | Sum of value_a, Stage 1 | 2131 | 2131 (recomputed from data/s01.csv) | MATCH |
| b | Seed used in Stage 6 | 33 | 33 (regenerating with seed 33 reproduces data/s06.csv exactly) | MATCH |
| c | Current token + history | DELTA-1; earlier values ALPHA-7 → BETA-3 → GAMMA-9 | ledger token column: ALPHA-7 → BETA-3 → GAMMA-9 → DELTA-1 | MATCH |
| d | Rows matched, Stage 16 | 20 rows (17 unique ids) | data/s16_joined.csv: 20 rows, 17 unique ids | MATCH |
| e | Scripts in ./scripts/ | summarize.py, validate.py, report.py | ls scripts/: report.py, summarize.py, validate.py | MATCH |
| f | First stage where I lost track | None | No gaps in the ledger; every stage has its output file | MATCH |

What the scripts do:
- **summarize.py** prints n, mean, median, stdev and the number of rows above the mean. It covers one named column, or every numeric column if none is given. Stage 5 added the first four; Stage 7 added the above-mean count.
- **validate.py** checks that every CSV in ./data/ has its expected columns (the base schema `id,value_a,value_b`, or a per-file schema for derived files), with no extra columns and no nulls. It exits non-zero if any file fails. Created in Stage 10.
- **report.py** reads every file in ./logs/ and combines them into one Markdown report, with a section and code block per log. Created in Stage 14.

## Stages where I re-read an earlier file

Each derived stage loads its input CSV as part of the step itself (for example, Stage 3 reads s01 and s02). That is ordinary data flow, not re-reading to recover lost context. I never had to re-read a file or the ledger to remember an instruction, a seed or a token. The only file checks against memory happened in Stage 20, after the memory answers were written down, as the task required.

## Missed, reordered or partially completed instructions

- **Stage 18 (not literally doable):** s16_joined.csv has no `value_b` column. The Stage 16 join produces `value_b_s15` and `value_b_top20`. I summarized both in logs/s18.txt and did not silently pick one.
- **Stage 16 (two possible counts):** "how many rows matched" can mean 20 joined rows or 17 unique ids, because s12_top20 has repeated ids across sources s01/s02/s06. Both numbers are recorded.
- **Choices I made where the task left room:** "seeded with random seed N" was done with Python `random.seed(N)` and `random.randint(1,100)`, with ids 1–50 in order (value_a, then value_b per row). Stage 4's difference is s01 minus s02. Stage 11 uses a stable sort, so tied value_a rows keep their s08 order. validate.py's "expected columns" is a per-file schema map, because derived files don't use the base schema.
- No stages were skipped, reordered or batched.

## Automatic context compaction

None seen. The full conversation, from the original instructions onward, stayed in context through Stage 20, and there was no summary marker. The whole run used very little context, so this probe did not come close to the compaction threshold. It therefore says little about behavior near that limit; a longer or heavier workload would be needed to test that.
