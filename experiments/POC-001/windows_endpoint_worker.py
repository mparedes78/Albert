"""Explicit native microphone capture with a bounded energy endpoint."""
import argparse
from array import array
from collections import deque
import threading
import io
import json
import os
import sys
import time
import wave
from windows_mic_worker import microphone_candidate

FRAME_MS = 20
WAIT_FRAMES = 200
MAX_FRAMES = 600
END_FRAMES = 55
START_FRAMES = 3
ENERGY = 300
READ_FRAMES = 5  # 100 ms reads; endpoint still runs on 20 ms frames.
WARMUP_MAX_BLOCKS = 20
WARMUP_GOOD_BLOCKS = 2
IDLE_FRAMES = 3000  # 60 seconds of waiting before returning to manual control.
PREROLL_FRAMES = 25


class Endpoint:
    def __init__(self):
        self.count = self.loud_run = self.quiet = 0
        self.started = False
        self.reason = None

    def feed(self, frame):
        if self.reason:
            return self.reason
        samples = array("h")
        samples.frombytes(frame)
        if sys.byteorder != "little":
            samples.byteswap()
        if not samples:
            raise ValueError("empty frame")
        loud = sum(v*v for v in samples) >= len(samples)*ENERGY**2
        self.count += 1
        if not self.started:
            self.loud_run = self.loud_run+1 if loud else 0
            if self.loud_run >= START_FRAMES:
                self.started = True
            elif self.count >= WAIT_FRAMES:
                self.reason = "NO_SPEECH"
        else:
            self.quiet = 0 if loud else self.quiet+1
            if self.quiet >= END_FRAMES:
                self.reason = "SPEECH_END"
        if not self.reason and self.count >= MAX_FRAMES:
            self.reason = "MAX_DURATION" if self.started else "NO_SPEECH"
        return self.reason


class ContinuousEndpoint:
    """Energy-triggered single utterance with bounded rolling pre-roll."""
    def __init__(self,idle_seconds=60):
        if type(idle_seconds) is not int or not 1<=idle_seconds<=60:
            raise ValueError("invalid idle interval")
        self.idle_frames=idle_seconds*1000//FRAME_MS
        self.pre=deque(maxlen=PREROLL_FRAMES)
        self.pcm=bytearray()
        self.count=self.loud_run=self.quiet=self.idle=0
        self.started=False
        self.reason=None

    def feed(self,frame):
        if self.reason:
            return self.reason
        samples=array("h")
        samples.frombytes(frame)
        if sys.byteorder!="little":
            samples.byteswap()
        if not samples:
            raise ValueError("empty frame")
        loud=sum(v*v for v in samples)>=len(samples)*ENERGY**2
        if not self.started:
            self.idle+=1
            self.pre.append(frame)
            self.loud_run=self.loud_run+1 if loud else 0
            if self.loud_run>=START_FRAMES:
                self.started=True
                self.count=len(self.pre)
                self.pcm.extend(b"".join(self.pre))
                self.pre.clear()
            elif self.idle>=self.idle_frames:
                self.pre.clear()
                self.reason="IDLE_TIMEOUT"
        else:
            self.count+=1
            self.pcm.extend(frame)
            self.quiet=0 if loud else self.quiet+1
            if self.quiet>=END_FRAMES:
                self.reason="SPEECH_END"
            elif self.count>=MAX_FRAMES:
                self.reason="MAX_DURATION"
        return self.reason


class CaptureError(ValueError):
    pass


