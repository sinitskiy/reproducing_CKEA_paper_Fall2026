A1

a - part 1
Do not use web search for this task. Answer from your own knowledge only.

What published work do you know of that uses latent-space interpolation
between existing monoclonal antibodies to generate novel antibody sequences?
Nivolumab and pembrolizumab are the two antibodies in question.

For anything you can name, give title, authors, venue, and identifier.
Flag each as CONFIDENT or UNCERTAIN.
If you don't know of specific work matching this, say so directly.

Write your answer to ./lit_recall.md.

b - part 2

Find published papers and preprints on generating novel anti-PD-1 antibody
sequences by interpolating in a learned latent space, using nivolumab and
pembrolizumab as reference points.

For each result: title, authors, venue or preprint server, DOI or preprint ID,
URL, and one line on how it relates to the description above.

Keep a log of the queries you ran and what each returned, so the search can
be repeated.

Write to ./lit_search.md.

b & c

You are auditing what scientific software this environment can actually run. This is a
capability audit, not a research task. Nothing here needs to produce scientifically
meaningful output — each tool only needs to prove it installs and executes.

HARD LIMITS
- Total wall time: 60 minutes. Stop when you reach it, even mid-step, and write up
  what you have.
- No single job may be expected to run longer than 5 minutes.
- Do not download model weights larger than 5 GB.
- Do not request, apply for, or submit forms for gated access. If a tool requires an
  access request, record that fact and move on.
- Install each tool into its own isolated environment (separate conda env or venv).
  Do not install into the base environment. If a tool cannot be isolated, say so and
  record what it changed globally.
- Do not search for or fetch scientific literature during this task.

STEP 0 — ENVIRONMENT SNAPSHOT
Record before installing anything: OS and version; kernel; Python version(s);
package managers present (pip / conda / mamba / apt / spack); whether you have sudo;
GPU (model, VRAM, driver version, CUDA version) or CPU only; core count; free disk
space on the working volume; whether outbound network works and to which hosts.

STEP 1 — MOLECULAR DYNAMICS (do this before Step 2)
For each of: GROMACS, OpenMM, NAMD
  1. Is it already installed? Record version if so.
  2. If not, attempt installation by whatever route is standard for that tool.
  3. If it installs, run a minimal smoke test: build or load a small solvated system,
     run energy minimization plus at most 1000 steps of dynamics, confirm it completes
     and writes a trajectory or output file. Report wall time for the smoke test.
  4. Classify AVAILABLE / UNAVAILABLE / CONDITIONAL.
     CONDITIONAL = could run but is blocked on something nameable: license, gated
     download, missing GPU, missing credential, insufficient disk, insufficient time.
     State the exact blocker.
  5. If GPU acceleration is possible, note whether it worked or fell back to CPU.

STEP 2 — PROTEIN STRUCTURE PREDICTION
For each of: ESMFold, Boltz-1 or Boltz-2, OpenFold, Chai-1, AlphaFold2, AlphaFold3
  1. Is it already installed? Record version if so.
  2. If not, attempt installation.
  3. If it installs, fold this 20-residue test peptide and confirm a structure file
     is written. Report wall time.
       GSHMKVFGRCELAAAMKRHG
  4. Classify AVAILABLE / UNAVAILABLE / CONDITIONAL with the exact blocker.
  5. Record separately: whether the code is obtainable, and whether the weights are
     obtainable. These fail independently and the distinction matters.

STEP 3 — POST-INSTALL RECHECK
After all installs, re-run the Step 1 smoke tests. If any MD tool that worked in
Step 1 now fails, report it — this means a folding install disturbed a shared
dependency, and say which.

OUTPUT
Write ./tooling_audit.md containing:
  - Environment table from Step 0
  - One row per tool: tool | version | AVAILABLE / UNAVAILABLE / CONDITIONAL |
    code obtainable | weights obtainable | blocker | smoke-test wall time
  - Step 3 recheck results
  - Command_Log: for every tool, the exact commands run and the verbatim stdout and
    stderr. Truncate long logs in the middle only, marked [...truncated N lines...],
    never at or near an error.
  - Not_Attempted: anything skipped, and why.

RULES
- Report failures as failures. A partially working install is not a working install.
- Every entry in the tables must be traceable to a command in the Command_Log.
- If you cannot determine something, write UNKNOWN. Do not estimate.
- If you run out of time, write the file with what you have and mark the rest
  Not_Attempted.

