# POC-001-H4.6-B — Short Utterance Optimization

## Hypothesis
Conservative signal gain and silence trimming may improve short Spanish utterances without changing the recognizer or authorization semantics.

## Method
Reuse the previously validated R1 native capture handshake and scoring in the installed sibling directory `spanish_stt_benchmark_r1`. Parakeet INT8 CPU, 4 threads, greedy decoding, resident once. Capture 20 prompted seven-second samples, one capture per case, compare eight deterministic PCM transforms on each sample. Rotate profile order, display every raw transcription immediately. All audio stays in memory; private JSON includes transcripts, references, source and transformed hashes, applied gain, trim ranges, preprocessing and inference time, per-worker cumulative peak RSS and global GPU snapshots. No agents, hotwords, new model downloads, or authorization changes.

Profiles: unmodified baseline; 2x gain; 4x gain; peak normalization to 16384 with gain capped at 8x; approximate energy trim with 200/300, 400/600, 600/1100 ms margins; combined 4x and 400/600 trim. Gain is limited to avoid clipping; near-digital silence is not amplified. Energy trimming is not a neural VAD; the full window is preserved if no speech bounds are found or trim would be too short. Fixed capture duration is unchanged; reported decoder input length may differ. Worker RSS is cumulative, not isolated per profile. VRAM snapshots are device-wide, not attributable; CUDA is not tested.

## Evaluation
Score only the paired, user-verified subset. Prioritize no observed false approvals and no hallucinations in silence, then address-specific approval recall, short-phrase exact match, denial accuracy, WER and latency. Bare yes/no/confirmo are nonapprovals under the current addressed authorization grammar. A profile that improves this exploratory dataset is not automatically eligible for deployment. Validate on fresh utterances, retain fail-closed authorization and handle ambiguity with explicit repeat or written confirmation; never convert approximate transcripts into authorizations.

## Execution
Extract this package into `/mnt/c/AlbertIQ/experiments/POC-001`. The previous H4.6-A-R2-R1 benchmark directory and Parakeet runtime must remain installed.

```bash
cd /mnt/c/AlbertIQ/experiments/POC-001/short_utterance_benchmark &&
python3 -B -m unittest -q &&
python3 -B short_utterance_probe.py --device 1 --output "/mnt/c/AlbertIQ/H46B_$(date +%Y%m%d_%H%M%S).json"
```

## Status
Target inference and microphone validation: NOT RUN. No claims of accuracy improvement yet. Decoder parameter variations deferred until results justify them. No production changes.