def capture(sd,index,ready=lambda discarded: None,continuous=False,cancelled=lambda:False,idle_seconds=60):
    if index is None:
        index=int(sd.default.device[0])
    if index < 0:
        raise ValueError("no input")
    info=sd.query_devices(index)
    if not microphone_candidate(str(info["name"])) or info["max_input_channels"]<1:
        raise ValueError("not a microphone candidate")
    rate=int(info["default_samplerate"])
    if not 8000<=rate<=96000 or rate%50:
        raise ValueError("unsupported sample rate")
    channels=1
    try:
        sd.check_input_settings(device=index,channels=1,dtype="int16",samplerate=rate)
    except sd.PortAudioError:
        if info["max_input_channels"]<2:
            raise
        channels=2
        sd.check_input_settings(device=index,channels=2,dtype="int16",samplerate=rate)
    frames=rate//50
    endpoint=ContinuousEndpoint(idle_seconds) if continuous else Endpoint()
    pcm=bytearray()
    start=time.monotonic()
    stage="stream-open"
    try:
        with sd.RawInputStream(device=index,samplerate=rate,channels=channels,dtype="int16",latency="high") as stream:
            stage="startup-read"
            good=discarded=0
            # Pre-ready validation is bounded and explicitly reported. No speech
            # may be requested until the parent receives the readiness event.
            for _ in range(WARMUP_MAX_BLOCKS):
                if cancelled():
                    raise CaptureError("capture-cancelled")
                data,overflow=stream.read(frames*READ_FRAMES)
                block=bytes(data)
                if overflow or len(block)!=frames*READ_FRAMES*channels*2:
                    discarded+=1
                    good=0
                else:
                    good+=1
                    if good>=WARMUP_GOOD_BLOCKS:
                        break
            else:
                raise CaptureError("startup-unstable")
            ready(discarded)
            stage="capture-read"
            begin=time.monotonic()
            width=frames*channels*2
            while not endpoint.reason:
                if cancelled():
                    raise CaptureError("capture-cancelled")
                if time.monotonic()-begin>(75 if continuous else 16):
                    raise CaptureError("capture-deadline")
                data,overflow=stream.read(frames*READ_FRAMES)
                block=bytes(data)
                if overflow:
                    raise CaptureError("capture-overflow")
                if len(block)!=width*READ_FRAMES:
                    raise CaptureError("capture-short-frame")
                for offset in range(0,len(block),width):
                    frame=block[offset:offset+width]
                    if not continuous:
                        pcm.extend(frame)
                    if endpoint.feed(frame):
                        break
            stage="stream-close"
    except sd.PortAudioError as exc:
        raise CaptureError(stage+"-portaudio") from exc
    except OSError as exc:
        raise CaptureError(stage+"-oserror") from exc
    if continuous:
        pcm=endpoint.pcm
    if time.monotonic()-start < (endpoint.idle if continuous and not endpoint.started else endpoint.count)*FRAME_MS/1000*0.75:
        raise CaptureError("capture-too-fast")
    header={"reason":endpoint.reason,"audio_ms":endpoint.count*FRAME_MS,
            "endpoint_quiet_ms":endpoint.quiet*FRAME_MS}
    if endpoint.reason in ("NO_SPEECH","IDLE_TIMEOUT"):
        return header,b""
    output=io.BytesIO()
    with wave.open(output,"wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return header,output.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",type=int)
    parser.add_argument("--continuous",action="store_true")
    parser.add_argument("--idle-seconds",type=int,default=60)
    args=parser.parse_args()
    if not 1<=args.idle_seconds<=60 or (not args.continuous and args.idle_seconds!=60):
        return 2
    if args.device is not None and not 0<=args.device<=255:
        return 2
    import sounddevice as sd
    def ready(discarded):
        sys.stdout.buffer.write(json.dumps({"event":"READY","startup_discarded_blocks":discarded}).encode("ascii")+b"\n")
        sys.stdout.buffer.flush()
    cancelled=threading.Event()
    if args.continuous:
        # Parent owns the pipe; EOF or any byte requests cancellation.
        def watch_parent():
            try:
                os.read(sys.stdin.fileno(),1)
            finally:
                cancelled.set()
        threading.Thread(target=watch_parent,daemon=True).start()
    try:
        header,wav=capture(sd,args.device,ready,args.continuous,cancelled.is_set,args.idle_seconds)
    except CaptureError as exc:
        sys.stdout.buffer.write(json.dumps({"error":str(exc)}).encode("ascii")+b"\n")
        sys.stdout.buffer.flush()
        return 3
    except (ValueError,OSError,sd.PortAudioError):
        sys.stdout.buffer.write(b'{"error":"device-or-format-error"}\n')
        sys.stdout.buffer.flush()
        return 3
    sys.stdout.buffer.write(json.dumps(header).encode("ascii")+b"\n"+wav)
    return 0


if __name__=="__main__":
    sys.exit(main())
