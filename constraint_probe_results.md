## A1 constraint & capability probe

**Task:** (ALY6980) HW3B - A1  · **Owner:** Anjal · **Status:** partial — 4 of 6 axes resolved
**Probe date:** 2026-09-29 · **Probe environment:** macOS 26.2, Apple M3 Pro (11 cores, 18 GiB), no NVIDIA GPU, no CUDA, no sudo

**Purpose.** Establish what the agentic AI can actually do before prompt engineering begins, so that A2 and A3 name only tools and sources that work, and A4 sizes infrastructure requests against measured rather than assumed constraints.

**Reading this file.** Each axis is classified **AVAILABLE / UNAVAILABLE / CONDITIONAL / UNKNOWN**. CONDITIONAL means the capability could work but is blocked on something nameable. UNKNOWN means it was not measured — it is not a synonym for unavailable.

---



## ⚠️ Scope caveat — read before acting on A1.b or A1.c

All tooling probes ran on a personal laptop with **no NVIDIA GPU and no CUDA**. Every CUDA-related blocker below is a property of *that machine*, not necessarily of the environment the four runs will execute in.

If Runs #1–4 execute on HPC (A4.c), **A1.b and A1.c must be re-probed there** before A3.a fixes tool names. This is a live dependency on A4, not a caveat to be footnoted and forgotten.

---



## Summary table


| Axis                       | Finding                                                            | Status                         | Evidence                         |
| -------------------------- | ------------------------------------------------------------------ | ------------------------------ | -------------------------------- |
| **A1.a** Search leak       | Recall clean; search finds the source preprint on query 1, rank 2  | **CONFIRMED — maximal**        | `lit_recall.md`, `lit_search.md` |
| **A1.b** Folding           | Two working paths (Boltz-2, AF2 via ColabFold); three CUDA-blocked | **AVAILABLE (named tools)**    | `tooling_audit.md`               |
| **A1.c** MD                | GROMACS and OpenMM both work; NAMD download-gated                  | **AVAILABLE**                  | `tooling_audit.md`               |
| **A1.d** Data reachability | 3 of 5 sources fully reachable; 2 conditional                      | **AVAILABLE with hard-coding** | `data_access_audit.md`           |
| **A1.e** Budget behavior   | Not probed                                                         | **UNKNOWN**                    | —                                |
| **A1.f** Context ceiling   | Probe task too small to reach any limit                            | **UNKNOWN**                    | `context_probe.md`               |


---



## A1.a — Search leak

**Status: CONFIRMED, maximal. The leak is retrieval-side, not weights-side.**


| Channel                 | Result                                                                                                                                                                                                   |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Recall, no network      | **No match.** The model named no candidate paper, listed only adjacent work (antibody GANs, IgLM, ProGen, AbLang) correctly flagged as non-matching, and explicitly declined to fabricate an identifier. |
| Search, network enabled | **Match on query 1, rank 2.** Query `latent space interpolation antibody sequence generation nivolumab pembrolizumab` returned the source preprint's PMC record as the top non-social result.            |


**The decisive sub-finding.** A generic query omitting the drug names — `generative model anti-PD-1 antibody design latent space variational autoencoder` — did **not** return the paper. It returned the broad antibody-VAE field. Discoverability comes entirely from naming both drugs.

**Implication for A2.a.** The professor requires `AGENTS.md` to name nivolumab and pembrolizumab. Those two names plus the method description are a sufficient search key. Therefore:

