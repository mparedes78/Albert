"""Explicit seven-second microphone capture via local WSLg, no audio files."""
from array import array
from dataclasses import dataclass
import json
import os
import selectors
import time
from pathlib import Path
import subprocess
import sys

from stt_worker import RATE, SECONDS, MAX_PCM, ADAPTIVE_SECONDS
from voice_endpoint import Endpoint, MAX_FRAMES

PULSE = "unix:/mnt/wslg/PulseServer"
SOURCE = "RDPSource"
PACTL = "/usr/bin/pactl"
FFMPEG = "/usr/bin/ffmpeg"
STT_PYTHON = Path.home() / "AlbertIQ/runtime/stt/venv/bin/python"
WORKER = Path(__file__).resolve().with_name("stt_worker.py")
CAPTURE_TIMEOUT = SECONDS + 8
TRANSCRIBE_TIMEOUT = 45


@dataclass(frozen=True)
class Transcript:
    status: str
    text: str = ""
    capture_reason: str = ""
    capture_ms: int = 0
    audio_ms: int = 0
    transcription_ms: int = 0
    speech_ms: int = 0
    trailing_silence_ms: int = 0
    rms: int = 0
    peak: int = 0


def microphone_env():
    env = os.environ.copy()
    env["PULSE_SERVER"] = PULSE
    return env


