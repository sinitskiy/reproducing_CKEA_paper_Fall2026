# Subtasks for Week 4 --- HW4A → GPU Agentic AI Runs → Scientific Analysis

## Goal

Build directly on the HW3 `AGENTS.md` and agentic AI work. For HW4, the
main goal is to move from testing whether the agent could perform the
computational workflow to actually running the workflow on GPUs and
taking it as far as possible toward answering the scientific questions.

Because of computational limits, it is acceptable to use 2--3
interpolated states instead of all 6 and to run MD simulations
approximately 5--10× shorter than the full protocol when necessary. Any
reduced computation must be clearly documented, and the workflow should
remain scalable to the full computation when additional GPU resources
are available.

The final HW4 deliverable will be a new `Analysis_of_AI_results.md`
containing the finalized scientific questions, GPU-generated results, a
new scoring table, evidence-based scientific answers, limitations, and a
short discussion.

------------------------------------------------------------------------

# AI-Focused Subtasks

## A1 --- GPU/HPC capability verification and execution setup

Owns the infrastructure validation. Before longer agentic runs begin,
establish exactly what GPU resources and software are usable and
demonstrate that the agent can successfully trigger and consume a real
GPU computation.

  ----------------------------------------------------------------------------------------------------
  \#         Subtask                Priority     Depends on       Feeds       Deadline      Owner
  ---------- ---------------------- ------------ ---------------- ----------- ------------- ----------
  **A1**     **GPU/HPC capability   🔴           HW3              A2, A3, A4  Sunday,       
             and execution setup    critically   infrastructure               Oct. 4 ---    
             (parent)**             important    findings                     8:00 PM       

  A1.a       **Confirm usable GPU   🔴           None             A1.b, A1.c, Sunday,       
             resources.** Identify  critically                    A4          Oct. 4 ---    
             the HPC                important                                 12:00 PM      
             partition/queue that                                                           
             can actually be used                                                           
             for the assignment.                                                            
             Record GPU type,                                                               
             maximum wall time, job                                                         
             limits, and relevant                                                           
             scheduler/resource                                                             
             requirements. Do not                                                           
             assume that a visible                                                          
             partition is                                                                   
             authorized without                                                             
             verification.                                                                  

  A1.b       **Verify GPU           🔴           A1.a             A2, A3      Sunday,       
             software.** Test the   critically                                Oct. 4 ---    
             structure-prediction   important                                 3:00 PM       
             and MD tools required                                                          
             by the final                                                                   
             `AGENTS.md` on the                                                             
             actual GPU                                                                     
             environment. Record                                                            
             versions and verify                                                            
             that GPU acceleration                                                          
             is actually being used                                                         
             rather than CPU                                                                
             fallback.                                                                      

  A1.c       **Agent-to-GPU smoke   🔴           A1.a, A1.b       A2, A3      Sunday,       
             test.** Verify that    critically                                Oct. 4 ---    
             the agentic AI can     important                                 5:00 PM       
             create the required                                                            
             script/input, launch                                                           
             or submit a GPU                                                                
             computation, obtain                                                            
             its output, read that                                                          
             output, and continue                                                           
             reasoning from the                                                             
             result.                                                                        

  A1.d       **GPU runbook.**       normal       A1.a--A1.c       A2, A3, A4  Sunday,       
             Document environment                                             Oct. 4 ---    
             activation,                                                      7:00 PM       
             scheduler/job                                                                  
             submission, resource                                                           
             request, output paths,                                                         
             logging, timeout                                                               
             handling,                                                                      
             checkpoint/restart                                                             
             procedure, and                                                                 
             cleanup.                                                                       

  A1.e       **Benchmark and        🔴           A1.b             A3, B2      Sunday,       
             resource record.** Run critically                                Oct. 4 ---    
             a small representative important                                 8:00 PM       
             GPU workload. Record                                                           
             wall-clock runtime,                                                            
             GPU/resource usage,                                                            
             workload size, and                                                             
             completion status so                                                           
             later scalability                                                              
             claims have measured                                                           
             evidence.                                                                      

  A1.f       **Takeda GPU           normal       A1.a--A1.d       A2, A4      Monday,       
             instructions.**                                                  Oct. 5 ---    
             Obtain/review the                                                12:00 PM      
             Takeda group's updated                                                         
             procedure for running                                                          
             agentic AI with GPU                                                            
             computations. Compare                                                          
             it against the working                                                         
             HPC procedure and                                                              
             record relevant                                                                
             additions or                                                                   
             contradictions. Do not                                                         
             block the initial GPU                                                          
             test while waiting for                                                         
             it.                                                                            

  A1.g       **Infrastructure       normal       Runs             A4, B2      Continuous;   
             failure log.** Record               continuously                 final update  
             GPU errors, scheduler                                            Wednesday,    
             failures, missing                                                Oct. 7 ---    
             software, unavailable                                            8:00 PM       
             resources, timeouts,                                                           
             and attempted fixes.                                                           
             Preserve exact error                                                           
             messages and logs.                                                             
             Failed computation                                                             
             must not be replaced                                                           
             with an estimated                                                              
             result.                                                                        

  A1.t       **Tail: complete an    🔴           A1.a--A1.g       A2/A3       Sunday,       
             end-to-end GPU test.** critically                    execution   Oct. 4 ---    
             Agent instruction →    important                                 9:00 PM       
             executable                                                                     
             input/script → GPU                                                             
             computation → output                                                           
             file → agent reads                                                             
             output. Commit the                                                             
             test evidence.                                                                 
  ----------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## A2 --- Agentic workflow, starting structures, and interpolated states

