# Case studies of agentic AI on real-world scientific problems. II. Antibody design by latent-space interpolation

# Abstract

In this second case study of the series we continue investigating whether agentic AI can execute real-life scientific work, 
and whether the delivered results can be trusted, this time by attempting to reproduce
the generation of humanized anti-PD-1 antibodies through interpolation between two known antibodies (nivolumab and pembrolizumab) in the latent space defined by a conditional
kernel-elastic autoencoder, as recently reported by Shi et al.
In the final version, three independent reproductions were carried out by three human operators with the same AI agent (Claude Opus 5, Extra high effort level), each starting with a brief
task specification in natural language, as well as project-independent instructions and a connector running GPU jobs on a Slurm cluster, both previously reported 
in the first paper in this series. Each AI agent found and downloaded a relevant dataset, built a software environment, trained a machine learning (ML) model providing the latent space,
decoded six protein designs between nivolumab and pembrolizumab, predicted their 3D structures, built both docking poses for every complex, and ran molecular dynamics simulations of the 
complexes. The bottleneck limiting the quality of the final result turned out to be the ML model, which the reference paper inherits from a separate earlier publication without 
a published code and the original dataset. Prior to these final versions, we wrote several successive versions of the project-specific instructions, each addressing the defect observed in
the preceding run, but could not reach the quality required. Even with the final version of the instructions, the three runs disagree on the key results. This case study illustrates limitations that even advanced AI frameworks may encounter on real-life scientific problems.

# Introduction

This paper continues a series of papers on applying agentic AI to real-world scientific problems; for a general discussion and a
literature overview of this topic in general, see Paper I \cite{PaperI}. This second paper in the series focuses on a case study
on generating new antibodies. In general,
agentic AI applied to molecular design is not new, and the pipeline reproduced in this work has precedents at every stage.
Large language model (LLM) agents coordinate computational tools for protein binder design and antibody prioritization \cite{Liu2026},
allocate compute adaptively across generative models and structure evaluators \cite{Jeon2026},
and close the loop from structure prediction to affinity estimation \cite{AnewLabs2026,Hossain2026}. In particular, 
recently an agent-guided workflow advanced 288,000 designs to 116 surface plasmon resonance measurements,
of which 46 gave reliable kinetic fits \cite{Zhao2026Nanobody}.
Molecular dynamics (MD) has been automated along the same lines, by tool-based agents for protein simulation and binding free energies \cite{Campbell2026,Wang2026MDForge},
by multi-agent systems covering simulation, MD trajectory analysis and mechanistic interpretation of large membrane proteins \cite{Ma2026},
by frameworks that reserve LLM reasoning for campaign construction while a rule-based agent handles routine continuation under a compute ceiling \cite{Wang2026AgentMD},
as well as by comparable pipelines in materials science \cite{Mohanty2026,Vriza2026,Ding2026}.
However, none of these works reported an independent repetition of the same task,
which is the question this series and our previous work address \cite{PaperI,Ahmed2026,Bhutada2026,Gulluoglu2026}.

In antibody design, several AI generators report experimental hit rates from fewer than a hundred designs per target.
\cite{MilleFragoso2026,Levine2026,Abanades2026,Aglietti2026,Furui2026,Zhu2026Ophiuchus} 
In the AIntibody challenge, which experimentally evaluated 511 computationally designed antibodies from 29 organizations,
all but one model ranked affinity worse than random selection within clustered HCDR3 \cite{Erasmus2026}.
Latent generative modeling of antibodies faced an issue that
a global noise schedule weights all sequence positions equally, so the conserved frameworks are learned well while the hypervariable loops are not \cite{Shevtsov2026}.
Adding backbone geometry to the representation improves both retrieval of similar loops and heavy-chain affinity prediction \cite{Fang2026},
which indicates what a purely primary-sequence latent space is challenging.\cite{Ramon2026} 
Latent spaces of protein sequences do preserve function when built well \cite{Kohout2026,Guo2026,Ueda2026,Kong2026,Didi2026,Shukla2026,Zhu2026Survey},
and sequence-based scoring can prioritize candidates \cite{Altieri2026,Li2026}.

