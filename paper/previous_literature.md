# Previous Literature

## 1. Automating Antibody Design with Agentic AI

[10.64898/2026.04.18.716776]: Hossain et al. implemented a proof-of-concept agentic pipeline using Claude Sonnet 4.6 and MCP for automated structural profiling and prioritization of single-domain antibodies. This supports the feasibility of agent-assisted antibody evaluation in our project, although their approach uses transformer-based sequence generation rather than CKEA latent-space interpolation.

[10.64898/2026.09.20.752967]: Liu and the Anew Labs Team present AnewDDE, which integrates structure prediction, affinity estimation, molecular design, and LLM-based reasoning into a closed-loop drug discovery system. Its reported 10.7% success rate for discovering nanomolar nanobody binders supports the feasibility of integrating antibody generation and evaluation within an agentic workflow.

[10.64898/2026.04.21.719907]: Liu et al. developed Open Intelligence Hub, an autonomous LLM-agent platform coordinating 32 computational tools for protein binder design and antibody-drug conjugate prioritization across five oncology targets. Its interface-based filtering and automated decision routing provide a relevant precedent for our agentic antibody design workflow, although its predictions await experimental validation.

[10.64898/2026.09.22.753604]: Jeon et al. developed T-REX, an agentic binder design framework that adaptively allocates computational resources across generative models and structure evaluators. Across seven targets, it achieved higher throughput of structurally distinct hits than the evaluated baselines, supporting adaptive compute allocation in our budget-constrained agentic workflow.

[10.64898/2026.04.13.717816]: Zhao et al. applied a four-stage agent-guided workflow to a Desmoplastic Small Round Cell Tumor target with no experimental structure and no prior antibodies, using a hotspot recommendation agent for epitope selection, three independent generation methods, multi-metric scoring, and a candidate selection agent. From 288,000 designs across eight epitope regions they advanced 100,000 to yeast surface display and 116 to surface plasmon resonance, of which 46 (39.7%) gave reliable kinetic fits with K_D from 0.66 to 305 nM. This is the closest published precedent for agent-directed antibody generation with experimental readout, against which our purely computational designs should be judged.

## 2. Automating Antibody Design with Other AI/ML Methods

[10.1038/s41587-026-03187-0]: Mille-Fragoso et al. present Germinal, which combines a structure predictor with an antibody-specific protein language model to jointly optimize antibody structure and sequence. Functional antibodies were obtained against all four tested targets using only 43–101 designs per antigen, providing experimental evidence for computational antibody generation without CKEA interpolation.

[10.64898/2026.01.14.699389]: Levine et al. present Origin-1, which combines epitope-conditioned structure generation, paired CDR sequence design, and co-folding-based scoring. Experimentally validated antibodies were obtained for four of ten targets in fewer than 100 design attempts per target, supporting the feasibility of computational generation followed by candidate prioritization.

[10.64898/2026.09.24.753155]: Abanades et al. present MIMOSA, which constrains diffusion-based antibody generation using known binder interaction geometries and chemistry, achieving experimental hit rates of 20–26% across three challenging targets. This supports our strategy of using information from existing antibodies to guide novel antibody design, although MIMOSA operates through structural constraints rather than latent-space interpolation.

[10.64898/2026.09.06.749721]: Gonzalez Hernandez et al. present GenCDR, which uses framework-conditioned autoregressive language models to generate antibody CDRs and incorporates binding and developability objectives during alignment. Its results support incorporating therapeutic property constraints into antibody generation rather than relying exclusively on sequence reconstruction quality.

[10.64898/2026.02.02.703197]: Zhu et al. present Ophiuchus-Ab, which uses diffusion language modeling trained on paired heavy- and light-chain antibody sequences for CDR generation, humanization, and chain pairing. Its results highlight the importance of modeling inter-chain dependencies when generating functional antibodies.

[10.64898/2026.10.21.760573]: Aglietti et al. present Pythia-1, which jointly models amino acid sequences and atomic structures to design full-length antibodies across 22 therapeutic targets. Its use of human germline frameworks and sequence constraints provides an alternative approach to preserving medicine-likeness during antibody generation.

[10.64898/2026.08.03.742397]: Peer et al. used an AI-assisted platform to generate nine dual-specific antibodies covering 15 distinct targets. Their reported affinity, specificity, and developability results support the feasibility of computationally optimizing multiple antibody properties simultaneously.

[10.1093/bib/bbag459]: Zhao et al. classify sequence-centric antibody ML methods into foundation models, scoring models, and generative optimizers. Their reporting framework emphasizes dataset splits, sequence novelty, and independent validation, providing useful criteria for evaluating our CKEA reproduction.

