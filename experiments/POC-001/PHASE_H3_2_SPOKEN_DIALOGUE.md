# POC-001-H3.2 — Conversational speech output

## Objective and hypothesis

The owner reported H3.1-R2 successful greeting, music clarification, contextual public search and typed confirmation, with three valid endpoint captures (119–195 ms resident transcription). This is a successful scenario, not the full ten-turn H3.1 acceptance. H3.2 tests whether the existing local Piper adapter can deliver contextual dialogue replies without simultaneous microphone capture or changing authorization.

## Architecture and requirements

- Optional --speak enables the existing synchronous local Piper synthesis and Windows WAV playback adapter. The default remains text-only.
- Print the full dialogue result first, speak it once, then prompt for the next turn. A confirmation uses the exact preview and a spoken request for typed confirmation, not CLI syntax.
- No microphone capture is started during synthesis/playback. There is no background capture or wake word. Confirmation remains typed.
- The existing speech text limit applies. Overlong messages are displayed in full and a short spoken notice directs the user to the display; no truncated proposal is treated as complete.
- A speech failure disables speech for the remainder of the session, preserving text and dialogue context. No automatic replay, new dependency, model, account, privacy or action scope.
- Existing local Piper runtime and voice must already be installed. The existing per-call Piper worker and synchronous playback remain unchanged.

## Test and acceptance

From WSL2:

```bash
python3 -B -m unittest -q
python3 -B voice_conversation.py --device 1 --speak --metrics
```

Wait until the microphone is ready. Greet Albert, request music, clarify genre/artists, confirm or cancel by typing. Observe that each reply is audible, the exact preview is displayed, and the next microphone prompt appears only after speech completion. Test an agent result and text-only fallback. Confirm no action without typed authorization. Record speech_ms (synthesis plus playback), capture_ms, dialogue_ms, transcription_ms, STT worker RSS, and user audible-output confirmation. No full-system RAM or Piper worker RSS claim is made.

## Evidence and limitations

275/275 offline tests passed, eight new mocked integration tests. Target audible output and ten-turn acceptance: NOT RUN. Piper may add noticeable latency because output remains synchronous and a worker is started for each utterance. No simultaneous speaking/listening or spoken confirmation yet. H3.3/H3.4 remain pending. No changes to EXP-002 formal gates.
