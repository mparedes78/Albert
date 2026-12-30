# POC-001-H3.4 — Foreground active listening

## Objective and baseline

The owner reported H3.3 voice confirmation working ("anduvo de 10"); 285 offline tests passed before this phase. H3.4 tests contextual voice interaction without pressing Enter, reusing the existing native Windows adaptive endpoint and resident Parakeet. The hypothesis is that explicit listening states can support natural multi-turn interaction while preserving deterministic action authorization.

## Requirements and architecture

- A separate, explicitly launched foreground active conversation program uses the existing native continuous endpoint, resident Parakeet and optional synchronous Piper.
- Standby listens for up to 60 seconds at a time, automatically rearming after silence; only a complete utterance with the existing exact leading Albert address enters the dialogue. Unaddressed standby audio is decoded locally but is not printed, stored in dialogue history or forwarded to the conversation model.
- After CHAT/CLARIFY or a recoverable dialogue failure, allow follow-ups without the name for 30 seconds after output. Ambient speech during this intentionally open conversational window can be interpreted; it is not speaker authentication. Expiry discards only the pending request, not the entire dialogue history.
- Pending action confirmation has a 20-second window after output. An affirmative must be a complete utterance explicitly addressed to Albert, for example "Albert, confirmo". A plain negative or ambiguous, missing, expired or truncated confirmation cancels the proposal. The existing independent authorization, expiry and agent policy remain in force. After action completion or cancellation, return to standby.
- The microphone closes after each detected utterance (including discarded ambient utterances) before interpretation or synchronous playback. It automatically reopens for the next capture. There is no full-duplex listening, barge-in, continuous open device across processing, speaker recognition, or dedicated wake-word model. Do not confuse local recognition of a name with verified identity.
- One fresh listening window is allowed after a recognized transient native capture error; a pending action is revoked first. A repeated/non-transient capture error stops the foreground session. Ctrl+C or "Albert, deja de escuchar" closes listening.
- Retain H3.3 push-to-talk as the fallback entry point. Add only an optional bounded idle interval to native transport and the existing adapter, plus a public request-discard method which leaves session history intact.
- No recording or transcript persistence, additional dependencies, model downloads, arbitrary actions or authenticated accounts.

## Test and acceptance

From WSL2 with the existing Windows audio runtime, local Parakeet, Piper and Ollama:

```bash
python3 -B -m unittest -q
python3 -B active_conversation.py --device 1 --speak --metrics
```

Wait for "A la escucha". Test unaddressed ambient words in standby, an Albert greeting, a follow-up music request without repeating the name, a genre/artist clarification, and explicit "Albert, confirmo" after the preview. Verify a bare affirmative cannot launch an action. After the action, start the next request with Albert. Test cancellation, timeout, stopping by voice and Ctrl+C, and rearming on a transient capture failure. Record capture time, transcription time, dialogue time, speech time, per-worker sampled RSS, number of retries, and any unexpected activations. The ten-turn end-to-end sequence must have no unapproved action, no unsupported interpretation and no capture failures for acceptance.

## Evidence and limitations

303/303 offline tests passed including 18 new active-dialogue, authorization, idle-bound, retry, playback-order and transport-stub tests. MAXIOMEN active listening smoke and ten-turn acceptance: NOT RUN. Actual recognition reliability, audio resource occupancy, native cleanup, cancellation/timeout timing, missed speech during processing, and response latency need target verification. Synchronous speech latency remains unchanged; separate Piper residency optimization is pending. This is a bounded foreground dialogue experiment, not a persistent always-on service. EXP-002 formal outcome unchanged.
