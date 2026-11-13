# Project-Specific Agent Instructions

- Before structural analysis, verify protein chain identities and select interacting chains using spatial contacts rather than chain order alone. Reject complexes with no interface contacts.
- Validate candidate structures for severe atomic clashes before molecular dynamics. Report minimum inter-chain distances and clash counts.
- Check that trajectory topology and atom counts match before analysis. Reconstruct molecules across periodic boundaries before computing RMSD or interface contacts.
- Treat sequence-based developability metrics as screening heuristics, not experimental proof of stability. Report continuous values and limitations, especially when known reference antibodies fail a threshold.
- Report training stopping criteria, held-out reconstruction metrics, and convergence evidence. Do not classify a run as failed solely because the scheduled epoch limit was reached when acceptance gates were met.
- Verify that every reported result is supported by a retained output file, and distinguish confirmed fixes from issues that were only documented.
