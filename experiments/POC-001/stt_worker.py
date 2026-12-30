"""Isolated, local multilingual Whisper transcription; raw PCM stdin."""
import json
import argparse
from pathlib import Path
import sys

RATE = 16000
SECONDS = 7
ADAPTIVE_SECONDS = 12
MAX_PCM = RATE * ADAPTIVE_SECONDS * 2
MODEL = Path.home() / "AlbertIQ/runtime/stt/model"
SMALL_MODEL = Path.home() / "AlbertIQ/runtime/stt/model-small"
CONTEXT = "Conversación en español de Argentina. Albert, YouTube, cotización del dólar, memoria RAM, GPU."
VAD_OPTIONS = {"threshold":0.45,"min_speech_duration_ms":200,"min_silence_duration_ms":500,"speech_pad_ms":150}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vad-detail",action="store_true")
    parser.add_argument("--model",choices=("base","small"),default="base")
    parser.add_argument("--context",action="store_true")
    args=parser.parse_args()
    model_path=SMALL_MODEL if args.model=="small" else MODEL
    if not all((model_path / filename).is_file() for filename in
               ("model.bin", "config.json", "tokenizer.json", "vocabulary.txt")):
        return 3
    pcm = sys.stdin.buffer.read(MAX_PCM + 1)
    if len(pcm) < RATE * 2 or len(pcm) > MAX_PCM or len(pcm) % 2:
        return 2
    import numpy as np
    from faster_whisper import WhisperModel
    audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    detailed = args.vad_detail
    metadata = {}
    if detailed:
        from faster_whisper.vad import get_speech_timestamps, VadOptions
        intervals = get_speech_timestamps(audio, vad_options=VadOptions(**VAD_OPTIONS))
        if not intervals:
            print(json.dumps({"text":"","speech_ms":0,"trailing_silence_ms":len(audio)*1000//RATE}),flush=True)
            return 0
        speech = sum(int(x["end"])-int(x["start"]) for x in intervals)
        tail = len(audio)-int(intervals[-1]["end"])
        metadata = {"speech_ms":max(0,speech*1000//RATE),
                    "trailing_silence_ms":max(0,tail*1000//RATE)}
    model = WhisperModel(str(model_path), device="cpu", compute_type="int8",
                         cpu_threads=4, num_workers=1, local_files_only=True)
    segments, _ = model.transcribe(audio, language="es", beam_size=1,
                                    vad_filter=True, vad_parameters=VAD_OPTIONS if detailed else None, condition_on_previous_text=False,
                                    initial_prompt=CONTEXT if args.context else None)
    text = " ".join(" ".join(segment.text.split()) for segment in segments
                    if segment.no_speech_prob < 0.6).strip()
    if len(text) > 512:
        return 2
    print(json.dumps({"text": text, **metadata}, ensure_ascii=True), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, ImportError, RuntimeError):
        sys.exit(1)
