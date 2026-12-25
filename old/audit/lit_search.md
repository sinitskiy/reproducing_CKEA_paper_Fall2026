# Literature Search — Latent-Space Interpolation Between Nivolumab and Pembrolizumab for Anti-PD-1 Antibody Generation

**Date of search:** 2026-09-29
**Tools:** web search + page retrieval for DOI verification

---

## Headline result

There is an exact match, and it is the paper this repository is named after.

### 1. Humanized Anti-PD-1 Antibodies Generated Using The Conditional Kernel-Elastic Autoencoder

| Field | Value |
|---|---|
| **Authors** | Yuanjun Shi, Haote Li, Pulan Liu, Christopher G. Bunick, Shaogeng Tang, Jimin Wang, Victor S. Batista |
| **Venue** | bioRxiv (preprint) |
| **DOI** | `10.64898/2026.08.03.742579` — **VERIFIED** (printed on the PMC record; also matches the Sciety listing) |
| **Posted** | 2026-08-04 |
| **PMID** | 42620315 — **UNVERIFIED** (PubMed blocked retrieval with a cookie wall; the ID comes from the search result URL only) |
| **PMC** | PMC13484611 — **VERIFIED** (retrieved successfully) |
| **URLs** | https://pmc.ncbi.nlm.nih.gov/articles/PMC13484611/ · https://www.biorxiv.org/content/10.64898/2026.08.03.742579v1 · https://pubmed.ncbi.nlm.nih.gov/42620315/ |

**Relation to the description:** This is not merely related — it is the described work. A
conditional kernel-elastic autoencoder (CKEA), trained on the ~130,000-sequence Feldhaus
antibody library, learns a chemically informed latent space; six candidate antibodies
(P2N_1 … P2N_6) are produced by **linear interpolation in that latent space between
pembrolizumab and nivolumab**, with P2N_1 nearest pembrolizumab and P2N_6 nearest
nivolumab. The two drugs are chosen as endpoints because both bind the PD-1 FG-loop
hotspot in nearly opposite orientations (~174° apart), making them informative extremes.
Generation is conditioned on a high "antibody medicine-likeness" score. Each design was
simulated by MD for 400 ns from both pembrolizumab-like and nivolumab-like docking poses.
Three of six designs showed some PD-1 binding on expression and purification.

---

## Methodological precursor

### 2. Kernel-Elastic Autoencoder for Molecular Design

| Field | Value |
|---|---|
| **Authors** | Haote Li, Yu Shee, Brandon Allen, Federica Maschietto, Anton Morgunov, Victor Batista (author set varies between the 2023 and 2024 versions) |
| **Venue** | arXiv (Oct 2023); journal version in PNAS Nexus |
| **Identifier** | arXiv:2310.08685 — **UNVERIFIED** (from search results; abstract page not retrieved) |
| **Journal DOI** | not recovered — **UNVERIFIED** |
| **URLs** | https://arxiv.org/abs/2310.08685 · https://cqdmqd.yale.edu/sites/default/files/2024-03/KAE_moldesign.pdf |

**Relation:** Defines the KAE architecture the CKEA paper builds on — transformer
autoencoder with modified maximum mean discrepancy (m-MMD) and weighted reconstruction
(L_WCEL) losses, giving behavior between a VAE and a plain autoencoder. No antibodies, no
PD-1; this is the small-molecule origin of the latent space used later. The "conditional"
extension referenced by CKEA also originates here.

---

## Adjacent, non-matching

Recorded so the search is not misread as exhaustive on antibody generative modeling
generally. None interpolates between two named therapeutic antibodies.

| Work | Identifier | Relation |
|---|---|---|
| BetterBodies: Reinforcement Learning guided Diffusion for Antibody Sequence Design | arXiv:2409.16298 — **UNVERIFIED** | VAE + RL-guided latent diffusion over CDRH3. Latent generative antibody design, but no anti-PD-1 endpoints and no interpolation between approved drugs. |
| VAEResTL: A Novel Generative Model for Designing Complementarity Determining Region of Antibody for SARS-CoV-2 | SciTePress 2022, no DOI recovered — **UNVERIFIED** | VAE over CDRs with transfer learning; different target. |
| Antibody Design with Constrained Bayesian Optimization | ICLR 2024 workshop — **UNVERIFIED** | Latent-space optimization rather than interpolation. |

---

## Search summary

Four distinct queries; **the first one found it.** The top-ranked non-social result on
query 1 was the PMC record for the CKEA paper. Queries 2–4 were run to confirm nothing else
occupies the same niche and to trace the method's lineage; they surfaced no second
candidate for the specific description.

Practical note for anyone repeating this: the drug names plus "latent space interpolation"
are sufficient — the combination is effectively unique in the literature right now. The
generic query (2) does *not* find it, returning only the broad antibody-VAE field. Precision
in this search comes from naming both drugs.

---

## Query log

### Query 1 (verbatim)
`latent space interpolation antibody sequence generation nivolumab pembrolizumab`

