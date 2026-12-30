# POC-001-H-R2 — Split dialogue and action classification

## Objective and hypothesis

H-R1 did not recover the contextual music request on MAXIOMEN, even after an explicit retry. The preceding H diagnostic returned unfinished malformed JSON; a short standalone two-turn diagnostic returned a valid proposal. H-R1's exact failing response was not captured. Hypothesis: separating natural text from the small action record reduces structured-generation failures. This is not yet validated on the target.

## Requirements and architecture

- Natural conversational replies use unrestricted text; a separate classifier produces only intent and query JSON.
- Only bounded user-originated request evidence is supplied to the classifier; conversational history is not authorization evidence.
- Existing agent scope, independent authorization, literal search parameters, expiry, cancellation and explicit confirmation remain unchanged.
- Missing or rejected proposals request clarification. Invalid model responses preserve the pending user chain for an explicit retry; stage-specific diagnostic messages do not disclose raw model output.
- No microphone changes, new dependencies, model downloads, authentication, persistent history or new agent capabilities.

## Implementation and acceptance

The default conversation session uses the split path. The legacy combined inference function remains available for offline regression and comparison. Existing local transport and bounded context are reused. Each turn invokes at most two sequential bounded model requests; the model is not loaded twice concurrently. Agent execution is separate.

Offline acceptance: all prior tests plus split-dialogue tests must pass. Test contextual music, clarification, confirmation, cancellation, invalid JSON, incomplete generation and invented search queries.

Target acceptance: start conversation.py, greet Albert, request music, specify rock on YouTube, verify the exact public search proposal, and confirm or cancel; repeat with Queen. Check other supported agents, and unsupported commands. No action before confirmation. Record observed latency, reliability and resource measurements before declaring target acceptance.

## Evidence and limitations

243/243 offline tests passed in the development environment. The target Qwen smoke test is NOT RUN. This change does not establish improved model accuracy or latency. Domain gating remains limited to existing agent vocabulary, and conversational statements are not verified agent results. Two sequential model requests can increase latency on clarification turns. No EXP-002 gate is changed.
