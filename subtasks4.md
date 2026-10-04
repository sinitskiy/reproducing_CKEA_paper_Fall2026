# Subtasks for Week 4 (HW4A: GPU Agentic AI → Scientific Analysis)

**Goal of the week:** build directly on the HW3 `AGENTS.md`, run the computational workflow on GPUs, take it as far as possible toward answering the scientific questions, and produce a new `Analysis_of_AI_results.md` with the results, scoring, evidence-based answers, limitations, and short discussion.

**Compute note:** if necessary, use 2–3 interpolated states instead of all 6 and run MD approximately 5–10× shorter than the full protocol. Any reduction must be documented, and the workflow should remain scalable to the full computation.

**Legend:** 🔴 = critically important (blocks other subtasks) · normal = standard priority · ⏳ = depends on another subtask (listed) · 🟢 = independent, can start immediately

**Claiming:** there are six parent subtasks — A1–A4 for the AI team and B1–B2 for the Bio team. Claim on the **parent row only**. Sub-rows are the decomposition of that person's work, not separate assignments.

---



## AI-focused subtasks



### A1 — GPU/HPC capability verification and execution setup


| #      | Subtask                                                                                                                                                                                                                                                  | Priority                | Depends on                    | Feeds          | Deadline                    | Owner |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ----------------------------- | -------------- | --------------------------- | ----- |
| **A1** | **GPU/HPC capability and execution setup** (parent)                                                                                                                                                                                                      | 🔴 critically important | ⏳ HW3 infrastructure findings | A2, A3, A4     | Sunday, Oct. 4 — 8:00 PM    |       |
| A1.a   | **Confirm usable GPU resources.** Identify the HPC partition/queue that can actually be used. Record GPU type, maximum wall time, job limits, and scheduler/resource requirements. Do not assume a visible partition is authorized without verification. | 🔴 critically important | 🟢 none — start immediately   | A1.b, A1.c, A4 | Sunday, Oct. 4 — 12:00 PM   |       |
| A1.b   | **Verify GPU software.** Test the structure-prediction and MD tools required by the final `AGENTS.md` on the actual GPU environment. Record versions and verify GPU acceleration rather than CPU fallback.                                               | 🔴 critically important | ⏳ A1.a                        | A2, A3         | Sunday, Oct. 4 — 3:00 PM    |       |
| A1.c   | **Agent-to-GPU smoke test.** Verify that the agent can create the required input/script, launch or submit a GPU computation, obtain its output, read the output, and continue reasoning from the result.                                                 | 🔴 critically important | ⏳ A1.a, A1.b                  | A2, A3         | Sunday, Oct. 4 — 5:00 PM    |       |
| A1.d   | **GPU runbook.** Document environment activation, scheduler/job submission, resource requests, output paths, logging, timeout handling, checkpoint/restart procedure, and cleanup.                                                                       | normal                  | ⏳ A1.a–A1.c                   | A2, A3, A4     | Sunday, Oct. 4 — 7:00 PM    |       |
| A1.e   | **Benchmark and resource record.** Run a small representative GPU workload. Record wall-clock runtime, GPU/resource usage, workload size, and completion status.                                                                                         | 🔴 critically important | ⏳ A1.b                        | A3, B2         | Sunday, Oct. 4 — 8:00 PM    |       |
| A1.f   | **Takeda GPU instructions.** Review the Takeda group's updated procedure for agentic AI with GPU computations. Compare it with the working HPC procedure and record relevant additions or contradictions.                                                | normal                  | ⏳ A1.a–A1.d                   | A2, A4         | Monday, Oct. 5 — 12:00 PM   |       |
| A1.g   | **Infrastructure failure log.** Record GPU errors, scheduler failures, missing software, unavailable resources, timeouts, and attempted fixes. Preserve exact errors and logs.                                                                           | normal                  | ⏳ runs continuously           | A4, B2         | Wednesday, Oct. 7 — 8:00 PM |       |
| A1.t   | **Tail: complete an end-to-end GPU test.** Agent instruction → executable input/script → GPU computation → output file → agent reads output. Commit the test evidence.                                                                                   | 🔴 critically important | ⏳ A1.a–A1.g                   | A2, A3         | Sunday, Oct. 4 — 9:00 PM    |       |




### A2 — Agentic workflow, starting structures, and interpolated states


