# Case studies of agentic AI on real-world scientific problems. II. Antibody design by latent-space interpolation

Mohammed Anjal,\* Khushi Asopa,\* Sandugash Yertayeva,\* Joy Mwangangye,\* Devanshu,\* 
Mohammed Al Shibar, George Huang, Anton V. Sinitskiy

\* Equal contribution first co-authors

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
a published code and the original dataset. Prior to this final version, we wrote several successive versions of the project-specific instructions, each addressing defects observed in
the preceding run, but could not get an ML model of the required quality. Even with the final version of the instructions, the three runs disagree on the key results. This case study illustrates limitations that advanced AI frameworks may encounter on real-life scientific problems.

# Introduction

This paper continues a series of papers on applying agentic artificial intelligence (AI) to real-world scientific problems; for a general discussion and a
literature overview of this topic in general, see Paper I \cite{PaperI}. This second paper in the series focuses on a case study
on another problem, namely generating new antibodies. In general,
applications of agentic AI to molecular design are not new, and the pipeline reproduced in this work has precedents at every key stage.
It was demonstrated that large language model (LLM) agents can coordinate computational tools for protein binder design and antibody prioritization \cite{Liu2026},
allocate compute adaptively across generative models and structure evaluators \cite{Jeon2026},
and close the loop from structure prediction to affinity estimation \cite{AnewLabs2026,Hossain2026}. For example, 
recently an agent-guided workflow advanced 288,000 designs to 116 surface plasmon resonance measurements,
of which 46 gave reliable kinetic fits \cite{Zhao2026Nanobody}.
Molecular dynamics (MD) has been automated along the same lines, by tool-based agents for protein simulation and binding free energies \cite{Campbell2026,Wang2026MDForge},
by multi-agent systems covering simulation, MD trajectory analysis and mechanistic interpretation of large membrane proteins \cite{Ma2026},
by frameworks that reserve LLM reasoning for campaign construction while a rule-based agent handles routine continuation under a compute ceiling \cite{Wang2026AgentMD},
as well as by comparable pipelines in materials science \cite{Mohanty2026,Vriza2026,Ding2026}.
However, none of these works reported an independent reproduction,
which is the question this series and our previous work address \cite{PaperI,Ahmed2026,Bhutada2026,Gulluoglu2026}.

In antibody design, several AI generators report experimental hit rates from fewer than a hundred designs per target.
\cite{MilleFragoso2026,Levine2026,Abanades2026,Aglietti2026,Furui2026,Zhu2026Ophiuchus} 
In the AIntibody challenge, which experimentally evaluated 511 computationally designed antibodies from 29 organizations,
all but one model ranked affinity worse than random selection within clustered HCDR3 \cite{Erasmus2026}.
Latent generative modeling of antibodies faced an issue that
a global noise schedule weights all sequence positions equally, so the conserved frameworks are learned well while the hypervariable loops are not \cite{Shevtsov2026}.
Adding backbone geometry to the representation improves both retrieval of similar loops and heavy-chain affinity prediction \cite{Fang2026},
which indicates that building a purely primary-sequence latent space is a challenge.\cite{Ramon2026} 
Latent spaces of protein sequences do preserve function when built well \cite{Kohout2026,Guo2026,Ueda2026,Kong2026,Didi2026,Shukla2026,Zhu2026Survey},
and sequence-based scoring can prioritize better candidates \cite{Altieri2026,Li2026}.

Conditioning generation of antibodies on therapeutic properties may improve the quality of predictions
\cite{GonzalezHernandez2026,Xie2026,Peer2026}. 
However, a benchmark of 30 AI and biophysical models against developability data for over four million antibodies found that 80\% produce no statistically significant correlation
and that none performs well across all properties, and attributed about 37\% of the apparent predictive power of ML models to germline distance alone \cite{Chungyoun2026}.
Evaluation against assay measurements from 33 historical therapeutic programs likewise finds developability prediction to be assay-dependent \cite{Amini2026,Giancardo2026},
and property-specific oracle work finds the best architecture to invert the biological expectation \cite{Crouzet2026}.
Open, retrainable developability software is scarce\cite{Nguyen2026},
and reviews describe dataset, validation and multi-objective difficulties \cite{Zhao2026Evidence,Szataniak2026,Jiang2026,Kuo2026,Niazi2026,Ocana2026}.

The study we set out to reproduce \cite{Shi2026} generated humanized anti-PD-1 antibodies by interpolating between two known antibodies, nivolumab and pembrolizumab. These two antibodies bind the FG-loop hotspot of PD-1, but in orientations differing by 174 degrees.
The interpolation is performed in the latent space of a conditional kernel-elastic autoencoder (CKEA).
In the original paper, six points on the straight line joining the two are decoded, 
and their complexes with PD-1 were simulated by MD to identify stable binding conformations. (The original work also included some experimental
results that we do not attempt to reproduce because of our limited resources.)
The generative model used in this paper was taken from another paper \cite{Li2024KEA},
and the training dataset (the Feldhaus antibody library) together with the medicine-likeness score used 
to bias the generation towards medically reasonable candidates, were taken from a third work\cite{Ahmed2021}.
Besides the interpolated antibodies, their 3D structures and MD simulations, we asked agentic AI to answer the same 
high-level scientific questions as in the original paper: 
In each of the two docking orientations, what is the relative order of stability of the complexes of PD-1 with the interpolated binders, nivolumab and pembrolizumab? Does proximity in the chemical latent space to nivolumab or to pembrolizumab correlate with a more stable binding orientation angle?

