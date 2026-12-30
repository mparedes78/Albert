"""WSL-to-native Windows microphone bridge; validate and convert in memory."""
import io
import subprocess
import time
import wave

NATIVE_PYTHON="/mnt/c/AlbertIQ/runtime/windows-audio/venv/Scripts/python.exe"
NATIVE_WORKER=r"C:\AlbertIQ\experiments\POC-001\windows_mic_worker.py"
FFMPEG="/usr/bin/ffmpeg"
NATIVE_TIMEOUT=22
MAX_NATIVE_WAV=3*1024*1024
RATE=16000
SECONDS=7
PCM_SIZE=RATE*SECONDS*2


def valid_native_wav(raw):
    if not isinstance(raw,bytes) or not 44<=len(raw)<=MAX_NATIVE_WAV:
        return False
    try:
        with wave.open(io.BytesIO(raw),"rb") as wav:
            rate=wav.getframerate()
            channels=wav.getnchannels()
            frames=wav.getnframes()
            if not 8000<=rate<=96000 or channels not in (1,2) or wav.getsampwidth()!=2 or frames!=rate*SECONDS:
                return False
            return len(wav.readframes(frames))==frames*channels*2
    except (wave.Error,EOFError,ValueError):
        return False


def capture_windows(device=None):
    started=time.monotonic()
    def result(status,pcm,reason):
        return status,pcm,reason,round((time.monotonic()-started)*1000)
    args=[NATIVE_PYTHON,"-B",NATIVE_WORKER]
    if device is not None:
        if type(device) is not int or not 0<=device<=255:
            return result("CAPTURE_FAILED",None,"native-device-invalid")
        args.extend(["--device",str(device)])
    try:
        native=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,timeout=NATIVE_TIMEOUT,shell=False,check=False)
    except subprocess.TimeoutExpired:
        return result("CAPTURE_FAILED",None,"native-capture-timeout")
    except OSError:
        return result("CAPTURE_FAILED",None,"native-launcher-unavailable")
    if native.returncode:
        return result("CAPTURE_FAILED",None,f"native-capture-exit-{native.returncode}")
    if not valid_native_wav(native.stdout):
        return result("CAPTURE_FAILED",None,"native-invalid-wav")
    if time.monotonic()-started<SECONDS*0.75:
        return result("CAPTURE_FAILED",None,"native-capture-too-fast")
    try:
        pcm=subprocess.run([FFMPEG,"-nostdin","-hide_banner","-loglevel","error",
                            "-f","wav","-i","pipe:0","-ac","1","-ar",str(RATE),
                            "-c:a","pcm_s16le","-f","s16le","pipe:1"],
                           input=native.stdout,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           timeout=10,shell=False,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return result("CAPTURE_FAILED",None,"native-resample-failed")
    if pcm.returncode or len(pcm.stdout)!=PCM_SIZE:
        return result("CAPTURE_FAILED",None,"native-resample-size")
    return result("CAPTURED",pcm.stdout,"NATIVE_FIXED_WINDOW")