| #      | Subtask                                                                                                                                                                                                           | Priority                | Depends on     | Feeds          | Deadline                  | Owner |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | -------------- | -------------- | ------------------------- | ----- |
| **A2** | **Agentic workflow and structural-state generation** (parent)                                                                                                                                                     | 🔴 critically important | ⏳ A1 GPU setup | A3, A4, B1, B2 | Monday, Oct. 5 — 7:00 PM  | Anjal |
| A2.a   | **Lock the execution workflow.** Review the final HW3 `AGENTS.md` and identify the exact computational sequence for HW4. Record any GPU/environment-driven changes rather than silently modifying the experiment. | 🔴 critically important | ⏳ A1           | A2.b–A2.f      | Monday, Oct. 5 — 10:00 AM |       |
| A2.b   | **Prepare endpoint/starting structures.** Obtain and preprocess required structures. Preserve identifiers, original files, preprocessing scripts, parameters, and resulting structures.                           | 🔴 critically important | ⏳ A2.a         | A2.c, A3       | Monday, Oct. 5 — 12:00 PM |       |
| A2.c   | **Generate interpolated states.** Execute the agentic procedure for intermediate states. If all 6 are computationally impractical, generate 2–3 representative states and record which were generated and why.    | 🔴 critically important | ⏳ A2.b         | A2.d, A3       | Monday, Oct. 5 — 3:00 PM  |       |
| A2.d   | **Initial structural checks.** Verify generated structures are readable, sufficiently complete for downstream processing, and suitable for the next stage. Record rejected or failed structures.                  | 🔴 critically important | ⏳ A2.c         | A3             | Monday, Oct. 5 — 5:00 PM  |       |
| A2.e   | **Preserve agent evidence.** Retain scripts, commands, configs, seeds, stdout/stderr, generated structures, intermediate files, and agent-generated conclusions.                                                  | 🔴 critically important | ⏳ A2.a–A2.d    | A4, B2         | Monday, Oct. 5 — 6:00 PM  |       |
| A2.f   | **Document reduced scope.** If 2–3 states are used instead of 6, document exactly what was reduced. Do not describe the reduced run as equivalent to executing all six states.                                    | normal                  | ⏳ A2.c         | A4, B2         | Monday, Oct. 5 — 6:00 PM  |       |
| A2.t   | **Tail: commit structural-stage results.** Commit usable starting structures, generated states, scripts, logs, configs, and intermediate evidence needed for A3.                                                  | 🔴 critically important | ⏳ A2.a–A2.f    | A3, B2         | Monday, Oct. 5 — 7:00 PM  |       |




### A3 — GPU structure evaluation and MD simulations


| #      | Subtask                                                                                                                                                                                                                            | Priority                | Depends on   | Feeds      | Deadline                   | Owner  |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ------------ | ---------- | -------------------------- | ------ |
| **A3** | **GPU evaluation and MD simulations** (parent)                                                                                                                                                                                     | 🔴 critically important | ⏳ A1, A2     | A4, B1, B2 | Tuesday, Oct. 6 — 8:00 PM  | Khushi |
| A3.a   | **Run structure prediction/evaluation.** Apply the verified GPU-capable structure method to selected generated states according to `AGENTS.md`. Preserve predicted structures, confidence outputs, scripts, logs, and raw results. | 🔴 critically important | ⏳ A1.b, A2.t | A3.b, B1   | Tuesday, Oct. 6 — 10:00 AM |        |
| A3.b   | **Select structures for MD using defined criteria.** Record which structures proceed to MD and why. Do not select structures only because they produce favorable results.                                                          | 🔴 critically important | ⏳ A3.a       | A3.c       | Tuesday, Oct. 6 — 11:00 AM |        |
| A3.c   | **Prepare MD systems.** Perform required system preparation, minimization, and equilibration. Record force field, solvent/system setup, parameters, seeds, and preparation outputs.                                                | 🔴 critically important | ⏳ A3.b       | A3.d       | Tuesday, Oct. 6 — 1:00 PM  |        |
| A3.d   | **Execute GPU MD.** Run selected structures using GPU acceleration. If the full simulation is impractical, use MD approximately 5–10× shorter as permitted and record the actual simulation length.                                | 🔴 critically important | ⏳ A3.c       | A3.e, B1   | Tuesday, Oct. 6 — 5:00 PM  |        |
| A3.e   | **Extract quantitative results.** Calculate required stability/structural measurements and other workflow metrics. Every reported number must trace to an output file or analysis script.                                          | 🔴 critically important | ⏳ A3.d       | B1, B2     | Tuesday, Oct. 6 — 6:00 PM  |        |
| A3.f   | **Scalability record.** Use actual benchmark/run information to document how the reduced workflow could scale to all states/full MD with additional GPU resources. Separate measured runtime from projections.                     | normal                  | ⏳ A1.e, A3.d | B2         | Tuesday, Oct. 6 — 7:00 PM  |        |
| A3.g   | **Preserve MD evidence.** Keep input files, configs, topology/system files, logs, relevant trajectories or trajectory summaries, analysis scripts, tables, and generated metrics.                                                  | 🔴 critically important | ⏳ A3.c–A3.e  | A4, B2     | Tuesday, Oct. 6 — 7:00 PM  |        |
| A3.t   | **Tail: commit GPU computational results.** Commit required structure and MD evidence so the Bio team can independently check the agent's conclusions.                                                                             | 🔴 critically important | ⏳ A3.a–A3.g  | B1, B2     | Tuesday, Oct. 6 — 8:00 PM  |        |




