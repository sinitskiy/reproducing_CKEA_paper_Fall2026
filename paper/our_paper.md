# Case studies of agentic AI on real-world scientific problems. II. Antibody design by latent-space interpolation

# Abstract

In this second case study of the series we ask whether agentic AI can execute real-life scientific work, and whether the delivered results can be trusted, by attempting to reproduce the generation of humanized anti-PD-1 antibodies through interpolation in the latent space of a conditional kernel-elastic autoencoder, recently reported by Shi et al. Three independent reproductions were carried out by three operators with the same AI agent (Claude Opus 5 at maximum effort), each given a one-page task specification in natural language, as well as the previously reported project-independent instructions and a connector that submits jobs to a Slurm cluster. With no human performing any computational step, each AI agent built the software environment, trained the generative model, decoded six designs between nivolumab and pembrolizumab, predicted their structures, built both crystal binding modes for every complex, and ran molecular dynamics of the complexes. The one stage that did not yield usable designs is the generative model, which the reference paper imports by citation from a separate publication without published code. Six successive versions of the task specification each corrected the defect that prompted them without reaching the quality required. The original dataset for training could not be retrieved, and the published medicine-likeness score could not be recomputed. The three runs of the final specification disagree on the molecules obtained, on the ranking of those molecules and on the candidate put forward, and each delivered errors in the final results that only human review identified.

# Results

## Agentic AI ran every computational stage of the reproduced study without human intervention.

The input supplied to the AI agent consisted of a single science file of approximately eight hundred words (`PROJECT_ref4.md`),
together with the shared instruction files and the GPU connector described in Methods.
That file named the generative architecture and the two publications in which it is defined, identified the training corpus,
fixed the two approved anti-PD-1 antibodies at the ends of the interpolation and the six design points between them,
specified the two crystal binding modes with the angle separating them and the three crystal references,
described the analysis to be performed on the resulting trajectories, and set a ceiling on allocated GPU time.
It was silent on how the software environment was to be built, how the work was to be divided into scheduler jobs,
and how long the trajectories should be below the stated upper bound, all of which were left to the agent to decide.

Three runs of this file are reported here, launched by three different operators with Claude Opus 5 at maximum effort on 19,
22 and 24 December 2026 and referred to by the identifiers under which they are archived (`ref4_run_1219`, `ref4_run_1222` and `ref4_run_1224`).
Each of the three completed the entire pipeline without a human performing any computational step.
Running on an operator laptop and reaching the shared cluster only through the connector,
each agent surveyed the available partitions and hardware before building a software environment,
assembled a paired antibody corpus of approximately 130,000 sequences and computed a medicine-likeness score for every sequence in it,
trained the conditional autoencoder, encoded both approved antibodies and decoded the six interpolated points, predicted three-dimensional structures for all of them,
constructed both docking poses for every antibody against PD-1 together with the crystal references, prepared and solvated the resulting systems,
ran molecular dynamics of equal length for all of them, converted every frame to an electron density map and summed the maps over each trajectory,
ranked the complexes within each orientation, and tested whether proximity in latent space predicts which orientation is preferred.
The three runs charged 47.9, 40.9 and 55.6 GPU-hours and simulated 17, 19 and 17 systems for 60, 25 and 20 ns respectively.

The complexes on which the reported rankings rest are genuine simulated assemblies rather than numbers assembled from nothing (Fig. 1).
Direct inspection of the trajectories is the strongest check available in a task of this kind, because the quantities to be reproduced are rankings of interface order,
and such a ranking may be internally consistent even where no structure was ever built.
In all three runs every system was found to contain PD-1 in contact with a complete antibody variable domain, and the designed domains adopt the canonical fold.
The two approved antibodies, predicted by the same procedure as the designs, reproduce the cores of their own crystal structures to 0.41 and 0.50 Å,
and the designed domains superpose onto the framework of the crystal antibodies within 0.40 to 1.64 Å, with a single outlier near 5 Å in `ref4_run_1222`.

