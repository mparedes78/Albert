# POC-001-D — Local LLM intent classification

## Objective and hypothesis

A locally hosted model can interpret less rigid Spanish commands while
retaining deterministic, independent validation and narrow agent dispatch.
This tests semantic intent classification, not autonomous tool execution.

## Requirements

Reuse Ollama and the previously reported installed qwen3:8b model.
Use only the local HTTP loopback endpoint 127.0.0.1:11434/api/chat.
R1 adds native Windows loopback fallback on initial WSL connection refusal
(see PHASE_D_R1_WINDOWS_LOOPBACK.md).
No model downloads, remote endpoints, credentials, browser account access,
or arbitrary tool, command or URL generation. The owner must opt in with
--llm. Existing recognized instructions use the original fast router.
Unrecognized requests are classified by the local model when opted in.
The account-specific playlist remains disabled.

Official references:
- https://docs.ollama.com/capabilities/structured-outputs
- https://docs.ollama.com/capabilities/thinking

## Architecture and implementation

Text -> existing deterministic interpreter -> optional local LLM fallback
-> typed proposal -> independent policy check -> registered read-only or
public media agent. Use the supported JSON schema format and disable thinking
output. Reject unrecognized actions, bad fields and duplicate keys.
The LLM may propose a public music/video search; the deterministic layer
checks domain cues, prohibited tokens, parameter shape and word-bounded
literal query membership in the original request. The public media adapter
validates the query independently and URL-encodes it into a fixed YouTube
results endpoint. The query is transmitted to YouTube only through the
owner's browser. No browser session inspection. The Windows launch script
is fixed apart from the percent-encoded, independently validated URL.
Do not claim video selection or playback.

These narrow checks are a POC policy, not a complete security solution;
natural language ambiguity, misspellings and prompt injection require
further adversarial testing. No system-level identity or permissions added.
Do not interpret model confidence as authorization.

## Resource constraints

One local inference call per unmatched command, context 2048 tokens,
prediction cap 128 tokens, temperature 0, 30-second requested keep-alive,
45-second per-socket timeout and 64 KiB response cap. The timeout is not a
proven hard total deadline. Model loading, RAM/VRAM and Ollama background
process lifecycle are not controlled by this POC. No claim of GPU fit,
latency, deterministic semantic behavior, or EXP-002 acceptance.

## Tests and acceptance

19 added offline fixtures; 65 total development unit tests passed.
Tests check literal query validation, malformed proposals, disallowed
URLs/commands, wrong domains, ambiguous and negated requests, fixed local
endpoint, JSON schema payload, failure paths, registry re-authorization,
no dispatch on errors, legacy routing, URL encoding and CLI orchestration.

Target WSL preflight:

```bash
curl --max-time 5 http://127.0.0.1:11434/api/tags
```

Confirm qwen3:8b is listed. If WSL cannot contact native Windows Ollama,
diagnose local interop without exposing Ollama on the LAN; do not change
firewall or server bind settings in this experiment.

```bash
python3 -B -m unittest -q
python3 -B albert.py --llm "Albert, las princesitas del panal en YouTube"
```

The desired target result is a valid model proposal, authorized public
search, and owner-observed browser results for the requested phrase.
No actual model inference or playback has been tested by the development
suite. Target connectivity, semantic classification, memory usage,
latency, and browser launch are pending. Video playback is not part of
this acceptance test.