Owns the beginning of the actual computational workflow. Use the final
HW3 `AGENTS.md` rather than creating an unrelated new workflow, and
preserve the evidence generated by the agent.

  ----------------------------------------------------------------------------------------------
  \#         Subtask             Priority     Depends on   Feeds        Deadline      Owner
  ---------- ------------------- ------------ ------------ ------------ ------------- ----------
  **A2**     **Agentic workflow  🔴           A1 GPU setup A3, A4, B1,  Monday,       
             and                 critically                B2           Oct. 5 ---    
             structural-state    important                              7:00 PM       
             generation                                                               
             (parent)**                                                               

  A2.a       **Lock the          🔴           A1           A2.b--A2.f   Monday,       
             execution           critically                             Oct. 5 ---    
             workflow.** Review  important                              10:00 AM      
             the final HW3                                                            
             `AGENTS.md` and                                                          
             identify the exact                                                       
             computational                                                            
             sequence to execute                                                      
             for HW4. Any change                                                      
             required by the GPU                                                      
             environment must be                                                      
             recorded rather                                                          
             than silently                                                            
             modifying the                                                            
             experiment.                                                              

  A2.b       **Prepare           🔴           A2.a         A2.c, A3     Monday,       
             endpoint/starting   critically                             Oct. 5 ---    
             structures.**       important                              12:00 PM      
             Obtain and                                                               
             preprocess the                                                           
             required structures                                                      
             according to the                                                         
             workflow. Preserve                                                       
             identifiers,                                                             
             original files,                                                          
             preprocessing                                                            
             scripts,                                                                 
             parameters, and                                                          
             resulting                                                                
             structures.                                                              

  A2.c       **Generate          🔴           A2.b         A2.d, A3     Monday,       
             interpolated        critically                             Oct. 5 ---    
             states.** Execute   important                              3:00 PM       
             the agentic                                                              
             procedure for                                                            
             generating                                                               
             intermediate                                                             
             states. If all 6                                                         
             states are                                                               
             computationally                                                          
             impractical,                                                             
             generate 2--3                                                            
             representative                                                           
             states as permitted                                                      
             for HW4. Clearly                                                         
             record which states                                                      
             were generated and                                                       
             why.                                                                     

  A2.d       **Initial           🔴           A2.c         A3           Monday,       
             structural          critically                             Oct. 5 ---    
             checks.** Verify    important                              5:00 PM       
             that generated                                                           
             structures are                                                           
             readable, complete                                                       
             enough for                                                               
             downstream                                                               
             processing, and                                                          
             suitable for the                                                         
             next computational                                                       
             stage. Record                                                            
             rejected/failed                                                          
             structures rather                                                        
             than silently                                                            
             removing them.                                                           

  A2.e       **Preserve agent    🔴           A2.a--A2.d   A4, B2       Continuous;   
             evidence.** Retain  critically                             final update  
             scripts, commands,  important                              Monday,       
             configs, seeds,                                            Oct. 5 ---    
             stdout/stderr,                                             6:00 PM       
             generated                                                                
             structures,                                                              
             intermediate files,                                                      
             and agent-generated                                                      
             conclusions.                                                             

  A2.f       **Document reduced  normal       A2.c         A4, B2       Monday,       
             scope.** If 2--3                                           Oct. 5 ---    
             states are used                                            6:00 PM       
             instead of 6,                                                            
             document exactly                                                         
             what was reduced.                                                        
             Do not claim that                                                        
             the reduced run is                                                       
             equivalent to                                                            
             having executed all                                                      
             six states.                                                              

  A2.t       **Tail: commit      🔴           A2.a--A2.f   A3, B2       Monday,       
             structural-stage    critically                             Oct. 5 ---    
             results.** Commit   important                              7:00 PM       
             the usable starting                                                      
             structures,                                                              
             generated states,                                                        
             scripts, logs,                                                           
             configs, and other                                                       
             intermediate                                                             
             evidence required                                                        
             for A3 to continue                                                       
             the GPU workflow.                                                        
  ----------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## A3 --- GPU structure evaluation and MD simulations