### A4 — Run coordination, compute tracking, and evidence packaging


| #      | Subtask                                                                                                                                                                                            | Priority                | Depends on     | Feeds    | Deadline                     | Owner    |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | -------------- | -------- | ---------------------------- | -------- |
| **A4** | **Run coordination and evidence packaging** (parent)                                                                                                                                               | 🔴 critically important | ⏳ A1–A3        | B1, B2   | Wednesday, Oct. 7 — 3:00 PM  | Devanshu |
| A4.a   | **Execution tracker.** Maintain a table of every major GPU run: stage, model/agent configuration, GPU/partition, start/end time, wall-clock usage, status, and output location.                    | 🔴 critically important | ⏳ A1           | A4.b, B2 | Wednesday, Oct. 7 — 10:00 AM |          |
| A4.b   | **Compute/resource tracking.** Record actual resource usage and shortened computations. Distinguish HPC maximum wall time from runtime actually allocated or used.                                 | 🔴 critically important | ⏳ A1.e, A3     | B2       | Wednesday, Oct. 7 — 10:00 AM |          |
| A4.c   | **Failure/deviation tracking.** Record infrastructure and scientific execution failures, evidence file, retry/fix, and final outcome.                                                              | normal                  | ⏳ A1.g, A2, A3 | B2       | Wednesday, Oct. 7 — 11:00 AM |          |
| A4.d   | **Evidence manifest.** Build an index mapping each major computational claim or metric to the exact file that produced it, including structures, MD outputs, scripts, logs, and result tables.     | 🔴 critically important | ⏳ A2, A3       | B1, B2   | Wednesday, Oct. 7 — 12:00 PM |          |
| A4.e   | **Reproducibility check.** Confirm software versions, parameters, seeds/configs, hardware information, commands, and output paths are recorded sufficiently to understand and repeat the workflow. | 🔴 critically important | ⏳ A1–A3        | B2       | Wednesday, Oct. 7 — 1:00 PM  |          |
| A4.f   | **Package results for scientific review.** Organize successful, partial, and failed results so B1/B2 can score the agent without searching unrelated files.                                        | 🔴 critically important | ⏳ A4.a–A4.e    | B1, B2   | Wednesday, Oct. 7 — 2:00 PM  |          |
| A4.t   | **Tail: final computational handoff.** Commit the evidence manifest, execution tracker, failure/deviation record, and organized computational outputs.                                             | 🔴 critically important | ⏳ A4.a–A4.f    | B1, B2   | Wednesday, Oct. 7 — 3:00 PM  |          |


---



## Bio-focused subtasks



### B1 — Scientific questions, biological success criteria, and scoring framework


| #      | Subtask                                                                                                                                                                             | Priority                | Depends on                     | Feeds                 | Deadline                  | Owner |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ------------------------------ | --------------------- | ------------------------- | ----- |
| **B1** | **Scientific questions and biological scoring framework** (parent)                                                                                                                  | 🔴 critically important | ⏳ HW3 questions; A2/A3 outputs | B2                    | Tuesday, Oct. 6 — 8:00 PM |       |
| B1.a   | **Collect candidate scientific questions.** Review HW3 questions plus additional group questions. Remove duplicates and combine questions addressing the same biological claim.     | 🔴 critically important | 🟢 previous work               | B1.b                  | Sunday, Oct. 4 — 5:00 PM  |       |
| B1.b   | **Finalize the scientific question list.** Refine questions so they are biologically meaningful and evaluable using expected computational outputs.                                 | 🔴 critically important | ⏳ B1.a                         | B1.c, B2              | Sunday, Oct. 4 — 8:00 PM  |       |
| B1.c   | **Define biological evidence required per question.** Specify structural, sequence, stability, MD, or other biological evidence that would support or reject each scientific claim. | 🔴 critically important | ⏳ B1.b                         | B1.d, B2              | Monday, Oct. 5 — 12:00 PM |       |
| B1.d   | **Create HW4 scoring criteria.** Define how evidence will be judged as supported, partially supported/incomplete, unsupported/hallucinated, or failed where applicable.             | 🔴 critically important | ⏳ B1.b, B1.c                   | B2                    | Monday, Oct. 5 — 5:00 PM  |       |
| B1.e   | **Prepare scientific analysis framework.** Set up the question/evidence/interpretation structure B2 will use to evaluate actual computational results.                              | normal                  | ⏳ B1.b–B1.d                    | B2                    | Monday, Oct. 5 — 7:00 PM  |       |
| B1.f   | **Preliminary biological evidence mapping.** As results arrive, map each question to available evidence and identify missing biological evidence early enough for a possible rerun. | 🔴 critically important | ⏳ A2, A3, B1.c                 | B2; possible A3 rerun | Tuesday, Oct. 6 — 7:00 PM |       |
| B1.t   | **Tail: commit scientific questions and scoring framework.** Commit final questions, biological evidence criteria, scoring rules, and analysis framework.                           | 🔴 critically important | ⏳ B1.a–B1.f                    | B2                    | Tuesday, Oct. 6 — 8:00 PM |       |




