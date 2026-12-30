# Vision

## Primary objective

Transform human-computer interaction into natural, intent-driven communication with an AI-native computing system, without requiring conventional applications or keyboard/mouse operation. Distributed cognitive computing is an enabling research direction; the user experience is the ultimate goal. Distribution must earn its place through measurable utility. See [WORK_PLAN.md](WORK_PLAN.md).

## The computer is the collective

The design inspiration is the behavior of the USS Enterprise NCC-1701-D computer from Star Trek: The Next Generation, not its proprietary visual interface. A user says “Computadora”, expresses an intent, and the computer helps clarify, plan and execute it. The system is aware of its available capabilities and can suggest actions proactively. Voice is primary, not mandatory; keyboard, mouse, text and visual interfaces remain useful alternatives.

The operating system should be AI-native, not a chatbot superimposed on a conventional desktop. Rather than asking the user to open applications, choose commands and engineer prompts, it helps co-create a goal, selects appropriate tools and returns results. The user defines the goal, the system determines a procedure, and the user retains control.

## The human team analogy

An organization survives when an individual gets sick, resigns, dies or joins another team. Tasks belong to the organization, not to the person. A computer joining AlbertIQ should be like a new team member: it advertises skills, accepts responsibility and can offer assistance. A node that leaves is not an irrevocable loss of the objective. A returning node may resume, assist, submit a useful partial result, discard obsolete work or become available for new responsibilities.

| Human organization | AlbertIQ |
|---|---|
| Team member | Autonomous cognitive node |
| Skills and training | Hardware capabilities, models and tools |
| Project | Shared goal |
| Assignment | Temporary, transferable responsibility |
| Handover notes | Durable semantic checkpoint |
| Expertise | Measured specialization and performance |
| Coordinator | Replaceable logical role |
| Peer review | Independent result validation |
| Joining or leaving | Dynamic node membership |

The organization should distribute **objectives and responsibilities**, not merely processes or prompts. Its intelligence is partly a result of how nodes organize, collaborate and learn from outcomes. Learning here includes performance history and routing improvements; training shared weights is a separate research question.

## Three distinct levels

1. Distributed agent computing: multiple models or services cooperate on a problem.
2. Distributed inference: one model may be partitioned across devices at layer, tensor or expert level.
3. Distributed learning: nodes may contribute to training or adaptation; future work, not required for the initial POC.

A unified cognitive experience does not require a single giant neural network. A collection of cooperating models may behave as a unified system, while true model-partition execution is independently researched.

## Future interactions

- “Computadora, why is the system slow?” The assistant reads authorized telemetry, identifies resource constraints, offers a remedy and requests approval when required.
- “Analyze this repository.” It delegates research, code analysis and verification, recovers from node loss, and synthesizes evidence.
- “Compare the solar illumination of Cydonia with the original Viking images.” It retrieves relevant data, asks for missing parameters and runs reproducible analysis.
- “Analyze my expenses.” It locates permitted sources, asks whether investments should be included, then assembles a report without requiring a particular application.

## Product direction

AlbertIQ OS / Albert OS is a working name. AlbertIQ Research is the initial experimental identity; DCOS describes the long-term paradigm. Neither trademark status nor commercial clearance has been established. A possible future product must be justified by repeatable results, not by a promise of a revolutionary OS.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.
