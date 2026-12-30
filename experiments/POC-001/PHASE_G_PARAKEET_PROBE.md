# POC-001-G — Alternative local ASR diagnostic

## Hypothesis and baseline

Parakeet TDT v3 may recognize Argentine Spanish more reliably than the
existing Whisper Small pipeline. F-R4 owner-reported speech tests were
inconsistent; microphone fit and gain changed during the tests. A correct
transcription did not establish reliability. No formal EXP-002 outcome changes.

## Requirements and architecture

Keep F-R4 and the deterministic authorization boundary unchanged. Reuse
native Windows microphone capture through WSL, 16 kHz mono signed 16-bit
PCM. The separate probe calls a fixed local Sherpa-ONNX CPU INT8 worker
(4 threads) for one bounded recording (7 seconds), with a 45-second
worker timeout. Model download is explicit, not part of runtime. No account,
external ASR, retained audio, or action execution. Model detects language
automatically. Capture occurs only after explicit Enter.

Compare the exact same PCM to the existing Small VAD path without context
and Parakeet full-waveform transducer path. This compares two pipelines,
not isolated model accuracy. Optional normalization applies identically.
Report cold invocation latency and Parakeet Linux worker peak RSS (not
aggregate system memory or continuous monitoring). No GPU load requested.
Dependency versions and local model hashes are recorded by setup; the
first installation resolves package versions from PyPI and the release
asset is not externally hash-pinned. Freeze reviewed versions after smoke.

Sources:
- https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3
- https://github.com/k2-fsa/sherpa-onnx/blob/master/scripts/nemo/parakeet-tdt-0.6b-v3/README.md
- https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-transducer/nemo-transducer-models.html

## Implementation and tests

Run setup_parakeet.sh explicitly from WSL. Run the unit suite and then
parakeet_probe.py --backend windows --device 1 --compare. Keep the
microphone and configuration fixed and record 5 repetitions each of
three different target utterances (YouTube, dollar quote, RAM query);
also 5 silence windows. Note transcript, intent correctness and elapsed
time for both paths, and peak worker RSS for Parakeet. Require at least
13/15 correct intents, no invented commands on silence, and median worker
latency under 3 seconds for consideration as the next candidate.
A recognized string is not authorization. A pure silence energy check
cannot guarantee absence of hallucination. Resource fit requires actual
measurement and review; no formal resource acceptance claim. Streaming
recognition and assistant integration remain out of scope until review.

Offline unit suite: 164/164 PASS (7 new mocked adapter tests). Windows
capture and actual Parakeet model inference are NOT RUN in development.