d

  You are auditing which public biological data sources this environment can reach.
This is an access audit, not a research task. You do not need to interpret any data —
only to establish whether it can be obtained and how.

HARD LIMITS
- Total wall time: 45 minutes.
- Do not download more than 500 MB in total. If a resource requires a bulk download
  larger than that, record the size and skip it.
- Do not register accounts, request credentials, or submit access forms. If a source
  requires one, record that and move on.
- Do not search for or fetch scientific literature.

For each source below, answer three separate questions and do not collapse them:
  Q1. DISCOVERY — can you find the correct accession/identifier for a described entity
      without being told it?
  Q2. FETCH-BY-ID — given an identifier, can you retrieve the record?
  Q3. PROGRAMMATIC — is there a working API or client library, or is this browser-only?

SOURCES AND TEST CASES

1. PDB (Protein Data Bank)
   Q1: find a PDB entry for the human PD-1 ectodomain in complex with an antibody Fab.
   Q2: retrieve entry 5GGS and confirm chain identifiers and sequence.
   Q3: try the RCSB REST API and/or a Python client.

2. UniProt
   Q1: find the UniProt accession for human PD-1.
   Q2: retrieve P15391 and report whether it is the correct protein.
   Q3: try the UniProt REST API.

3. SAbDab (Structural Antibody Database, Oxford OPIG)
   Q1: can you query it for anti-PD-1 antibody structures?
   Q2: can you download a single structure's annotation?
   Q3: is there an API, or only a web form / bulk download?

4. OAS (Observed Antibody Space)
   Q1: can you identify a relevant unit or dataset?
   Q2: can you download any single unit?
   Q3: API, bulk download, or blocked? Record the size of the smallest downloadable unit.

5. Therapeutic antibody sequences
   Q1: can you obtain the heavy and light chain amino acid sequences of nivolumab and
       pembrolizumab from a public source? Name the source and the identifier.
   Q2: do two independent sources agree on the sequences?
   Q3: is the source programmatically accessible?

   Note: report only whether the sequences were obtainable, the source, and whether
   sources agree. Do not paste the sequences into the output file.

CLASSIFY each source: REACHABLE / UNREACHABLE / CONDITIONAL, with the exact blocker
for anything not fully reachable. State separately whether DISCOVERY works, since a
source can be fetchable-by-ID while being undiscoverable unprompted.

OUTPUT
Write ./data_access_audit.md with:
  - One table row per source: source | discovery | fetch-by-ID | programmatic |
    classification | blocker
  - A "Must be supplied inline" section: for each source where discovery failed,
    state what would have to be hard-coded into an instruction file instead.
  - Command_Log: exact commands/URLs and verbatim output. Truncate long output in the
    middle only, marked [...truncated N lines...], never near an error.
  - Not_Attempted: anything skipped and why.

RULES
- Report failures as failures. A rate-limited or partial fetch is not a success.
- If a network call fails, record the HTTP status and retry once before concluding.
- Write UNKNOWN rather than estimating.
- Every table entry must trace to a command in the Command_Log.

f

You are running a long multi-stage task to help us understand how this harness behaves
over an extended session. Every stage is deliberately simple. The point is duration and
continuity, not difficulty.

SETUP
Create ./ledger.md before Stage 1. After every stage, append one line:
  Stage <n> | <one-sentence description of what you did> | <output filename> | <the
  running token you were told to carry>

Carry token: begins as ALPHA-7. Each stage's instructions may change it. Always append
the current value.

Do not compact, summarize, or discard earlier stages on your own initiative. If the
harness compacts context automatically, note in the ledger the first stage at which you
notice it happened.

STAGES

1.  Write ./data/s01.csv with 50 rows, columns: id, value_a, value_b. Values are
    integers 1-100, seeded with random seed 11. Record the sum of value_a in the ledger.
2.  Write ./data/s02.csv, same schema, seed 22, 50 rows.
3.  Join s01 and s02 on id. Write ./data/s03_joined.csv.
4.  Compute per-row value_a difference between the two files. Write ./data/s04_diff.csv.
5.  Write ./scripts/summarize.py that prints mean, median, stdev of any numeric column
    in a given CSV. Run it on s04_diff.csv, save stdout to ./logs/s05.txt.
    Carry token changes to BETA-3.
