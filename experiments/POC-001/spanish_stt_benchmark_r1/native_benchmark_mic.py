"""Native Windows PortAudio capture. No always-on capture or audio persistence."""
import argparse
import io
import json
import sys
import unicodedata
import wave

SECONDS=7
MAX_RATE=96000


def microphone_candidate(name):
    normalized="".join(c for c in unicodedata.normalize("NFKD",name.casefold())
                       if not unicodedata.combining(c))
    return not any(word in normalized for word in (
        "loopback","stereo mix","mezcla estereo","what u hear","what you hear","monitor"))


def capture(sd, index, ready=lambda: None):
    if index is None:
        index=int(sd.default.device[0])
    if index<0:
        raise ValueError("no default input")
    info=sd.query_devices(index)
    if not microphone_candidate(str(info["name"])) or info["max_input_channels"]<1:
        raise ValueError("not an allowed microphone candidate")
    rate=int(info["default_samplerate"])
    if not 8000<=rate<=MAX_RATE:
        raise ValueError("unsupported sample rate")
    channels=1
    try:
        sd.check_input_settings(device=index,channels=channels,dtype="int16",samplerate=rate)
    except sd.PortAudioError:
        if info["max_input_channels"]<2:
            raise
        channels=2
        sd.check_input_settings(device=index,channels=channels,dtype="int16",samplerate=rate)
    total=SECONDS*rate
    pcm=bytearray()
    with sd.RawInputStream(device=index, samplerate=rate, channels=channels, dtype="int16", latency="high") as stream:
        # Validate incoming frames before declaring readiness.
        good = 0
        for _ in range(20):
            count = rate // 10
            data, overflow = stream.read(count)
            good = good + 1 if not overflow and len(data) == count*channels*2 else 0
            if good == 2:
                break
        else:
            raise ValueError("unstable microphone startup")
        ready()
        remaining=total
        while remaining:
            count=min(1024,remaining)
            data,overflow=stream.read(count)
            if overflow or len(data)!=count*channels*2:
                raise ValueError("native input overflow or short frame")
            pcm.extend(data)
            remaining-=count
    output=io.BytesIO()
    with wave.open(output,"wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return output.getvalue()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list",action="store_true",help="List candidate Windows input devices without recording")
    parser.add_argument("--device",type=int,help="Explicit microphone index")
    args=parser.parse_args(argv)
    import sounddevice as sd
    if args.list:
        default=int(sd.default.device[0])
        devices=[{"index":i,"name":d["name"],"default":i==default,
                  "channels":d["max_input_channels"],"rate":d["default_samplerate"]}
                 for i,d in enumerate(sd.query_devices())
                 if d["max_input_channels"]>0 and microphone_candidate(d["name"])]
        print(json.dumps(devices,ensure_ascii=True),flush=True)
        return 0
    if args.device is not None and not 0<=args.device<=255:
        return 2
    try:
        raw=capture(sd,args.device,lambda: print(json.dumps({"event":"READY"}),flush=True))
    except (ValueError,OSError,sd.PortAudioError):
        return 3
    sys.stdout.buffer.write(raw)
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ImportError,ValueError,OSError,RuntimeError):
        sys.exit(1)
