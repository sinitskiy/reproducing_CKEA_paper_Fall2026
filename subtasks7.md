# Subtasks — Week 7

**Schedule:** Dates are proposed internal milestones, with the Thursday class used for a progress review; the professor specified the collaborator deliverables within one week, not exact individual task deadlines.

**Order of work:** 0 → (1, 2, 3 can run in parallel). Task 4 can begin immediately using existing results and be updated as new findings arrive. Task 5 starts with available literature and is completed after receiving the CI group's report. Task 6 consolidates the collaborator deliverables.

| **#** | **Task** | **Claimed by** | **Due** |
|---|---|---|---|
| 0 | Identify and document the best agentic-AI variant found so far | Devanshu | Tuesday (Oct 27) |
| 1 | Find errors, hallucinations, and scientific inconsistencies in AI results | Khushi | Wednesday (Oct 28) |
| 2 | Develop automated methods for detecting AI errors and hallucinations | Anjal | Thursday (Oct 29) |
| 3 | Test improvements to the agentic-AI workflow and update the step-by-step manual | Sandugash | Thursday (Oct 29) — class progress review |
| 4 | Begin the bioRxiv paper: central message, title, main results, and figure drafts | Joy | Thursday (Oct 29) — initial outline |
| 5 | Coordinate with the CI group and write a concise literature review | — | Thursday (Oct 29) — initial draft |
| 6 | Prepare and verify the final deliverables for the Gilead collaborator | — | Tuesday (Nov 3) — within one week |
---

### Task details

**0 — Identify the best agentic-AI variant** Review the Week 6 runs and previous experiments to determine the strongest setup currently available. Compare the initial Markdown instructions (`PROJECT.md`, `AGENTS_0b_full.md`, and relevant manuals), base AI model, effort settings, HPC GPU-hour allocation, and whether to load skills from the two previously identified K-Dense repositories. Consider scientific completeness, validation results, errors, reproducibility, and compute costs. Document why the selected variant is the current best, including its known limitations. Do not assume that the run completing all stages is automatically the best if it exceeded the GPU budget.

**1 — Identify errors and hallucinations in AI results** Inspect intermediate outputs and final results from the selected agentic-AI variant. Compare the AI-generated findings against the reference paper, original data, scientific requirements, and available experiment logs. Look for incorrect calculations, unsupported scientific conclusions, fabricated or misrepresented evidence, missing validation steps, and deviations from the reference methodology. Record each confirmed error with supporting evidence, its impact, and whether it affects the scientific conclusions. Clearly distinguish confirmed errors from suspected problems and incomplete work.

**2 — Automate error and hallucination detection** Develop practical checks that can identify recurring mistakes without requiring every output to be reviewed manually. Focus on reproducible validation of numerical results, file and evidence references, sequence reconstruction thresholds, GPU-budget accounting, and consistency between intermediate outputs and final conclusions. Where feasible, implement scripts or structured checks and test them against known Week 6 issues. Document which errors are detected automatically and which still require expert review.

**3 — Improve the agentic-AI workflow and update the manual** Investigate ways to improve the current best variant and avoid known failures. Prioritize problems such as reconstruction accuracy below the C.3a threshold, GPU time wasted on environment setup, incompatible CUDA/PyTorch configurations, checkpoint recovery, and incomplete downstream validation. Test improvements when practical and compare them with the selected baseline using the same evaluation criteria. Update the step-by-step manual with verified fixes, necessary checks, and procedures for reproducing the workflow. Clearly label proposed solutions that have not yet been tested.

**4 — Start the bioRxiv paper and figure planning** Begin drafting the research paper from the top down. Define its central scientific message, propose a working title, and identify three to five main results supported by the experiments so far. Develop an outline with the main sections, titles for multi-panel figures, and initial figure drafts or layouts. Prioritize results that show what agentic AI successfully reproduced, where it failed, how errors were identified, and what workflow improvements were demonstrated. Do not present incomplete experiments or unverified results as established findings.

**5 — Literature review using the CI group's research** Coordinate with the CI group to obtain its report on recent research relevant to agentic AI, antibody design, scientific reproducibility, and automated molecular workflows. Review the report, verify important references, and convert its findings into a concise literature review for the bioRxiv paper. Explain how the group's project relates to existing research, what has already been demonstrated in the field, and which scientific or methodological gaps the current study addresses. Keep the literature review focused on the paper's central message.

**6 — Prepare the Gilead collaborator deliverables** Consolidate the updated step-by-step manual and a structured list of which aspects of the reference paper have been reproduced using AI. For each aspect, report the reproduction status, supporting evidence, errors, hallucinations, deviations, and unresolved issues. Separate successful reproductions from partial attempts, failed checks, and stages not yet executed. Verify that the manual reflects the actual workflow and that all reported findings can be traced to logs, outputs, or source materials. Prepare both deliverables for submission within the professor's one-week deadline.

---

### Deliverable

**Required for the Gilead collaborator within one week:**

1. **Updated step-by-step manual** — documenting the best available agentic-AI workflow, verified improvements, required validation checks, and known limitations.
2. **Reference paper reproduction and error report** — listing what was reproduced with AI, what was only partially reproduced or not attempted, and all confirmed errors, hallucinations, deviations, and other issues discovered so far.

**Additional Week 7 work:** Document the selected best variant, error-detection methods, workflow comparisons, initial bioRxiv paper outline, figure drafts, and literature review progress. Record evidence and outcomes in the team's Week 7 results file.

The professor will provide specific GitHub filenames and may add further deliverables. Use the final names once announced.
