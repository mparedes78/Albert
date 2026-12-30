# POC-001-H3.3 — Explicit spoken confirmation

## Objective and evidence

Owner H3.2 report: 275/275 tests, successful contextual clarification and public search, Piper calls completed with speech_ms approximately 3.4–8.2 seconds (includes playback). Output audibility is not independently measured. H3.3 tests explicit push-to-talk spoken confirmation, building on the existing preview and session expiry rather than asking the LLM to authorize actions.

## Requirements and constraints

- Opt-in --voice-confirm, adaptive native microphone endpoint only; fixed-window confirmation is disallowed.
- Display the complete proposal before input. Piper speaks a concise equivalent public search preview without removing the literal query. Other previews remain as before. Playback completes before the next prompt.
- An explicit Enter during a pending proposal starts one confirmation capture. Typed s/N or correction remains available.
- Only complete valid speech matching an exact affirmative phrase (yes/confirm in Spanish, no question punctuation) maps to the existing typed affirmative path. All other confirmation audio, including silence, ambiguous correction, failure and truncation, cancels the proposal. No model inference determines confirmation. Corrections can be typed or submitted as a new request after cancellation.
- Existing expiry, authorization, user-evidence and agent scope remain unchanged. Push-to-talk confirmation is not speaker identification or authentication; only the existing restricted public/read-only actions are in scope.
- No background capture or new dependencies. No change to model runtime or speech synthesis implementation.

## Acceptance and evidence

285/285 offline tests passed including ten new tests for exact affirmative, negative, ambiguous, failed/truncated and expired confirmation; typed fallback, fixed mode rejection, preview preservation and no dispatch before explicit confirmation. Target voice confirmation NOT RUN. Actual speech accuracy, resource consumption and latency remain target-dependent.

Run from WSL2:

```bash
python3 -B -m unittest -q
python3 -B voice_conversation.py --device 1 --speak --voice-confirm --metrics
```

Request music, clarify genre, wait for the preview to finish, press Enter and say yes or no. Verify the exact proposal and outcome. Repeat with an ambiguous correction and confirm cancellation. Ten-turn end-to-end acceptance remains pending. H3.4 continuous capture is separate. No EXP-002 formal gate changes.