Owns the compute-heavy scientific stage. Execute the evaluation and MD
procedures rather than merely describing what could be run.

  -----------------------------------------------------------------------------------------------------------------
  \#         Subtask                                  Priority     Depends on   Feeds      Deadline      Owner
  ---------- ---------------------------------------- ------------ ------------ ---------- ------------- ----------
  **A3**     **GPU evaluation and MD simulations      🔴           A1, A2       A4, B1, B2 Tuesday,      
             (parent)**                               critically                           Oct. 6 ---    
                                                      important                            8:00 PM       

  A3.a       **Run structure prediction/evaluation.** 🔴           A1.b, A2.t   A3.b, B1   Tuesday,      
             Apply the verified GPU-capable structure critically                           Oct. 6 ---    
             method to the selected generated states  important                            10:00 AM      
             according to `AGENTS.md`. Preserve                                                          
             predicted structures, confidence                                                            
             outputs, scripts, logs, and raw results.                                                    

  A3.b       **Select structures for MD using defined 🔴           A3.a         A3.c       Tuesday,      
             criteria.** Record which structures      critically                           Oct. 6 ---    
             proceed to MD and why. Do not choose     important                            11:00 AM      
             structures solely because they produce                                                      
             the most favorable result.                                                                  

  A3.c       **Prepare MD systems.** Perform the      🔴           A3.b         A3.d       Tuesday,      
             required system                          critically                           Oct. 6 ---    
             preparation/minimization/equilibration   important                            1:00 PM       
             steps. Record force field,                                                                  
             solvent/system setup, parameters, seeds,                                                    
             and preparation outputs.                                                                    

  A3.d       **Execute GPU MD.** Run the selected     🔴           A3.c         A3.e, B1   Tuesday,      
             structures using GPU acceleration. If    critically                           Oct. 6 ---    
             the full simulation is computationally   important                            5:00 PM       
             impractical, use a simulation                                                               
             approximately 5--10× shorter as                                                             
             permitted for HW4. Record the actual                                                        
             simulation length rather than the                                                           
             intended full length.                                                                       

  A3.e       **Extract quantitative results.**        🔴           A3.d         B1, B2     Tuesday,      
             Calculate the required                   critically                           Oct. 6 ---    
             stability/structural measurements and    important                            6:00 PM       
             other metrics defined by the workflow.                                                      
             Every reported number must trace back to                                                    
             an output file or analysis script.                                                          

  A3.f       **Scalability record.** Using the actual normal       A1.e, A3.d   B2         Tuesday,      
             benchmark and run information, document                                       Oct. 6 ---    
             how the reduced workflow could scale to                                       7:00 PM       
             all states/full MD when additional GPU                                                      
             resources are available. Clearly                                                            
             separate measured runtime from                                                              
             projections.                                                                                

  A3.g       **Preserve MD evidence.** Keep relevant  🔴           A3.c--A3.e   A4, B2     Continuous;   
             input files, configs, topology/system    critically                           final update  
             files, logs, trajectories or required    important                            Tuesday,      
             trajectory summaries, analysis scripts,                                       Oct. 6 ---    
             tables, and generated metrics.                                                7:00 PM       

  A3.t       **Tail: commit GPU computational         🔴           A3.a--A3.g   B1, B2     Tuesday,      
             results.** Commit all required structure critically                           Oct. 6 ---    
             and MD evidence so the bio/scientific    important                            8:00 PM       
             team can independently check the agent's                                                    
             conclusions.                                                                                
  -----------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## A4 --- Run coordination, compute tracking, and evidence packaging

