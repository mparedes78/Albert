# EXP-XXX — Experiment title

Status: proposed / running / completed / rejected

## Research question and hypothesis

What is the narrow claim? What observation would falsify it?

## Baseline and controls

Hardware, OS, engine/runtime, driver, model identifier/hash, quantization, prompt corpus, context and decoding configuration, topology, resource limits, network settings, random seed where supported. Identify simulated versus physical nodes.

## Procedure

Exact reproducible setup, commands, measurements and fault-injection steps. Define what is held constant, what changes and number of trials. Avoid destructive actions on personal hardware; use disposable environments for failure tests.

## Acceptance criteria

Record expected observable behavior and a baseline-derived threshold (if one is warranted). Specify result validation, safety checks, and whether retry/recompute is acceptable.

## Results

Raw files, logs and artifact references under evidence/; tables of metrics and variability. Record failed runs as well as successful ones. Do not fill this section before running the experiment.

## Analysis and limitations

Explain data, confounders, uncertainty, transferability and any unsupported conclusions.

## Decision and next experiment

Retain, revise or reject hypothesis. Record ADR or follow-up if appropriate.

## Platform dependency and migration assessment (required before execution)

- Host OS, guest OS, kernel, virtualization and driver/runtime versions; identify actual device access path.
- OS APIs, ABI, device interfaces, firmware and vendor-specific dependencies; licensing and support constraints.
- Portable versus platform-bound components, candidate replacement boundary, migration risks and alternatives.
- Evidence status: verified on tested platform / reported / hypothesis / unknown; distinguish native from virtualized execution.
- Acceptance: dependencies and blockers documented; portability claims require independent tests on the target platform. Record any exception and owner approval. Do not require alternative-kernel execution for an initial baseline.
