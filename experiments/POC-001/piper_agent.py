"""Local CPU Piper synthesis and native Windows WAV playback."""
from dataclasses import dataclass
import base64
import io
from pathlib import Path
import subprocess
import re
import time
import wave

from speech_agent import MAX_TEXT, POWERSHELL
from piper_worker import MAX_WAV

ROOT = Path.home() / "AlbertIQ/runtime/piper"
PYTHON = ROOT / "venv/bin/python"
WORKER = Path(__file__).resolve().with_name("piper_worker.py")
SYNTH_TIMEOUT = 60
PLAY_TIMEOUT = 100
MAX_SECONDS = 90
PLAY_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$stream = $null
$player = $null
try {
    $encoded = [Console]::In.ReadToEnd()
    if ($encoded.Length -gt 11184812) { exit 2 }
    $bytes = [Convert]::FromBase64String($encoded)
    if ($bytes.Length -gt 8388608) { exit 2 }
    $stream = [System.IO.MemoryStream]::new([byte[]]$bytes)
    $player = [System.Media.SoundPlayer]::new($stream)
    $player.Load()
    $player.PlaySync()
    exit 0
} catch {
    exit 1
} finally {
    if ($null -ne $player) { $player.Dispose() }
    if ($null -ne $stream) { $stream.Dispose() }
}
"""
ENCODED_PLAY_SCRIPT = base64.b64encode(PLAY_SCRIPT.encode("utf-16-le")).decode("ascii")


def valid_wav(raw):
    if not isinstance(raw, bytes) or not 44 <= len(raw) <= MAX_WAV:
        return False
    try:
        with wave.open(io.BytesIO(raw), "rb") as wav:
            frames, rate = wav.getnframes(), wav.getframerate()
            if (wav.getnchannels() != 1 or wav.getsampwidth() != 2 or
                not 8000 <= rate <= 48000 or not 0 < frames <= rate * MAX_SECONDS):
                return False
            return len(wav.readframes(frames)) == frames * 2
    except (wave.Error, EOFError, ValueError):
        return False


def synthesize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        return None
    try:
        result = subprocess.run(
            [str(PYTHON), "-B", str(WORKER)],
            input=text.encode("utf-8"), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=SYNTH_TIMEOUT,
            shell=False, check=False,
        )
        if result.returncode == 0 and valid_wav(result.stdout):
            return result.stdout
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        pass
    return None


def play(raw):
    if not valid_wav(raw):
        return False
    try:
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-EncodedCommand", ENCODED_PLAY_SCRIPT],
            input=base64.b64encode(raw), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=PLAY_TIMEOUT,
            shell=False, check=False,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def speak(text):
    raw = synthesize(text)
    return raw is not None and play(raw)


# A separate fixed script preserves the existing legacy playback API.
PROFILE_PLAY_SCRIPT = PLAY_SCRIPT.replace(
    "$stream = $null", "$timer = [System.Diagnostics.Stopwatch]::StartNew()\n$stream = $null", 1
).replace(
    "    $player.PlaySync()\n",
    "    $before = $timer.ElapsedMilliseconds\n"
    "    $player.PlaySync()\n"
    "    $after = $timer.ElapsedMilliseconds\n"
    "    [Console]::WriteLine(('ALBERT_TIMING_V1 {0} {1}' -f $before, ($after - $before)))\n", 1
)
ENCODED_PROFILE_PLAY_SCRIPT = base64.b64encode(PROFILE_PLAY_SCRIPT.encode("utf-16-le")).decode("ascii")


@dataclass(frozen=True)
class PlaybackTiming:
    ok: bool
    wall_ms: int
    native_prepare_ms: int | None = None
    native_play_sync_ms: int | None = None


@dataclass(frozen=True)
class SpeechTiming:
    ok: bool
    tts_synthesis_ms: int
    wav_duration_ms: int | None = None
    playback_invocation_offset_ms: int | None = None
    playback_wall_ms: int | None = None
    native_prepare_ms: int | None = None
    native_play_sync_ms: int | None = None


def wav_duration_ms(raw):
    if not valid_wav(raw):
        return None
    with wave.open(io.BytesIO(raw), "rb") as wav:
        return round(wav.getnframes() * 1000 / wav.getframerate())


def play_profiled(raw, clock=time.monotonic):
    start = clock()
    if not valid_wav(raw):
        return PlaybackTiming(False, round((clock()-start)*1000))
    try:
        result = subprocess.run(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-EncodedCommand", ENCODED_PROFILE_PLAY_SCRIPT],
            input=base64.b64encode(raw), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=PLAY_TIMEOUT,
            shell=False, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return PlaybackTiming(False, round((clock()-start)*1000))
    wall = round((clock()-start)*1000)
    if result.returncode != 0:
        return PlaybackTiming(False, wall)
    # Only parse the fixed numeric marker; never retain subprocess output.
    raw_marker = result.stdout
    match = (re.fullmatch(rb"ALBERT_TIMING_V1 ([0-9]{1,8}) ([0-9]{1,8})[\r]?\n?", raw_marker)
             if isinstance(raw_marker, bytes) and len(raw_marker) <= 128 else None)
    if match:
        prepare, sync = map(int, match.groups())
        if prepare + sync <= wall + 2:
            return PlaybackTiming(True, wall, prepare, sync)
    # Playback completion and timing availability are separate properties.
    return PlaybackTiming(True, wall)


def speak_profiled(text, clock=time.monotonic):
    start = clock()
    raw = synthesize(text)
    synthesis = round((clock()-start)*1000)
    duration = wav_duration_ms(raw)
    if duration is None:
        return SpeechTiming(False, synthesis)
    invocation = round((clock()-start)*1000)
    played = play_profiled(raw, clock=clock)
    return SpeechTiming(played.ok, synthesis, duration, invocation,
                        played.wall_ms, played.native_prepare_ms, played.native_play_sync_ms)


if __name__ == "__main__":
    raw = synthesize("Hola Max. Soy Albert. Esta es una prueba de voz local.")
    if raw is None:
        print("PIPER-SYNTHESIS: FAILED")
        raise SystemExit(2)
    print(f"PIPER-SYNTHESIS: PASS; WAV bytes: {len(raw)}")
    if not play(raw):
        print("WINDOWS-PLAYBACK: FAILED")
        raise SystemExit(3)
    print("WINDOWS-PLAYBACK: CALL-COMPLETED; audible output requires owner confirmation")