### B2 — Biological validation, scientific adjudication, and final analysis


| #      | Subtask                                                                                                                                                                                                                       | Priority                | Depends on         | Feeds                   | Deadline                     | Owner |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ------------------ | ----------------------- | ---------------------------- | --Joy- |
| **B2** | **Biological validation and final scientific analysis** (parent)                                                                                                                                                              | 🔴 critically important | ⏳ A3, A4, B1       | Final HW4B submission   | Wednesday, Oct. 7 — 10:00 PM |       |
| B2.a   | **Biological evidence audit.** Inspect computational evidence for each scientific question and confirm that the files and metrics support the biological interpretation.                                                      | 🔴 critically important | ⏳ A3, A4.d, B1     | B2.b–B2.f               | Wednesday, Oct. 7 — 4:00 PM  |       |
| B2.b   | **Answer each scientific question.** Determine whether each question is supported, partially answered, unsupported, or could not be answered. Explain the biological evidence behind each decision.                           | 🔴 critically important | ⏳ B1, B2.a         | B2.c, B2.d              | Wednesday, Oct. 7 — 5:00 PM  |       |
| B2.c   | **Complete the new scoring table.** Apply B1 criteria consistently to actual agentic AI/GPU results. Every score must correspond to evidence or a documented failure.                                                         | 🔴 critically important | ⏳ B1.d, B2.a, B2.b | final analysis          | Wednesday, Oct. 7 — 6:00 PM  |       |
| B2.d   | **Write scientific results interpretation.** Explain what structural and MD results mean in relation to biological questions without making conclusions beyond available evidence.                                            | 🔴 critically important | ⏳ B2.a–B2.c        | B2.e                    | Wednesday, Oct. 7 — 7:00 PM  |       |
| B2.e   | **Write the short scientific discussion.** Explain what the agent reproduced, what it could not reproduce, what results suggest biologically, and what remains uncertain.                                                     | 🔴 critically important | ⏳ B2.b–B2.d        | final analysis          | Wednesday, Oct. 7 — 8:00 PM  |       |
| B2.f   | **Biological limitations and scalability review.** Explain how fewer interpolated states and/or shortened MD affect biological conclusions. Distinguish demonstrated findings from conclusions requiring the full experiment. | normal                  | ⏳ A3.f, B2.d       | final analysis          | Wednesday, Oct. 7 — 8:30 PM  |       |
| B2.g   | **Final scientific fact/evidence check.** Check the completed analysis for unsupported biological claims, inconsistent interpretations, missing evidence references, or conclusions stronger than the data allow.             | 🔴 critically important | ⏳ B2.a–B2.f        | B2.t                    | Wednesday, Oct. 7 — 9:30 PM  |       |
| B2.t   | **Tail: final scientific handoff.** Finalize the Bio/scientific portion of `Analysis_of_AI_results.md` and confirm the scoring table, questions, answers, discussion, and limitations are complete.                           | 🔴 critically important | ⏳ B2.a–B2.g        | final GitHub submission | Wednesday, Oct. 7 — 10:00 PM |       |


---



## Final integration and submission


| #   | Task                                                                                                                              | Depends on   | Deadline                         | Owner |
| --- | --------------------------------------------------------------------------------------------------------------------------------- | ------------ | -------------------------------- | ----- |
| F1  | Merge verified computational results from A1–A4 with biological/scientific evaluation from B1–B2.                                 | A1–A4, B1–B2 | Wednesday, Oct. 7 — 10:30 PM     |       |
| F2  | Complete the new `Analysis_of_AI_results.md` and preserve the renamed HW3 analysis separately.                                    | F1           | Wednesday, Oct. 7 — 11:00 PM     |       |
| F3  | Check quantitative claims, supporting evidence, reduced simulation/state disclosures, GitHub paths, tables, and supporting files. | F2           | Wednesday, Oct. 7 — 11:30 PM     |       |
| F4  | **Final GitHub submission.**                                                                                                      | F3           | **Wednesday, Oct. 7 — 11:59 PM** |       |