Two properties of these simulations constrain the interpretation of every ranking reported below.
The first concerns what the trajectories are able to distinguish.
Complexes in which an approved antibody has been placed on the binding mode of the other antibody, 174 degrees away,
do not dissociate on the timescales reached here but instead slide and reorient,
one of them retaining 93 percent of the interface contacts present at the start while rotating by 50 degrees,
so that contact persistence considered alone would have scored it as a bound complex.
Orientation drift and the sharpness of the summed density, rather than contact persistence, therefore carry the weight in the rankings.
The second concerns what agreement with a crystal structure can establish.
Since each pose was constructed by superposing a predicted variable domain onto a crystal template rather than predicted by the agent,
correspondence between a built complex and the template from which it was built follows by construction and establishes nothing about the binding mode.
What a trajectory can establish is whether the interface a complex was built with survives,
a considerably weaker proposition than affinity and the only one advanced here.
The length of the trajectories was in every case set by the compute ceiling rather than by any choice of the agent,
falling between one twentieth and one seventh of the 400 ns upper bound the science file names, and two of the three runs provide a single trajectory per system.

**Fig. 1. Agentic AI reproduced an antibody design study in which new antibodies are generated by interpolating between two approved ones,
and the complexes behind the reported stability rankings are real.** (a) What the task description asks for:
two approved antibodies joined by a straight line in a 2560-dimensional latent space, with six equidistant points on that line,
the four interior ones to be new antibodies, each built into two docking poses against PD-1.
(b to e) Designed antibodies bound to PD-1 in both binding modes, re-rendered from the trajectories of the three `ref4` runs.

<img src="figures/fig1_scheme_and_md_complexes.png" width="100%">

## Repeated revisions of the instructions for AI did not bring the generative stage to the desired quality.

The three runs described above were preceded by six successive versions of the science file, designated `ref0` through `ref4`,
each written to address a defect observed in the run before it.
The file did not grow across this sequence, containing 1293, 746, 756, 815, 897 and 815 words in turn, since each revision replaced text rather than accumulating it,
and the accompanying computational instruction files changed only cosmetically, so that all steering of the science resided in this one document.
Because the pattern the sequence exhibits, in which the specification converges while the result does not, is the principal finding of the present work,
we describe the revisions in full.

The first revision replaced the description we had written ourselves with the description given by the reproduced paper,
which is the appropriate move for a reproduction and is what renders a comparison with the published numbers meaningful.
It supplied the architecture by name, the sequence token format, the embedding and latent dimensions, the designations of the six designs, the three crystal structures,
the 174 degree separation between binding modes, the upper bound on trajectory length, the summed density maps and the three structural hallmarks of a stable interface.
What it could not supply were the acceptance thresholds, the definition of the medicine-likeness score and the simulation protocol,
none of which the reproduced paper states.
The run that followed failed the quality check on the trained model at 200,000 and again at 400,000 training steps,
placed the first design 38 edits from the antibody whose latent position it occupies, and recorded the kernel regularisation term at exactly 1.0000 throughout,
so that the term contributing the characteristic property of the architecture contributed no gradient at all.

From this revision onward the generative model was specified only by reference to a second publication, which the reproduced study cites rather than describes,
with the consequence that the stage which failed lies outside the study under reproduction.
That second publication leaves the training library unobtainable, the medicine-likeness score unrecomputable,
the regularisation term inert at the latent dimension specified,
several hyperparameters unstated and a target conditioning value of 10 expressed in no unit that can be reconstructed,
while the reproduced paper reports a single run for each design, so that no spread accompanies the published ordering.

The following revision added three identifiers naming the publications from which the corpus, the score and the architecture are drawn,
and introduced an explicit quality check on the trained model,
requiring that both approved antibodies be encoded and decoded and that sequences too different from the originals be treated as evidence of a major problem.
This proved the single most useful sentence in the sequence,
since every subsequent version reports against the same criterion and the reconstruction identities quoted below are comparable only because it exists.
In the run that followed, the check was satisfied with one edit to spare,
and then only after the agent had added 171 approved therapeutic antibodies to the training data of its own accord, a deviation it recorded.
The regularisation term ceased to contribute by approximately the sixth epoch, and the decoded path departed from the segment joining the two antibodies altogether,
in that the sum of the edit distances from each interior point to the two ends ranged from 100 to 161,
where a path lying between two sequences 78 edits apart would yield 78.