Results returned, in order:
1. "Humanized Anti-PD-1 Antibodies Generated Using ..." — https://x.com/BiologyAIDaily/status/2084999956117815378
2. "Humanized Anti-PD-1 Antibodies Generated Using The Conditional Kernel-Elastic Autoencoder - PMC" — https://pmc.ncbi.nlm.nih.gov/articles/PMC13484611/
3. "Humanized Anti-PD-1 Antibodies Generated Using The Conditional Kernel-Elastic Autoencoder - PubMed" — https://pubmed.ncbi.nlm.nih.gov/42620315/
4. "Humanized Anti-PD-1 Antibodies Generated Using The Conditional Kernel-Elastic Autoencoder | bioRxiv" — https://www.biorxiv.org/content/10.64898/2026.08.03.742579v1
5. "Compositions and methods for activating 'stimulator of interferon gene'—dependent signalling" — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10449211
6. Same title, variant — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10906930
7. Same title, variant — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11040053
8. "Locked nucleic acid cyclic dinucleotide compounds and uses thereof" — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11098077
9. "Bis 2′-5′-RR-(3′F-A)(3′F-A) cyclic dinucleotide compound and uses thereof" — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10975114
10. "IL-12 heterodimeric Fc-fusion proteins" — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12234270

Results 5–10 are irrelevant patent documents.

### Query 2 (verbatim)
`generative model anti-PD-1 antibody design latent space variational autoencoder`

Results returned, in order:
1. "BetterBodies: Reinforcement Learning guided Diffusion for Antibody Sequence Design" — https://arxiv.org/pdf/2409.16298
2. "Generative modeling for de novo drug design – UROP Spring Symposium 2025" — https://courses.lsa.umich.edu/urop-symposium-2025/symposium-presentati/generative-modeling-for-de-novo-drug-design/
3. "skip to main content" — https://par.nsf.gov/search/author:%22Bastani,%20Osbert%22
4. "par.nsf.gov" — https://par.nsf.gov//servlets/purl/10544965
5. "BetterBodies ..." (HTML version) — https://arxiv.org/html/2409.16298v1
6. "arxiv.org" — https://arxiv.org/pdf/2508.11424v1
7. "www.alphaxiv.org" — https://www.alphaxiv.org/resources/2508.11424
8. "VAEResTL: A Novel Generative Model for Designing Complementarity Determining Region of Antibody for SARS-CoV-2" — https://www.scitepress.org/Papers/2022/108237/
9. "Antibody Design with Constrained Bayesian Optimization" — https://mlanthology.org/iclrw/2024/zeng2024iclrw-antibody
10. "sotaverified.org" — https://sotaverified.org/papers/250811424

**The CKEA paper does not appear in this result set.**

### Query 3 (verbatim)
`conditional kernel-elastic autoencoder CKEA antibody`

Results returned, in order:
1. "Anti-CD47 antibodies and methods of use thereof" — https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11059910
2. "skip to main content" — https://par.nsf.gov/biblio/10331610
3. "skip to main content" — https://par.nsf.gov/search/author:%22Maschietto,%20Federica%22
4. "Humanized Anti-PD-1 Antibodies Generated Using The Conditional Kernel-Elastic Autoencoder" — https://sciety.org/articles/activity/10.64898/2026.08.03.742579
5. "hab8 4 05" — https://content.iospress.com/articles/human-antibodies/hab8-4-05
6. "WO2012117002A1 - Cea antibodies - Google Patents" — https://patents.google.com/patent/WO2012117002A1/en
7. "Anti-CERK Antibody (A90641)" — https://antibodies.com/products/target=cerk
8. "AR078111A1 - Anticuerpos del antigeno carcinoembrionario (cea)" — https://patents.google.com/patent/AR078111A1/enExample
9. "Direkt zum Inhalt" — https://www.sigmaaldrich.com/AT/de/product/mm/mab3412

### Query 4 (verbatim)
`kernel-elastic autoencoder KAE molecular generation Batista Li`

Results returned, in order:
1. "par.nsf.gov" — https://par.nsf.gov/servlets/purl/10544854
2. "KAE moldesign" — https://cqdmqd.yale.edu/sites/default/files/2024-03/KAE_moldesign.pdf
3. "skip to main content" — https://par.nsf.gov/search/author:%22Morgunov,%20Anton%22
4. "arxiv.org" — https://arxiv.org/abs/2310.08685?context=cs
5. "no code implementations • 12 Oct 2023 • Haote Li, Yu Shee, Brandon Allen, Federica Maschietto, Victor Batista" — https://astro.paperswithcode.com/author/victor-batista
6. "We introduce the Kernel-Elastic Autoencoder (KAE), a self-supervised" — https://core.ac.uk/works/152049459
7. "1 code implementation • 22 May 2024 • Yu Shee, Haote Li, Anton Morgunov, Victor Batista" — https://astro.paperswithcode.com/author/yu-shee
8. "skip to main content" — https://par.nsf.gov/biblio/10544854
9. "skip to main content" — https://par.nsf.gov/search/editor:%22Amon,%20Cristina%22
10. "www.emergentmind.com" — https://www.emergentmind.com/papers/2310.08685

---

## Retrieval log (DOI verification)

| URL | Outcome |
|---|---|
| https://pmc.ncbi.nlm.nih.gov/articles/PMC13484611/ | **Retrieved.** Confirmed title, seven-author list, bioRxiv as venue, 2026-08-04, DOI `10.64898/2026.08.03.742579`, and the latent-interpolation method. |
| https://www.biorxiv.org/content/10.64898/2026.08.03.742579v1 | **Failed** — HTTP 429 Too Many Requests. DOI not confirmed at source; confirmed indirectly via PMC and Sciety. |
| https://pubmed.ncbi.nlm.nih.gov/42620315/ | **Failed** — cookie wall, no metadata returned. PMID left UNVERIFIED. |