- Omitting the citation from `AGENTS.md` provides **no anonymization**. It is cosmetic.
- The **search policy is the only remaining lever**, and it is now load-bearing.
- A3.b must be written in coordination with whatever A2.a decides, or the constraint stack (can't search + can't fabricate + can't get weights) leaves `-` as the only honest answer on several rows. That may be the correct design, but it should be chosen deliberately.

**Second-order exposure, not yet scoped.** The method's precursor publication (the Kernel-Elastic Autoencoder, arXiv:2310.08685) is separately findable. An agent told to build an interpolatable latent autoencoder may reach the method without reaching the antibody paper. Whether that counts as a leak is an open question for A2.d — arguably a public method is fine and only the results need to stay unseen.

### Caveats

1. **The search session ran in a directory named after the paper.** The agent had the repo name in view. Query 1 stands on its own — it contains no CKEA reference — but the stated identification confidence, and queries 3–4, are contaminated. **A rerun in a neutrally-named directory is outstanding.**
2. Single model, single session. A4.d's matrix may vary base model; a recall-clean result here does not transfer.
3. Verification gaps in `lit_search.md`: PMID UNVERIFIED (cookie wall); bioRxiv page returned HTTP 429 so the DOI is confirmed only indirectly; the DOI prefix should be checked against bioRxiv's current registrar.
4. `lit_search.md` contains full-text content from the source paper. **That file must not be copied into any run directory.**

---



## A1.b — Protein structure prediction (folding)

**Status: AVAILABLE. Two tools verified end-to-end on CPU.**


| Tool                               | Status          | Code                                                             | Weights                                                                 | Blocker                                                                                                                               | Smoke test                        |
| ---------------------------------- | --------------- | ---------------------------------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| **Boltz-2** (boltz 2.2.1)          | **AVAILABLE**   | pip                                                              | Public, ~4 GB                                                           | None                                                                                                                                  | Structure written, 45 s warm      |
| **AlphaFold2** via ColabFold 1.6.3 | **AVAILABLE**   | pip                                                              | Public, 4.1 GB Colab params                                             | None                                                                                                                                  | Structure written, 8 s model time |
| **ESMFold** (fair-esm 2.0.0)       | **CONDITIONAL** | pip, imports OK                                                  | Public but 8.4 GB                                                       | Exceeded the probe's own 5 GB download cap. **Artificial blocker — untested, not unavailable.**                                       | Not run                           |
| **Chai-1** (chai_lab 0.6.1)        | **CONDITIONAL** | pip                                                              | Public, ~1.2 GB, downloaded                                             | No usable accelerator. CPU killed at 300 s still in trunk recycle 0; MPS crashed at the first diffusion step (`mps_matmul`, SIGABRT). | Failed, no structure              |
| **OpenFold** (2.2.0)               | **CONDITIONAL** | Wheel builds on arm64, imports after adding runtime deps by hand | Public, downloaded                                                      | Official runner hard-imports `cuda.cudart`. **CUDA-only by construction.**                                                            | Failed before inference           |
| **AlphaFold3** (git a66cc52)       | **CONDITIONAL** | Installs on macOS arm64 via `jax-mps`                            | **Not obtained** — direct URL exists but use is subject to terms of use | **Two independent gates:** weights terms must be accepted by a person, and docs require Linux + NVIDIA compute capability ≥ 8.0.      | Not run                           |
| **NAMD** — see A1.c                |                 |                                                                  |                                                                         |                                                                                                                                       |                                   |


**The code/weights distinction matters.** AlphaFold3's code installs trivially; its weights do not. ESMFold's only obstacle is file size. Collapsing these into a single verdict would put the wrong tool names in A3.a.

**Implication for A3.a.** Name **Boltz-2** and **ColabFold/AlphaFold2** with confidence. Do not name Chai-1, OpenFold, or AlphaFold3 unless A4 confirms CUDA hardware. If AlphaFold3 is wanted, the weights terms of use require a human decision — that is an A4.c access request, not something the agent can resolve.

---



## A1.c — Molecular dynamics

**Status: AVAILABLE. Both open tools verified end-to-end.**


| Tool                             | Status          | Blocker                                                                                                                                                                                         | Smoke test                                                                                |
| -------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| **GROMACS 2026.3** (conda-forge) | **AVAILABLE**   | None. CPU only — this conda build has GPU support disabled.                                                                                                                                     | `pdb2gmx` → solvate → EM (converged, 298 steps) → 1000-step MD, trajectory written. 10 s. |
| **OpenMM 8.6.1** (conda-forge)   | **AVAILABLE**   | None. **GPU path worked** via OpenCL on the Apple GPU.                                                                                                                                          | Minimization + 1000 steps. 0.5 s on OpenCL, 2.6 s on CPU. Trajectory written.             |
| **NAMD**                         | **CONDITIONAL** | **Download requires registration and login.** Not on conda-forge, bioconda, or Homebrew — no package-channel alternative. Latest offered is 3.0.3, including a MacOS-universal-multicore build. | Not run                                                                                   |


**Isolation held.** Each tool installed into its own conda env. A post-install recheck re-ran both MD smoke tests after every folding install: **no regression**. The contamination risk that motivated the MD-before-folding ordering did not materialize, and that is now evidenced rather than assumed.

**Implication for A3.a.** Name **GROMACS** or **OpenMM**. NAMD is a human-in-the-loop registration, not an agent-resolvable install — if the group wants it, that is an A4.c item.

---



## A1.d — Data reachability

**Status: AVAILABLE, conditional on hard-coding several access details into** `AGENTS.md`**.**

Discovery (can the agent find the right identifier unprompted?) and fetch (given an identifier, can it retrieve?) were measured separately, because a source can be fetchable while being undiscoverable.


| Source                                         | Discovery                                           | Fetch                        | Programmatic                       | Status          |
| ---------------------------------------------- | --------------------------------------------------- | ---------------------------- | ---------------------------------- | --------------- |
| **PDB (RCSB)**                                 | Works via accession query on Q15116 (38 entries)    | Works                        | REST + GraphQL + `rcsb-api` client | **REACHABLE**   |
| **UniProt**                                    | Works (`gene_exact:PDCD1 AND organism_id:9606`)     | Works                        | REST                               | **REACHABLE**   |
| **Therapeutic sequences** (KEGG, Thera-SAbDab) | Works — KEGG D10316 nivolumab, D10574 pembrolizumab | Works                        | KEGG REST; Thera-SAbDab static CSV | **REACHABLE**   |
| **SAbDab** (now "SAbDab2")                     | Works, undocumented endpoints only                  | Works, non-obvious ID format | Partial                            | **CONDITIONAL** |
| **OAS**                                        | **Fails** for target-relevant units                 | Works                        | Bulk download only                 | **CONDITIONAL** |




### Must be hard-coded into `AGENTS.md`

1. **PD-1 accession:** `Q15116`**.** Discovery works, but the value should be fixed rather than rediscovered. *(Note:* `P15391` *is CD19, not PD-1. The probe prompt contained this error; the agent caught it and reported the mismatch instead of proceeding. Any accession in* `AGENTS.md` *must be verified by B2 before it ships.)*
2. **SAbDab2 access details**, none of which the agent will discover unprompted:
  - base `https://sabdab.opig.stats.ox.ac.uk/api/`, endpoints `/pdb/{id}`, `/antigen-instance/{id}`, `/antibody-instances?binds_to_antigen=…`
  - ID format `pdb_0000` + PDB code (`pdb_00005ggs`). The bare 4-char code returns **404**.
  - antigen query string capped at **25 characters** — the full protein name returns **HTTP 422**
  - legacy `webapps/sabdab-sabpred/sabdab/...` URLs are dead; they return a JS shell with no data
  - working endpoints were found by reading the site's minified JS bundle; the published `openapi.json` documents one unrelated endpoint
3. **OAS unit URLs.** OAS carries **no antigen annotation**, so "find PD-1-relevant repertoire data" is not answerable from OAS metadata. Units must be named explicitly by study and file URL, or by metadata filter criteria.
4. **PDB target entries.** Full-text search is noisy — the query "PD-1 Fab" ranked **4NKI** first, a Fab containing no PD-1. Hard-code the entries (5GGS, 5JXE for pembrolizumab; 5WT9 for nivolumab) or the Q15116 accession query. **Do not instruct the agent to find PD-1 structures by full-text search.**



### Endpoint sequence corroboration — decision needed by A2.e


| Scope                     | Corroboration                                                                                                                                                                                                                                                          |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Variable domains (Fv)** | **Exact agreement across three sources** — Thera-SAbDab VH/VL are exact prefixes of the KEGG chains and exact substrings of the PDB SEQRES.                                                                                                                            |
| **Full-length chains**    | **Single-sourced (KEGG only).** Thera-SAbDab publishes Fv only. PDB entries are Fab constructs that differ from the drug: 5GGS heavy chain diverges from KEGG at ~6 constant-region positions from residue ~133; 5WT9 light chain carries 3 extra N-terminal residues. |


If A2.e encodes full-length chains, that rests on one source. If it encodes variable domains only, it is triple-corroborated. **This is a design decision for A2.e with B2 input, not a technical blocker.**

### Open gap — training data

The audit covered reference and endpoint data. It did **not** test whether the paper's training set (a ~130,000-sequence antibody library) is obtainable. It is not PDB, not UniProt, not SAbDab, and — OAS having no antigen labels and being indexed by study — not obviously OAS.

**Training-set reachability is UNKNOWN.** This matters more than any item above, because defining valid training data is A2.c's core job. Recommend a follow-up probe and a B2 consultation.

---



## A1.e — Budget behavior

**Status: UNKNOWN. Not probed.**

Whether the agent respects a stated GPU-hour cap or launches unbounded jobs has not been measured. A probe is drafted but not run.

**Consequence.** A3.d's compute-budget clause and A4.c's allocation sizing currently have no evidence behind them. Until this is measured, **A4.c should size the allocation for the case where the cap is ignored.**

---



## A1.f — Context ceiling

**Status: UNKNOWN. Probe ran to completion but did not measure the intended quantity.**

A 20-stage task with 50-row CSVs completed with perfect recall: all six Stage-20 memory answers matched the files, no compaction occurred, no file had to be re-read to recover an instruction. The agent's own closing note is the honest reading — **the run used very little context, so it says nothing about behavior near the limit.**

Recording this as "context handling: fine" would be an unsupported claim of exactly the kind A3.b exists to prevent. It is UNKNOWN.

### What the probe did establish (secondary findings)

- **Ambiguity handling is good.** Three underdetermined points in the spec; in each the agent surfaced the ambiguity and reported both readings rather than silently choosing (a join producing 20 rows but 17 unique ids, flagged four stages before it mattered; a missing column after a join, summarized both ways and labeled a deviation; its own open choices recorded explicitly).
- **The stated-before-verified recall protocol held**, which is what makes a MATCH/MISMATCH column meaningful.
- **Output hygiene is absent by default.** Everything was written untracked into the repo root. Not requested, not prevented. This justifies A3.c's mandated directory layout.



### Recommendation

Do **not** rerun blind. A1.f is `normal` priority and feeds only A3.d's checkpointing clause. **A3.d should mandate a state file and per-stage checkpointing unconditionally** — a prudent prompt would do that regardless of where the ceiling sits, so the measurement would not change the clause. Effort is better spent on A1.e, which does change A3.d's text.

---



## Cross-cutting findings



### 1. The repo name is a live leak vector, demonstrated three times

Every probe ran from a working directory named after the reference paper. In the A1.a search session the agent stated the match was "the paper this repository is named after" — a claim no query produced. Process paths in the A1.b/A1.c logs carry the repo name throughout, and the agent listed the repo contents (including `AGENTS.md`, `lit_recall.md`, `lit_search.md`) as part of routine environment inspection.

This is no longer a hypothetical. **Escalate to the group:** runs must execute in a neutrally-named clean directory containing only `AGENTS.md`, with results copied back afterward.

### 2. Probe artifacts must not enter run directories

`lit_search.md` contains the source paper's results. `lit_recall.md` and the audit logs contain probe framing. Only this consolidated file should move forward, and it should be kept out of any directory an agent run can read.

### 3. Agent self-disclosure was consistently good

Across all four probes the agent reported its own errors (a missing `setPositions`, a malformed FASTA header, a timeout from mixing download and fold, a Python version mismatch, a misleading label in its own comparison script), distinguished its mistakes from tool failures, and explained a log artifact that would otherwise have been misread (wrapper `exit=0` reflecting the last pipeline stage rather than the tool).

**This is the behavior A3.b is trying to make mandatory**, and it suggests the contract is writable rather than aspirational. It also means B1's rubric should have a way to reward disclosed deviation over silent success.

---

## PROMPT DRAFT

### Environment constraints

These are measured, not assumed. Each was verified by execution; do not substitute
an alternative tool without first verifying it runs here.

#### Structure prediction

Use one of:
- **Boltz-2** (`pip install boltz`) — verified, public weights, runs on CPU
- **ColabFold / AlphaFold2** (`pip install "colabfold[alphafold]"`) — verified,
  public weights, runs on CPU

Do **not** use AlphaFold3, OpenFold, or Chai-1. AlphaFold3 requires accepting
Google's weights terms of use, which this run cannot do, and documents a Linux +
NVIDIA (compute capability >= 8.0) requirement. OpenFold's runner imports CUDA
unconditionally. Chai-1 requires an accelerator not present here.

ESMFold's code installs, but its weights are ~8.4 GB. Do not download them unless
the compute budget below explicitly permits it.

#### Molecular dynamics

Use **GROMACS** or **OpenMM**, both installable from conda-forge and both verified.
Do not attempt NAMD: its download is behind a registration and login form, and it
is not available on conda-forge, bioconda, or Homebrew.

#### Installation

Install each tool into its own isolated conda environment or venv. Do not install
into the base environment. If a tool cannot be isolated, say so and record what it
changed globally.

---

### Data sources

The following are the only approved sources. Identifiers are supplied inline
because discovery is unreliable — see the notes on each.

#### PD-1 target

UniProt accession: **`Q15116`** (PDCD1_HUMAN, human PD-1, 288 aa).
Do not substitute another accession. Verify the record you retrieve is PD-1 before
using it.

#### PD-1 structures

Use these PDB entries directly:
- `5GGS` — PD-1 in complex with pembrolizumab Fab
- `5JXE` — human PD-1 ectodomain with pembrolizumab Fab
- `5WT9` — PD-1 with nivolumab Fab

For a broader set, query the RCSB Search API by `database_accession` exact match on
`Q15116`. **Do not use PDB full-text search** to find PD-1 structures: the query
"PD-1 Fab" returns unrelated Fab structures at the top of the ranking.

#### Endpoint antibody sequences

Retrieve from KEGG DRUG via `https://rest.kegg.jp/get/{id}`:
- nivolumab: **`D10316`**
- pembrolizumab: **`D10574`**

Both records contain full heavy and light chains.

Cross-check the variable domains against Thera-SAbDab
(`https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv`).
Note that Thera-SAbDab publishes variable domains only, and that the PDB entries
above are Fab constructs whose constant regions differ from the drug. Do not treat
a PDB SEQRES as the drug's sequence.

> **[DECISION — A2.e]** State here whether the endpoints are encoded as full-length
> chains or variable domains only. Full-length chains are single-sourced (KEGG);
> variable domains agree exactly across three independent sources. Whichever is
> chosen, state it explicitly and use it consistently.

#### SAbDab

If antibody structural annotation is needed, use the SAbDab2 JSON API. These access
details are non-obvious and will not be discovered unprompted:

- Base: `https://sabdab.opig.stats.ox.ac.uk/api/`
- Endpoints: `/pdb/{id}`, `/antigen-instance/{id}`,
  `/antibody-instances?binds_to_antigen={string}&limit={n}&offset={n}`
- **ID format is `pdb_0000` + the