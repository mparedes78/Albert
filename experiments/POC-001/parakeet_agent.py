"""Parakeet fixed-window capture adapter for Albert; no action authorization."""
from dataclasses import dataclass
import time
from stt_agent import Transcript, capture_input, audio_levels, normalize_pcm
from stt_worker import RATE
from parakeet_probe import recognize
from stt_trim_profile import trim_pcm, PROFILE


@dataclass(frozen=True)
class ParakeetTranscript(Transcript):
    worker_peak_rss_bytes: int = 0
    endpoint_quiet_ms: int = 0
    capture_return_to_transcript_ms: int | None = None
    stt_profile: str = "baseline"
    stt_input_ms: int = 0
    preprocess_ms: float = 0.0


def listen(backend="windows", device=None, normalize_audio=False, adaptive=False, resident=None, continuous=False, on_ready=None, idle_seconds=None, trim_audio=False):
    quiet=0
    if adaptive:
        from windows_endpoint_agent import capture_windows_endpoint
        options={}
        if continuous:
            options["continuous"]=True
        if on_ready is not None:
            options["on_ready"]=on_ready
        if idle_seconds is not None:
            options["idle_seconds"]=idle_seconds
        status,pcm,reason,elapsed,quiet=capture_windows_endpoint(device,**options)
    else:
        status, pcm, reason, elapsed = capture_input("vad-fixed", backend, device)
    capture_returned = time.monotonic()
    if status != "CAPTURED":
        return ParakeetTranscript(status, capture_reason=reason, capture_ms=elapsed)
    if continuous and reason!="SPEECH_END":
        return ParakeetTranscript("INCOMPLETE_UTTERANCE",capture_reason=reason,capture_ms=elapsed)
    rms, peak = audio_levels(pcm)
    source_ms = len(pcm)*1000//(RATE*2)
    profile = "baseline"
    preprocess_ms = 0.0
    if trim_audio and not normalize_audio and (not adaptive or reason == "SPEECH_END"):
        prep_start = time.monotonic()
        pcm = trim_pcm(pcm)
        preprocess_ms = round((time.monotonic()-prep_start)*1000, 3)
        profile = PROFILE
    if normalize_audio:
        pcm, _ = normalize_pcm(pcm)
    result = resident.recognize(pcm) if resident is not None else recognize(pcm)
    return ParakeetTranscript(
        status=result.status, text=result.text,
        capture_reason=reason if adaptive else "PARAKEET_FIXED_WINDOW", capture_ms=elapsed,
        audio_ms=source_ms, transcription_ms=result.elapsed_ms,
        stt_profile=profile, stt_input_ms=len(pcm)*1000//(RATE*2), preprocess_ms=preprocess_ms,
        rms=rms, peak=peak, worker_peak_rss_bytes=result.peak_rss_bytes, endpoint_quiet_ms=quiet,
        capture_return_to_transcript_ms=round((time.monotonic()-capture_returned)*1000))
