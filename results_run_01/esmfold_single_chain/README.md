# ESMFold Single-Chain Structure Prediction — How We Did It

This documents our process for predicting antibody VH/VL domain
structures with ESMFold's browser tool, so the rest of the team (or
future contributors) can reproduce or extend this work without GPU/HPC
access.

## When to use this method

Use this when you need **fast, single-chain** structure predictions
(VH alone, VL alone) and don't yet have HPC/GPU access for paired-complex
tools like Boltz-2 or ColabFold. It is **not** a substitute for paired
VH+VL complex prediction — see "Known limitation" below.

## Step-by-step process

1. **Prepare your sequences.** Collect each antibody's VH and VL amino
   acid sequences separately (FASTA format, one chain per prediction —
   ESMFold's browser tool does not pair chains).
2. **Go to the ESMFold web tool** (`esmatlas.com/resources?action=fold`)
   — no sign-in or installation required.
3. **Paste one chain's sequence** into the input box and submit.
4. **Download the resulting PDB file** once the prediction completes.
   Name it clearly: `<antibody>_<chain>.pdb`, e.g. `candidate_0.50_VH.pdb`.
5. **Repeat for every chain** you need. For N antibodies, this means
   2N predictions (VH + VL each).
6. **Check the confidence score (pLDDT)** shown with each result —
   note it down per structure; this becomes part of your results summary.
7. **Organize all files into one folder** (`results/esmfold_single_chain/`)
   and write a short summary file alongside them covering method, any
   deviations from the planned protocol, and known limitations.
8. **Commit to the `main` branch** with a clear commit message
   describing what was added.

## Practical tips / things that worked for us

- Running one chain at a time avoided timeouts — don't batch multiple
  sequences in one submission.
- A consistent naming convention from the start (`<id>_VH.pdb` /
  `<id>_VL.pdb`) made it much easier to track 18 files without mixing
  them up.
- Save pLDDT scores as you go rather than re-opening each result later.

## Known limitation (read before using downstream)

ESMFold's browser tool only predicts **single chains**. It does **not**
model the VH-VL paired interface. Our project's method (`AGENTS.md`
§5.2) specifies Boltz-2 or ColabFold for full antibody complex
prediction — treat this ESMFold output as a fast first-pass only.
Paired complex prediction via Boltz-2/ColabFold on GPU/HPC is still
required for any step that needs the actual binding interface (e.g.
downstream MD simulations).

## Where this was used

See `results/esmfold_single_chain/` for the 18 structures we produced
(2 true reference antibodies + 7 interpolated candidates, VH and VL
each) and `A3a_A3b_summary.md` for the specific results and
candidate-selection reasoning from this run.