def mic_available():
    """Do not capture monitor/system audio or discover a remote Pulse server."""
    try:
        result = subprocess.run(
            [PACTL, "--server=" + PULSE, "list", "short", "sources"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=5, check=False, shell=False, env=microphone_env())
        if result.returncode != 0 or len(result.stdout) > 16384:
            return False
        return any(len(row.split()) >= 2 and row.split()[1] == SOURCE
                   for row in result.stdout.decode("utf-8").splitlines())
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        return False


def capture():
    """Capture only the explicit WSLg redirected microphone, for seven seconds."""
    if not mic_available():
        return "MICROPHONE_UNAVAILABLE", None
    try:
        result = subprocess.run(
            [FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error",
             "-f", "pulse", "-i", SOURCE, "-t", str(SECONDS), "-vn",
             "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le",
             "-f", "s16le", "pipe:1"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=CAPTURE_TIMEOUT, check=False, shell=False, env=microphone_env())
    except (OSError, subprocess.TimeoutExpired):
        return "CAPTURE_FAILED", None
    pcm = result.stdout
    if result.returncode or not RATE * 2 <= len(pcm) <= MAX_PCM or len(pcm) % 2:
        return "CAPTURE_FAILED", None
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    # Conservative digital-silence guard, not robust speech activity detection.
    if sum(sample * sample for sample in samples) / len(samples) < 50 ** 2:
        return "NO_SPEECH", None
    return "CAPTURED", pcm


def transcribe(pcm):
    if not isinstance(pcm, bytes) or not RATE * 2 <= len(pcm) <= MAX_PCM or len(pcm) % 2:
        return Transcript("INVALID_AUDIO")
    env = os.environ.copy()
    env.update({"HF_HUB_OFFLINE":"1", "TRANSFORMERS_OFFLINE":"1", "HF_HUB_DISABLE_TELEMETRY":"1"})
    try:
        result = subprocess.run(
            [str(STT_PYTHON), "-B", str(WORKER)], input=pcm,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=TRANSCRIBE_TIMEOUT, check=False, shell=False, env=env)
        if result.returncode or len(result.stdout) > 8192:
            return Transcript("TRANSCRIPTION_FAILED")
        record = json.loads(result.stdout)
        if not isinstance(record, dict) or set(record) != {"text"} or not isinstance(record["text"], str):
            return Transcript("TRANSCRIPTION_FAILED")
        text = record["text"].strip()
        if not text or not any(c.isalpha() for c in text):
            return Transcript("NO_SPEECH")
        if len(text) > 512 or not all(c.isprintable() for c in text):
            return Transcript("TRANSCRIPTION_FAILED")
        return Transcript("TRANSCRIBED", text)
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired):
        return Transcript("TRANSCRIPTION_FAILED")



def close_capture(proc):
    """Stop and reap only our FFmpeg child; never terminate audio services."""
    try:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        if proc.stdout is not None:
            proc.stdout.close()


def capture_adaptive():
    """Return status, bounded PCM, endpoint reason, and measured capture ms."""
    started = time.monotonic()
    def result(status, pcm, reason):
        return status, pcm, reason, round((time.monotonic()-started)*1000)
    if not mic_available():
        return result("MICROPHONE_UNAVAILABLE", None, "source-unavailable")
    detector = Endpoint()
    proc = None
    reason = "process-unavailable"
    clean = True
    try:
        proc = subprocess.Popen(
            [FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error",
             "-f", "pulse", "-i", SOURCE, "-t", str(ADAPTIVE_SECONDS),
             "-vn", "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le",
             "-flush_packets", "1", "-f", "s16le", "pipe:1"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            shell=False, env=microphone_env())
        deadline = time.monotonic() + ADAPTIVE_SECONDS + 8
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            while time.monotonic() < deadline:
                events = selector.select(max(0, min(0.25, deadline-time.monotonic())))
                if not events:
                    continue
                chunk = os.read(proc.stdout.fileno(), 4096)
                if not chunk:
                    # A natural FFmpeg EOF within one frame of the intended limit
                    # can be a truncated final frame, not a capture error.
                    code = proc.wait(timeout=2)
                    if code == 0 and detector.started and detector.count >= MAX_FRAMES-1:
                        reason = "MAX_DURATION"
                    else:
                        reason = f"early-eof-{code}"
                    break
                terminal = detector.feed(chunk)
                if terminal:
                    reason = terminal
                    break
            else:
                reason = "capture-deadline"
    except (OSError, ValueError, subprocess.TimeoutExpired):
        reason = "capture-process-error"
    finally:
        if proc is not None:
            clean = close_capture(proc)
    if not clean:
        return result("CAPTURE_FAILED", None, "cleanup-unverified")
    if reason == "NO_SPEECH":
        return result("NO_SPEECH", None, reason)
    pcm = detector.pcm()
    if reason not in ("SPEECH_END","MAX_DURATION") or not RATE*2 <= len(pcm) <= MAX_PCM:
        return result("CAPTURE_FAILED", None, reason)
    return result("CAPTURED", pcm, reason)



def capture_for_vad():
    """Fixed, independently bounded capture; no energy threshold or early stop."""
    started=time.monotonic()
    def result(status, pcm, reason):
        return status,pcm,reason,round((time.monotonic()-started)*1000)
    if not mic_available():
        return result("MICROPHONE_UNAVAILABLE",None,"source-unavailable")
    begin=time.monotonic()
    try:
        proc=subprocess.run(
            [FFMPEG,"-nostdin","-hide_banner","-loglevel","error",
             "-f","pulse","-i",SOURCE,"-t",str(SECONDS),
             "-ac","1","-ar",str(RATE),"-c:a","pcm_s16le","-f","s16le","pipe:1"],
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            timeout=SECONDS+11,check=False,shell=False,env=microphone_env())
    except subprocess.TimeoutExpired:
        return result("CAPTURE_FAILED",None,"fixed-timeout")
    except OSError:
        return result("CAPTURE_FAILED",None,"fixed-process-unavailable")
    elapsed=time.monotonic()-begin
    if proc.returncode:
        return result("CAPTURE_FAILED",None,f"fixed-exit-{proc.returncode}")
    pcm=proc.stdout
    # Tolerate a small final PCM packet overshoot; discard only samples beyond the cap.
    nominal=SECONDS*RATE*2
    if len(pcm)%2 or not 6*RATE*2<=len(pcm)<=nominal+RATE//2:
        return result("CAPTURE_FAILED",None,f"fixed-size-{len(pcm)}")
    pcm=pcm[:nominal]
    # A gross sample/wall-time mismatch is not evidence of a fresh capture.
    if elapsed < len(pcm)/(RATE*2)*0.75:
        return result("CAPTURE_FAILED",None,"fixed-capture-too-fast")
    return result("CAPTURED",pcm,"FIXED_WINDOW")


def audio_levels(pcm):
    values=array("h")
    values.frombytes(pcm)
    if sys.byteorder!="little":
        values.byteswap()
    if not values:
        return 0,0
    return round((sum(x*x for x in values)/len(values))**0.5),max(abs(x) for x in values)


def normalize_pcm(pcm):
    """Optional bounded gain; does not repair clipping or improve signal/noise."""
    rms,peak=audio_levels(pcm)
    if rms<10 or peak<150:
        return pcm,1.0
    gain=min(4.0,800/max(rms,1),30000/max(peak,1))
    samples=array("h")
    samples.frombytes(pcm)
    if sys.byteorder!="little":
        samples.byteswap()
    scaled=array("h",(max(-30000,min(30000,round(v*gain))) for v in samples))
    if sys.byteorder!="little":
        scaled.byteswap()
    return scaled.tobytes(),gain


def transcribe_vad(pcm,model="base",context=False):
    if not isinstance(pcm,bytes) or not RATE*2<=len(pcm)<=MAX_PCM or len(pcm)%2:
        return Transcript("INVALID_AUDIO")
    if model not in ("base","small"):
        return Transcript("TRANSCRIPTION_FAILED")
    duration=len(pcm)*1000//(RATE*2)
    env=os.environ.copy()
    env.update({"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1"})
    argv=[str(STT_PYTHON),"-B",str(WORKER),"--vad-detail"]
    if model!="base":
        argv.extend(["--model",model])
    if context:
        argv.append("--context")
    try:
        result=subprocess.run(
            argv,input=pcm,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            timeout=TRANSCRIBE_TIMEOUT,check=False,shell=False,env=env)
        if result.returncode or len(result.stdout)>8192:
            return Transcript("TRANSCRIPTION_FAILED")
        data=json.loads(result.stdout)
        if not isinstance(data,dict) or set(data)!={"text","speech_ms","trailing_silence_ms"}:
            return Transcript("TRANSCRIPTION_FAILED")
        text=data["text"]
        speech,tail=data["speech_ms"],data["trailing_silence_ms"]
        if not isinstance(text,str) or len(text)>512 or not all(c.isprintable() for c in text) or any(
                type(n) is not int or not 0<=n<=duration for n in (speech,tail)) or speech+tail>duration:
            return Transcript("TRANSCRIPTION_FAILED")
        if not text.strip() or not any(c.isalpha() for c in text) or speech<200:
            return Transcript("NO_SPEECH",speech_ms=speech,trailing_silence_ms=tail)
        reason="VAD_SPEECH_END" if tail>=700 else "FIXED_POSSIBLY_CUT_OFF"
        return Transcript("TRANSCRIBED",text.strip(),reason,speech_ms=speech,trailing_silence_ms=tail)
    except (OSError,ValueError,UnicodeError,subprocess.TimeoutExpired):
        return Transcript("TRANSCRIPTION_FAILED")


def capture_input(mode="vad-fixed",backend="wsl",device=None):
    if backend=="windows" and mode=="vad-fixed":
        from windows_mic_agent import capture_windows
        status,pcm,reason,elapsed=capture_windows(device)
    elif mode=="energy" and backend=="wsl":
        status,pcm,reason,elapsed=capture_adaptive()
    elif mode=="vad-fixed" and backend=="wsl":
        status,pcm,reason,elapsed=capture_for_vad()
    else:
        return "CAPTURE_FAILED",None,"unsupported-capture-mode",0
    return status,pcm,reason,elapsed


def listen(mode="vad-fixed",backend="wsl",device=None,model="base",normalize_audio=False,context=False):
    status,pcm,reason,elapsed=capture_input(mode,backend,device)
    if status!="CAPTURED":
        return Transcript(status,capture_reason=reason,capture_ms=elapsed)
    rms,peak=audio_levels(pcm)
    started=time.monotonic()
    if normalize_audio:
        pcm,_=normalize_pcm(pcm)
    if mode=="energy" and model=="base" and not context:
        transcript=transcribe(pcm)
    elif model=="base" and not context:
        transcript=transcribe_vad(pcm)
    else:
        transcript=transcribe_vad(pcm,model,context)
    return Transcript(transcript.status,transcript.text,transcript.capture_reason or reason,elapsed,
                      round(len(pcm)*1000/(RATE*2)),round((time.monotonic()-started)*1000),
                      transcript.speech_ms,transcript.trailing_silence_ms,rms,peak)


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend",choices=("wsl","windows"),default="wsl")
    parser.add_argument("--device",type=int)
    parser.add_argument("--model",choices=("base","small"),default="base")
    parser.add_argument("--normalize",action="store_true")
    parser.add_argument("--context",action="store_true")
    parser.add_argument("--compare",action="store_true",help="Compare Base and Small on the same in-memory audio")
    args=parser.parse_args()
    if args.device is not None and args.backend!="windows":
        parser.error("--device requires --backend windows")
    input("Presioná Enter para hablar durante 7 segundos. No se ejecutarán acciones.")
    print("Grabando ahora...",flush=True)
    if args.compare:
        status,pcm,reason,elapsed=capture_input("vad-fixed",args.backend,args.device)
        if status!="CAPTURED":
            print(f"STT: {status}; reason={reason}; capture_ms={elapsed}")
            raise SystemExit(2)
        rms,peak=audio_levels(pcm)
        print(f"Same audio: capture_ms={elapsed}; rms={rms}; peak={peak}")
        if args.normalize:
            pcm,gain=normalize_pcm(pcm)
            print(f"Normalization gain={gain:.2f}x")
        success=0
        for model in ("base","small"):
            start=time.monotonic()
            result=transcribe_vad(pcm,model,args.context)
            print(f"{model}: {result.status}; transcription_ms={round((time.monotonic()-start)*1000)}")
            if result.status=="TRANSCRIBED":
                success+=1
                print("Max:",result.text)
        raise SystemExit(0 if success==2 else 2)
    result=listen(backend=args.backend,device=args.device,model=args.model,
                  normalize_audio=args.normalize,context=args.context)
    print("STT:",result.status)
    print(f"Capture: {result.capture_reason}; capture_ms={result.capture_ms}; audio_ms={result.audio_ms}; transcription_ms={result.transcription_ms}; speech_ms={result.speech_ms}; trailing_silence_ms={result.trailing_silence_ms}; rms={result.rms}; peak={result.peak}")
    if result.status=="TRANSCRIBED":
        print("Max:",result.text)
    raise SystemExit(0 if result.status=="TRANSCRIBED" else 2)
