"""Bounded PCM energy endpoint detector; no model or microphone dependence."""
from array import array
from collections import deque
import sys

RATE = 16000
FRAME_MS = 20
FRAME_BYTES = RATE * FRAME_MS // 1000 * 2
PREROLL_FRAMES = 15
START_FRAMES = 3
WAIT_FRAMES = 200
END_FRAMES = 55
MAX_FRAMES = 600
ENERGY = 140


class Endpoint:
    def __init__(self):
        self.pending = bytearray()
        self.pre = deque(maxlen=PREROLL_FRAMES)
        self.audio = bytearray()
        self.count = 0
        self.loud_run = 0
        self.quiet = 0
        self.started = False
        self.reason = None

    def feed(self, data):
        """Supply bounded chunks; subsequent bytes ignored after terminal state."""
        if self.reason:
            return self.reason
        if len(data) > 8192:
            raise ValueError("input chunk exceeds capture bound")
        self.pending.extend(data)
        while len(self.pending) >= FRAME_BYTES and not self.reason:
            frame = bytes(self.pending[:FRAME_BYTES])
            del self.pending[:FRAME_BYTES]
            self.count += 1
            samples = array("h")
            samples.frombytes(frame)
            if sys.byteorder != "little":
                samples.byteswap()
            loud = sum(v*v for v in samples) >= ENERGY**2 * len(samples)
            if not self.started:
                self.pre.append(frame)
                self.loud_run = self.loud_run + 1 if loud else 0
                if self.loud_run >= START_FRAMES:
                    self.started = True
                    self.audio.extend(b"".join(self.pre))
                elif self.count >= WAIT_FRAMES:
                    self.reason = "NO_SPEECH"
            else:
                self.audio.extend(frame)
                self.quiet = 0 if loud else self.quiet + 1
                if self.quiet >= END_FRAMES:
                    self.reason = "SPEECH_END"
            if not self.reason and self.count >= MAX_FRAMES:
                self.reason = "MAX_DURATION" if self.started else "NO_SPEECH"
        if self.reason:
            self.pending.clear()
        return self.reason

    def pcm(self):
        return bytes(self.audio)
