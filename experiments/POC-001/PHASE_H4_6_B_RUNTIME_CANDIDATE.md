# POC-001 — H4.6-B Runtime Candidate

Date: 2026-12-26. Narrow follow-up to POC closure, authorized by the owner to use the measured signal-processing candidate.

- Profile: trim_600_1100; 600 ms pre-margin, 1100 ms post-margin, no gain.
- Reuses H4.6-B energy threshold and PCM16 slicing. Supports variable-length adaptive captures in addition to the seven-second benchmark input. The runtime retains at least one second, or falls back to the unmodified input. No detected energy also retains the input.
- Enable explicitly with voice_conversation.py --stt-trim. Default remains the baseline; active_conversation.py and voice authorization are unchanged. The new option rejects --voice-confirm.
- Metrics separate raw audio_ms, actual stt_input_ms, preprocess_ms, transcription_ms, and the selected stt_profile. RSS remains resident-worker RSS; capture and playback are not counted as inference.
- Prior paired benchmark: exact matches 14/20 -> 15/20; WER 14.63% -> 12.20%; median processing plus inference 155.79 -> 83.69 ms. These results apply to the fixed-window corpus, not to the new adaptive deployment.
- Acceptance: offline baseline and candidate tests pass, no change to action routing or authorization. 458 core tests passed in the workspace copy (446 prior + 12 new).
- Target live acceptance: NOT RUN. Adaptive capture accuracy and latency require owner smoke evaluation. No voice-authorization approval is claimed.
- No new dependencies, no new model, no EXP-002 or roadmap change. POC closure remains in force.
