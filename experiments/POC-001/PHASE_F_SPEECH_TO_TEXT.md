# POC-001-F — Local microphone input

## Objective and hypothesis

Add explicit microphone capture and local Spanish transcription to the
existing interactive assistant, without permanent listening, wake word,
remote STT, or persistent recordings. A recognized command is shown and
requires explicit keyboard confirmation before reaching the existing core.
No changes to authorization of agent actions.

## Architecture and constraints

WSLg redirected microphone (RDPSource on local Unix PulseAudio socket)
-> fixed FFmpeg capture, 7 seconds, 16 kHz mono signed 16-bit PCM
-> pipe in memory -> isolated faster-whisper CPU worker -> validated text
-> owner confirmation -> existing intent router -> registered agent ->
optional Piper spoken response. No recording begins without Enter.
Reject output-monitor sources. The POC assumes WSLg audio redirection is
available and Windows microphone permissions permit use; unavailable cases
fail visibly. Do not use arbitrary Pulse servers, devices or external URLs.
No queued voice recording while playing speech, no audio stored to disk by
the application. Transcripts are displayed locally and subsequently handled
like normal typed requests (a confirmed public YouTube search may transmit
its validated search term to YouTube). No authentication by voice.

## Dependencies and resources

Reuse FFmpeg and PulseAudio tools in Ubuntu, local faster-whisper 1.2.1,
and public Systran/faster-whisper-base multilingual model (about 148 MB
including files), isolated in ~/AlbertIQ/runtime/stt/venv. CPU INT8, 4
threads, one worker, Spanish, beam size 1, VAD enabled. Model loaded per
request; cold latency and actual RAM unmeasured. No GPU allocation requested.
The model is explicitly downloaded once before use; inference is local
with local-files-only and offline environment flags. Setup will require
network access and additional disk space for packages. Transitive versions
are not locked; record exact dependencies and model hashes before formal
reproducibility claims.

Fixed capture duration 7 s, maximum PCM 224000 bytes, capture timeout 15 s,
transcription timeout 45 s, transcript length 512 characters. FFmpeg's
capture duration and post-read size checks bound accepted input; these
are not an independently validated OS-level hard memory limit. Simple RMS
silence guard and per-segment no-speech filtering can reject quiet speech
or miss false positives. Confirmation is mandatory. No guarantee of
transcription accuracy or cleanup of external audio services after timeout.

Sources:
- https://github.com/SYSTRAN/faster-whisper
- https://pypi.org/project/faster-whisper/1.2.1/
- https://huggingface.co/Systran/faster-whisper-base

## Explicit target setup

```bash
sudo apt install -y ffmpeg pulseaudio-utils
pactl --server=unix:/mnt/wslg/PulseServer list short sources
STT_ROOT="$HOME/AlbertIQ/runtime/stt"
mkdir -p "$STT_ROOT/model"
python3 -m venv "$STT_ROOT/venv"
"$STT_ROOT/venv/bin/python" -m pip install "faster-whisper==1.2.1"
"$STT_ROOT/venv/bin/python" -c 'from huggingface_hub import snapshot_download; from pathlib import Path; snapshot_download(repo_id="Systran/faster-whisper-base",local_dir=str(Path.home()/"AlbertIQ/runtime/stt/model"),allow_patterns=["model.bin","config.json","tokenizer.json","vocabulary.txt"],token=False)'
```

If RDPSource is absent or permission denied, diagnose WSLg audio and
Windows microphone privacy settings instead of capturing a monitor source.

## Acceptance

14 new offline tests (108 development unit tests passed); covers fixed
microphone source, no monitor recording, no recording on failed preflight,
capture bounds, digital silence, timeout, isolated worker invocation,
invalid transcripts, unavailable worker, mandatory confirmation and
no capture without explicit activation.

```bash
python3 -B -m unittest -q
python3 -B stt_agent.py
python3 -B albert.py --llm --speak --voice piper --mic --interactive
```

Owner presses Enter, speaks for at most seven seconds, reviews transcript
and confirms with s before dispatch. Target acceptance: actual microphone
speech recognized in Spanish, correct confirmed action, correct spoken
response; cancellation does not dispatch. Real capture/model inference,
transcript quality, latency, memory and full circuit remain pending.
No changes to EXP-002 formal outcome. Media playback control is deferred.
