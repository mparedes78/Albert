# AlbertIQ

AlbertIQ is an experimental AI-native computing system research project. Its
long-term direction is a distributed cognitive operating system in which
cooperating actors pursue shared objectives, with deterministic authorization
and technology-independent boundaries.

The project has two related workstreams in one repository:

- **Research** investigates and measures enabling technologies. Existing
  research identifiers, experimental protocols, negative results and evidence
  limitations are preserved.
- **Core** develops usable behavior incrementally from qualified evidence and
  reusable components. No production runtime or final technology stack is
  established yet.

## Repository map

| Location | Purpose |
|---|---|
| [research/](research/) | Research questions and programs |
| [experiments/](experiments/) | Historical experiments, POCs, prototypes and their own tests |
| [benchmarks/](benchmarks/) | Reproducible benchmark material |
| [docs/](docs/) | Shared vision, architecture, decisions and research records |
| [docs/core/](docs/core/) | Core baseline, execution plan and architecture proposal |
| [src/albert/](src/albert/) | Functional Core reference implementation |
| [tests/](tests/) | Core contract and runtime tests |
| [scripts/](scripts/) | Project utilities and scoped verification |

## Start here

- [Vision](docs/VISION.md) and [architecture principles](docs/ARCHITECTURE_PRINCIPLES.md)
- [Research charter](RESEARCH_CHARTER.md) and [research roadmap](docs/RESEARCH_ROADMAP.md)
- [Core baseline](docs/core/BASELINE.md), [execution plan](docs/core/EXECUTION_PLAN.md)
  and [architecture proposal](docs/core/ARCHITECTURE_PROPOSAL.md)
- [Actor runtime](docs/core/ACTOR_RUNTIME.md), [conversational integration](docs/core/CONVERSATION.md), [native memory capability](docs/core/SYSTEM_MEMORY.md) and [GitFlow](docs/BRANCHING_STRATEGY.md)
- [INTENT-E2E-007-J candidate](experiments/EXP-001/intent-execution/README.md)
- [POC-001 closure](experiments/POC-001/POC-001_CLOSURE.md)

## Development

Run the lightweight repository layout check from the repository root:

~~~bash
python -B scripts/check_core_foundation.py
~~~

Run the affected logging contract check only when needed:

~~~bash
python -B scripts/check_core_foundation.py --authorization-log
~~~

The latter uses simulated input; neither command starts a model, microphone,
external application or hardware workload. Existing experiment regressions
remain available in their respective directories. Live target testing is a
separate activity with its own acceptance criteria.

Technical documentation and code are in English. Keep private recordings,
raw evidence, local model weights, dependencies and credentials outside Git.
