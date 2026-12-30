"""Explicit local microphone diagnostic; no agent dispatch or audio persistence."""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import time

from stt_agent import capture_input, audio_levels, normalize_pcm, transcribe_vad
from stt_worker import RATE, MAX_PCM

PYTHON = Path.home() / "AlbertIQ/runtime/parakeet/venv/bin/python"
WORKER = Path(__file__).resolve().with_name("parakeet_worker.py")


@dataclass(frozen=True)
class Result:
    status: str
    text: str = ""
    elapsed_ms: int = 0
    peak_rss_bytes: int = 0


def recognize(pcm):
    if not isinstance(pcm, bytes) or not RATE*2 <= len(pcm) <= MAX_PCM or len(pcm) % 2:
        return Result("INVALID_AUDIO")
    if audio_levels(pcm)[0] < 10:
        return Result("NO_SPEECH")
    start = time.monotonic()
    def elapsed():
        return round((time.monotonic()-start)*1000)
    try:
        run = subprocess.run([str(PYTHON), "-B", str(WORKER)], input=pcm,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=45, check=False, shell=False,
                             env={**os.environ, "OMP_NUM_THREADS":"4", "OPENBLAS_NUM_THREADS":"4"})
        if run.returncode or len(run.stdout) > 8192:
            return Result("MODEL_MISSING" if run.returncode == 3 else "TRANSCRIPTION_FAILED", elapsed_ms=elapsed())
        data = json.loads(run.stdout)
        if not isinstance(data, dict) or set(data) != {"text", "peak_rss_bytes"}:
            return Result("TRANSCRIPTION_FAILED", elapsed_ms=elapsed())
        text, rss = data["text"], data["peak_rss_bytes"]
        if not isinstance(text, str) or len(text)>512 or not all(c.isprintable() for c in text) or type(rss) is not int or rss <= 0:
            return Result("TRANSCRIPTION_FAILED", elapsed_ms=elapsed())
        if not any(c.isalpha() for c in text):
            return Result("NO_SPEECH", elapsed_ms=elapsed(), peak_rss_bytes=rss)
        return Result("TRANSCRIBED", text.strip(), elapsed(), rss)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return Result("TRANSCRIPTION_FAILED", elapsed_ms=elapsed())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("windows", "wsl"), default="windows")
    parser.add_argument("--device", type=int)
    parser.add_argument("--compare", action="store_true", help="Compare existing Whisper Small VAD pipeline with raw Parakeet on identical PCM")
    parser.add_argument("--normalize", action="store_true")
    args = parser.parse_args()
    if args.device is not None and (args.backend != "windows" or not 0 <= args.device <= 255):
        parser.error("Device must be a Windows index from 0 to 255")
    input("Presioná Enter para hablar durante 7 segundos. No se ejecutarán acciones.")
    print("Grabando ahora...", flush=True)
    status, pcm, reason, ms = capture_input("vad-fixed", args.backend, args.device)
    if status != "CAPTURED":
        print(f"STT: {status}; reason={reason}; capture_ms={ms}")
        return 2
    rms, peak = audio_levels(pcm)
    print(f"Same audio: capture_ms={ms}; rms={rms}; peak={peak}", flush=True)
    if args.normalize:
        pcm, gain = normalize_pcm(pcm)
        print(f"Normalization gain={gain:.2f}x", flush=True)
    if args.compare:
        start = time.monotonic()
        result = transcribe_vad(pcm, "small", False)
        print(f"Whisper Small (VAD): {result.status}; transcription_ms={round((time.monotonic()-start)*1000)}", flush=True)
        if result.status == "TRANSCRIBED":
            print("Max:", result.text, flush=True)
    result = recognize(pcm)
    print(f"Parakeet (full audio): {result.status}; transcription_ms={result.elapsed_ms}; worker_peak_rss_bytes={result.peak_rss_bytes}")
    if result.status == "TRANSCRIBED":
        print("Max:", result.text)
    return 0 if result.status=="TRANSCRIBED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
