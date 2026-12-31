# Albert Core source

CORE-003 is a Python standard-library reference for an initial cooperative
actor interaction. The logical contracts are independent of any permanent
runtime, model provider or transport. The read-only memory capability uses
an injected provider; it does not access hardware by itself.

See [contract design and evidence](../../docs/core/CONTRACTS_DESIGN.md)
and the [execution plan](../../docs/core/EXECUTION_PLAN.md).

CORE-004 adds a local ActorRuntime for discovery, bounded cooperative
dispatch and diagnostic journals. See [runtime design](../../docs/core/ACTOR_RUNTIME.md).

CORE-005 adds a bounded conversation bridge and a replaceable local
intent interpreter. The model proposes slots; the runtime and policy
execute only a configured read capability. See [conversation design](../../docs/core/CONVERSATION.md).

CORE-006 adds separate native Windows RAM and NVIDIA VRAM adapters to the
existing read-only capability. See [system memory design and validation](../../docs/core/SYSTEM_MEMORY.md).
