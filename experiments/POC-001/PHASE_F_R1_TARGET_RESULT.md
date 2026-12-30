# POC-001-F-R1 — Target result

Owner reported unstable adaptive capture with headset. Logged attempts:
NO_SPEECH at capture wall times 9222, 1633, 8798 ms; one SPEECH_END
at 959 ms capture wall time with 2040 ms audio, STT 1108 ms, inaccurate
partial transcript and owner cancellation. No action executed on cancellation.
WSLg RDPSource volume reported 100%, 0 dB, mute no. The physical Windows
input device selection was not independently verified.
The audio-duration/wall-time mismatch suggests buffered audio or timing
irregularity; no root cause established. R1 adaptive capture is not
accepted for regular use. Retain as experimental comparison.