[10.3390/antib15050081]: Szataniak and Packi review the progression from structure-based antibody engineering to modern generative AI methods. They identify dataset bias, limited experimental validation, and model interpretability as persistent challenges relevant to assessing our generated antibodies.

[10.1093/abt/tbag054]: Furui et al. combined diffusion-based CDR-H3 design, Boltz-1 structure prediction, and phage display screening. Six hTIGIT-binding antibodies were identified, illustrating the value of experimental screening of computationally generated candidates.

[10.1038/s43588-026-00976-0]: Xie et al. developed DualGPT-AB, combining conditional sequence generation with reinforcement learning to optimize multiple antibody properties. Eight of 100 randomly selected designs exhibited strong HER2 binding, providing an alternative to CKEA interpolation for therapeutic antibody optimization.

[10.1038/s44386-026-00084-z]: Niazi et al. review computational design of TCR-mimic scFvs targeting peptide-HLA complexes, distinguishing target presentation, cross-reactivity, and immunogenicity. These distinctions highlight the need to evaluate specificity and therapeutic suitability separately from predicted binding.

## 3. Building Latent Spaces of Antibody Primary Sequences Using Encoder/Decoder Models

[10.1093/bib/bbag436]: Kohout et al. present FireProtASR 2.0, which integrates a variational autoencoder that captures evolutionary constraints in a low-dimensional protein sequence space. Prior experimental validation of its VAE strategy on haloalkane dehalogenases produced variants with improved thermostability while retaining catalytic activity, supporting the plausibility of generating functional proteins from learned latent spaces.

[10.1073/pnas.2536965123]: Shukla et al. constructed parallel two-dimensional VAE latent spaces from amino acid sequences and structure-informed representations across five protein families. Their findings show that sequence and structural variation can encode different functional relationships, suggesting that sequence reconstruction alone may be insufficient for evaluating our antibody latent space.

[10.64898/2026.09.12.751118]: Didi et al. used reward-guided inference-time search to jointly generate protein sequences and structures within a continuous latent space. Screening more than one million designs produced experimentally validated binders, supporting latent-space optimization as an alternative to direct interpolation, although the study is not specifically focused on antibodies.

[10.1038/s44386-026-00054-5]: Zhu et al. survey generative models and optimization algorithms for controllable protein sequence design. Their review provides broader methodological context for comparing CKEA latent-space interpolation with alternative approaches to generating sequences under functional constraints.

[10.64898/2026.11.05.764447]: Ueda et al. developed pLM-bVAE, combining pretrained protein language model representations with a binary variational autoencoder. Across three protein variant datasets, the method improved sequence reconstruction and generated more high-scoring, diverse sequences than the conventional bVAE, suggesting that pretrained sequence representations could improve our latent-space modeling.

[10.64898/2026.02.14.705947]: Guo et al. developed hierarchical latent representations that compress protein sequences while preserving organizational information. Sampling from this latent space generated synthetic actin-remodeling proteins that retained F-actin severing activity despite substantial sequence changes, supporting the potential for learned protein representations to preserve function during sequence generation.

[10.64898/2026.02.14.705870]: Kong et al. developed ProtFlow, combining protein language model representations with rectified flow matching for protein sequence generation. Its improved generation of antimicrobial peptides targeting underrepresented bacterial species provides an alternative approach to exploring protein representation spaces beyond direct CKEA interpolation.

