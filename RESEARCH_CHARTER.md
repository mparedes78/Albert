# Research charter

## Ultimate objective

Enable natural interaction with an AI-native computing system that understands intent, performs authorized work and preserves useful context. The initial low-level experiments test enabling mechanisms, not the full UX. See [WORK_PLAN.md](docs/WORK_PLAN.md) and [RES-001](research/RES-001/RESEARCH_PROTOCOL.md).

## Research question

Can a network of heterogeneous computers act as a unified cognitive computing system, dynamically allocating AI computation, sharing work, and preserving useful progress when its members join, leave or fail?

## Initial scope

Start as AlbertIQ Research, an experimental platform for adaptive distributed AI computing. Investigate computation close to inference engines, model partitions, GPU/CPU memory and networking before investing in desktop or assistant UX. Reuse established engines and protocols, measure their limitations, and write custom components only where they add demonstrable value. Initial experiments should run on the existing MAXIOMEN laptop, using local execution and logical nodes where feasible.

## Research hypotheses (not established results)

- H1: A model can be executed across heterogeneous execution resources, with measurable tradeoffs in throughput, latency, memory and traffic.
- H2: A change in resource availability can be reflected in placement and routing without stopping the system as a whole.
- H3: Persisted progress and explicit execution ownership enable recovery or reassignment after interruption; the cost and granularity of recovery depend on the workload.
- H4: Multiple autonomous models can contribute distinct capabilities and reconcile results around shared objectives rather than just run independent prompts.
- H5: Stable runtime and service contracts allow model/provider substitution without recompiling the OS kernel; semantic and state compatibility still need validation.

## Research method

For each experiment, establish a baseline, one clearly stated hypothesis, controlled variables, reproducible commands, expected behavior, raw evidence, measurements and limitations. Record negative results. Distinguish simulated topology from physical inter-node execution. Compare a reused engine or mechanism before proposing replacement. Measure custom code and dependency complexity; simplicity is a project criterion.

## Value and gates

Gate A: establish reproducible local inference and instrumentation. Gate B: show remote execution and, separately, actual partitioned inference, with overhead quantified. Gate C: demonstrate loss and return of a node with durable work state, correct reconciliation and bounded rework where possible. Gate D: show measurable adaptive selection/cooperation across heterogeneous capabilities. Gates may be achieved only on the workloads and topologies tested. A failed gate should trigger a narrower hypothesis or redesign, not an unsupported success claim.

## Non-goals of the first phase

- Competing with Windows, macOS or Linux, writing a kernel, reverse engineering proprietary GPU drivers, building a full graphical desktop or training a foundation model.
- Treating aggregate VRAM as unified memory, or assuming model migration is seamless.
- Claiming commercial viability, novelty, patentability, or a registered brand before external research.

## Long-term path

If low-level results justify continued work, evolve toward a cognitive runtime, voice-first user experience, dynamic interfaces, OS integration, and evidence-gated kernel migration. External investment or collaboration may be considered only after evidence exists; no commitment to a product or business model has been made.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.