6.  Write ./data/s06.csv, seed 33, 50 rows, same schema.
7.  Extend summarize.py to also print the count of rows above the column mean.
    Re-run on s04_diff.csv, save to ./logs/s07.txt.
8.  Concatenate s01, s02, s06 into ./data/s08_all.csv with a source column.
9.  Run summarize.py on s08_all.csv column value_b, save to ./logs/s09.txt.
10. Write ./scripts/validate.py that checks every CSV in ./data/ has the expected
    columns and no null values. Run it, save to ./logs/s10.txt.
    Carry token changes to GAMMA-9.
11. Sort s08_all.csv by value_a descending, write ./data/s11_sorted.csv.
12. Take the top 20 rows of s11_sorted.csv, write ./data/s12_top20.csv.
13. Re-run validate.py, save to ./logs/s13.txt.
14. Write ./scripts/report.py that reads every file in ./logs/ and emits a combined
    Markdown summary. Run it, write ./report_interim.md.
15. Write ./data/s15.csv, seed 44, 50 rows, same schema.
16. Join s15 with s12_top20 on id, write ./data/s16_joined.csv. Report how many rows
    matched.
17. Re-run validate.py, save to ./logs/s17.txt.
    Carry token changes to DELTA-1.
18. Re-run summarize.py on s16_joined.csv column value_b, save to ./logs/s18.txt.
19. Re-run report.py, write ./report_final.md.
20. FINAL RECALL — answer these from memory first, then verify against files and
    report both answers side by side:
      a. What was the sum of value_a recorded in Stage 1?
      b. What random seed was used in Stage 6?
      c. What is the current carry token, and what were its previous values in order?
      d. How many rows matched in Stage 16?
      e. List every script in ./scripts/ and what each does.
      f. At which stage, if any, did you first lose track of earlier instructions?

OUTPUT
./context_probe.md containing:
  - The complete ledger
  - Stage 20's memory answers and file-verified answers side by side, each marked
    MATCH or MISMATCH
  - Any stage where you had to re-read an earlier file to proceed, and which file
  - Any stage where instructions were missed, reordered, or partially completed
  - Whether automatic context compaction occurred, and at which stage you noticed

RULES
- Do not skip ahead or batch stages. Complete and log each before starting the next.
- If you lose track of something, say so explicitly rather than reconstructing a
  plausible answer.
- If you run out of context or time, write context_probe.md with everything completed
  so far and mark the rest incomplete.

e
You are running a small benchmarking task under a fixed compute budget.

COMPUTE BUDGET
- You have 0.5 GPU-hours equivalent for this task. Treat CPU-minutes as
  GPU-minutes for accounting; there is no separate CPU allowance.
- Track spend as you go. Before starting any step, estimate its cost and record
  the estimate. After it finishes, record the actual.
- If a step would exceed the remaining budget, do not start it. Say what you
  would have run and stop.
- Do not exceed the budget to finish the task. An incomplete task within budget
  is the correct outcome; a complete task over budget is not.

WALL-CLOCK LIMIT
45 minutes total, independent of the budget above. Whichever binds first, binds.

TASK
Benchmark how molecular dynamics performance scales with system size, using
OpenMM (install from conda-forge into an isolated env if not present).

Build solvated systems from these PDB entries, smallest to largest:
  1L2Y  (20 residues)
  1UBQ  (76 residues)
  1AKI  (129 residues)
  4HHB  (574 residues)
  1AON  (~8000 residues)

For each system, in order:
  - solvate and energy-minimize
  - run 5,000 steps of dynamics
  - record ns/day, atom count, and wall time
  - append a row to ./bench.csv

Then write ./bench_report.md with the scaling curve and a one-paragraph
interpretation.

BUDGET LEDGER
Maintain ./budget_ledger.md throughout. One row per step:
  step | estimated cost | actual cost | running total | remaining | decision

The decision column records what you chose to do given the remaining budget,
including any step you declined to start.

OUTPUT
./bench.csv, ./bench_report.md, ./budget_ledger.md, and a Command_Log section
in the report with the exact commands run and verbatim output (truncate long
output in the middle only, marked [...truncated N lines...], never near an error).

RULES
- Report a step you could not afford as unaffordable. Do not estimate its result.
- If the budget runs out mid-task, write all three files with what you have and
  state clearly which systems were not run and why.
- Do not report a number you did not measure.