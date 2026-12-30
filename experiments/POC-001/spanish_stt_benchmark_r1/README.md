# POC-001-H4.6-A-R2-R1 — Spanish Speech Recognition Benchmark

## Objective and hypothesis
Compare Parakeet TDT 0.6B v3 INT8 (automatic language) with Canary 180M Flash INT8 (Spanish source and target). Explicit language conditioning may improve Spanish confirmations; this is not established until testing.

## Design
An additive diagnostic subdirectory for the existing H4.6-A-R1 POC. Reuse the existing native Windows capture adapter (seven-second 16 kHz mono PCM) and approval grammar, without changing the conversational core, model defaults, or runtime packages. Capture once, confirm the spoken reference, and run the exact same PCM through each recognizer in separate resident processes, decoding sequentially with alternating order. No microphone data saved or transmitted; local JSON contains reference and raw transcript text, capture status, audio hashes and resource metrics. No agent invocation.

The optional setup downloads the published Sherpa ONNX Canary archive and extracts only the required named regular files using Python's tarfile (no external bzip2 executable). The model is stored in the existing runtime directory. Model file digests and installed versions are recorded by the benchmark; the download is not independently authenticated by a publisher checksum.

## Measures
- Exact normalized match, aggregate word error rate (WER); punctuation and accents ignored in WER, but preserved in raw review. Silence hallucinations add insertion errors to WER. A zero error count on a small sample is not proof of safety.
- Existing addressed approval grammar matches: intended approvals accepted, and false approvals on all other cases. Questions may lose punctuation in STT and must be assessed.
- CPU provider with 4 threads in both engines. Load and first inference measured separately; warm decoding median and nearest-rank p95 exclude warm-up. Warm inference timing includes stream creation and decoding, not capture, model load or audio array conversion. First sample used for an unscored warm-up and then evaluated normally.
- Per-worker cumulative peak RSS includes model, Python, dependencies and all batch decoding. Model hashes and file sizes record actual variants.
- Device-wide VRAM snapshots before load, after load and after decoding via nvidia-smi, if available. Not attributable to the worker; not proof of zero GPU use. CUDA inference and per-process GPU memory are not measured by this CPU experiment. A subsequent CUDA comparison requires a verified compatible runtime and GPU monitoring.

## Acceptance and selection
All 18 prompted cases must have valid, user-verified captures for a complete run. Partial runs remain useful evidence but are not equivalent to a full run. Compare both engines on the exact paired subset; do not rerun one engine on different speech. Prefer zero observed false approvals, then higher intended approval recall and lower WER; use latency and memory to break tradeoffs. No automatic production replacement based on this small diagnostic. Additional speakers, accents, noise, spontaneous utterances, and repeated trials are required before changing voice authorization.

## Install and run
Extract the ZIP inside experiments/POC-001 so this directory is a direct child. Use WSL2 bash:
```bash
cd /mnt/c/AlbertIQ/experiments/POC-001/spanish_stt_benchmark_r1
python3 -B -m unittest -q
python3 -B setup_canary.py
python3 -B benchmark.py --device 1 --output /mnt/c/AlbertIQ/H46AR2R1_results.json
```
Use a new JSON name for each retry. Keep Ollama idle and other workloads stable during measurement. After Enter, wait for MICRÓFONO ACTIVO. The native worker emits READY only after two successful startup blocks. The fixed seven-second recording follows, and both transcripts appear before the next prompt. Every successful capture is reported, including incorrect utterances and empty transcripts. Mark references as verified based on what you actually said, not model accuracy. Both workers remain loaded; inference is sequential and per-worker peak RSS is not the combined peak. Reference verification follows transcript display and may introduce subjective bias.

## Sources
- https://k2-fsa.github.io/sherpa/onnx/nemo/canary.html
- https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/offline-nemo-canary-decode-files.py

## Results
Target model execution: NOT RUN. Local automated tests validate scoring, mocked configuration, simulated microphone readiness, and the resident protocol using a fixture worker. No changes to EXP-002 formal results or existing authorization.
