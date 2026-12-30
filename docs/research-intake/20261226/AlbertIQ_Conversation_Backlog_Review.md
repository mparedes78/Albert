# AlbertIQ | Notes from this conversation

**26 December 2026 · For later review**

This document records ideas, challenges and agreements from this chat. It does not establish project status, priorities or backlog entries.

## 1. The central question

Can a human-directed organization of artificial intelligences improve how it cooperates and preserve what it learns as its members, engines and infrastructure change?

## 2. How the vision changed

The original reference was the Enterprise computer. A person could express an incomplete intention, ask the computer to theorize, refine the request through dialogue, inspect the proposed action and remain in control. Voice was the preferred entry point. A modern terminal, text commands, traditional input and task-specific visual interfaces remain useful alternatives.

The discussion moved from a personal assistant to a distributed cognitive operating system and then to a broader question about how intelligences organize work. This distinction determines what belongs in the project's foundations.

| Level | Meaning for AlbertIQ | What may change |
|---|---|---|
| Proposed paradigm | Human-directed cooperation, continuity, learning and accountability | Principles may be revised when evidence exposes limits. |
| Reference architecture | Roles, capabilities, work records and cooperation among autonomous nodes, provisionally called the Cognitive Fabric | Components, boundaries, protocols and topology |
| Product or module | The Computer experience, a personal scheduler, or a future Albert OS | Interface, deployment and product scope |
| Implementation | Current runtime, drivers, models and hardware | Any technology that can be replaced while meeting the relevant acceptance conditions |

The comparison with Domain-Driven Design was an analogy about organizing existing ideas into a useful approach. Novelty remains an open research question. The team may produce a useful synthesis even if it discovers no new paradigm.

### Working vocabulary

A human owns the goal, constraints, permissions and acceptance criteria. The organization keeps the objective, evidence and outstanding obligations. An agent temporarily assumes a role. A reasoning engine supplies a capability. A node provides an execution environment. Devices can supply resources without becoming agents.

Researcher, architect, challenger, developer, reviewer and scientific validator describe responsibilities. One participant can cover several. Independent review requires access to evidence and the ability to disagree. Six agents using the same assumptions can repeat the same error.

## 3. Architecture and execution

- Preserve goals, memory, constraints and evidence independently of a specific LLM. Language models may interpret human requests, plan or analyze. Deterministic logic, symbolic reasoning, mathematical solvers and probabilistic engines may serve other tasks. A shared API alone cannot ensure equivalent meaning.
- Keep the design modular. Requiring every capability to run as a plugin could introduce unnecessary complexity. Compare direct calls, internal interfaces, dynamic plugins, IPC and remote execution at different task sizes. Measure latency percentiles, throughput, memory, CPU and energy.
- Explore selecting implementations according to latency, energy, memory, communication cost and risk. Count monitoring, migration and optimization overhead. Repeated compatible operations might eventually be combined if evidence supports it.
- Treat heterogeneous nodes as autonomous contributors. Responsibilities should survive disconnection. Hierarchical or hybrid coordination is a hypothesis for scaling. Success with a few nodes cannot establish feasibility at a million.
- Compare paid reasoning models, local execution and possible future hardware such as DGX Spark by the questions they let us answer. Defer hardware purchases until a measured limitation justifies them.

## 4. Communication and collective learning

Human language is useful for interaction and explanation. Agents may exchange typed commands, evidence, constraints, uncertainty or specialized signals. Devices can use existing interfaces. Internal decisions must remain auditable.

Compare designed protocols, emergent communication and a hybrid approach. A small experiment could give two agents partial information, a shared task and a limited channel. Test a third unfamiliar agent, changed tasks and evolving meanings. Measure accuracy, semantic loss, bandwidth, training cost, latency and onboarding effort. Direct exchange of latent representations may fail across incompatible models.

Human communication suggests lessons about specialization, translation, ambiguity, misinformation and lost context. Preserve provenance, distinguish evidence from speculation, verify understanding and allow corrections. Evaluate individual ability, communication and collective performance separately. Improvement in one does not guarantee improvement in the others.