Owns execution discipline across A1--A3. Make sure the computational
work remains reproducible and that B1/B2 receive a clean evidence
package rather than unsupported claims.

  ----------------------------------------------------------------------------------------------
  \#         Subtask               Priority     Depends on   Feeds      Deadline      Owner
  ---------- --------------------- ------------ ------------ ---------- ------------- ----------
  **A4**     **Run coordination    🔴           A1--A3       B1, B2     Wednesday,    
             and evidence          critically                           Oct. 7 ---    
             packaging (parent)**  important                            3:00 PM       

  A4.a       **Execution           🔴           A1           A4.b, B2   Continuous;   
             tracker.** Maintain a critically                           final update  
             table of every major  important                            Wednesday,    
             GPU run: stage,                                            Oct. 7 ---    
             model/agent                                                10:00 AM      
             configuration,                                                           
             GPU/partition,                                                           
             start/end time,                                                          
             wall-clock usage,                                                        
             status, and output                                                       
             location.                                                                

  A4.b       **Compute/resource    🔴           A1.e, A3     B2         Wednesday,    
             tracking.** Record    critically                           Oct. 7 ---    
             actual resource usage important                            10:00 AM      
             and shortened                                                            
             computations.                                                            
             Distinguish HPC                                                          
             maximum wall time                                                        
             from the runtime                                                         
             actually                                                                 
             allocated/used by the                                                    
             experiment.                                                              

  A4.c       **Failure/deviation   normal       A1.g, A2, A3 B2         Wednesday,    
             tracking.** Combine                                        Oct. 7 ---    
             infrastructure and                                         11:00 AM      
             scientific execution                                                     
             failures into a clear                                                    
             record. Note what                                                        
             failed, evidence                                                         
             file, retry/fix, and                                                     
             final outcome.                                                           

  A4.d       **Evidence            🔴           A2, A3       B1, B2     Wednesday,    
             manifest.** Build one critically                           Oct. 7 ---    
             index mapping each    important                            12:00 PM      
             major computational                                                      
             claim/metric to the                                                      
             exact file that                                                          
             produced it. Include                                                     
             structure files, MD                                                      
             outputs, scripts,                                                        
             logs, and result                                                         
             tables.                                                                  

  A4.e       **Reproducibility     🔴           A1--A3       B2         Wednesday,    
             check.** Confirm      critically                           Oct. 7 ---    
             software versions,    important                            1:00 PM       
             important parameters,                                                    
             seeds/configs,                                                           
             hardware information,                                                    
             commands, and output                                                     
             paths are recorded                                                       
             sufficiently for                                                         
             another group member                                                     
             to understand/repeat                                                     
             the workflow.                                                            

  A4.f       **Package results for 🔴           A4.a--A4.e   B1, B2     Wednesday,    
             scientific review.**  critically                           Oct. 7 ---    
             Organize successful,  important                            2:00 PM       
             partial, and failed                                                      
             results so B1/B2 can                                                     
             score the agent                                                          
             without searching                                                        
             through unrelated                                                        
             files.                                                                   

  A4.t       **Tail: final         🔴           A4.a--A4.f   B1, B2     Wednesday,    
             computational         critically                           Oct. 7 ---    
             handoff.** Commit the important                            3:00 PM       
             final evidence                                                           
             manifest, execution                                                      
             tracker,                                                                 
             failure/deviation                                                        
             record, and organized                                                    
             computational                                                            
             outputs.                                                                 
  ----------------------------------------------------------------------------------------------

------------------------------------------------------------------------

# Bio-Focused Subtasks

