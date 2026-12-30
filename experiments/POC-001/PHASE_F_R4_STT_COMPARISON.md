# POC-001-F-R4 — STT quality comparison and public YouTube launch

## Objective

Compare Whisper Base and multilingual Small on the same explicit recorded
utterance instead of confusing capture variation with model performance.
Retain the existing native audio capture and source selection. Add the
separate explicit public YouTube homepage navigation intent.

## Architecture and scope

Use existing CPU INT8 faster-whisper venv. Base remains default;
Small is an optional fixed local model directory
~/AlbertIQ/runtime/stt/model-small. The model is a public multilingual
CTranslate2 conversion (~486 MB including files); do not use the
English-only small.en variant. Explicit owner download pinned to the
identified repository revision, no automatic model fetching at runtime.
No GPU assignment or actual resource-fit claim. Compare mode holds only
one bounded PCM buffer in memory and invokes each model sequentially;
it never dispatches actions or saves audio. Report each transcription
and latency. Compare identical parameters and gain.

Optional --normalize on the probe / --stt-normalize on the assistant
applies bounded digital gain targeting whole-window RMS 800, up to 4x,
capped at absolute peak 30000. Near-silent data is not amplified.
This cannot remove noise or restore clipping; default off to isolate
model comparison. --context / --stt-context optionally supplies fixed
Argentine Spanish domain vocabulary to Whisper. This may bias or
hallucinate phrases, so contextual mode requires confirmation for all
voice requests regardless of --voice-auto. Discard punctuation-only
transcripts. Existing language is explicitly Spanish. No arbitrary
model paths, downloads, continuous listening, or remote ASR.

The distinct deterministic intent media.open-youtube accepts exact
public homepage requests such as "Albert, abrí YouTube". It launches a
fixed HTTPS homepage via the existing Windows adapter and explicitly
does not claim video playback. Spoken media actions still require manual
confirmation. No account or playlist access. No change to EXP-002 gates.

Model source:
https://huggingface.co/Systran/faster-whisper-small/tree/03feb38459a0c9abc5336827440d32db28b7c373
API source: https://github.com/SYSTRAN/faster-whisper

## Target setup from WSL

```bash
STT_ROOT="$HOME/AlbertIQ/runtime/stt"
"$STT_ROOT/venv/bin/python" -c 'from huggingface_hub import snapshot_download; from pathlib import Path; snapshot_download(repo_id="Systran/faster-whisper-small",revision="03feb38459a0c9abc5336827440d32db28b7c373",local_dir=str(Path.home()/"AlbertIQ/runtime/stt/model-small"),allow_patterns=["model.bin","config.json","tokenizer.json","vocabulary.txt"],token=False)'
```

## Tests and acceptance

Ten new offline unit tests; 157 total development tests passed. Validate
bounded gain, silence, near-peak control, fixed model option, invalid
model rejection, punctuation refusal, homepage intent/dispatch,
confirmation with contextual ASR; no actual model inference or Windows
browser tested in development.

```bash
python3 -B -m unittest -q
python3 -B stt_agent.py --backend windows --device 1 --compare
python3 -B stt_agent.py --backend windows --device 1 --compare --normalize
python3 -B albert.py --llm --speak --voice piper --brief-voice --mic --mic-backend windows --mic-device 1 --stt-model small --voice-auto --metrics --interactive
```

Repeat the same phrases (dollar quote and open YouTube) on the same
microphone across comparison captures. Record transcripts, latency,
accuracy and failure counts before selecting Small. Introduce optional
gain and context independently. Context assisted requests always ask
confirmation. Require observed public browser launch; no playback claim.
Target Small installation, recognition quality and resource use pending.
