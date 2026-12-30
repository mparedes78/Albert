"""Isolated CPU batch inference with model and resource metrics."""
import argparse
import base64
import hashlib
import importlib.metadata
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

ROOT = Path.home() / "AlbertIQ/runtime/parakeet"
MODELS = {
    "parakeet": ("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8",
                 ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")),
    "canary": ("sherpa-onnx-nemo-canary-180m-flash-en-es-de-fr-int8",
               ("encoder.int8.onnx", "decoder.int8.onnx", "tokens.txt")),
}


def gpu_context():
    """Device-wide VRAM only; not attributable to the current process."""
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total",
                            "--format=csv,noheader,nounits"], capture_output=True,
                           text=True, timeout=3, check=True)
        return [{"used_mib": int(a), "total_mib": int(b)}
                for a,b in (line.split(",") for line in p.stdout.strip().splitlines())]
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def load(engine):
    import sherpa_onnx as s
    name, files = MODELS[engine]
    paths = {f: str(ROOT/name/f) for f in files}
    common = dict(encoder=paths["encoder.int8.onnx"], decoder=paths["decoder.int8.onnx"],
                  tokens=paths["tokens.txt"], num_threads=4, provider="cpu",
                  decoding_method="greedy_search")
    if engine == "parakeet":
        return s.OfflineRecognizer.from_transducer(
            **common, joiner=paths["joiner.int8.onnx"], model_type="nemo_transducer")
    recognizer = s.OfflineRecognizer.from_nemo_canary(**common)
    # Official Python example configures the source and target on the recognizer.
    recognizer.recognizer.set_config(config=s.OfflineRecognizerConfig(
        model_config=s.OfflineModelConfig(canary=s.OfflineCanaryModelConfig(
            src_lang="es", tgt_lang="es", use_pnc=True))))
    return recognizer


def decode(recognizer, pcm):
    import numpy as np
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    start = time.perf_counter_ns()
    stream = recognizer.create_stream()
    stream.accept_waveform(16000, audio)
    recognizer.decode_stream(stream)
    ms = (time.perf_counter_ns() - start) / 1e6
    return {"text": stream.result.text.strip(), "inference_ms": round(ms,3)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=MODELS)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    name, files = MODELS[args.engine]
    manifest = []
    for f in files:
        p = ROOT/name/f
        with p.open("rb") as fd:
            manifest.append({"name":f,"bytes":p.stat().st_size,
                             "sha256":hashlib.file_digest(fd,"sha256").hexdigest()})
    if args.check:
        import sherpa_onnx
        method = "from_nemo_canary" if args.engine == "canary" else "from_transducer"
        if not hasattr(sherpa_onnx.OfflineRecognizer, method):
            raise RuntimeError(f"Missing runtime method {method}")
        print(json.dumps({"model":name,"files":manifest}))
        return
    gpu_before = gpu_context()
    import sherpa_onnx
    import numpy
    start = time.perf_counter_ns()
    recognizer = load(args.engine)
    load_ms = (time.perf_counter_ns()-start)/1e6
    gpu_loaded = gpu_context()
    metadata = {"model":name,"provider":"cpu","threads":4,
                "language":"es" if args.engine=="canary" else "auto",
                "sherpa_onnx":importlib.metadata.version("sherpa-onnx"),
                "numpy":numpy.__version__, "files":manifest,
                "model_load_ms":round(load_ms,3),
                "device_wide_vram":{"before":gpu_before,"loaded":gpu_loaded},
                "process_vram":"NOT_MEASURED; CPU provider requested"}
    print(json.dumps({"event":"READY","metadata":metadata}),flush=True)
    first = True
    for line in sys.stdin.buffer:
        if len(line)>400000:
            raise ValueError("Request oversized")
        request=json.loads(line)
        if request=={"event":"FINISH"}:
            print(json.dumps({"event":"FINISHED","worker_peak_rss_bytes":rss(),
                              "device_wide_vram_after":gpu_context()}),flush=True)
            break
        pcm=base64.b64decode(request["pcm"],validate=True)
        if not 12800 <= len(pcm) <= 224000 or len(pcm)%2:
            raise ValueError("Invalid bounded PCM")
        first_ms=None
        if first:
            first_ms=decode(recognizer,pcm)["inference_ms"]
            first=False
        row=decode(recognizer,pcm)
        print(json.dumps({"event":"TRANSCRIPT","case_id":request["case_id"],"profile":request["profile"],
                          **row,"first_inference_ms":first_ms,
                          "worker_peak_rss_bytes":rss()},ensure_ascii=False),flush=True)


if __name__ == "__main__":
    main()
