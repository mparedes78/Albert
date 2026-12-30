"""Bounded local Parakeet inference, one-shot or framed resident mode."""
import argparse
import json
from pathlib import Path
import resource
import struct
import sys
from stt_worker import RATE, MAX_PCM

MODEL = Path.home() / "AlbertIQ/runtime/parakeet/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
FILES = ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")


def valid_pcm(pcm):
    return RATE*2 <= len(pcm) <= MAX_PCM and len(pcm)%2==0


def load():
    import sherpa_onnx
    encoder, decoder, joiner, tokens = (str(MODEL / name) for name in FILES)
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=encoder, decoder=decoder, joiner=joiner, tokens=tokens,
        model_type="nemo_transducer", num_threads=4, provider="cpu",
        decoding_method="greedy_search")


def decode(recognizer, pcm):
    import numpy as np
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    stream = recognizer.create_stream()
    stream.accept_waveform(RATE, audio)
    recognizer.decode_stream(stream)
    text = " ".join(stream.result.text.split())
    if len(text)>512 or not all(c.isprintable() for c in text):
        raise ValueError("invalid transcription")
    return {"text":text,"peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}


def resident(recognizer, source, output):
    print(json.dumps({"ready":True}),file=output,flush=True)
    while True:
        header=source.read(4)
        if not header:
            return 0
        if len(header)!=4:
            return 2
        n=struct.unpack("!I",header)[0]
        if not RATE*2<=n<=MAX_PCM or n%2:
            return 2
        pcm=source.read(n)
        if len(pcm)!=n:
            return 2
        print(json.dumps(decode(recognizer,pcm)),file=output,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resident",action="store_true")
    args=parser.parse_args()
    if not all((MODEL / name).is_file() for name in FILES):
        return 3
    if args.resident:
        return resident(load(),sys.stdin.buffer,sys.stdout)
    pcm=sys.stdin.buffer.read(MAX_PCM+1)
    if not valid_pcm(pcm):
        return 2
    print(json.dumps(decode(load(),pcm)),flush=True)
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,ImportError,RuntimeError,TypeError):
        sys.exit(1)
