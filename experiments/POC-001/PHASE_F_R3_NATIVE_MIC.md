# POC-001-F-R3 — Native Windows microphone and brief speech

## Objective

Isolate the intermittent WSLg capture boundary with optional native
Windows PortAudio input; keep the WSL backend available. Reduce spoken
progress delays and accept common explicit greetings without expanding
automatic action authority.

## Architecture

Explicit Enter -> native Windows Python worker via WSL interop ->
selected/default PortAudio input -> seven seconds PCM WAV in stdout ->
local WSL format validation and FFmpeg mono/16k resample -> existing
Silero VAD / Whisper -> deterministic policy -> agent -> optional Piper.

Install sounddevice==0.5.3 in a dedicated Windows Python virtual
environment under C:\AlbertIQ\runtime\windows-audio\venv (native Python
availability previously verified on MAXIOMEN). No new LLM, no downloads at
runtime. Device list is explicit and does not capture audio. The owner
selects the physical microphone using --mic-device index; if omitted,
the Windows PortAudio default input is used. Reject obvious monitor and
loopback names; this heuristic is not proof of physical source identity.
No persistent recording, remote capture, or automatic recovery retry.
Only the fixed-window VAD mode is supported by the native backend.
Native worker captures exact frames at device-default sample rate (8–96
kHz) mono, or stereo if mono is unsupported; reject overflow. Validate
PCM WAV envelope and duration before conversion; output exactly 224000
bytes. Accepted native WAV capped at 3 MiB. Subprocess capture timeout
22 s, resample timeout 10 s; reject gross wall/sample timing discrepancy.
No OS-level continuous resource guarantee or proof of native timeout
cleanup. The Windows worker path is fixed for MAXIOMEN's C:\AlbertIQ
checkout. Actual input compatibility, native device selection and
latency remain target validation items.

--brief-voice skips spoken progress announcements only and still prints
them as text. Final response is spoken. This avoids two sequential Piper
calls in the previously measured query without claiming Piper startup
cost or future latency. Existing speech behavior remains default.
Recognize explicit leading "hola albert", "buen dia albert", "che albert"
and similar greeting prefixes; broaden deterministic dollar-query verbs
to dame/decime/dime. Automatic authorization remains read-only, named
address + safe text guard + VAD endpoint required. No new media authority,
identity or wake word. No change to EXP-002 formal gates.

Sources:
- https://pypi.org/project/sounddevice/0.5.3/
- https://python-sounddevice.readthedocs.io/en/0.5.3/installation.html
- https://python-sounddevice.readthedocs.io/en/0.5.3/api/

## Tests and acceptance

15 new offline tests (147 total development tests) cover native WAV bounds,
mocked exact worker capture, overflow rejection, monitor rejection, fixed
native launch/resampling, invalid device, timeout, missing runtime,
invalid/too-fast capture, VAD reuse, greeting policy and brief speech.
No real PortAudio device, Windows Python runtime, or target audio tested.

Target install (run from WSL):
```bash
powershell.exe -NoProfile -Command '$p=Get-Command python.exe -CommandType Application -All | Where-Object { $_.Source -notmatch "\\WindowsApps\\" } | Select-Object -First 1; if ($null -eq $p) { Write-Output "Native Python not found"; exit 1 }; & $p.Source -m venv "C:\AlbertIQ\runtime\windows-audio\venv"; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & "C:\AlbertIQ\runtime\windows-audio\venv\Scripts\python.exe" -m pip install "sounddevice==0.5.3"'
```

Explicit device inventory (does not activate capture):
```bash
/mnt/c/AlbertIQ/runtime/windows-audio/venv/Scripts/python.exe -B 'C:\AlbertIQ\experiments\POC-001\windows_mic_worker.py' --list
```

Target probe (default input; add --device N if necessary):
```bash
python3 -B -m unittest -q
python3 -B stt_agent.py --backend windows
```

Target interactive:
```bash
python3 -B albert.py --llm --speak --voice piper --brief-voice --mic --mic-backend windows --voice-auto --metrics --interactive
```

Try "Hola Albert, dame la cotización del dólar". Confirm accurate
transcription, no manual confirmation for qualifying read-only requests,
audible final response and latency improvement. Repeat at least five
captures and compare failure frequency and elapsed metrics to WSL input.
Do not assert reliability from one success.