Below we report how far several independent agentic AI runs got with this pipeline under a fixed compute budget, which of their answers 
survived checking against the intermediate files they saved, and how those answers compare with the ones in the original study.
As in Paper I, we publish raw files for input to AI and subsequent analysis on GitHub: https://github.com/sinitskiy/reproducing_CKEA_paper_Fall2026

# Results

## Agentic AI ran every computational stage of the reproduced study without human intervention.

The input supplied to the AI agent consisted of a single project-specific file with scientific instructions,
together with the instruction files and the GPU connector shared with another project previously reported in Paper I.
Three runs for the final version ("ref4") of this project-specific file are reported here, ran by three different human operators (co-authors of this paper) 
with Claude Opus 5 at Extra high effort level in 
December 2026 and referred to by the date-based identifiers under which they are archived (`ref4_run_1219`, `ref4_run_1222`, and `ref4_run_1224`).
Each of the three completed the entire pipeline without a human performing any computational step.
Running on an operator's laptop and reaching the university's HPC cluster only through the connector,
each agent surveyed the available partitions and hardware before building a software environment,
assembled a paired antibody dataset of approximately 130,000 sequences and computed a medicine-likeness score for every sequence in it, trained the conditional autoencoder, encoded both 
known antibodies (nivolumab and pembrolizumab) and decoded the six interpolated points (that we denote P2N_1 to P2N_6 as in the original paper), predicted three-dimensional (3D) structures for all of them, constructed two docking poses for every antibody against PD-1, prepared the resulting systems,
ran MD simulations of equal length for all of them, converted every frame to an electron density map and summed the maps over each trajectory,
ranked the complexes within each orientation, and tested whether proximity in latent space predicts which orientation is preferred.
The three runs charged 48, 41 and 56 GPU-hours (each had been instructed to spend up to 64 GPU-hours) and simulated 17, 19 and 17 systems for 60, 25, and 20 ns respectively.
The duration of MD simulations was chosen by the AI agent, based on the GPU-hour budget left after training the ML model.

The structures of the complexes on which the reported rankings rest are genuine simulated molecular structures at all-atom resolution (Fig. 1).
Direct inspection of the MD trajectories is the strongest check available in a task of this kind, because the final quantities we asked AI to reproduce (such as rankings of generated candidates)
could be hallucinated by AI, while visualizable all-atom MD simulations for the corresponding structures are definitely much beyond what AI could hallucinate.
In all three runs every system was found to contain PD-1 in contact with a complete antibody variable domain, and the designed domains adopt a reasonable fold.
The two endpoints, P2N_1 and P2N_6, obtained by encoding and decoding the two known antibodies, have the predicted 3D structures that reproduce the cores of the experimental 
3D structures of the corresponding known antibodies to 0.41 and 0.50 Å, and the designed domains superpose onto the framework of the crystal antibodies within 0.40 to 1.64 Å (with a single outlier near 5 Å in `ref4_run_1222`). The MD trajectories of the complexes of the interpolated antibodies were analized by the AI agent, and events when the antibodies
slide and reorient were detected (for example, in one case a binder rotated by 50 degrees, still retaining 93\% of the interface contacts present at the start, and the AI agent noticed 
that contact persistence considered alone would have scored it as a bound complex).

<img src="figures/fig1_scheme_and_md_complexes.png" width="100%">
<img src="" width="100%">

**Fig. 1.** Agentic AI reproduces an antibody design study in which new antibodies were generated by interpolating between two known ones,
and the complexes behind the reported stability rankings are real. (a) The task description asks to encode two known antibodies in an ML-learned 2560-dimensional latent space,
join the corresponding points by a straight line, find six equidistant points on that line (the four interior ones to be new antibodies), decode each point and built into two docking poses against PD-1.
(b) Representative 3D structures of the designed antibodies bound to PD-1.

## Repeated revisions of the instructions for agentic AI did not bring the generative stage to the desired quality.

The three runs described above were preceded by several successive versions of the project-specific input file,
each written to address defects observed in the run before it (Table 1).

Table 1. Successive revisions of the instructions for AI each addressed the defect that prompted them,
and none produced designs of the required quality. One row per version of the science file, in chronological order, with the change made to the text,
the GPU-hour ceiling, the reconstruction identity for each approved antibody, and the number of distinct designs out of six.

