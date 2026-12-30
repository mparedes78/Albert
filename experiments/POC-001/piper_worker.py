"""Isolated Piper process: bounded plaintext stdin, PCM WAV stdout."""
import io
from pathlib import Path
import sys
import wave

MAX_TEXT = 1200
MAX_WAV = 8 * 1024 * 1024


class BoundedBuffer(io.BytesIO):
    def write(self, chunk):
        if self.tell() + len(chunk) > MAX_WAV:
            raise ValueError("speech audio exceeds cap")
        return super().write(chunk)


def main():
    model = Path.home() / "AlbertIQ/runtime/piper/voices/es_ES-davefx-medium.onnx"
    if not model.is_file() or not Path(str(model) + ".json").is_file():
        return 3
    raw = sys.stdin.buffer.read(MAX_TEXT * 4 + 1)
    if len(raw) > MAX_TEXT * 4:
        return 2
    text = raw.decode("utf-8")
    if not text.strip() or len(text) > MAX_TEXT:
        return 2
    # The optional dependency is isolated in the dedicated Piper venv.
    from piper_tts import PiperVoice
    voice = PiperVoice.load(str(model), use_cuda=False)
    output = BoundedBuffer()
    with wave.open(output, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    sys.stdout.buffer.write(output.getvalue())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, ImportError):
        sys.exit(1)
