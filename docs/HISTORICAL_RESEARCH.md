# Historical research consolidation
Status: Historical context, not binding architecture decisions | 2026-12-20

## Sources reviewed
- MaxAIOS_Research_Charter.md (2026-12-12): https://chatgpt.com/library?file_id=libfile_f47507c2cdb48191a706f32623183a86&account_id=personal
- MaxAIOS_Project_Instructions.md (2026-12-12): https://chatgpt.com/library?file_id=libfile_fc60ca07bf6c8191b1080aaa22ac5881&account_id=personal
- MaxAIOS_Research_Planning.zip (2026-12-12): https://chatgpt.com/library?file_id=libfile_d38d1269d16881918150f9c38cb8ee8f&account_id=personal
- MaxAIOS_Research_Starter.zip (2026-12-12): https://chatgpt.com/library?file_id=libfile_71d7657a6f04819195e8961fb6a83fb1&account_id=personal

The archives contain charters, roadmaps, evaluation methods, templates and initial references. They contain no measured experimental results. The earlier plan explicitly left technical ADRs open. Prior conversation retrieval also confirms the later voice-first, intent-oriented DCOS objective. AlbertIQ v0.1.0-draft and the current owner instructions take precedence over historical proposals.

## Reuse mapping
| Historical subject | AlbertIQ treatment |
|---|---|
| Tensor/model/graph abstractions | RES-001.01–03, .07, .11 |
| AIOS and agent runtimes | RES-001.10, .13 |
| GPUfs, StarPU, accelerator-centric OS | RES-001.07, .11 |
| Memory residency, locality, KV cache | RES-001.06 |
| Strong Linux/CUDA baseline | EXP-001, subject to feasibility |
| No-build/runtime/modified kernel/hybrid/clean-sheet alternatives | RES-001.11; kernel work deferred |
| Evidence register and alternative evaluation | RES-001 protocol, experiment template |
| Deterministic security, isolation and recovery | RES-001.08–12; cross-cutting |
| Legacy binary compatibility, new hardware and commercial plans | Not prerequisites; decisions open |
| January–February 2027 readiness window | Historical indicative window only; no current deadline |

Historical numbering is not imported as active identifiers. No historical chat instruction overrides the current Spanish discussion/English documentation rule.