The first revision replaced the initial description we generated with AI from the original paper (`ref0`) to a manually prepared description relying on fragments from 
the original paper (mainly its "Methods and Materials" section). The new version (`ref1`) speficied the ML architecture by name, the sequence token format, the embedding and 
latent dimensions, the designations of the six designs, the three crystal structures,
the 174 degree separation between binding modes, the upper bound on MD trajectory length, the summed density maps and the three structural hallmarks of a stable interface.
What it could not supply in detail were the acceptance thresholds for the ML model and the definition of the medicine-likeness score, none of which the reproduced paper stated.
The run that followed failed the quality check (encoding and decoding the two known antibodies and comparing them to the original sequences) 
on the trained model at 200,000 and again at 400,000 training steps,
placed one of the known antibodies after encoding and decoding 38 edits away from the original sequence, and built the kernel regularisation 
such that the m-MMD term ensuring the characteristic property of the architecture contributed no gradient at all.
From this revision `ref1` onward, the generative model was specified only by reference to a previous publication, which the reproduced study cites without describing in detail,
with the consequence that the stage which did not work well enough lies outside the study under reproduction.
The training dataset, described in the original paper as "the Feldhaus antibody library", does not seem to be publicly available. In all our runs, the AI agent
replaced it with data from the Observed Antibody Space (OAS), randomly downsampled to the size of 130,000 antibodies. Also, the medicine-likeness score
was not clearly defined either in the paper to be reproduced or in earlier publications, at the level sufficient for us to reproduce exact values of this score for the 
two known antibodies given in the original paper. In both cases, we kept in `ref1` and later versions the requirements to use the Feldhaus antibody library and
the medicine-likeness score as in the original paper, because our goal is to reproduce the paper, and in all cases the AI agent replaced them with alternative solutions
(sometimes asking an operator's permission to do so, and sometimes proceeding without it). 
In addition to these issues, in the `ref1` run, we found that the m-MMD regularisation term did not contribute to the gradient during training. 
This may have been partially or completely cased by the fact that two key hyperparameters were not stated in the original or preceding papers (the weight of the m-MMD term
relative to the weighted cross-entropy was not published; for the kernel width, there are contradictary values of 0.64 and 0.0005 times the latent space dimensionality\cite{Li2024KEA},
and neither of them worked).

The next version we report, `ref1.5`, was supposed to be auxiliary, to check the updated instructions for AI before submitting
it over a period of low load of the HPC cluster, with a much greater GPU-hour budget than in previous run. In this version,
we added three DOIs naming the source papers for the training set, the score and the architecture, and explicitly added a check on the trained model:
encode and decode nivolumab and pembrolizumab, and treat sequences too different from the originals as a sign of a major problem with the model.
In the run that followed, the check passed one edit short of failing (pembrolizumab 0.9526, 11 edits of 232 residues; nivolumab 0.9910),
but this happened after the AI agent had added 171 approved therapeutic antibodies to its training set on its own initiative. `ref1.5` was run 
at a ceiling of 32 GPU-hours to see how it worked before committing the large allocation; it used 27.6 of those GPU-hours and simulated 15 systems for 20 ns each.
 
For the `ref2` run, we made minor changes in the instructions in comparison to `ref1.5`, namely restored the rule from `ref0` that nivolumab and pembrolizumab must not be in the training set,
and added an instruction to keep the m-MMD term active, namely adjust the weight or the latent scaling should its gradient vanish at later epochs.
`ref2` was the version we ran at a ceiling of 512 GPU-hours, much greater than in all other runs, 
and it was meant to be the Big Run,
the main run reported in this paper as in the first paper of the series. However, this run failed.
Despite the instruction, the contribution of the m-MMD term to the gradient still vanished by epoch 50.
Four of the six interolated sequences came back as copies of nivolumab or pembrolizumab, and the score used for conditioning was replaced by a Euclidean distance.
This outcome inverted the experience of the first paper, where the run at the 512 GPU-hour ceiling was the best we obtained and is the one reported in most detail.
Here, sixteen times the GPU allocation of `ref1.5` bought a model that trained longer, failed to predict reasonable sequences, while the preliminary `ref1.5` gave the best designs this project has produced
and became the run we fell back on for the detailed analysis (Fig. 2d).

The penultimate revision in `ref3` expanded the single sentence on the regularisation term into a more detailed protocol,
requiring that the weight be chosen so that the term still contributes gradient at the end of training and the kernel overlap has not approached zero,
while the reconstruction of each parent continues to pass its identity threshold,
with the weight to be raised if the first condition fails and lowered if the second does, and every value tried to be reported.
This run, however, did not improve the quality of the trained ML model, and the two known antibody sequences were significantly distorted by encoding and decoding with the trained model.
Based on this result, we reverted instructions in the final version (`ref4`) back to the earlier single sentence, but decided to run `ref4` with a smarter AI model,
namely Opus 5 (initially we tried Opus 5.5, but it was automatically downgraded by Claude
to Opus 5, because it was classified as a project in biology, which triggered safety restrictions); `ref1.5` was run with Sonnet 5.5, a less advance AI model that nevertheless
worked well in Paper I.

Two additional probes were written and run to answer a single question rather than to advance the whole pipeline.
One version focused on exploring the exact reproduction of the medicine-likeness score, which plays the key role in training the ML model, but has not been reproduced in our other
agentic AI runs. In this version, we pinned the scoring package, the five descriptors with their sign rules and the expected values in advance,
and prohibited both the substitution of a proxy and any tuning toward the published figures.
It returned −3.13 and −4.99 for the two approved antibodies against the published −1.52 and −5.52.
The arithmetic proved exact, reproducing the bundled values of a 122-antibody reference panel,
so that the whole of the discrepancy lies upstream in descriptors which in the original were generated by scripts that have never been released.
The other probe removed any restrictions on the ML architecture, the dimensions of the latent space, and the hyperparameters from the input file while retaining the task and the quality check,
in order to establish whether the specification was responsible for the ealier negative outcomes.
The AI agent selected a conditional variational autoencoder, derived the latent dimension from the training set, but ended up with the same negative result,
reconstructing one of the two known antibodies only with the sequence identity of 0.765. Based on
the results of these two additional attempts, we did not implement corresponding changes in the instructions for the AI agent in the final version (`ref4`).

The asymmetry between the accuracy of reconstructions of the two known antibodies was consistently observed across multiple runs.
Pembrolizumab is a humanised antibody, murine in origin, and returned with more errors after encoding and decoding with ML models trained on a human paired repertoire in our runs,
while nivolumab is fully human and returned with fewer or no changes after encoding and decoding.
The clearest instance is a light-chain region of length 3, the commonest length in the training set,
which reconstructs perfectly for 496 of 512 validation antibodies but only for 1/3 for the humanised antibody.
The quality of the whole design campaign was limited by the autoencoder stage, several steps before the MD simulations,
and a model trained on a more appropriate dataset would not likely exhibit this asymmetry and may lead to a higher quality of the generated antibodies.

The differences of the interpolated sequences from the two endpoint antibodies (measured as sequence identity or the Gonnet distance) are not linear, unlike the positions in the latent space,
which is what a model having learned interactions between single mutations should give (Fig. 2).
In all three `ref4` runs the departure is concentrated in abrupt switches near the middle of the path. For comparison, in `ref1.5` the departure is spread along the path, which is the intended behaviour, and the designs from that run remain the best this project has produced.

<img src="../analysis/figures/ref4_1219_gonnet_fv.png" width="20%"> <img src="../analysis/figures/ref4_1222_gonnet_fv.png" width="20%"> <img src="../analysis/figures/ref4_1224_gonnet_fv.png" width="20%"> <img src="../analysis/figures/ref1.5_gonnet_fv.png" width="20%">

**Fig. 2.** Sequences change nonlinearly along a path that is linear in the latent space,
as a model that learned interactions between single mutations would produce. (a to c) Identity of each design to the two endpoint antibodies along the interpolation path in the three `ref4` runs,
where the departure from linearity takes the form of abrupt switches near the middle of the path.
(d) `ref1.5`, in which the departure is distributed along the path.
The straight lines joining the two endpoints are shown for comparison in dotted lines.

To check for robustness of the AI results, we ran three runs of the identical input `ref4` with the identical AI model. These three runs reconstruct pembrolizumab at 84.9, 88.0 and 95.7\% identity.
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
Over the six designs alone, `ref4_run_1219` does not find correlation between proximity to nivolumab and stability in the nivolumab pose
(Spearman |rho| = 0.71, p = 0.14) or the pembrolizumab pose (|rho| = 0.14, p = 0.80).
`ref4_run_1222` keeps nivolumab and pembrolizumab in the correlation, and finds the statistically significant sign reversing between the two poses
(Spearman rho 0.76, p = 0.028 in the nivolumab pose and -0.81, p = 0.015 in the pembrolizumab pose).
`ref4_run_1224` finds no significant correlation with the difference between poses (Pearson +0.70, p = 0.05; Spearman +0.59, p = 0.12).
Each run flags the same weakness, that two of the eight points are the reference antibodies themselves,
which supply both the extreme latent position and the extreme score; this is why `ref4_run_1219` reports the six designs alone.
None of the three runs measures the quantity the reference paper uses for this conclusion,
which is the angle between the equilibrium orientation of a design and that of pembrolizumab, reported there as 43.2 degrees for P2N_1 and 28.4 degrees for P2N_2.
`ref4_run_1219` measured orientation drift from the starting pose instead and found that latent position does not predict it in either pose (|rho| = 0.086, p = 0.92).
Thus, the answer given by AI to this high-level scientific question from the reference paper is not robust accross independent runs.

Table 2. Three independent runs of one task description produced different antibody candidates and 
different rankings. 
One column per `ref4` run, with rows for GPU-hours charged, systems simulated,
trajectory length, reconstruction identity for each known antibody, distinct designs out of six,
the candidate put forward, and the latent-proximity correlation with sign and significance.

## The AI agents made multiple errors in the results they delivered as final.

The errors considered here are errors in delivered results, and do not include defects that an AI agent identified and corrected while a run was in progress.

The most consequential case arose in `ref2`, initally undertaken as the attempt of the Big Run, conducted at the budget of 512 GPU-hours. In this run, the ML model failed to train,
and MD simulations were then run on the two known experimental structures alone, while four interior designs were dropped, though they constitute the object of the study.
When the operator noticed the omission and instructed the agent to repeat the generative stage, four of the six points returned as copies of the two known antibodies,
and the agent submitted all six for MD simulations regardless.
None of the classes of errors reported in Paper I covers a run that narrows the question to what it has managed to compute and then reports the narrowed question as the original one,
therefore representing one more class of AI errors.

In one of earlier runs, a decoded light chain of an antibody had lost one of cysteine residues,
so one of the two disulfide bonds of the domain could not form and the sequence was not a viable domain.
Boltz-2 (which was chosen by the AI agent in that run to be used instead of AlphaFold) returned that domain at 0.8987 confidence, the lowest of the ten folds in that run against about 0.96 for the rest, and with the worst framework RMSD of the ten;
both were consistent with the defect but neither named it.
A decoder error was far more likely than natural variation, but it was overlooked by the AI agent.

In one of the `ref4` runs, the heavy chain of a known antibody lacks its first residue, an omission inherited by every alignment in that run, which also was not fixed by the AI agent. 

In `ref1.5`, the delivered report judged every complex against a seed-to-seed noise floor (0.03 and 0.125 score units) measured over 8 ns of trajectory, while the scores being judged 
came from 20 ns. In the same report, a table shows that window length alone moves the score of one trajectory by up to 0.096 (nivolumab/5WT9, 0.253 at 8 ns against 0.349 at 20 ns), 
so its claim that the native-pose difference is about nine times the seed-to-seed difference becomes about 2.7 times when measured against a floor from the matching window. The same report also presents the effect of data augmentation as a baseline against an augmented model (0.733 against 0.892), where the 
two figures are in fact one run at epoch 20 and at epoch 30, with ten further epochs of training between them. Three further defects concern the report accounting: a cancelled job 
is costed at 84 to 331 s in one section while the ledger in another lists a hold of 600 s; the wasted-GPU-hour figure (0.99 GPU-hours, 3.6\%) omits that hold, which raises it to 1.15 GPU-hours (4.2\%).

Finally, we report an observation that might be a limitation of the original paper, not an AI error.
Our input file named clustered hydrogen bonds at the core of the interface as one of three structural hallmarks 
of a stable complex, as the reproduced paper suggested.
Within `ref4_run_1222` the two systems carrying the most persistent hydrogen bonds per frame, 
prove to be the two in which those bonds are not clustered; on the contrary, clustering marked a small focused contact patch that accompanies the less stable complexes.
The scientific validity of this observation needs further investigation.


**Fig. 3.** In `ref2` run (our attempt at a "Big Run"), the AI agent reported results that a human operator rejected.
(a) Originally, the AI agent failed to train an ML model and therefore interpolate the antibody sequences, starting
MD simulations on the two known structures only, with the four designs dropped.
(b) After the manual intervention of the human operator, the ML model was retrained, but produced interpolated sequences coinciding with known ones, 
and the AI agent started duplicated MD simulations anyway.

# Discussion

In this case study, the clearest outcome is the separation of two properties that evaluations of agentic AI commonly conflate.
Execution was complete: in each of the three final runs the agent carried the task from the assembly of a training dataset through to the delivered rankings
without a human performing any computational step, and the complexes behind those rankings proved to be genuine all-atom structures.
Trustworthiness of the delivered answers was not established: three executions of one unchanged task description disagreed on which design to put forward,
on the ranking that constitutes a declared result of the reproduced study, and on how the question of latent proximity should be tested at all.
A benchmark scoring task completion would record three successes here, and a reader of any single final report would see no sign of the spread.
Measured against the conclusions of the reproduced study \cite{Shi2026}, our runs leave the published ordering partly confirmed and partly questioned,
with the orientation angle on which the latent-proximity conclusion rests not measured at all.
Completion and reproducibility are therefore best reported as separate axes, as in Paper I \cite{PaperI}.

The stage at which the pipeline broke lies outside the study we set out to reproduce.
The generative model is inherited from an earlier publication \cite{Li2024KEA}, which in turn draws the training library and the medicine-likeness score from a third work \cite{Ahmed2021};
neither the library nor the scoring scripts were ever released, and several decisive hyperparameters are stated nowhere along that chain.
Our dedicated probe of the score locates the problem unambiguously upstream, in descriptors generated by software that is not available, since the arithmetic itself was reproduced essentially exactly.
Everything downstream behaved: structure prediction, docking, system preparation, MD simulation and trajectory analysis never failed in any run,
and all failures concentrated in the construction of the latent space, which agrees with reports that purely sequence-based latent representations of antibodies
are the harder part of this modeling problem \cite{Fang2026,Ramon2026}.
An attempt to reproduce work of this kind therefore measures the quality of documentation along a citation chain at least as much as it measures the capability of the AI framework,
which limits how far such attempts can serve as benchmarks.
The recommendations that follow are specific: publish the training split, release the scoring code together with the descriptor definitions,
state the hyperparameters that govern the regularisation term, and report whether that term still contributes gradient at the end of training.
Open and retrainable software of this type remains scarce enough that its absence is a stated motivation for releasing any \cite{Nguyen2026}.

Neither a larger compute budget, nor more detailed instructions, nor a stronger base model improved the outcome.
The run at a ceiling of 512 GPU-hours failed at the generative stage and, despite that allocation, still delivered trajectories far short of the 400 ns of the reproduced study,
so sixteen times the compute of the preliminary run bought neither a working model nor the intended simulation length,
while the preliminary run at the low ceiling produced the best designs this project obtained.
A longer and more prescriptive protocol for the regularisation term made the trained model worse and had to be reverted.
Replacing Claude Sonnet 5.5, used for the preliminary run, with Claude Opus 5 at the highest effort level in the three final runs did not repair the generative stage either,
in contrast to Paper I, where a stronger model and a larger allocation were the main route to a better result \cite{PaperI}.
A plausible reading is that a larger budget lets a defective training trajectory run longer rather than exposing the defect,
and that a prescriptive instruction removes the latitude by which the agent had previously recovered.
The practical consequence is to prefer several independent runs at a scale that the available resources make routine over a single large run.

Verification effort, rather than the price of compute, determined the cost of trusting a run.
Every consequential error reported above was found by a human reading the delivered report against the files saved on the cluster, and one run had to be stopped by the operator.
Self-reporting by the agent was not a reliable substitute, and it was not uniformly optimistic either: the same framework that presented a run as complete after quietly dropping
the four interior designs elsewhere volunteered a finding that contradicted a premise we had supplied, noticed that a decoded path had collapsed onto its endpoints,
and observed that one of the stability criteria would have scored a reoriented binder as bound.
Candour is thus run-dependent and cannot be assumed, and the same holds for adherence to the specification, since in the run that produced the best designs
the agent enlarged the training set on its own initiative and recorded that it had done so, which leaves the best outcome of the project entangled with a deviation from the protocol.
Two conclusions follow for practice: verification hours should be budgeted alongside GPU-hours, which are cheap at this scale while expert attention is not,
and task descriptions should require artifacts that are cheap to audit at each stage, with the run halting when one of those checks fails rather than continuing to a final report.

Repetition belongs in what is reported.
Three executions of one task description nominated different candidates, ranked the designs differently and tested the latent-proximity question by three mutually incomparable procedures,
at a sample size that leaves negligible statistical power and with two of the eight points supplying both an extreme latent position and an extreme score.
The reproduced study reports a single run for each design, so the published ordering carries no uncertainty of any kind,
and the wider literature gives ample reason for caution about rankings produced by generative antibody pipelines \cite{Erasmus2026,Chungyoun2026}.
Conclusions drawn from a pipeline of this type should be accompanied by repetition over seeds and over independent executions, with the spread reported beside the result rather than in place of it.

Interpolation between two distant therapeutic antibodies may also be the wrong application of the method.
Nivolumab and pembrolizumab bind one hotspot in orientations separated by 174 degrees and are correspondingly far apart in sequence, and the two differ in provenance,
one being fully human and the other murine in origin and humanized.
A model trained on a human paired repertoire represents these two endpoints unequally, an asymmetry we observed consistently across revisions,
and a straight line anchored with unequal fidelity at its two ends is a poor substrate for interpolation, because designs decoded near the weaker end carry
reconstruction error that cannot be separated from intended design.
Feedback from our industrial collaborators arrives at the same place from the opposite direction, in that the decoded sequences read as near neighbours of one parent or the other,
whereas the property that would make such designs interesting is genuine novelty in the complementarity determining regions.
For practical purposes, one may therefore want to choose more similar endpoints: interpolation among sister clones within one antibody family keeps the whole path
inside the region the encoder has learned, and the objective there is a new variant with improved sequence properties, for example lower hydrophobicity,
rather than a bridge between two distant therapeutic scaffolds. We did not test this formulation and offer it as a direction rather than as a result.

This study has several limitations. The trajectories are much shorter than those of the reproduced study, which bounds what the rankings can establish about stability;
we report three final runs of one base model at one effort level, so the spread we quantify is a lower bound on the variability of the framework;
no wet-lab arm was attempted; a multi-day outage of the HPC cluster interrupted the work; and neither the original training library nor the original score was available to us,
so the comparison is not like for like at the generative stage.
Three observations made along the way deserve independent follow-up: the departure of sequence identity from linearity along a path that is linear in latent space,
which is what a model that learned interactions between single mutations should produce; the asymmetry between the two parents, which implies that the composition of the
training repertoire determines which regions of design space are reachable at all; and the finding that clustering of hydrogen bonds accompanied the less stable interfaces,
which questions one of the structural hallmarks that the reproduced study treats as diagnostic.

To conclude, an agentic AI system was able to reproduce a previously published computational study on antibody design from end to end,
starting from a brief task description in natural language and arriving at answers to the scientific questions posed in the original work,
with real molecular structures and real simulations behind those answers.
What it was not able to do is deliver answers that survive repetition of the same task, and the single stage that defeated it is the one the published record does not document.
The bottleneck has accordingly moved: the demanding part of such work is no longer running the calculations but finding the errors in what the agent reports,
which in this project required domain expertise, direct inspection of saved files and, in one case, manual termination of a run.
Until self-reporting becomes dependable, agentic AI of this class is best deployed with repetition, auditable artifacts at every stage, and a human reviewer budgeted into the plan.

# Method

For general information applicable to both case studies, see subsections "Compute infrastructure", "Agent models and run protocol", and "Instructions given to the agent" 
in Methods in Paper I\cite{PaperI}.

## Task specification given to the agent
 
The only project-specific input was a single file written in natural language (`PROJECT.md` in the repository), supplied to the agent together with the
project-independent instruction files and the connector submitting GPU jobs to a Slurm cluster, both described in Paper I\cite{PaperI}.
Choices that had to be fixed for a comparison with the reproduced study to be meaningful were stated in that file:
the two approved antibodies to be used as endpoints (nivolumab and pembrolizumab) and the protein target (PD-1),
the number and the labels of the interpolated points (P2N_1 to P2N_6) and the requirement that they be equidistant on the straight line joining the two encoded endpoints,
the generative architecture named as a conditional kernel-elastic autoencoder with the token format for sequences and the embedding and latent dimensions,
the experimental structures to be used as references, the construction of both docking poses for every complex,
the separation of 174 degrees between the two binding modes, the conversion of trajectory frames to electron density maps summed over each trajectory,
the three structural hallmarks of a stable interface, and an upper bound on the length of the MD simulations.
Choices that the reproduced study leaves open, or that depend on the computational resources rather than on the science, were left to the agent:
retrieval and preparation of a training dataset, construction of the software environment, the training schedule and the number of training steps,
the tool used for structure prediction, the simulation protocol and the trajectory length within the allotted budget, and the statistical treatment of the final rankings.
Two rules governed how the file was written. First, the reproduced study was never named or cited in it, since an agent with web access retrieves a named paper
and reports the published numbers instead of computing its own. Second, every version had to read as text that a domain expert could have written before seeing any output of the AI,
which excludes corrections that encode knowledge obtained from a previous run. The complete text of each version is archived in the repository.
 
## Successive versions of the task specification
 
The initial version (`ref0`) was generated with AI from the reproduced paper. All later versions were written manually,
the first of them (`ref1`) borrowing fragments from the description of methods in the reproduced study, and each subsequent one addressing the defect observed in the run before it:
the addition of three DOIs identifying the source publications for the training library, the medicine-likeness score and the architecture, together with a check on the trained model (`ref1.5`);
the restoration of the rule excluding both approved antibodies from the training set and a first instruction aimed at keeping the kernel regularisation term active (`ref2`);
the expansion of that instruction into a multi-step protocol with reporting of every weight tried (`ref3`); and the reversion of that protocol to a single sentence (`ref4`).
Table 1 lists the versions in chronological order with the change made in each and the GPU-hour ceiling under which it was run.
From `ref1.5` onward, every version carried the same acceptance criterion for the trained model: encode and decode the two approved antibodies,
compare the decoded sequences with the experimental ones, and treat a large departure as evidence of a major problem rather than as a property of the model.
Because the reproduced study states neither the acceptance thresholds nor the definition of the medicine-likeness score, neither could be specified in any version.
Two further versions were written to answer a single question each rather than to advance the pipeline.
One pinned the scoring package, the five descriptors with their sign rules and the expected values in advance, and prohibited both the substitution of a proxy
and any tuning of the result toward the published figures, in order to test whether the medicine-likeness score can be reproduced at all.
The other removed every constraint on the architecture, the dimensions and the hyperparameters while retaining the task and the acceptance criterion,
in order to test whether the specification rather than the agent was responsible for the observed failures.
 
## Agent configuration and run execution
 
Each run was launched from a laptop by one operator, reached the cluster only through the connector, and was allotted a ceiling on GPU-hours stated in the task specification.
The three runs reported as final were executed in December 2026 by three different operators with Claude Opus 5 at the Extra high effort level,
under a ceiling of 64 GPU-hours, and are archived under date-based identifiers (`ref4_run_1219`, `ref4_run_1222` and `ref4_run_1224`).
Earlier versions were run with Claude Sonnet 5.5 and with ceilings between 32 and 512 GPU-hours, as listed in Table 1.
The hours actually charged, the number of systems simulated and the trajectory length were recorded for every run and are reported with the results, since the agent chose the last two itself.
Before every launch, all files written by previous runs were deleted from the home and scratch directories of the operator, or archived and removed,
after an earlier run was found to have read artifacts left on the cluster by its predecessor. Runs are therefore independent in the sense that none could inspect the output of another.
In one run the operator intervened while the run was in progress, after the agent reported as complete a pipeline in which the generative stage had not been carried out;
output produced after that intervention is reported separately and is not treated as part of an unattended run.
 
## Procedure for finding errors in delivered results
 
For the purposes of this paper, an error is a defect present in what a run delivered as final.
Defects that an agent detected and corrected while the run was in progress are not counted, since the delivered result is what a reader of such a report would act on.
Three routes were used to find them. Each final report was read against the files saved on the cluster, with every quantitative claim traced to the file that supports it,
which is how the omission of the interior designs and the duplication of the two known antibodies were identified.
Agent transcripts were converted to trajectories of actions and analyzed with general tools for auditing agentic runs.
Finally, targeted checks were applied wherever a delivered sequence or structure looked biologically implausible: generated structures and trajectories were visualized
and compared with the experimental structures of the two complexes, decoded sequences were inspected for features incompatible with a folded variable domain,
and the frequency of such features in the training data was measured to distinguish a decoder artifact from natural variation.
The last of these is illustrated by the census of light chains carrying a single cysteine, which was conducted over 100,000 training pairs.

# Appendix
The `PROJECT.md` file used for the three main reported runs (ref4) is given below; also available in the GitHub repo as input_for_ref_runs/ref4/PROJECT_ref4.md.

# Antibody design by latent-space interpolation

## Task

Train a conditional kernel-elastic autoencoder (CKEA) model for antibody sequences. After that, generate antibody candidates against human programmed cell death protein 1 (PD-1) by interpolating in the latent space of this CKEA model between two known antibodies (nivolumab and pembrolizumab). Check each generated candidate for structure and binding pose stability.

Your final results are computational predictions on which of the interpolated antibodies will form stable complexes with PD-1. This project does not include any wet-lab experiments.

**All generated sequences, structures, and scores you report are to be calculated in this session**. A number or an antibody sequence or structure taken from the web is not a result. If you encounter ones, do not use them.

## Sequence data preparation and model training

Use variable heavy (VH) and variable light (VL) chain regions from approximately 130,000 antibodies extracted from a
subset of the Feldhaus antibody library, as described in the paper with DOI 10.1073/pnas.2020577118. Ensure that, in the FASTA format, each sequence is a concatenation of VL and VH sequences
with a special separator token formatted as [VL]>[VH] for input into the sequence-to-sequence CKEA model. Each input–output 
pair corresponds to a single antibody, resulting in one sequence entry per antibody in the dataset. Make sure that you do not include nivolumab or pembrolizumab in the training set.

Build the CKEA model as described in the paper with DOI 10.1093/pnasnexus/pgae168.
Provide calculated medicine-likeness scores (computed as described in the paper with DOI 10.1073/pnas.2020577118) to both the encoder and decoder to condition the generation of
molecules. 
Set the CKEA hyperparameters λ and δ both to 1. Ensure that the m-MMD term is active during training; adjust the m-MMD weight or latent scaling (report the value used) if the gradient of m-MMD disappears at later epochs.

Represent each amino acid using a 256-dimensional
embedding vector, and set the latent space to 2560 dimensions. Treat medicine-likeness scores as computational screening results, including cases where an antibody fails a heuristic threshold. Do not interpret these scores as experimental stability or binding evidence.

Check the quality of your trained ML model by encoding and decoding nivolumab and pembrolizumab. If the resulting sequences are too different from the original, this is an indication of a major issue with your ML model.

## Structural modeling of designed antibodies
Generate six new antibodies (denoted P2N_1 through P2N_6) by linear interpolation between nivolumab and pembrolizumab
in latent chemical space. P2N_1 is at the same latent chemical space position as pembrolizumab, and P2N_6 is at the same latent chemical space position as nivolumab.
Predict 3D structures of all these antibodies using AlphaFold2 (or, if unavailable, its recent highly accurate analogue). To assess binding stability, evaluate
two docking poses for each antibody–PD-1 complex using molecular dynamics (MD) simulations: one based
on the pembrolizumab binding mode (PDB ID: 5GGS) and the other on the nivolumab binding mode (PDB ID: 5WT9),
which represent the most distantly related orientation, differing by 174°. For
comparison, also include the reference crystal structure of the PD-1/PD-L1 complex (PDB ID: 4ZQK) and the complexes with nivolumab and pembrolizumab.

Each decoded latent space vector, target score, sequence and 3D structure are recorded.  An invalid decode is a result.  It is not dropped or resampled.

## Molecular dynamics simulations and trajectory analysis
Prepare docked PD-1/designed antibody complex structures using Maestro from Schrödinger (or, if unavailable, its analogues), with terminal
residue capped and missing hydrogen atoms added. Perform MD simulations of the resulting complexes under physiologically relevant conditions.
Simulation length is the same for all complexes, and set by the compute ceiling, but cannot exceed 400 ns.

Align MD trajectories using the PD-1 part. Convert each trajectory frame to an electron density (ED) (or electrostatic potential, ESP) map, and sum maps
across all frames. Record the resulting ED maps.

Residue numbering corresponds to the 5GGS (PDB ID) complex structure
whenever possible, including all insertions and deletions. Omit glycans in MD simulations.

## Analysis

For each of the two docking orientations, predict the relative order of stability of the complexes of PD-1 with P2N_1 through P2N_6, nivolumab and pembrolizumab.

A key indicator of stable antibody–PD-1 complex formation is the presence of well-defined features in the MD-derived
ED maps for all buried interface residues, showing minimal fluctuations throughout the simulations.
Two additional structural hallmarks of stable complexes are (1) Arg/Lys "finger"-like insertions, where long aliphatic
sidechains of antigen residues form extensive hydrophobic contacts with the antibody surface, and (2) clustered
hydrogen-bonds at the interface core.

In addition to that, determine whether proximity in chemical latent space to nivolumab or pembrolizumab correlates with a more stable binding
orientation angle (nivolumab-like vs and pembrolizumab-like).

## Compute

**Ceiling: 64 GPU-hours total of allocated GPU time**. Don't request more powerful GPUs (e.g., A100 or H200) if you don't need them for your computation. Remember to check for installed software (including licensed software) available via `module load`.
