"""H4.6-B candidate PCM16 trim, with bounded adaptive-capture support."""
from array import array
import math
import sys

from stt_worker import RATE, MAX_PCM

PROFILE = "trim_600_1100"
FRAME = 320


def trim_pcm(pcm):
    """Return PCM with 600/1100 ms margins; never amplify or invent audio."""
    if not isinstance(pcm, bytes) or len(pcm) % 2 or not RATE * 2 <= len(pcm) <= MAX_PCM:
        return pcm
    signal = array("h")
    signal.frombytes(pcm)
    if sys.byteorder != "little":
        signal.byteswap()
    energy = []
    for i in range(0, len(signal), FRAME):
        block = signal[i:i + FRAME]
        energy.append(math.sqrt(sum(v * v for v in block) / len(block)))
    quiet = sorted(energy)[len(energy) // 5]
    threshold = max(20.0, quiet * 3, max(energy) * 0.06)
    active = [i for i, rms in enumerate(energy) if rms >= threshold]
    if not active:
        return pcm
    start = max(0, active[0] * FRAME - 600 * RATE // 1000)
    end = min(len(signal), (active[-1] + 1) * FRAME + 1100 * RATE // 1000)
    # Runtime recognizers require at least one second of PCM.
    if end - start < RATE:
        return pcm
    return pcm[start * 2:end * 2]