[https://neurips.cc/virtual/2026/poster/152987]: Shevtsov et al. show that standard latent diffusion fails on antibodies because a global noise schedule treats all positions equally, so the model learns the conserved frameworks well while the hypervariable loops remain poorly captured; they address this by learning a latent space that redistributes information evenly, reducing Fréchet Distance tenfold on organism-conditioned generation across six species, and confirm the effect across five protein encoders. Their diagnosis bears directly on our observation that CKEA reconstructs framework regions while failing on CDRs.

[10.1080/19420862.2026.2646361]: Ramon et al. present AbNatiV2, models each trained on at least 20 million sequences that score a candidate's nativeness, its likelihood of belonging to natural immune repertoires, and detect nativeness changes upon CDR grafting. The companion p-AbNatiV2, fine-tuned on 3.7 million paired human sequences, adds pairing likelihood and assigns the native partner a higher score in 74% of held-out cases. Nativeness is the quantity our reconstruction gate approximates crudely by identity to the two parent drugs, and pairing likelihood bears on whether a decoded VL and VH belong together at all.

[10.1080/19420862.2026.2645271]: Fang et al. introduce Igloo, a multimodal tokenizer that encodes antibody loops from backbone dihedral angles together with sequence, trained contrastively so that loops with similar backbone geometry lie close in latent space. Igloo improves retrieval of similar H3 loops by 6.1% over existing protein encoders, and incorporating its tokens into a protein language model (IglooLM) improves heavy-chain binding-affinity prediction on 8 of 10 antibody-antigen targets. Because Igloo adds structural information to the representation, it indicates what a purely primary-sequence latent space such as CKEA's cannot encode about the CDR loops that determine binding.

## 4. Automating Molecular Dynamics Simulations with Agentic AI

[10.1088/2632-2153/ae4b07]: Campbell et al. present MDCrow, which uses 40 expert-designed tools to automate protein MD workflows, including simulation preparation and output analysis. Evaluation across 25 tasks of varying complexity showed GPT-4o completing increasingly complex tasks with low variance, followed closely by the open-source Llama3-405B, and found prompt style to affect smaller models but not the best ones. This provides a relevant precedent for automating our antibody–antigen MD studies.

[10.18653/2026.emnlp-main.672]: Wang et al. present MDForge, which uses an LLM agent and multi-agent feedback to generate MD pipelines for binding free-energy calculations. It achieved results competitive with human experts across three host–guest benchmarks and identified an experimentally confirmed high-affinity binder, demonstrating agentic MD pipeline design in a system simpler than antibody–antigen complexes.

[10.48550/arXiv.2611.26782]: Mohanty et al. present ChatAtom, which coordinates specialized LLM agents for simulation planning, script generation, HPC job submission, visualization, and analysis. Although demonstrated in materials science rather than antibody research, its architecture provides a precedent for automating HPC-based MD workflows similar to those required in our project.

[10.1039/D5DD00435G]: Vriza et al. developed a multi-agent framework that automates structure generation, LAMMPS simulation execution on HPC systems, and post-simulation analysis. Although demonstrated on elemental and alloy systems rather than antibodies, the framework provides a precedent for end-to-end agentic MD automation.

[10.48550/arXiv.2608.07637]: Wang et al. developed Agent-MD, which places LLM reasoning only at campaign construction and event-triggered review while a persistent rule-based agent handles routine continuation, analysis and state progression. Across 15 system-RH states of a clay desorption campaign it completed 120 segmented simulation cycles with no live reasoning-agent invocation during routine production. Although demonstrated on montmorillonite rather than biomolecular systems, this division between rule-based execution and selective reasoning is directly relevant to managing long, restart-driven MD campaigns under a compute ceiling.

[10.1039/D5DD00471C]: Ding et al. developed ToPolyAgent, a four-agent framework that automates initial configuration generation, LAMMPS simulation execution, conformational analysis, and report preparation. Although evaluated on coarse-grained polymer systems rather than antibodies, its modular architecture provides a relevant example of end-to-end agentic MD automation.

[10.48550/arXiv.2604.18622]: Ma et al. propose MDAgent, a multi-agent framework spanning problem understanding, literature-guided strategy design, simulation, trajectory analysis, mechanistic interpretation and quality supervision, with a case-based Skill and Memory mechanism that transfers parameter choices and analytical logic across tasks without retraining. It completed system design, simulation and mechanistic analysis for the large membrane proteins TMEM16F and XKR8, making it the closest precedent among the agentic MD frameworks to the biomolecular simulations our project automates.

## 5. Computational Scoring, Prioritization, and Prediction of Drug-Design-Relevant Antibody Properties

[10.1080/19420862.2026.2647489]: Amini et al. evaluate protein language models against developability assay measurements from 33 historical therapeutic programs, spanning polyspecificity reagent, hydrophobic interaction chromatography, and affinity-capture self-interaction nanoparticle spectroscopy. Domain-adaptive fine-tuning on internal antibody sequences consistently improved on pretrained representations alone, and pretrained sequence likelihoods served as unsupervised indicators of developability risk with assay-dependent limitations. This anchors our medicine-likeness conditioning against assay-grounded industrial measurements rather than a heuristic alone.

[10.1016/j.patter.2026.101713]: Chungyoun and Gray present FLAb2, which benchmarks 30 AI and biophysical models using developability data for over four million antibodies across seven properties. Most models (80%) fail to produce statistically significant correlations and none performs well across all properties, indicating that our generated antibodies should be evaluated using multiple complementary predictors rather than a single medicine-likeness score. Their partial-correlation analysis further attributes about 37% of language models' apparent predictive power to germline distance alone, a confounder that matters directly for us because our runs' designs drift toward germline at the pembrolizumab end.

[10.1038/s41587-026-03238-6]: Erasmus et al. report the AIntibody challenge, which experimentally evaluated 511 computationally designed or predicted antibodies from 29 organizations. Although several groups produced developable antibodies with affinities below 100 pM, all but one model performed worse than random selection in the clustered HCDR3 affinity-ranking task, highlighting the need for experimental validation of our generated candidates.

[10.1093/abt/tbag039]: Jiang et al. review AI-based developability predictors and multi-objective optimization methods, including Pareto optimization, Bayesian optimization, and conditional generative modeling. Their analysis supports evaluating our generated antibodies across multiple therapeutic properties while accounting for prediction uncertainty.

[10.1038/s44222-026-00444-4]: Kuo et al. review ML-based antibody optimization across competing properties such as affinity, specificity, stability, aggregation, and immunogenicity. These trade-offs support evaluating whether CKEA-generated antibodies retain favorable therapeutic characteristics while improving other properties.

[10.64898/2026.04.17.719295]: Altieri et al. present the Synthetic Epitope Atlas, which combines computationally designed antibody-antigen complexes with over 26 million experimental affinity measurements. Models trained using these data outperform commonly used confidence-based ranking metrics, highlighting the value of experimentally grounded scoring for prioritizing generated antibodies.

[10.64898/2026.09.16.750421]: Nguyen et al. present DELPHI, open and retrainable software for training sequence-based developability predictors, motivated explicitly by the observation that such software and trained models are rarely released. It compares 25 language-model and classifier combinations under CDR-H3-cluster cross-validation to limit sequence-similarity leakage, reaching mean AUC 0.959 for polyreactivity and 0.933 for size-exclusion data, and transferring to a 246,293-antibody public library at AUC 0.950 without training on it. Its release of runnable models is the direct contrast to the medicine-likeness score of the study we reproduce, which was computed with unreleased MOE scripts.

[10.48550/arXiv.2604.09369]: Crouzet presents CrossAbSense, property-specific developability oracles that pair frozen protein language model encoders with configurable attention decoders, selected over more than 200 hyperparameter runs per property. On the GDPa1 benchmark of 242 therapeutic IgGs it improves on established baselines by 12–20% for three of five assays. Its central finding is that the optimal decoder architecture inverts the biological expectation: self-attention alone suffices for aggregation-related properties, whereas bidirectional cross-attention is required for expression yield and thermal stability, which depend on heavy- and light-chain compatibility. This is a caution against assuming which architectural choices follow from the biology, relevant to our runs' treatment of the specified CKEA architecture.

[10.1038/s41392-026-03057-w]: Ocana et al. review computational antibody-drug conjugate engineering, including prediction of antibody affinity, stability, and developability. These antibody-specific properties are relevant to our candidate evaluation, although conjugate-specific optimization lies outside our project scope.

[10.1038/s41540-026-00723-1]: Giancardo et al. integrate text and protein language models for context-conditioned antibody developability prediction. Using 876,898 heavy-chain sequences with simulated batch effects, the model achieved Spearman correlations above 0.8 across multiple properties, supporting multi-property evaluation of CKEA-generated antibodies.

[10.1016/j.isci.2026.116522]: Li et al. developed MochiBind, a sequence-only pairwise affinity predictor with comparable or superior ranking and retrieval performance to evaluated structure-based baselines. It provides an alternative for prioritizing generated antibodies before expensive MD simulations.

## 6. Prior Evaluations of Agentic AI on Published Studies (This Series)

[10.64898/2026.06.24.734302]: Ahmed et al. evaluated five advanced AI research frameworks on three real-life tasks and found that no framework matched the scope or depth of the original studies, that results varied across multiple runs of the same framework with the same prompt, and that final reports contained severe hallucinations. That run-to-run variability under an identical prompt is what our three final runs quantify for a single reproduction.

[10.64898/2026.09.03.749176]: Bhutada et al. extended the same evaluation to antibody developability prediction and all-atom MD of lipid-RNA interactions, again finding unprompted identification of methodological issues alongside severe failures. It is the closest precedent within our own work for both halves of the present project.

[10.64898/2026.06.23.734132]: Gulluoglu et al. assigned three practical problems first to autonomous frameworks and then to human-led AI-assisted work, concluding that current frameworks can execute engineering and analysis once a human expert leads the project but cannot yet engineer a novel solution without oversight. We test that conclusion where the human contribution is confined to the task description.

## 7. The Study Reproduced in This Work

[10.64898/2026.08.03.742579]: Shi et al. generate anti-PD-1 antibodies by interpolating between nivolumab and pembrolizumab, which bind the FG-loop hotspot of PD-1 in orientations differing by 174 degrees, in the latent space of a conditional kernel-elastic autoencoder, then simulate the six designed complexes by MD and test the antibodies experimentally, three of six showing some binding. Every stage from interpolation onward is described there, while the autoencoder, its training corpus and its medicine-likeness conditioning score are inherited by citation from an earlier publication.
