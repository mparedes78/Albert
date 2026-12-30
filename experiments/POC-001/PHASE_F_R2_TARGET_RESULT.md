# POC-001-F-R2 — Target result

132/132 target tests passed (0.116 s). First probe failed with
fixed-size-101008, capture_ms=8384, equivalent to about 3.16 s of PCM
instead of seven seconds. The next interactive capture succeeded:
capture_ms=7393, audio_ms=7000, transcription_ms=1209,
speech_ms=3788, trailing_silence_ms=2882, rms=336, peak=3092,
reason=VAD_SPEECH_END. Transcription: "Hola Albert, dame la cortización
del dólar". Owner confirmed the greeting was intentional. Original
auto-confirmation rejected the greeting, so owner confirmed manually.
Qwen local inference 3331 ms, speech announcements 3804 and 4976 ms,
exchange-rate agent 243 ms, total dispatch 12376 ms. Stage times are
nested; capture + transcription + dispatch ~20.98 s, excluding human
confirmation and final spoken response. No claim of root cause, stable
WSLg capture, optimal model accuracy or measured Piper startup cost.
