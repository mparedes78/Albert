# POC-001-H3.1 — Voice input to contextual dialogue

## Objective and hypothesis

The owner reported successful H-R2 greeting, clarification, contextual rock search, typed confirmation and accepted public YouTube results launch on MAXIOMEN (243/243 tests). H3.1 isolates voice input integration. The hypothesis is that the same dialogue session can accept Parakeet utterances without modifying the model, agent authorization or contextual state machine.

## Architecture and requirements

- Use the existing native Windows microphone endpoint and session-owned resident Parakeet worker.
- Explicit Enter starts one capture. No always-on capture, wake-word detector, or speaker verification.
- Default adaptive capture must report SPEECH_END for an utterance to enter dialogue. A maximum-duration or failed capture must not mutate dialogue state. The optional fixed-window diagnostic does not prove utterance completeness.
- Both written and transcribed turns use the existing H-R2 conversation object. The explicit push-to-talk interaction addresses Albert; repeated use of a wake word is unnecessary.
- A pending action is confirmed or corrected through typed input only; the microphone is not opened by the bridge while awaiting confirmation. Blank confirmation cancels.
- No new actions, private account access, persistent audio/transcript storage, new model or dependency. The existing local inference transport and independent authorization remain unchanged.
- The microphone backend is unchanged; intermittent native capture failures previously observed may still occur. No automatic retry or hidden fixed-window fallback.
- Speech synthesis and voice confirmation are deferred to H3.2/H3.3. Continuous active listening is deferred to H3.4.

## Execution and acceptance

From WSL2, with the existing Windows audio runtime, local Parakeet model and Ollama available:

```bash
python3 -B -m unittest -q
python3 -B voice_conversation.py --device 1 --metrics
```

Verify the device index on the target if the default hardware changes. Wait for the microphone-ready message before speaking. Test a greeting, a music request, an artist clarification without repeating Albert, then inspect the proposal and type s or n. Repeat with hardware and exchange-rate requests. Test cancellation and correction. Record capture and transcription timing, dialogue timing and sampled STT worker RSS. Do not infer whole-system resource usage from the STT worker RSS.

Offline acceptance: unchanged regression suites plus bridge tests pass. Target acceptance: ten consecutive spoken turns across multiple dialogue sequences, no capture failure in the accepted sequence, correct clarification context and no actions without typed confirmation. No formal EXP-002 or EXP-003 gates are changed.

## Evidence and limitations

251/251 offline tests passed, including eight bridge-specific tests with simulated capture and dialogue. Target voice smoke and ten-turn acceptance are NOT RUN. ASR accuracy, native microphone stability, memory utilization and latency are target-dependent. No performance superiority is claimed.