## 5. A possible scientific contribution

**The replacement question.** If every agent, reasoning engine, protocol and machine changes over time, what must persist for the organization to remain recognizably the same? Candidate invariants include the authorized objective, commitments, completed effects, unresolved dissent, evidence lineage and the ability to correct mistaken conclusions. Exact reproduction of an earlier model's behavior is neither assumed nor required.

A proposed comparison would vary the handover between a summary, checklist and structured record. Check whether a successor recovers the evidence, respects the original limits, preserves dissent and avoids repeating completed work. Include total cost and the ability to revise obsolete conclusions.

### Prior work already raised in conversation

These are reading leads from the earlier exploratory search. A systematic review and replication remain outstanding. Compare actual methods before claiming a research gap.

| Work | What to check before proposing new work |
|---|---|
| [MOISE+](https://www.emse.fr/~boissier/enseignement/maop19-winter/pdf/Hubner-sbia2002.pdf) | Organizational roles, obligations and missions |
| [Learning to Communicate with Strangers](https://kclpure.kcl.ac.uk/ws/portalfiles/portal/218901171/Learning_to_Communicate_with_Strangers_Camera_Ready_.pdf) | Communication with unfamiliar partners |
| [LEGOMem](https://arxiv.org/abs/2510.04851) and [Multi-Agent Transactive Memory](https://arxiv.org/abs/2606.19911) | Reuse of procedural knowledge across agents |
| [Self-Organizing Agent Teams](https://arxiv.org/abs/2609.22682) | Learned collaboration strategies and comparisons under equal compute |
| [HSC-Bench](https://arxiv.org/abs/2610.36523) | Recovery of evidence and continuation of inherited work |
| [TRACE](https://arxiv.org/abs/2609.33517) | Validity of previously learned information |
| [RELIC](https://www.hongyidu.ai/relic/paper/Relic_Preprint.pdf) | Organizational procedures retained and revised across membership changes |

## 6. Applying AlbertIQ to its own development

We called this *albertear*. The human sets goals and priorities. Artificial participants can research, propose, challenge, implement and review. Tools run tests. The project retains evidence, decisions and failures. Compare one agent performing six roles against separate review, partial specialization, one agent per role and adaptive assignment. Count corrected mistakes, newly introduced errors, cost and coordination time. Model consensus alone does not validate a claim.

## 7. Personal adaptive cognitive scheduler

The conversation suggested that creative exchanges may cluster between 19:00 and 02:00 Argentina time, with technical validation often in the afternoon. The sample was selective. We lack comparable exposure across hours, so these observations cannot establish peak performance.

The independent research idea is to adapt flexible tasks to individual patterns within normal working hours. Use voluntary, local records of task type, difficulty, duration, interruptions, energy, focus, outcome, AI assistance and rework. Avoid employer data and unauthorized monitoring.

The tentative study included two weeks of calibration, four of baseline observation, two of predictions without intervention and four comparing schedules. Account for onboarding, task familiarity and feedback loops. Assess quality, fatigue, satisfaction, time and corrections. Preserve breaks and user control. Maximizing utilization may reduce sustainable collective performance.

## 8. Research discipline and decisions reached here

- Classify ideas as feasible, complex, experimental, currently infeasible or *falopa*. Keep speculative ideas available for smaller testable questions.
- Define the hypothesis, comparison, success criteria, limits and stopping condition before testing. Distinguish implementation failure, negative evidence, inconclusive findings and invalid experiments.
- At each stage ask what we expected, what happened, what we learned, which errors could recur, whether the work still serves the goal and what to change next.
- The concern was too many ideas and too few visible completions. The agreed sequence in this chat was to finish the voice POC within its existing scope, then plan January 2027 around real availability and demonstrable milestones.
- Briefly assess new ideas and set them aside for later review. If a discovery materially changes the paradigm, close the current investigation properly, examine the discovery and revise the plan explicitly. Account for displaced work.

**Order and progress.** Keep creative exploration open while limiting simultaneous execution. Measure progress through demonstrated capabilities and validated learning.
