# RES-002 — Intent-Driven Human–Computer Interaction
Status: Proposed research program, no implementation authorized.
Objective: transform human-computer interaction from operating applications to naturally expressing objectives. Voice-first not voice-only; user retains control. Research requirements now in parallel with foundational AI work; implementation follows validated foundations.

| Track | Focus |
|---|---|
| RES-002.01 | Natural language interfaces |
| RES-002.02 | Intent recognition and representation |
| RES-002.03 | Conversational context management |
| RES-002.04 | Collaborative goal/prompt refinement |
| RES-002.05 | Voice interaction and wake word |
| RES-002.06 | Dynamic user interface generation |
| RES-002.07 | Application-independent execution |
| RES-002.08 | Proactive/context-aware computing |
| RES-002.09 | Human authorization, cancellation and control |
| RES-002.10 | Continuous multimodal interaction |
| RES-002.11 | HCI evaluation |
| [RES-002.12](RES-002.12_Human-Albert_Interaction_Protocol.md) | Human–Albert Interaction Protocol (pending; registration only) |

RES-002.12 studies cooperative adaptation between user and system through a
structured intent protocol rather than requiring human-like dialogue for every
operation. It integrates the relevant existing HCI tracks without renumbering
them and remains independent of RES-003.09 node communication.

First research output: a bounded reference scenario (repository analysis is a proposed candidate), acceptance intent, alternative manual/text workflow, required controls and measurable outcomes (completion, latency, corrections, accessibility, privacy and authorization). Research relevant prior art before design. See docs/EXECUTION_PLAN.md; POC-005 deferred until its prerequisites.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## 2026-12-26 pending research registration

[RES-002.13 — Adaptive Personal Cognitive Scheduling](RES-002.13_Adaptive_Personal_Cognitive_Scheduling.md) is registered as deferred, independent human-task scheduling research under explicit consent and privacy controls; not computational/node scheduling. [POC-001 Computer handoff](../../docs/ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md) consolidates exploratory interaction evidence and limitations for RES-002.12 and related tracks. No change to POC-005 prerequisites, implementation authorization or RES-002.12 research status.
