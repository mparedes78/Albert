"""Fixed window native capture with actual post-startup readiness event."""
import os
import subprocess
import time
from pathlib import PureWindowsPath

def capture_ready(device, on_ready):
    from windows_mic_agent import NATIVE_PYTHON, NATIVE_WORKER, FFMPEG, valid_native_wav
    from windows_endpoint_agent import read_event, read_output
    worker = str(PureWindowsPath(NATIVE_WORKER).parent /
                 "spanish_stt_benchmark_r1" / "native_benchmark_mic.py")
    start = time.monotonic()
    proc = None
    ready_ms = None

    def result(status, pcm, reason):
        return status, pcm, reason, round((time.monotonic()-start)*1000), ready_ms

    try:
        proc = subprocess.Popen([NATIVE_PYTHON,"-B",worker,"--device",str(device)],
                                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL,bufsize=0)
        if read_event(proc,start+10) != {"event":"READY"}:
            return result("CAPTURE_FAILED",None,"native-ready-invalid")
        ready_ms = round((time.monotonic()-start)*1000)
        on_ready()
        ready_at = time.monotonic()
        wav = read_output(proc,ready_at+15)
        if proc.returncode or not valid_native_wav(wav):
            return result("CAPTURE_FAILED",None,"native-invalid-wav-or-exit")
        if time.monotonic()-ready_at<5.25:
            return result("CAPTURE_FAILED",None,"native-capture-too-fast")
        converted = subprocess.run([FFMPEG,"-nostdin","-hide_banner","-loglevel","error",
                "-f","wav","-i","pipe:0","-ac","1","-ar","16000","-c:a","pcm_s16le",
                "-f","s16le","pipe:1"],input=wav,stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,timeout=10)
        if converted.returncode or len(converted.stdout)!=224000:
            return result("CAPTURE_FAILED",None,"native-resample-failed")
        return result("CAPTURED",converted.stdout,"READY_FIXED_WINDOW")
    except (OSError,ValueError,TimeoutError,EOFError,subprocess.SubprocessError):
        return result("CAPTURE_FAILED",None,"native-transport-or-timeout")
    finally:
        if proc is not None:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=3)
            proc.stdout.close()
