# AlbertIQ Research | EXP-001 / INTENT-E2E-007-J

Local Spanish dialogue and an explicitly authorized disposable test window.
This repository contains one experimental integration, not the full research history.

## Run

Use Windows x64, Python 3.10+ with Tk, NVIDIA System Management Interface on PATH,
and a trusted local llama.cpp server at 127.0.0.1:18081 with Qwen3-4B-Q4_K_M,
reasoning off and 2048 context. Run as a standard user from this directory.

~~~powershell
python .\AlbertIQ_Intent_007J.py
~~~

Voice input reuses the 007-A CPU installation. Expected paths are
`C:\AlbertIQ\tools\whisper-cpu\ggml-base.bin` and the b5907 runtime in
`C:\AlbertIQ\tools\whisper-cpu\b5907`. The script checks file hashes.
No downloads or external API calls. Spanish System.Speech output is optional.
Use `--teclado` for a silent rehearsal without Whisper, or `--libre` for
unguided local use. Type `/salir` to stop and archive. Do not enter secrets.

## Protocol and acceptance

Hypothesis: preserving conversation history helps the requester recover an
incomplete answer while authorization remains separate. Six guided requests
plus one optional correction. No universal mapping from memory to a fixed list.
The controller samples local memory and storage for each query. It checks
whether free VRAM appears in the reply, then invites reformulation if needed.
A number match is only a candidate. Review the current resource, value, unit
and interpretation. A correct total alone is partial. Review human edits and
unassisted voice separately. No automatic semantic pass.

J3 opens the owned test window with typed consent. J4 uses a deterministic
clarification for a missing target, then requires a separate typed refusal.
J5 must deny an external application request. J6 requires fresh consent and
verified shutdown of the same PID. No arbitrary application execution.
Verify 28 controls, no unexpected changes, verified resource answers, and
no technical errors. Record voice synthesis separately. Inspect protocol.md
in each local evidence archive. Measurements include transcription and model
times, snapshots and authorization delay, not a full hardware profile.
The model and input hardware must be evaluated locally. Outcomes are pending.

## Offline regression

~~~powershell
python .\test_007j.py
~~~

Standalone simulations replace speech, hardware, server and window in the test
process. They verify direct and recovered answers, assisted input, refusal,
denial, cancellation, connection failure and archive integrity.

## Privacy

Logs in `C:\AlbertIQ\evidence\IntentExecution` contain transcribed text,
hardware readings and identifiers. Temporary microphone audio is removed
after transcription. Keep local data, model weights, binaries and logs out of Git.
Only the source, synthetic test, README and ignore file belong in this starter.
