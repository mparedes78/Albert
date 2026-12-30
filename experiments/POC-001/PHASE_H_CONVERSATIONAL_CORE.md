# POC-001-H — Text conversational core

## Objective and hypothesis

Separate dialogue, context, intent building and authorization from
microphone capture and model choice. G4 owner reported 10/12 correct
initial textual completeness decisions and 7/8 after alternate prompt;
audio endpoint and driver stabilization remain open. Hypothesis:
bounded session context and explicit clarification improve task
completion with the existing local 8B model without increasing agent
privileges. EXP-002 formal outcome unchanged.

## Architecture and constraints

Standalone conversation.py entry point, with injectable model and executor.
Qwen via existing loopback transport produces a strict JSON record:
CHAT, CLARIFY or PROPOSE, natural Spanish reply, allowlisted intent,
and literal media search query. No tools or arbitrary commands offered
to the model. Model responses remain untrusted; conversational output
does not signify an executed action. Deterministic state manager stores
at most 12 bounded messages (512 characters each), at most four user
turns/512 characters per pending clarification chain, and 120 seconds
of idle lifetime for a pending request. The dialogue may use prior
session messages to converse; evidence to authorize a proposed action
is restricted to current request user turns. No persistent context,
voice input, personal accounts, shell, or expanded agent permissions.
The underlying Ollama service may have its own operational logging;
this application does not write transcripts to disk.

A CLARIFY result asks one short question. Follow-up text can complete the
request without repeating Albert. PROPOSE must pass independent
user-evidence checks and the existing intent authorization. A public
homepage requires an explicit user request; a public music search
requires a literal artist/title span; generic music requires an
explicit unrestricted choice. Fixed preview describes the exact action.
Only explicit typed s/si/confirmar while the pending proposal is valid
dispatches one allowlisted agent through existing CognitiveCore.
The executor is restricted to that confirmed intent and uses a fixed
canonical command with the checked search span. Other text invalidates
the pending offer before generating another; cancellation and expiry
clear pending chain and conversation context conservatively.
This is not identity authentication; interactive session authorization
only. Conversation may still make inaccurate claims; label model-only
output separately from actual agent results. No live information claims
are validated unless an agent returns them. No automatic voice execution.

## Test plan and resource constraints

Run the suite then conversation.py with existing Ollama running. Test
greeting, "Quiero escuchar música" followed by "Queen", preview and
explicit cancel, new request, correction to Beatles, confirmation and
actual public search browser launch. Test unrelated chat, unsupported
action, expiration and reset. Confirm no unintended actions or invented
artist/site, and distinguish a browser launch from video playback.
Measure user-visible latency/model resource usage later; no new models
or dependencies, local Qwen request bounded by existing transport,
one model call per dialogue turn; actual host memory and cold/warm
latency pending. Actual Qwen, agents and browser target smoke NOT RUN
in development. 224/224 offline tests passed (16 added, mocked model
and dispatch where needed). Require repeatable greetings and correct
clarification for three distinct requests, no actions before consent,
and no stale execution after cancellation/correction. Existing voice,
endpoint, microcapture and G4 standalone probe unchanged.