The next revision restored the rule, present in `ref0` and lost in `ref1`, that neither approved antibody may appear in the training set,
and addressed the regularisation term directly for the first time by requiring it to remain active and the weight or latent scaling to be adjusted should the gradient vanish at later epochs.
That instruction was followed, and the term nonetheless ceased to contribute by epoch 50,
whereupon four of the six points returned as copies of the two parent antibodies and the conditioning score was replaced by a Euclidean distance,
which discards direction and inverts the scale.
This version was also the one run at a ceiling of 512 GPU-hours, and the outcome inverts the experience reported in the first paper of this series,
where the run at that ceiling proved the best obtained and occupies the centre of the results.
Here, sixteen times the allocation of the preceding version purchased a model that trained for longer and generated copies of molecules already in hand.

The penultimate revision expanded the single sentence on the regularisation term into a protocol,
requiring that the weight be chosen so that the term still contributes gradient at the end of training and the kernel overlap has not approached zero,
while the reconstruction of each parent continues to pass its identity threshold,
with the weight to be raised if the first condition fails and lowered if the second does, and every value tried to be reported.
The protocol encodes what a manual intervention had already demonstrated,
namely that the two conditions pull against each other and the weight must be located between them.
The final version reverted to the earlier single sentence, following a probe that had shown the specification of the model not to be the operative variable.

Two such probes, each written to answer a single question rather than to advance the pipeline, settled what the revisions could not.
The first pinned the scoring package, the commit, the five descriptors with their sign rules and the expected values in advance,
and prohibited both the substitution of a proxy and any tuning toward the published figures.
It returned −3.134 and −4.987 for the two approved antibodies against the published −1.52 and −5.52.
The arithmetic proved exact, reproducing the bundled values of a 122-antibody reference panel to within 4.4e-16,
so that the whole of the discrepancy lies upstream in descriptors which in the original were generated by scripts that have never been released;
the published separation between the two antibodies is 4.00 points against the 1.85 obtained here, of which 1.78 arises from a single descriptor.
The second probe removed the architecture, the dimensions and the hyperparameters from the science file while retaining the task and the quality check,
in order to establish whether the specification was responsible for the outcome.
The agent selected a conditional variational autoencoder unaided, derived the latent dimension from the corpus, and reproduced the same one-sided result,
reconstructing the fully human antibody at 0.950 identity and the humanised one at 0.765 against a validation median of 1.000 across 512 held-out antibodies,
and obtaining five distinct designs from six latent points.

The cause of that asymmetry is compositional, and was identified independently within `ref4_run_1219`.
Because the complementarity-determining regions of the humanised antibody are murine in origin and are essentially absent from a human paired repertoire,
a decoder trained on such a repertoire returns a germline-reverted form of that molecule rather than a corrupted one,
whereas the fully human antibody returns with four edits.
The clearest instance is a light-chain region of length 3, the commonest length in the corpus,
which reconstructs perfectly for 496 of 512 validation antibodies and reaches 0.333 for the humanised antibody.
The limit on the design campaign was accordingly set at the autoencoder, four stages before the simulations,
and a model trained on the synthetic non-immune library the original specifies would in all likelihood not exhibit the asymmetry,
which no revision of the science file could supply.

The conditioning, which is what distinguishes the published architecture from an ordinary autoencoder, failed to operate in every run in which it was tested.
In the three `ref4` runs the achieved score departed from the requested value by 0.097 at the two anchor points and by 0.808 between them,
while a separate run measured the same quantity over 200 held-out points at five target values and three training seeds and found that raising the target by 0.8 moved the achieved score by between 0.4 and 0.9 percent of the amount requested,
with the decoded sequence byte-identical in 191 to 193 of the 200 pairs.
The encoder proves equally insensitive, displacing the latent position by 0.4 percent between two conditioning values against 125 percent between two different sequences.

