# Previous Literature

## 1. Automating Antibody Design with Agentic AI

[10.64898/2026.04.18.716776]: Hossain et al. (2026) implemented a proof-of-concept agentic pipeline using Claude Sonnet 4.6 and MCP for automated structural profiling and prioritization of single-domain antibodies. This supports the feasibility of agent-assisted antibody evaluation in our project, although their approach uses transformer-based sequence generation rather than CKEA latent-space interpolation.

[10.64898/2026.09.20.752967]: AnewDDE integrates structure prediction, affinity estimation, molecular design, and LLM-based reasoning into a closed-loop drug discovery system. Its reported 10.7% success rate for discovering nanomolar nanobody binders supports the feasibility of integrating antibody generation and evaluation within an agentic workflow.

[10.64898/2026.04.21.719907]: Liu et al. developed Open Intelligence Hub, an autonomous LLM-agent platform coordinating 32 computational tools for protein binder design and antibody-drug conjugate prioritization across five oncology targets. Its interface-based filtering and automated decision routing provide a relevant precedent for our agentic antibody design workflow, although its predictions await experimental validation.

[10.64898/2026.09.22.753604]: Jeon et al. developed T-REX, an agentic binder design framework that adaptively allocates computational resources across generative models and structure evaluators. Across seven targets, it achieved higher throughput of structurally distinct hits than the evaluated baselines, supporting adaptive compute allocation in our budget-constrained agentic workflow.