## B1 --- Scientific questions, biological success criteria, and scoring framework

Owns the biological/scientific question set and evaluation criteria. B1
defines what the computational results must demonstrate biologically
before the final adjudication.

  --------------------------------------------------------------------------------------------------------
  \#         Subtask                            Priority     Depends on   Feeds      Deadline   Owner
  ---------- ---------------------------------- ------------ ------------ ---------- ---------- ----------
  **B1**     **Scientific questions and         🔴           HW3          B2         Tuesday,   
             biological scoring framework       critically   questions;              Oct. 6 --- 
             (parent)**                         important    A2/A3                   8:00 PM    
                                                             outputs                            

  B1.a       **Collect candidate scientific     🔴           Previous     B1.b       Sunday,    
             questions.** Review the HW3        critically   work                    Oct. 4 --- 
             scientific questions plus          important                            5:00 PM    
             additional questions developed by                                                  
             the group. Remove duplicates and                                                   
             combine questions addressing the                                                   
             same biological claim.                                                             

  B1.b       **Finalize the scientific question 🔴           B1.a         B1.c, B2   Sunday,    
             list.** Refine the questions so    critically                           Oct. 4 --- 
             they are biologically meaningful   important                            8:00 PM    
             and can be evaluated using the                                                     
             outputs expected from the                                                          
             computational workflow.                                                            

  B1.c       **Define biological evidence       🔴           B1.b         B1.d, B2   Monday,    
             required per question.** Specify   critically                           Oct. 5 --- 
             what structural, sequence,         important                            12:00 PM   
             stability, MD, or other biological                                                 
             evidence would support or reject                                                   
             each scientific claim.                                                             

  B1.d       **Create the HW4 scoring           🔴           B1.b, B1.c   B2         Monday,    
             criteria.** Define how actual      critically                           Oct. 5 --- 
             evidence will be judged as         important                            5:00 PM    
             supported, partially                                                               
             supported/incomplete,                                                              
             unsupported/hallucinated, or                                                       
             failed where applicable.                                                           

  B1.e       **Prepare the scientific analysis  normal       B1.b--B1.d   B2         Monday,    
             framework.** Set up the                                                 Oct. 5 --- 
             question/evidence/interpretation                                        7:00 PM    
             structure that B2 will use when                                                    
             evaluating the actual                                                              
             computational results.                                                             

  B1.f       **Preliminary biological evidence  🔴           A2, A3, B1.c B2;        Tuesday,   
             mapping.** As computational        critically                possible   Oct. 6 --- 
             results arrive, map each question  important                 A3 rerun   7:00 PM    
             to available evidence and identify                                                 
             missing biological evidence early                                                  
             enough for a possible rerun.                                                       

  B1.t       **Tail: commit scientific          🔴           B1.a--B1.f   B2         Tuesday,   
             questions and scoring framework.** critically                           Oct. 6 --- 
             Commit the final question list,    important                            8:00 PM    
             biological evidence criteria,                                                      
             scoring rules, and analysis                                                        
             framework.                                                                         
  --------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## B2 --- Biological validation, scientific adjudication, and final analysis