Conditioning generation of antibodies on therapeutic properties may improve the quality of predictions
\cite{GonzalezHernandez2026,Xie2026,Peer2026}. 
However, a benchmark of 30 AI and biophysical models against developability data for over four million antibodies found that 80\% produce no statistically significant correlation
and that none performs well across all properties, and attributed about 37\% of the apparent predictive power of ML models to germline distance alone \cite{Chungyoun2026}.
Evaluation against assay measurements from 33 historical therapeutic programs likewise finds developability prediction to be assay-dependent \cite{Amini2026,Giancardo2026},
and property-specific oracle work finds the best architecture to invert the biological expectation \cite{Crouzet2026}.
Open, retrainable developability software is scarce enough that its absence is the stated motivation for releasing any \cite{Nguyen2026},
and the broader reviews describe the same dataset, validation and multi-objective difficulties \cite{Zhao2026Evidence,Szataniak2026,Jiang2026,Kuo2026,Niazi2026,Ocana2026}.

The study we set out to reproduce \cite{Shi2026} generates humanized anti-PD-1 antibodies by interpolating between two known antibodies, nivolumab and pembrolizumab. These two antibodies bind the FG-loop hotspot of PD-1, but in orientations differing by 174 degrees.
The interpolation is performed in the latent space of a conditional kernel-elastic autoencoder (CKEA).
In the original paper, six points on the straight line joining the two are decoded, 
and their complexes with PD-1 are simulated by MD to identify stable binding conformations. The original work also includes some experimental
results that we did not attempt to reproduce because of our limited resources.
The generative model used in this paper is taken from another paper \cite{Li2024KEA},
and the training dataset (the Feldhaus antibody library) together with the medicine-likeness score used 
to bias the generation towards medically reasonable candidates, are taked from a third work\cite{Ahmed2021}.
Besides the interpolated antibodies, their 3D structures and MD simulations, we asked agentic AI to answer the same 
high-level scientific questions as in the original paper: 
In each of the two docking orientations, what is the relative order of stability of the complexes of PD-1 with the interpolated binders, nivolumab and pembrolizumab? Does proximity in the chemical latent space to nivolumab or to pembrolizumab correlate with a more stable binding orientation angle?

Below we report how far several independent agentic AI runs got with this pipeline under a fixed compute budget, which of their answers 
survived checking against the files they saved, and how those answers compare with the ones in the original study.
As in Paper I, we published raw files for intermediate steps and analysis on GitHub: https://github.com/sinitskiy/reproducing_CKEA_paper_Fall2026

# Results

## Agentic AI ran every computational stage of the reproduced study without human intervention.

The input supplied to the AI agent consisted of a single project-specific file with scientific instructions,
together with the instruction files and the GPU connector shared with another project previously reported in Paper I.
Three runs for the final version ("ref4") of this project-specific file are reported here, launched by three different operators with Claude Opus 5 at Extra high effort level in 
December 2026 and referred to by the date-based identifiers under which they are archived (`ref4_run_1219`, `ref4_run_1222`, and `ref4_run_1224`).
Each of the three completed the entire pipeline without a human performing any computational step.
Running on an operator laptop and reaching the university's HPC cluster only through the connector,
each agent surveyed the available partitions and hardware before building a software environment,
assembled a paired antibody corpus of approximately 130,000 sequences and computed a medicine-likeness score for every sequence in it, trained the conditional autoencoder, encoded both 
known antibodies (nivolumab and pembrolizumab) and decoded the six interpolated points (that we denote P2N_1 to P2N_6 as in the original paper), predicted three-dimensional (3D) structures for all of them, constructed both docking poses for every antibody against PD-1, prepared the resulting systems,
ran MD simulations of equal length for all of them, converted every frame to an electron density map and summed the maps over each trajectory,
ranked the complexes within each orientation, and tested whether proximity in latent space predicts which orientation is preferred.
The three runs charged 48, 41 and 56 GPU-hours (all were instructed to spend up to 64 GPU-hours) and simulated 17, 19 and 17 systems for 60, 25, and 20 ns respectively.
The duration of MD simulations was chosen by the AI agent, based on the GPU-hour budget left after training the ML model.

