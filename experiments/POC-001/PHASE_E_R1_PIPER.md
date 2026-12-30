# POC-001-E-R1 — Piper local TTS

## Objective and architectural decision

Reuse Piper for Spanish synthesis independent of the Windows system voice
inventory. Retain the original System.Speech backend. Select the alternative
only with --speak --voice piper. The voice backend is presentation only;
there is no change to intent handling or action authorization.

## Dependencies and constraints

- Dedicated Linux virtual environment at ~/AlbertIQ/runtime/piper/venv.
- Piper package piper-tts==1.9.2 (GPLv3 project; review license obligations
  before redistribution). No Piper binary or model is bundled in this patch.
- Public es_ES-davefx-medium Spanish voice, approximately 63.2 MB model
  plus configuration; dataset card identifies CC0. Voice choice is a
  POC default and not an asserted owner accent preference.
- CPU inference only; no GPU requirement or additional Ollama model.
- Installation/voice download is an explicit owner operation. Runtime does
  not download voices, use a cloud service, or require a user profile on
  any external service.

Sources:
- https://pypi.org/project/piper-tts/
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
- https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
- https://huggingface.co/rhasspy/piper-voices/tree/main/es/es_ES/davefx/medium

## Design

Albert's existing message output -> optional Piper worker in the isolated
virtual environment -> bounded in-memory PCM WAV -> validation -> base64
audio on stdin of a fixed Windows PowerShell script -> System.Media.SoundPlayer
using the default Windows audio device. No model/SSML-generated code,
message contents in argv, network calls during normal synthesis, microphone,
or stored audio file. WAV validation checks mono 16-bit PCM, rate, duration,
size, and complete declared samples. Text limited to 1200 characters,
WAV to 8 MiB and 90 seconds. Per-process synthesis and playback timeouts
60 and 100 seconds respectively; sampled performance, CPU/RAM use, native
cleanup and actual audible playback remain unverified. Piper model loads
per message, prioritizing isolation and a simple prototype over latency.

## Setup (WSL)

```bash
PIPER_ROOT="$HOME/AlbertIQ/runtime/piper"
mkdir -p "$PIPER_ROOT/voices"
python3 -m venv "$PIPER_ROOT/venv"
"$PIPER_ROOT/venv/bin/python" -m pip install "piper-tts==1.9.2"
"$PIPER_ROOT/venv/bin/python" -m piper_tts.download_voices --data-dir "$PIPER_ROOT/voices" es_ES-davefx-medium
```

Dependency versions below the top-level package and downloaded voice hashes
are not locked in this POC; inventory them before reproducibility claims.
Installation may need Ubuntu python3-venv support and network access.
No other model downloads are required.

## Acceptance

12 new offline tests; 94 total development unit tests passed. They validate
the WAV envelope, bounds, isolated worker invocation, input/output failures,
fixed Windows playback script, no playback on invalid audio, backend selection,
and fallback to text. Actual Piper installation, model loading, voice quality,
and playback are not tested in development.

```bash
python3 -B -m unittest -q
python3 -B piper_agent.py
python3 -B albert.py --speak --voice piper "Albert, decime cuánta RAM tenemos disponible"
```

Probe distinguishes synthesis success from native playback-call completion.
Owner must hear Spanish speech to accept target audio output. A successful
WAV does not imply audible playback. No change to EXP-002 formal results.
