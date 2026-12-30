# POC-001-G4 — End-of-utterance replay experiment

## Objective and hypothesis

Separate acoustic pause detection from semantic completeness before
designing conversation activation. G3 owner observed recurrent alternating
native capture-overflow / capture-read-portaudio failures. G3 remains
experimental; the persistent audio service and actual active listening
are deferred. A semantic completeness check may prevent premature
endpointing at a natural mid-phrase pause. No change to agents,
authorization, audio drivers, G3, or formal EXP-002 outcome.

## Proposed architecture and constraints

Explicit seven-second capture via existing fixed Windows backend;
wait briefly for startup before speaking. No audio files or retention.
Replay the same bounded 16 kHz PCM in memory. A 20 ms frame energy
detector with RMS threshold 300 and 60 ms onset proposes endpoints
at 1.1 s and 2.4 s quiet intervals. At most six candidates per capture.
The first acoustic candidate is the baseline. Decode each cumulative
prefix using an existing session-resident Parakeet worker; compare
a conservative lexical incompleteness veto and a local Qwen semantic
classifier using the existing fixed loopback Ollama transport, no tools.
Classification is independent of supported agent intents. The first
COMPLETE candidate is the simulated semantic endpoint. INCOMPLETE or
UNCERTAIN never imply acceptance. Then decode the full capture as a
reference, not ground truth. An empty candidate list or no COMPLETE
represents unresolved endpoint. Model output is untrusted and is
never dispatched. No cloud call, no account access, no recording saved.
This is replay after capture, not a live adaptive service; classification
time is recorded separately rather than misrepresented as audio offset.
The fixed window may truncate long phrases or omit trailing silence,
and energy thresholds may misinterpret noise. Lexical veto is a
limited heuristic, not a grammatical parser. Qwen may misclassify.

## Implementation and test plan

Run tests; start existing Windows Ollama server; launch utterance_probe.py.
For each trial report candidate offsets, estimated last energetic frame,
transcript, classification, STT and Qwen elapsed time. Human label
whether each candidate contains the entire intended request. Compare
premature acceptance and unresolved endpoints, not just coverage.
Suggested at least five short requests, five requests with deliberate
1.2–1.7 s internal pause (fit within seven seconds), and five silence
or incomplete requests. Candidate criteria: no premature COMPLETE
on incomplete requests, at least 4/5 complete short and 4/5 complete
paused requests selected, no agent execution, and report classification
cost before considering real-time integration. Track false accepts,
false rejects, acoustic and semantic candidate delay relative to
owner-verified intended speech end; not proven by energy metadata.
Actual model and capture smoke NOT RUN in development. 208/208 offline
tests pass (10 added). No formal gate or latency acceptance claim.

Next stage after evidence: design live endpoint decisions, then start
and contextual conversation addressing; keep those separate from
identity verification and authorization.