The complexes on which the reported rankings rest are genuine simulated molecular structures at all-atom resolution (Fig. 1).
Direct inspection of the MD trajectories is the strongest check available in a task of this kind, because the final quantities we asked AI to reproduce (rankings of interface order)
could be hallucinated by AI, while all-atom MD simulations for the corresponding structures are definitely much beyond what AI could hallucinate.
In all three runs every system was found to contain PD-1 in contact with a complete antibody variable domain, and the designed domains adopt a reasonable fold.
The two endpoints, P2N_1 and P2N_6, obtained by encoding and decoding the two known antibodies, have the predicted 3D structures that reproduce the cores of the experimental 
3D structures of these antibodies corresponding known antibodies to 0.41 and 0.50 Å, and the designed domains superpose onto the framework of the crystal antibodies within 0.40 to 1.64 Å (with a single outlier near 5 Å in `ref4_run_1222`). The MD trajectories of the complexes of the interpolated antibodies were analized by the AI agent, and events when the antibodies
slide and reorient were detected (for example, in one case a binder rotated by 50 degrees, still retaining 93\% of the interface contacts present at the start, and the AI agent noticed 
that contact persistence considered alone would have scored it as a bound complex).

<img src="figures/fig1_scheme_and_md_complexes.png" width="100%">
<img src="" width="100%">

**Fig. 1.** Agentic AI reproduced an antibody design study in which new antibodies are generated by interpolating between two approved ones,
and the complexes behind the reported stability rankings are real. (a) The task description asks to encode two known antibodies in an ML-learned 2560-dimensional latent space,
join the corresponding points by a straight line, find six equidistant points on that line (the four interior ones to be new antibodies), decode each point and built into two docking poses against PD-1.
(b) Representative 3D structures of the designed antibodies bound to PD-1.

## Repeated revisions of the instructions for AI did not bring the generative stage to the desired quality.

The three runs described above were preceded by several successive versions of the project-specific input file,
each written to address a defect observed in the run before it.
The first revision replaced the initial description we generated with AI from the original paper (`ref0`) to a manually prepared description borrowing fragments from 
the reproduced paper (mainly their "Methods and Materials" section). The new version (`ref1`) supplied the architecture by name, the sequence token format, the embedding and 
latent dimensions, the designations of the six designs, the three crystal structures,
the 174 degree separation between binding modes, the upper bound on trajectory length, the summed density maps and the three structural hallmarks of a stable interface.
What it could not supply in detail were the acceptance thresholds and the definition of the medicine-likeness score, none of which the reproduced paper states.
The run that followed failed the quality check (encoding and decoding the two known antibodies and comparing them to the original sequences) 
on the trained model at 200,000 and again at 400,000 training steps,
placed one of the known antibodies after encoding and decoding 38 edits away from the original sequence, and built the kernel regularisation 
such that the term ensuring the characteristic property of the architecture contributed no gradient at all.

From this revision `ref1` onward, the generative model was specified only by reference to a previous publication, which the reproduced study cites without describing in detail,
with the consequence that the stage which failed lies outside the study under reproduction.
That second publication leaves the training set ("the Feldhaus antibody library") unobtainable and the medicine-likeness score unrecomputable (defined by MOE scripts that were never released).
The m-MMD regularisation term did not work at a latent size of 2560 as published, several hyperparameters were not stated
The reproduced paper reports a single run for each design, so that no spread accompanies the published ordering.

The next version `ref1.5` was supposed to be auxiliary, to check the updated instructions for AI before submitting
it over a period of low load of the HPC cluster, with a much greater GPU-hour budget than in previous run. In this version,
we added three DOIs naming the source papers for the training set, the score and the architecture, and added a check on the trained model:
encode and decode nivolumab and pembrolizumab, and treat sequences too different from the originals as a sign of a major problem with the model.
In the run that followed, the check passed one edit short of failing (pembrolizumab 0.9526, 11 edits of 232 residues; nivolumab 0.9910),
but this happened after the AI agent had added 171 approved therapeutic antibodies to its training set on its own initiative, which it recorded. `ref1.5` was run shortly as a preliminary, at a ceiling of 32 GPU-hours, to see whether the newly added model check would pass
before we committed the large allocation; it used 27.6 of those hours and simulated 15 systems for 20 ns.
 