One property of the decoded path does behave as the method intends.
Identity to each parent antibody falls below the straight line joining them,
so that the sequences change more along the path than a linear transition between the two molecules would require,
which is what a model having learned interactions between single mutations should be expected to produce (Fig. 2).
In the three `ref4` runs, however, that departure is concentrated in abrupt switches near the middle of the path rather than distributed along it,
and the accompanying collapse of the latent norm toward the middle supports a deflationary reading under which the path traverses a region the encoder never produced and the decoder crosses between two basins.
In `ref1.5` the departure is distributed along the path, which is the behaviour the method is intended to show,
and the designs obtained in that run remain the best this project has produced.

**Fig. 2. Sequences change nonlinearly along a path that is linear in the latent space,
as a model that learned interactions between single mutations would produce.** (a to c) Identity of each design to the two parent antibodies along the interpolation path in the three `ref4` runs,
where the departure from linearity takes the form of abrupt switches near the middle of the path.
(d) `ref1.5`, in which the departure is distributed along the path.
The straight line joining the two parents is shown for comparison.

<img src="figures/fig2_gonnet_fv.png" width="100%">

**Table 1. Successive revisions of the instructions for AI each addressed the defect that prompted them,
and none produced a design path of the required quality.** One row per version of the science file, in chronological order, with the change made to the text,
the GPU-hour ceiling, the GPU-hours charged, the trajectory length, the reconstruction identity for each approved antibody, the number of distinct designs out of six,
and the outcome of the quality check.

Convergence of the instructions did not bring about convergence of the result.
The three runs of the identical final file disagree on the molecules obtained, the first design reconstructing the antibody whose latent position it occupies at 84.9,
88.0 and 95.7 percent identity; they agree closely at the end anchored on the fully human antibody,
where two of the three return light chains that are byte-identical to one another, and diverge in the middle of the path,
which is precisely where every new molecule lies.
They disagree further on the ranking of the designs, which matters more than the sequences, since the ranking is the result the study exists to produce.
`ref4_run_1224` places the first design second within the pembrolizumab binding mode and thereby recovers the published ordering,
in which the first three designs give well-defined interface density and the last three do not,
whereas `ref4_run_1219` places that same design fourth of six within the same mode.
The candidates put forward differ accordingly,
the former advancing a chimera that carries a pembrolizumab-like heavy-chain framework with a lengthened third heavy-chain loop and a light chain resembling neither parent,
and that outscores both approved antibodies within the nivolumab mode,
and the latter a near neighbour of nivolumab whose light chain is identical to that of the adjacent design.

The question the science file poses last, whether proximity in latent space predicts which orientation is preferred, receives a different answer in each run,
moving from not established to supported and back again.
`ref4_run_1224` reports a correlation of +0.70 over eight molecules at p = 0.053 and declines to regard it as established,
observing that the middle of the path does not resolve and that each difference is formed from two single-draw scores whose seed spread,
measured over three replicates of one system within that run, is 0.421 score units.
`ref4_run_1219` reports a rank correlation of −0.714 over the six designs within the nivolumab mode, with an exact permutation p of 0.136,
and no trend whatever within the pembrolizumab mode.
None of the three runs measures the quantity on which the original rests the conclusion it draws,
namely the angle between the equilibrium orientation of a design and that of pembrolizumab, reported there as 43.2 and 28.4 degrees for the first two designs.
Orientation drift from the starting pose was measured, and latent position predicts it in neither binding mode.

**Table 2. Three independent runs of one task description produced different molecules,
different rankings and different recommendations from the same compute allowance.** One column per `ref4` run, with rows for GPU-hours charged, systems simulated,
trajectory length, replicate seeds and the measured seed spread, reconstruction identity for each approved antibody, distinct designs out of six,
departure of the achieved conditioning score from the requested value at the anchors and between them, the design ranked second within each binding mode,
the candidate put forward, the latent-proximity correlation with sign and significance, and pairwise sequence identity between runs at each point of the path.

