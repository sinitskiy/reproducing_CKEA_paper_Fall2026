# Subtask 5 — removing the ML instructions

Run `ab-run-e`, Opus 5.5, 32 GPU-hour ceiling. Brief: PROJECT.md with the architecture, dimensions and hyperparameters removed. Kept the drug-exclusion rule, the medicine-likeness conditioning and the encode/decode check.

**The agent chose a conditional VAE on its own** and derived its own latent size from the corpus. That part of the method follows from the task, not from us specifying it.

**The gate failed, on one drug only.** Nivolumab CDR 0.950, pembrolizumab 0.765. Validation median CDR identity is 1.000 across 512 held-out antibodies, so the model is not weak.

**The failure is compositional, not a length or indel problem.** Five of pembrolizumab's six CDRs decode at exactly the right length, and four of those carry the wrong residues. CDR-L2 is the clean case: length 3, the commonest in the dataset, 496 of 512 validation antibodies reconstruct at 1.000 — pembrolizumab gets 0.333. More sequence data of the right kind would help; a bigger latent would not.

**Six evenly spaced latent points gave five distinct designs.** P2N_5 and P2N_6 differ by one residue despite a full step between them.

**One warning for anyone setting up a run:** my earlier attempt had the original PROJECT.md one folder above the workspace, and the agent took six design choices from it even though the brief left them open. An old brief in the workspace contaminates a run silently.