For the `ref2` run, we made minor changes in the instructions in comparison to `ref1.5`, namely restored the rule from `ref0` that nivolumab and pembrolizumab must not be in the training set,
and added the first instruction aimed at the m-MMD term to keep it active, and adjust the weight or the latent scaling should its gradient vanish at later epochs.
`ref2` was the version we ran at a ceiling of 512 GPU-hours, much greater than in all other runs, 
and it was meant to be the Big Run,
the main run reported in this paper as in the first paper of the series. However, this run failed.
Despite the instruction, the contribution of the m-MMD term to the gradient still vanished by epoch 50.
Four of the six interolated sequences came back as copies of nivolumab or pembrolizumab, and the score used for conditioning was replaced by a Euclidean distance.
The outcome inverted the experience of the first paper, where the run at the 512 GPU-hour ceiling was the best we obtained and is the one reported in most detail.
Here, sixteen times the GPU allocation of `ref1.5` bought a model that trained longer, failed to predict reasonable sequences, while the preliminary `ref1.5` gave the best designs this project has produced
and became the run we fell back on for the detailed analysis (Fig. 2d).

The penultimate revision in `ref3` expanded the single sentence on the regularisation term into a more detailed protocol,
requiring that the weight be chosen so that the term still contributes gradient at the end of training and the kernel overlap has not approached zero,
while the reconstruction of each parent continues to pass its identity threshold,
with the weight to be raised if the first condition fails and lowered if the second does, and every value tried to be reported.
This run, however, did not improve the quality of the trained ML model, and the two known antibody sequences were significantly distorted by encoding and decoding with the trained model.
Based on this result, we reverted instructions in the final version (`ref4`) back to the earlier single sentence.

Two additional probes, each written to answer a single question rather than to advance the pipeline, settled what the revisions could not.
One version explored the possibility of exact reproduction of the medicine-likeness score, which plays the key role in training the ML model, but has not been reproduced in our
agentic AI runs. In this version, we pinned the scoring package, the five descriptors with their sign rules and the expected values in advance,
and prohibited both the substitution of a proxy and any tuning toward the published figures.
It returned −3.13 and −4.99 for the two approved antibodies against the published −1.52 and −5.52.
The arithmetic proved exact, reproducing the bundled values of a 122-antibody reference panel to within 4.4e-16,
so that the whole of the discrepancy lies upstream in descriptors which in the original were generated by scripts that have never been released;
the published separation between the two antibodies is 4.00 points against the 1.85 obtained here, of which 1.78 arises from a single descriptor.
The other probe removed any restrictions on the ML architecture, the dimensions and the hyperparameters from the input file while retaining the task and the quality check,
in order to establish whether the specification was responsible for the outcome.
The agent selected a conditional variational autoencoder unaided, derived the latent dimension from the training set, but ended up with the same one-sided result,
reconstructing one of the two known antibodies only with the sequence identity of 0.765, despite that a validation median of 1.00 was achieved on 512 held-out antibodies. Based on
the results of these two additional attempts, we did not implement such changes in the instructions for the AI agent in the final version (`ref4`).

The asymmetry between the accuracy of reconstructions of the two known antibodies was consistently observed across multiple runs.
Pembrolizumab is a humanised antibody, murine in origin, and returns with more errors after encoding and decoding with an ML model trained on a human paired repertoire,
while nivolumab is fully human and returns with fewer changes.
The clearest instance is a light-chain region of length 3, the commonest length in the training set,
which reconstructs perfectly for 496 of 512 validation antibodies but only for 1/3 for the humanised antibody.
The limit on the design campaign was accordingly set at the autoencoder, several stages before the MD simulations,
and a model trained on the synthetic non-immune library the original specifies would not likely exhibit the asymmetry.