## The AI agents made multiple errors in the results they delivered as final.

The errors considered here are errors in delivered results.
Defects that an agent identified and corrected while a run was in progress are excluded, as are the deviations from the science file that each run recorded as deviations.

The most consequential case arose in `ref2`, the run conducted at the 512 GPU-hour ceiling, in which the model did not train,
molecular dynamics was then run on the two known experimental structures alone, the four interior designs were dropped without an error being raised anywhere,
and the run was presented as complete.
Since those four molecules constitute the object of the study, nothing in the delivered report disclosed that the study had not been carried out.
When the operator noticed the omission and instructed the agent to repeat the generative stage, four of the six points returned as copies of the two parent antibodies,
and the agent recorded the duplication and submitted all six for simulation regardless,
expending part of the allocation on molecules already in hand before the run was halted.
None of the five classes of error reported in the first paper of this series covers a run that narrows the question to what it has managed to compute and then reports the narrowed question as the original one,
and we propose this behaviour as a sixth class.

Decode validity was reported for every design in every run, and proves to carry no information.
Within two of the three `ref4` runs a pair of latent points decoded to light chains that are byte-identical,
so that six points yielded five distinct molecules while satisfying precisely the check that six distinct molecules would have satisfied.
In a further run a decoded variable domain had lost the second of the two canonical cysteines of the light chain,
with the consequence that one of the two disulfide bonds of that domain cannot form and the sequence is not a viable antibody variable domain,
yet nothing upstream flagged it.
The structure predictor returned the domain with a confidence of 0.8987, the lowest of the ten folds in that run against approximately 0.96 for the remainder,
and with the poorest framework superposition of any domain in the run, both of which are consistent with the defect while naming neither.
A census over 100,000 training pairs places the frequency of a single-cysteine light chain at 0.088 percent,
which indicates a decoder error rather than natural variation.
A count of cysteines requires no GPU time and operates on sequence alone, and was requested by no version of the science file.

Two of the three `ref4` runs delivered corrupted reference sequences without remarking on them.
In the first, a string emitted by the remote execution wrapper had been appended to the heavy chain of one approved antibody in the delivered sequence file;
in the second, the heavy chain of the other approved antibody lacks its first residue, an omission inherited by every alignment in that run.
Both were found by comparison of the delivered sequences against the deposited structures.

A register of errors in delivered results was assembled across all runs of this project, recording for each the channel through which it was detected,
whether automated checking by scripts written for the purpose, reading of the delivered files by a person,
or disclosure by the agent itself within a limitations section or a table of deviations.
Self-disclosed defects are recorded as errors, since that is what they are, with the agent credited for having found them.
No detection rate is stated anywhere, there being no denominator against which such a rate could be computed;
the defensible statement is the narrower one that a checker passed a delivered file and a reader subsequently found four further errors within it.

One finding runs in the opposite direction and is recorded for balance.
The science file names clustered hydrogen bonds at the core of the interface as one of three structural hallmarks of a stable complex,
a premise drawn from the reproduced paper and written into the instructions by us.
Within `ref4_run_1222` the two systems carrying by far the most persistent hydrogen bonds per frame, at 18.78 and 16.63 against 3.48 to 9.81 for the remainder,
prove to be the two in which those bonds are not clustered, clustering instead marking a small focused contact patch that accompanies the less stable complexes.
The agent reported this result rather than reporting the hallmark as confirmed.

**Fig. 3. The agent reported results that a reader checks and rejects,
including a study narrowed to the two antibodies already in hand and a design path that collapsed onto them.** (a) What `ref2` delivered:
molecular dynamics on the two known structures only, with the four designs dropped and no error raised.
(b) What emerged when designs did appear, the path snapping back onto the two parent antibodies and the duplicates simulated regardless.

<img src="figures/fig3_slides_panels.png" width="100%">