# POC-001-G1 — Selectable local Parakeet engine

## Objective and evidence

Integrate the G diagnostic engine without changing existing agents or the
Whisper default. Owner-reported G smoke: three distinct requests correctly
transcribed (dollar quote, memory, Queen on YouTube); latency 1895, 1802,
1938 ms, mean 1878 ms, worker RSS peak 925282304 bytes. The preceding
comparison returned "Albert, carga youtube" for both pipelines (Whisper
2268 ms, Parakeet 1724 ms). This is preliminary evidence only. Fifteen
intent trials and five silence windows defined in G remain incomplete.
Near-full-scale peaks do not establish clipping.

Target installation required replacing the setup script's bzip2-dependent
tar decompression with Python bz2 streaming into tar. The owner completed
setup and inference with sherpa-onnx 2.0.4, sherpa-onnx-core 2.0.4, numpy
2.5.5. The local setup modification is intentionally not overwritten.

## Architecture and constraints

Explicit --stt-engine parakeet selects the fixed-window adapter; default
is whisper. Reuse existing bounded microphone capture, local Parakeet
CPU worker, optional PCM normalization, intent engine and speech
output. No VAD speech duration is measured; reported zero values are
not measured silence. Show worker peak RSS and elapsed child invocation.
Every Parakeet speech request requires a leading explicit address to
Albert and manual keyboard confirmation, even with --voice-auto.
This address check is not identity authentication or a wake-word detector.
Typed commands and existing agent authorization are unchanged.
No background capture or persistent audio. Worker loads per request,
retaining the G timeout. Resident model, automatic endpointing and
continuous wake detection are deferred until integration smoke and
resource review.

## Acceptance and tests

Seven new offline tests cover routing, adapter metrics and failure,
explicit address requirement, confirmed dispatch, no auto-confirm bypass,
silence, and contradictory options. All 171 offline tests passed.
Target integration smoke: NOT RUN. In the interactive session test
"I want to open YouTube", dollar quote, RAM and public music search in
Spanish with leading Albert; inspect transcript before confirming,
cancel one request deliberately, and test silence/unaddressed speech.
Report status, actual browser launch, latency, worker RSS, and speech
output. Apply the existing G repeatability criteria before selecting the
default engine. Formal EXP-002 outcome unchanged.