Owns the biological interpretation of the computational results. Inspect
the evidence, determine which scientific questions were actually
answered, and provide the biological/scientific content for the new
`Analysis_of_AI_results.md`.

  -------------------------------------------------------------------------------------------------------
  \#         Subtask                       Priority     Depends on   Feeds        Deadline     Owner
  ---------- ----------------------------- ------------ ------------ ------------ ------------ ----------
  **B2**     **Biological validation and   🔴           A3, A4, B1   Final HW4B   Wednesday,   
             final scientific analysis     critically                submission   Oct. 7 ---   
             (parent)**                    important                              10:00 PM     

  B2.a       **Biological evidence         🔴           A3, A4.d, B1 B2.b--B2.f   Wednesday,   
             audit.** Inspect the          critically                             Oct. 7 ---   
             computational evidence        important                              4:00 PM      
             relevant to each scientific                                                       
             question. Confirm that the                                                        
             files/metrics being used                                                          
             actually support the                                                              
             biological interpretation                                                         
             being made.                                                                       

  B2.b       **Answer each scientific      🔴           B1, B2.a     B2.c, B2.d   Wednesday,   
             question.** Use the generated critically                             Oct. 7 ---   
             evidence to determine whether important                              5:00 PM      
             each question is supported,                                                       
             partially answered,                                                               
             unsupported, or could not be                                                      
             answered. Explain the                                                             
             biological evidence behind                                                        
             each decision.                                                                    

  B2.c       **Complete the new scoring    🔴           B1.d, B2.a,  Final        Wednesday,   
             table.** Apply the B1 scoring critically   B2.b         analysis     Oct. 7 ---   
             criteria consistently to the  important                              6:00 PM      
             actual agentic AI/GPU                                                             
             results. Every score must                                                         
             correspond to evidence or a                                                       
             documented failure.                                                               

  B2.d       **Write the scientific        🔴           B2.a--B2.c   B2.e         Wednesday,   
             results interpretation.**     critically                             Oct. 7 ---   
             Explain what the structural   important                              7:00 PM      
             and MD results mean in                                                            
             relation to the biological                                                        
             questions without making                                                          
             conclusions beyond the                                                            
             available evidence.                                                               

  B2.e       **Write the short scientific  🔴           B2.b--B2.d   Final        Wednesday,   
             discussion.** Explain what    critically                analysis     Oct. 7 ---   
             the agent successfully        important                              8:00 PM      
             reproduced, what it could not                                                     
             reproduce, what the results                                                       
             suggest biologically, and                                                         
             what remains uncertain.                                                           

  B2.f       **Biological limitations and  normal       A3.f, B2.d   Final        Wednesday,   
             scalability review.** Explain                           analysis     Oct. 7 ---   
             how using fewer interpolated                                         8:30 PM      
             states and/or shortened MD                                                        
             affects the strength of the                                                       
             biological conclusions.                                                           
             Distinguish demonstrated                                                          
             findings from conclusions                                                         
             requiring the full                                                                
             experiment.                                                                       

  B2.g       **Final scientific            🔴           B2.a--B2.f   B2.t         Wednesday,   
             fact/evidence check.** Review critically                             Oct. 7 ---   
             the completed analysis for    important                              9:30 PM      
             unsupported biological                                                            
             claims, inconsistent                                                              
             interpretations, missing                                                          
             evidence references, or                                                           
             conclusions stronger than the                                                     
             generated data allow.                                                             

  B2.t       **Tail: final scientific      🔴           B2.a--B2.g   Final GitHub Wednesday,   
             handoff.** Finalize the       critically                submission   Oct. 7 ---   
             biological/scientific portion important                              10:00 PM     
             of the new                                                                        
             `Analysis_of_AI_results.md`                                                       
             and confirm the scoring                                                           
             table, questions, answers,                                                        
             discussion, and limitations                                                       
             are complete.                                                                     
  -------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

# Final Integration and Submission

After A1--A4 and B1--B2 are complete:

-   Merge the verified computational results from the AI team with the
    biological/scientific evaluation from the Bio team.
-   Complete the new `Analysis_of_AI_results.md`.
-   Preserve the renamed HW3 analysis separately.
-   Check that important quantitative claims have supporting evidence.
-   Check that reduced simulations/states are clearly disclosed.
-   Check GitHub paths, files, tables, and supporting evidence.
-   Complete the final GitHub submission by **Wednesday, October 7 at
    11:59 PM**.

## Shared execution rules

1.  A1--A4 are AI-focused tasks; B1--B2 are Bio-focused tasks.
2.  GPU-dependent results must come from actual GPU computations.
3.  Do not report a planned computation as successfully executed.
4.  Preserve scripts, configs, parameters, seeds, logs, structures,
    relevant trajectories, intermediate files, and final outputs.
5.  Every important quantitative claim must be traceable to evidence.
6.  Failed computations must be documented rather than replaced with
    estimated results.
7.  If computational constraints require 2--3 states instead of 6 or
    shorter MD simulations, clearly state what was actually executed.
8.  Reduced runs must not be described as equivalent to completing the
    full experiment.
9.  Measured GPU/runtime results must be distinguished from projected
    scalability.
10. The new HW4 `Analysis_of_AI_results.md` must remain separate from
    the renamed HW3 analysis.
