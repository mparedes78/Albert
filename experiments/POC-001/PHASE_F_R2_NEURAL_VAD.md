# POC-001-F-R2 — Fixed-window capture with neural VAD

## Objective and corrective strategy

R1 energy endpointing was unreliable on the owner's headset. Restore a
predictable seven-second capture as the default, then evaluate speech
with the Silero VAD already distributed with faster-whisper 1.2.1.
Do not claim real-time neural endpointing. The previous energy mode
remains an opt-in experimental comparison (--capture-mode energy).
No new model or dependency download. No permanent microphone recording.

## Architecture and constraints

Explicit activation -> local WSLg RDPSource -> fixed seven-second FFmpeg
PCM capture -> validate duration/size/pace -> Silero speech timestamps ->
Whisper transcription -> independent authorization -> existing agents ->
optional speech output.

Accept 6–7 seconds of PCM, allowing a small final packet overshoot and
trimming only bytes beyond the nominal cap. Reject suspicious capture
wall time under 75% of audio duration rather than dispatch a potentially
buffered/stale transcript. This heuristic does not prove freshness.
Capture timeout 18 s. No automatic capture retries. Preserve source,
return-code and size diagnostics without audio files.

Use faster_whisper.vad.get_speech_timestamps with threshold 0.45,
minimum speech length 200 ms, minimum silence 500 ms and speech padding
150 ms. Transcription retains the built-in VAD filter. Report speech
duration, trailing silence, PCM RMS and peak. Silence/no speech -> no
dispatch. For --voice-auto, require the existing explicit Albert
prefix and read-only deterministic allowlist plus at least 700 ms of
VAD-indicated trailing silence; if the phrase might be clipped, require
manual review. Thresholds and VAD behavior need target tuning.
No change to identity, media authorization or EXP-002 gates.

Source: https://github.com/SYSTRAN/faster-whisper/blob/master/faster_whisper/vad.py

## Tests and acceptance

11 additional offline tests cover fixed capture, boundary overshoot,
short/accelerated capture and timeout, VAD metadata validation,
no speech, possible cutoff, read-only auto-confirmation, levels and
metrics; 132 total development tests passed.
Real Silero dependency behavior is not exercised by the offline fixtures.

```bash
python3 -B -m unittest -q
python3 -B stt_agent.py
python3 -B albert.py --llm --speak --voice piper --mic --voice-auto --metrics --interactive
```

Owner should start speaking immediately after the capture announcement,
speak clearly for roughly 3–5 seconds, and pause before the seven-second
window ends. Repeat several trials, inspect capture_ms, audio_ms,
speech_ms, trailing_silence_ms, rms and peak, then validate confirmed
voice replies. If capture fails, verify the physical Windows microphone
input/meter separately. Real VAD/transcription reliability and latency
are pending. True dynamic neural endpointing and wake word remain
separate subsequent research.