[https://www.amazon.science/publications/agent-guided-de-novo-design-of-nanobody-binders-against-a-novel-cancer-target]: Zhao et al. investigate agent-guided de novo nanobody design against a cancer target, providing a comparison for our agentic antibody generation workflow.

## 2. Automating Antibody Design with Other AI/ML Methods

[10.1038/s41587-026-03187-0]: Germinal combines a structure predictor with an antibody-specific protein language model to jointly optimize antibody structure and sequence. Functional antibodies were obtained against all four tested targets using only 43–101 designs per antigen, providing experimental evidence for computational antibody generation without CKEA interpolation.

[10.64898/2026.01.14.699389]: Origin-1 combines epitope-conditioned structure generation, paired CDR sequence design, and co-folding-based scoring. Experimentally validated antibodies were obtained for four of ten targets in fewer than 100 design attempts per target, supporting the feasibility of computational generation followed by candidate prioritization.

[10.64898/2026.09.24.753155]: MIMOSA constrains diffusion-based antibody generation using known binder interaction geometries and chemistry, achieving experimental hit rates of 20–26% across three challenging targets. This supports our strategy of using information from existing antibodies to guide novel antibody design, although MIMOSA operates through structural constraints rather than latent-space interpolation.

[10.64898/2026.09.06.749721]: GenCDR uses framework-conditioned autoregressive language models to generate antibody CDRs and incorporates binding and developability objectives during alignment. Its results support incorporating therapeutic property constraints into antibody generation rather than relying exclusively on sequence reconstruction quality.

[10.64898/2026.02.02.703197]: Ophiuchus-Ab uses diffusion language modeling trained on paired heavy- and light-chain antibody sequences for CDR generation, humanization, and chain pairing. Its results highlight the importance of modeling inter-chain dependencies when generating functional antibodies.

[10.64898/2026.10.21.760573]: Pythia-1 jointly models amino acid sequences and atomic structures to design full-length antibodies across 22 therapeutic targets. Its use of human germline frameworks and sequence constraints provides an alternative approach to preserving medicine-likeness during antibody generation.

[10.64898/2026.08.03.742397]: Peer et al. used an AI-assisted platform to generate nine dual-specific antibodies covering 15 distinct targets. Their reported affinity, specificity, and developability results support the feasibility of computationally optimizing multiple antibody properties simultaneously.

[10.1093/bib/bbag459]: Zhao et al. classify sequence-centric antibody ML methods into foundation models, scoring models, and generative optimizers. Their reporting framework emphasizes dataset splits, sequence novelty, and independent validation, providing useful criteria for evaluating our CKEA reproduction.

[10.3390/antib15050081]: Szataniak and Packi review the progression from structure-based antibody engineering to modern generative AI methods. They identify dataset bias, limited experimental validation, and model interpretability as persistent challenges relevant to assessing our generated antibodies.

[10.1093/abt/tbag054]: Furui et al. combined diffusion-based CDR-H3 design, Boltz-1 structure prediction, and phage display screening. Six hTIGIT-binding antibodies were identified, illustrating the value of experimental screening of computationally generated candidates.

[10.1038/s43588-026-00976-0]: Xie et al. developed DualGPT-AB, combining conditional sequence generation with reinforcement learning to optimize multiple antibody properties. Eight of 100 randomly selected designs exhibited strong HER2 binding, providing an alternative to CKEA interpolation for therapeutic antibody optimization.

[10.1038/s44386-026-00084-z]: Niazi et al. review computational design of TCR-mimic scFvs targeting peptide-HLA complexes, distinguishing target presentation, cross-reactivity, and immunogenicity. These distinctions highlight the need to evaluate specificity and therapeutic suitability separately from predicted binding.

## 3. Building Latent Spaces of Antibody Primary Sequences Using Encoder/Decoder Models

[10.1093/bib/bbag436]: FireProtASR 2.0 integrates a variational autoencoder that captures evolutionary constraints in a low-dimensional protein sequence space. Prior experimental validation of its VAE strategy on haloalkane dehalogenases produced variants with improved thermostability while retaining catalytic activity, supporting the plausibility of generating functional proteins from learned latent spaces.

[10.1073/pnas.2536965123]: Shukla et al. constructed parallel two-dimensional VAE latent spaces from amino acid sequences and structure-informed representations across five protein families. Their findings show that sequence and structural variation can encode different functional relationships, suggesting that sequence reconstruction alone may be insufficient for evaluating our antibody latent space.

[10.64898/2026.09.12.751118]: Schoeder et al. used reward-guided inference-time search to jointly generate protein sequences and structures within a continuous latent space. Screening more than one million designs produced experimentally validated binders, supporting latent-space optimization as an alternative to direct interpolation, although the study is not specifically focused on antibodies.

[10.1038/s44386-026-00054-5]: Zhu et al. survey generative models and optimization algorithms for controllable protein sequence design. Their review provides broader methodological context for comparing CKEA latent-space interpolation with alternative approaches to generating sequences under functional constraints.

[10.64898/2026.11.05.764447]: Ueda et al. developed pLM-bVAE, combining pretrained protein language model representations with a binary variational autoencoder. Across three protein variant datasets, the method improved sequence reconstruction and generated more high-scoring, diverse sequences than the conventional bVAE, suggesting that pretrained sequence representations could improve our latent-space modeling.

[10.64898/2026.02.14.705947]: Guo et al. developed hierarchical latent representations that compress protein sequences while preserving organizational information. Sampling from this latent space generated synthetic actin-remodeling proteins that retained F-actin severing activity despite substantial sequence changes, supporting the potential for learned protein representations to preserve function during sequence generation.

[10.64898/2026.02.14.705870]: Kong et al. developed ProtFlow, combining protein language model representations with rectified flow matching for protein sequence generation. Its improved generation of antimicrobial peptides targeting underrepresented bacterial species provides an alternative approach to exploring protein representation spaces beyond direct CKEA interpolation.

[https://openreview.net/forum?id=8sQbpdeyFo]: Shevtsov et al. propose antibody generation via redistributed latent diffusion, providing an alternative latent-space generation strategy to compare with CKEA interpolation.

[10.1080/19420862.2026.2646361]: Ramon et al. present AbNatiV2 for assessing antibody and nanobody nativeness and pairing likelihood. These properties are relevant to evaluating whether CKEA-generated sequences preserve antibody-like characteristics.

[10.1080/19420862.2026.2645271]: Fang et al. investigate tokenization of antibody loops, providing a representation strategy to compare with the primary-sequence representations used in CKEA.

## 4. Automating Molecular Dynamics Simulations with Agentic AI

[10.1088/2632-2153/ae4b07]: MDCrow uses 40 expert-designed tools to automate protein MD workflows, including simulation preparation and output analysis. Evaluation across 25 tasks showed that GPT-4o and Llama3-405B could handle increasingly complex workflows, providing a relevant precedent for automating our antibody–antigen MD studies.

[10.18653/2026.emnlp-main.672]: MDForge uses an LLM agent and multi-agent feedback to generate MD pipelines for binding free-energy calculations. It achieved results competitive with human experts across three host–guest benchmarks and identified an experimentally confirmed high-affinity binder, demonstrating agentic MD pipeline design in a system simpler than antibody–antigen complexes.

[10.48550/arXiv.2611.26782]: ChatAtom coordinates specialized LLM agents for simulation planning, script generation, HPC job submission, visualization, and analysis. Although demonstrated in materials science rather than antibody research, its architecture provides a precedent for automating HPC-based MD workflows similar to those required in our project.

[10.1039/D5DD00435G]: Vriza et al. developed a multi-agent framework that automates structure generation, LAMMPS simulation execution on HPC systems, and post-simulation analysis. Although demonstrated on elemental and alloy systems rather than antibodies, the framework provides a precedent for end-to-end agentic MD automation.

[https://arxiv.org/abs/2608.07637]: Wang et al. developed Agent-MD, which uses selective LLM intervention and event-driven escalation for stateful GCMC–MD simulation campaigns. Its approach is relevant to managing simulation failures and reducing unnecessary LLM interventions in our automated MD workflows.

[10.1039/D5DD00471C]: Ding et al. developed ToPolyAgent, a four-agent framework that automates initial configuration generation, LAMMPS simulation execution, conformational analysis, and report preparation. Although evaluated on coarse-grained polymer systems rather than antibodies, its modular architecture provides a relevant example of end-to-end agentic MD automation.

[https://arxiv.org/abs/2604.18622]: Ma et al. propose MDAgent, a multi-agent framework for end-to-end molecular dynamics research. Its workflow is relevant to our efforts to automate antibody–antigen simulations and analysis.

## 5. Computational Scoring, Prioritization, and Prediction of Drug-Design-Relevant Antibody Properties

[10.1080/19420862.2026.2647489]: Amini et al. investigate the application of protein language models to antibody developability prediction. Their study provides a directly relevant comparison for evaluating the medicine-likeness of our CKEA-generated antibody sequences.

[10.1016/j.patter.2026.101713]: FLAb2 benchmarks 30 AI and biophysical models using developability data for over four million antibodies across seven properties. No model performed well across all properties, indicating that our generated antibodies should be evaluated using multiple complementary predictors rather than a single medicine-likeness score.

[10.1038/s41587-026-03238-6]: The AIntibody challenge experimentally evaluated 511 computationally designed or predicted antibodies from 29 organizations. Although several groups produced developable antibodies with affinities below 100 pM, all but one model performed worse than random selection in the clustered HCDR3 affinity-ranking task, highlighting the need for experimental validation of our generated candidates.

[10.1093/abt/tbag039]: Jiang et al. review AI-based developability predictors and multi-objective optimization methods, including Pareto optimization, Bayesian optimization, and conditional generative modeling. Their analysis supports evaluating our generated antibodies across multiple therapeutic properties while accounting for prediction uncertainty.

[10.1038/s44222-026-00444-4]: Kuo et al. review ML-based antibody optimization across competing properties such as affinity, specificity, stability, aggregation, and immunogenicity. These trade-offs support evaluating whether CKEA-generated antibodies retain favorable therapeutic characteristics while improving other properties.

[10.64898/2026.04.17.719295]: The Synthetic Epitope Atlas combines computationally designed antibody-antigen complexes with over 26 million experimental affinity measurements. Models trained using these data outperform commonly used confidence-based ranking metrics, highlighting the value of experimentally grounded scoring for prioritizing generated antibodies.

[10.64898/2026.09.16.750421]: Nguyen et al. present an interpretable platform for sequence-based antibody developability prediction. This provides a potentially relevant comparison for evaluating therapeutic properties of our CKEA-generated sequences.

[https://arxiv.org/abs/2604.09369]: Crouzet investigates biologically grounded multi-encoder architectures for antibody developability prediction, providing a potential comparison for assessing the therapeutic suitability of CKEA-generated sequences.

[10.1038/s41392-026-03057-w]: Ocana et al. review computational antibody-drug conjugate engineering, including prediction of antibody affinity, stability, and developability. These antibody-specific properties are relevant to our candidate evaluation, although conjugate-specific optimization lies outside our project scope.

[10.1038/s41540-026-00723-1]: Giancardo et al. integrate text and protein language models for context-conditioned antibody developability prediction. Using 876,898 heavy-chain sequences with simulated batch effects, the model achieved Spearman correlations above 0.8 across multiple properties, supporting multi-property evaluation of CKEA-generated antibodies.

[10.1016/j.isci.2026.116522]: Li et al. developed MochiBind, a sequence-only pairwise affinity predictor with comparable or superior ranking and retrieval performance to evaluated structure-based baselines. It provides an alternative for prioritizing generated antibodies before expensive MD simulations.