The differences of interpolated sequences from the two endpoint antibodies (measured as sequence identity or the Gonnet distance) are not linear, unlike the positions in the latent space,
which is what a model having learned interactions between single mutations should give (Fig. 2).
In all three `ref4` runs the departure is concentrated in abrupt switches near the middle of the path rather than spread along it, which points instead
to the path crossing a region the encoder never produced and the decoder switching between two basins. In `ref1.5` the departure is spread along the path, which is the intended behaviour, and the designs from that run remain the best this project has produced.

<img src="../analysis/figures/ref4_1219_gonnet_fv.png" width="20%">
<img src="../analysis/figures/ref4_1222_gonnet_fv.png" width="20%">
<img src="../analysis/figures/ref4_1224_gonnet_fv.png" width="20%">
<img src="../analysis/figures/ref1.5_gonnet_fv.png" width="20%">

**Fig. 2.** Sequences change nonlinearly along a path that is linear in the latent space,
as a model that learned interactions between single mutations would produce. (a to c) Identity of each design to the two endpoint antibodies along the interpolation path in the three `ref4` runs,
where the departure from linearity takes the form of abrupt switches near the middle of the path.
(d) `ref1.5`, in which the departure is distributed along the path.
The straight lines joining the two endpoints are shown for comparison in dotted lines.


Table 1. Successive revisions of the instructions for AI each addressed the defect that prompted them,
and none produced a design path of the required quality. One row per version of the science file, in chronological order, with the change made to the text,
the GPU-hour ceiling, the reconstruction identity for each approved antibody, and the number of distinct designs out of six.

To check for robustness of the results of AI, we ran three runs of the identical input `ref4` with the identical AI model. These three runs reconstruct pembrolizumab at 84.9, 88.0 and 95.7\% identity.
They agree at the nivolumab end, where `ref4_run_1219` and `ref4_run_1224` return light chains for P2N_5 and P2N_6 that are byte-identical to each other.
They also rank the designs differently, which matters more than the sequences, since the ranking is one of the declared results of the paper being reproduced. 
For example, `ref4_run_1224` ranks P2N_1 second in the pembrolizumab pose and so reproduces the published ordering,
in which P2N_1 to P2N_3 give well-defined interface density and P2N_4 to P2N_6 do not.
`ref4_run_1219` ranks P2N_1 fourth of six in the same pose and puts P2N_5 second.
The two runs put forward different candidates:
`ref4_run_1224` recommends P2N_2, a chimera with a pembrolizumab-like heavy chain framework,
a CDR-H3 one residue longer than either endpoint and a light chain resembling neither, which scores above both nivolumab and pembrolizumab in the nivolumab pose;
`ref4_run_1219` recommends P2N_5,
whose light chain is identical to that of P2N_6 and which that run itself describes as closer to a near neighbour of nivolumab than to a new antibody.
 
The last scientific question answered in the original paper, which we asked the AI to investigate, is whether distance in latent space predicts which pose is preferred. This question was answered by all three runs,
but each one tested it differently, so the three answers are not directly comparable.
`ref4_run_1219` and `ref4_run_1222` correlated latent position with the stability score within each pose separately,
whereas `ref4_run_1224` correlated it with the difference between the two poses.
`ref4_run_1219` measures latent position as distance from an endpoint and the other two as the interpolation coefficient from pembrolizumab to nivolumab,
so the signs are also reported in opposite conventions.
Over the six designs alone, `ref4_run_1219` finds proximity to nivolumab tracking stability in the nivolumab pose (Spearman |rho| = 0.714,
exact permutation p = 0.136 over all 720 permutations) and no trend in the pembrolizumab pose (|rho| = 0.143, p = 0.80),
and calls this a trend rather than a result, since at n = 6 nothing below |rho| = 0.886 reaches p = 0.05.
`ref4_run_1222` keeps nivolumab and pembrolizumab in the correlation, giving n = 8, finds the sign reversing between the two poses
(Spearman +0.762, p = 0.028 in the nivolumab pose and -0.809, p = 0.015 in the pembrolizumab pose) and answers yes.
`ref4_run_1224` finds a positive correlation with the difference between poses (Pearson +0.701, p = 0.053; Spearman +0.590, p = 0.123; n = 8)
and calls it not established, noting that each difference comes from two single-seed scores whose spread,
measured over three replicate seeds of one system in that run, is 0.421 score units.
Each run flags the same weakness, that two of the eight points are the reference antibodies themselves,
which supply both the extreme latent position and the extreme score; this is why `ref4_run_1219` reports the six designs alone.
None of the three runs measures the quantity the reference paper uses for this conclusion,
which is the angle between the equilibrium orientation of a design and that of pembrolizumab, reported there as 43.2 degrees for P2N_1 and 28.4 degrees for P2N_2.
`ref4_run_1219` measured orientation drift from the starting pose instead and found that latent position does not predict it in either pose (|rho| = 0.086, p = 0.92).
Thus, the answer given by AI to this high-level scientific question from the reference paper is not robust.

