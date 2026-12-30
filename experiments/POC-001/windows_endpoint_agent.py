"""Bounded Windows energy-endpoint bridge, returning in-memory 16 kHz PCM."""
import io
import json
import os
import select
import subprocess
import time
import wave
from windows_mic_agent import NATIVE_PYTHON, FFMPEG, RATE

WORKER=r"C:\AlbertIQ\experiments\POC-001\windows_endpoint_worker.py"
MAX_WAV=5*1024*1024


def parse_record(raw):
    head,sep,wav=raw.partition(b"\n")
    if not sep or len(head)>512 or len(wav)>MAX_WAV:
        raise ValueError("invalid endpoint response")
    data=json.loads(head)
    if not isinstance(data,dict) or set(data)!={"reason","audio_ms","endpoint_quiet_ms"}:
        raise ValueError("invalid endpoint metadata")
    reason,ms,quiet=data["reason"],data["audio_ms"],data["endpoint_quiet_ms"]
    if reason not in ("NO_SPEECH","IDLE_TIMEOUT","SPEECH_END","MAX_DURATION") or type(ms) is not int or type(quiet) is not int or not 0<=quiet<=ms<=12000 or ms%20 or quiet%20:
        raise ValueError("invalid endpoint values")
    if reason=="IDLE_TIMEOUT":
        if wav or ms or quiet:
            raise ValueError("invalid idle record")
        return reason,ms,quiet,b""
    if reason=="NO_SPEECH":
        if wav or ms!=4000 or quiet:
            raise ValueError("invalid silence")
        return reason,ms,quiet,b""
    if reason=="SPEECH_END" and quiet!=1100 or reason=="MAX_DURATION" and ms!=12000:
        raise ValueError("invalid endpoint reason")
    with wave.open(io.BytesIO(wav),"rb") as audio:
        rate,channels,frames=audio.getframerate(),audio.getnchannels(),audio.getnframes()
        if not 8000<=rate<=96000 or channels not in (1,2) or audio.getsampwidth()!=2 or frames*1000!=rate*ms or len(audio.readframes(frames))!=frames*channels*2:
            raise ValueError("invalid wav")
    return reason,ms,quiet,wav


ERRORS={"capture-cancelled","startup-unstable","capture-deadline","capture-overflow","capture-short-frame","capture-too-fast","device-or-format-error"}
for stage in ("stream-open","startup-read","capture-read","stream-close"):
    ERRORS.update((stage+"-portaudio",stage+"-oserror"))


def read_event(proc,deadline):
    fd=proc.stdout.fileno()
    data=bytearray()
    while len(data)<=512:
        remaining=deadline-time.monotonic()
        if remaining<=0 or not select.select([fd],[],[],remaining)[0]:
            raise TimeoutError("native readiness deadline")
        ch=os.read(fd,1)
        if not ch:
            raise EOFError("native ended before readiness")
        if ch==b"\n":
            return json.loads(data)
        data.extend(ch)
    raise ValueError("native readiness message too large")


def error_reason(data):
    if isinstance(data,dict) and set(data)=={"error"} and isinstance(data["error"],str) and data["error"] in ERRORS:
        return "native-"+data["error"]
    return "native-endpoint-protocol"


def read_output(proc, deadline):
    fd=proc.stdout.fileno()
    result=bytearray()
    while True:
        remaining=deadline-time.monotonic()
        if remaining<=0 or not select.select([fd],[],[],remaining)[0]:
            raise TimeoutError("native capture deadline")
        chunk=os.read(fd,65536)
        if not chunk:
            proc.wait(timeout=max(0.1,deadline-time.monotonic()))
            return bytes(result)
        result.extend(chunk)
        if len(result)>MAX_WAV+513:
            raise ValueError("capture output oversized")


def capture_windows_endpoint(device=None, on_ready=None, continuous=False, idle_seconds=None):
    start=time.monotonic()
    def result(status,pcm,reason,quiet=0):
        return status,pcm,reason,round((time.monotonic()-start)*1000),quiet
    args=[NATIVE_PYTHON,"-B",WORKER]
    if device is not None:
        if type(device) is not int or not 0<=device<=255:
            return result("CAPTURE_FAILED",None,"native-device-invalid")
        args.extend(["--device",str(device)])
    if idle_seconds is not None and (not continuous or type(idle_seconds) is not int or not 1<=idle_seconds<=60):
        return result("CAPTURE_FAILED",None,"native-idle-invalid")
    if continuous:
        args.append("--continuous")
        if idle_seconds is not None:
            args.extend(["--idle-seconds",str(idle_seconds)])
    proc=None
    try:
        proc=subprocess.Popen(args,stdin=subprocess.PIPE if continuous else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0,shell=False)
        event=read_event(proc,start+10)
        if not isinstance(event,dict) or set(event)!={"event","startup_discarded_blocks"} or event["event"]!="READY" or type(event["startup_discarded_blocks"]) is not int or not 0<=event["startup_discarded_blocks"]<=20:
            return result("CAPTURE_FAILED",None,error_reason(event))
        if on_ready is None:
            print("Albert: Micrófono activo. Decí Albert y tu pedido (Ctrl+C para salir)." if continuous else "Albert: Escuchando. Hablá y hacé una pausa al terminar...",flush=True)
            print(f"[mic] startup_discarded_blocks={event['startup_discarded_blocks']}",flush=True)
        else:
            on_ready(event["startup_discarded_blocks"])
        if continuous:
            raw=read_output(proc,time.monotonic()+(idle_seconds or 60)+18)
        else:
            raw,_=proc.communicate(timeout=18)
        if proc.returncode:
            try:
                reason=error_reason(json.loads(raw)) if len(raw)<=512 else "native-endpoint-protocol"
            except ValueError:
                reason="native-endpoint-protocol"
            return result("CAPTURE_FAILED",None,reason)
        reason,ms,quiet,wav=parse_record(raw)
        if time.monotonic()-start<ms/1000*0.75:
            return result("CAPTURE_FAILED",None,"native-capture-too-fast")
        if reason in ("NO_SPEECH","IDLE_TIMEOUT"):
            return result(reason,None,reason)
        converted=subprocess.run([FFMPEG,"-nostdin","-hide_banner","-loglevel","error","-f","wav","-i","pipe:0","-ac","1","-ar",str(RATE),"-c:a","pcm_s16le","-f","s16le","pipe:1"],input=wav,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,check=False,shell=False)
        if converted.returncode or len(converted.stdout)!=ms*RATE*2//1000:
            return result("CAPTURE_FAILED",None,"native-resample-size")
        return result("CAPTURED",converted.stdout,reason,quiet)
    except (OSError,ValueError,EOFError,wave.Error,subprocess.TimeoutExpired):
        return result("CAPTURE_FAILED",None,"native-endpoint-transport-or-timeout")
    finally:
        if proc is not None:
            if continuous and proc.stdin is not None:
                proc.stdin.close()
                if proc.poll() is None:
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
            if proc.poll() is None:
                proc.kill()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass
            proc.stdout.close()
