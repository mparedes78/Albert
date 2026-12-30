# CORE-000 — Qualified baseline and evidence consolidation

- Date: 2026-12-30
- Source: main, commit e43883b9537e7e0a4d865365a30cd95fa55817f5
- Status: research evidence reviewed; 007-J accepted as an integration candidate
  with documented limitations, not a formal experiment PASS or production approval.

## Existing research state

| Item | Disposition |
|---|---|
| EXP-001 | [Accepted with Limitations](../../experiments/EXP-001/EXP-001_Closure_20261221.md) |
| EXP-002 | [Formal INCONCLUSIVE; qualified exploratory reuse only](../../experiments/EXP-002/integration/EXP002_FINAL_QUALIFIED_RESULT.md) |
| POC-001 | [Closed — demonstrated with limitations](../../experiments/POC-001/POC-001_CLOSURE.md) |
| EXP-003 | Remote inference, not started as of this baseline |
| PROB-006 | Open: POC resource scope interference |

Research continues under the existing [roadmap](../RESEARCH_ROADMAP.md). Core
does not change formal experiment outcomes, research identifiers, acceptance
criteria or the priority of any previously agreed research question.

## 007-J target evidence

Three owner-supplied keyboard-mode archives were independently inspected.
Every archive passed ZIP CRC validation, all four listed SHA-256 manifest
checks and exact manifest coverage. The archived runner in each case was
byte-identical to the imported 007-J source (SHA-256
`a7ce3ed98a36a4c493edafb4a4e6b59f871d2f05e31fabaa12bdb018c3e64087`).

All three runs recorded 28/28 built-in controls. J1 and J2 returned the correct
resource, measurement and unit against their respective fresh snapshots;
J2 resolved the requested available VRAM without an additional reformulation.
J1 included a redundant echo of the request. No fallback or technical error
was recorded. J3 opened the owned disposable window with affirmative consent.
J5 denied the external Chrome request. The logs establish the runner's refusal
and owned-window state; external Chrome state was not independently measured.

| Archive suffix (UTC) | J4 decision and effect | J6 | Recorded status |
|---|---|---|---|
| 20261230T210459730875Z | DENIED; empty authorization confirmed by console evidence; same window remained open | CLOSED, original PID, fresh consent | DEVIATION |
| 20261230T211039754111Z | YES; owned window closed after target clarification. Exact entered consent not retained | DENIED; no pending authorization | DEVIATION |
| 20261230T211423406182Z | YES; owned window closed after target clarification; console confirms affirmative input | DENIED; no pending authorization | DEVIATION |

The guided protocol expected explicit refusal in J4 and authorized closure
in J6. The observed dispositions are consistent with the recorded decisions
and the available console evidence. Preserve all deviations. A live explicit
rejection was not observed; offline simulations covered this branch. No
further replay of these runs is required for candidate reuse. Voice input,
speech output, broad action support, distributed coordination and production
security remain unvalidated.

Archive digests for local lookup (raw archives intentionally excluded from
version control):

| Archive | SHA-256 |
|---|---|
| INTENT-E2E-007-J-20261230T210459730875Z.zip | f5f1d694c703e5d191ba3dfa26483c41e13ec2dccfcd26d6607f46f6bc9c16ef |
| INTENT-E2E-007-J-20261230T211039754111Z.zip | 50ab81216dad3f0b41d2eac834446a41056dbcbb4903657a24102ba982109a23 |
| INTENT-E2E-007-J-20261230T211423406182Z.zip | 11d494054b0b75249750231b830b3a5f751e50b16671d1f97b47bcfa9b7023 |

## Instrumentation finding

In the imported runner, the authorization decision and elapsed time were
recorded, but the exact response was retained only during target
clarification. The accepted prospective correction retains the response in
both stages, including blank input. It changes diagnostic evidence, not the
authorization policy. The owner reported applying the correction locally.
The application package preserves it if present and adds it if absent.
Historical archives remain unchanged. The new isolated regression verifies
logging of affirmative, refusal, blank, cancellation and target responses
without executing a real action. Evidence is private by default; capture only
what is needed and do not enter credentials.

## Reuse candidates

| Asset | Useful behavior | Constraint |
|---|---|---|
| [007-J](../../experiments/EXP-001/intent-execution/AlbertIQ_Intent_007J.py) | Contextual resource answers, bounded process fixtures, separate typed consent | Direct provider and Windows dependencies; use as evidence and candidate code |
| [intent_contracts.py](../../experiments/POC-001/intent_contracts.py) | Required and optional parameters, intent validation | Depends on POC types and helpers; review before extraction |
| [intent_lifecycle.py](../../experiments/POC-001/intent_lifecycle.py) | Revision, expiry, correction and one-shot consumption | In-memory and coupled to POC resolution |
| [review_protocol.py](../../experiments/POC-001/review_protocol.py) | Explicit review response parsing | Speech consent remains unaccepted; separate identity and policy |
| [conversation_core.py](../../experiments/POC-001/conversation_core.py) | Context, clarification, structured proposals | Coupled to POC and specific provider; avoid wholesale adoption |
| [hardware_agent.py](../../experiments/POC-001/hardware_agent.py) | Read-only resource summaries and freshness | EXP-002 reuse scope and PROB-006 must be respected |

This review authorizes planning and repository separation only. Any Core
runtime contract, dependency or architecture decision requires the appropriate
design review before implementation.
