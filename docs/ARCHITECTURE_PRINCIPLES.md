# Architecture principles

## Design direction

- AI-native and intent-first; voice-first, not voice-only.
- Local-first; operation should not depend on an external AI service where local capability is sufficient.
- Distributed by design, including a useful single-node mode and explicitly bounded degraded modes.
- Modular and replaceable; model-agnostic, kernel-agnostic by architectural intent, hardware-aware.
- Reuse → Configure → Integrate → Extend → Build. Custom code must earn its place.
- Secure by design and human-controlled: intelligence proposes, deterministic policies govern permissions and effects.
- Goal persistence, knowledge continuity, dynamic responsibility, cooperative execution, adaptive organization, collective learning, non-exclusive leadership.

## Logical architecture

| Layer | Role | Initial scope |
|---|---|---|
| User experience | Wake word, speech recognition and synthesis, intent/prompt co-creation, dynamic canvas | Deferred |
| Cognitive plane | Context, goals, planning, model/tool choice, agent cooperation | Experimental after low-level foundations |
| Coordination plane | Ownership, state, leases, checkpoints, validation and recovery | Early experiments |
| Distributed inference engine | Model placement, tensor/layer/expert partitioning, context/cache handling | Primary research |
| Distributed resource layer | Capability registry, CPU/GPU scheduling, memory and network telemetry | Primary research |
| System abstraction | Stable contracts for process, filesystem, devices, inference and networking | Incremental, minimal |
| OS and hardware | Linux initially, NVIDIA CUDA path, CPU/GPU/NPU, storage and interconnect | Existing technology |

The cognitive plane decides or recommends strategies, but a deterministic coordination plane enforces legal state transitions and prevents conflicting effects. The kernel, data integrity and permission checks must not depend on a language model answering correctly.

## Replaceable models

Expose inference through a stable, versioned provider contract. Local and remote implementations can use the same consumer-facing abstraction. Model configuration, lifecycle and routing are separate from kernel builds. Record model identity, version, capabilities, quantization, context limits and resource requirements. Validate a replacement before routing new work to it; define draining and rollback policies for ongoing work. Do not assume KV caches or hidden state transfer between different models. Embedding changes may require reindexing; tool-call behavior and reasoning quality must be reevaluated. Model substitution without kernel recompilation is a requirement; hot switching of arbitrary ongoing inference is not yet demonstrated.

## Future OS surface

Possible component names (illustrative): Albert Listener (wake word), Albert Mind (reasoning), Albert Composer (prompt collaboration), Albert Memory (context), Albert Vision (multimodal input), Albert Executor (tools), Albert Guardian (security), Albert Canvas (dynamic interfaces). Semantic file discovery, cognitive scheduling, model resource management and telemetry-aware suggestions are deferred use cases.

## Kernel independence

Begin over Linux rather than write a kernel. Keep dependencies on system interfaces explicit. A native microkernel or existing microkernel adaptation is only justified after experiments show a need and a credible driver plan. CUDA and proprietary NVIDIA driver support cannot be assumed outside their supported environments. Kernel independence is an architectural option, not an obligation.

## Conceptual dependency view

```mermaid
flowchart TD
  UX[Future intent and voice experience] --> CP[Cognitive plane]
  CP --> CO[Deterministic coordination plane]
  CP --> MC[Model provider contract]
  CO --> RS[Distributed resource layer]
  MC --> INF[Inference engine adapters]
  RS --> INF
  INF --> HAL[System and hardware interfaces]
  HAL --> LIN[Linux initially]
  LIN --> HW[CPU / GPU / memory / network]
  HAL -. future investigation .-> MK[Optional microkernel]
```

This expresses logical dependencies, not finalized service boundaries or physical placement.

## Kernel independence and hardware compatibility (D-015)

AlbertIQ shall preserve a credible migration path from Linux/WSL2 to an AI-native operating system with a replaceable underlying kernel, including a potential AlbertIQ kernel. Continued access to NVIDIA and other existing hardware ecosystems is a mandatory architectural objective, not a verified capability. Cognitive and coordination logic shall not directly depend on platform-specific APIs where a justified, versioned boundary can isolate them. Platform-specific optimizations are permitted when documented and replaceable. Do not build speculative abstractions before evidence warrants them.

Every research review, technology selection and experiment shall record OS/kernel coupling, user-space ABI and runtime dependencies, driver/firmware dependencies, hardware capabilities, licensing constraints, migration alternatives, unresolved blockers and evidence status. Unknown compatibility must remain explicit. A platform-specific result is valid within its tested scope; it is not evidence of portability.