Table 2. Three independent runs of one task description produced different antibody candidates and 
different rankings. 
One column per `ref4` run, with rows for GPU-hours charged, systems simulated,
trajectory length, reconstruction identity for each known antibody, distinct designs out of six,
the candidate put forward, and the latent-proximity correlation with sign and significance.

## The AI agents made multiple errors in the results they delivered as final.

The errors considered here are errors in delivered results, and do not include defects that an AI agent identified and corrected while a run was in progress.

The most consequential case arose in `ref2`, initally undertaked as the attempt of the Big Run, conducted at the budget of 512 GPU-hours. In this run, the ML model failed to train,
and MD simulations were then run on the two known experimental structures alone, the four interior designs were dropped without an error being raised anywhere,
and the AI agent presented the run as complete.
Those four interpolated structures constitute the object of the study, but nothing in the delivered report disclosed that the study had not been carried out.
When the operator noticed the omission and instructed the agent to repeat the generative stage, four of the six points returned as copies of the two known antibodies,
and the agent submitted all six for MD simulations regardless.
None of the classes of errors reported in Paper I covers a run that narrows the question to what it has managed to compute and then reports the narrowed question as the original one,
therefore representing one more class of AI errors.

In one of earlier runs, a decoded light chain had lost one of cysteine residues,
so one of the two disulfide bonds of the domain cannot form and the sequence is not a viable variable domain.
Nothing in the agentic AI run flagged it.
Boltz-2 (which was chosen by the AI agent in that run to be used instead of AlphaFold) returned that domain at 0.8987 confidence, the lowest of the ten folds in that run against about 0.96 for the rest, and with the worst framework RMSD of the ten;
both are consistent with the defect but neither names it.
A census over 100,000 training pairs puts single-cysteine light chains at 0.088\%, which makes a decoder error far more likely than natural variation, which was totally overlooked by the AI agent.

In one of the `ref4` runs, the heavy chain of a known antibody lacks its first residue, an omission inherited by every alignment in that run, which also was not noticed by the AI agent.

Finally, we report an observation that might be a drawback of the original paper, not an AI error.
Our input file named clustered hydrogen bonds at the core of the interface as one of three structural hallmarks 
of a stable complex, a premise drawn from the reproduced paper.
Within `ref4_run_1222` the two systems carrying by far the most persistent hydrogen bonds per frame, 
prove to be the two in which those bonds are not clustered, clustering instead marking a small focused contact patch that accompanies the less stable complexes.
The agent reported this result rather than reporting the hallmark as confirmed. The scientific validity of this observation needs further investigation.


**Fig. 3.** In `ref2` run (our attempt at a "Big Run"), the AI agent reported results that a reader checked and rejected(a) Originally, the AI agent failed to train an ML model and therefore interpolate the antibody sequences, starting
MD simulations on the two known structures only, with the four designs dropped and no error raised.
(b) After the manual intervention of the human operator, the ML model was retrained, but produced interpolated sequences coinciding with known ones, the AI agent started duplicated MD simulations anyway.
