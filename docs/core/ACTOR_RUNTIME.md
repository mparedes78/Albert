# CORE-004 — Initial Actor Runtime

Date: 2026-12-31. Reported baseline: main at e8f5dbc.
Feature branch: `feature/CORE-004-actor-runtime`.

## Objective and hypothesis

A requester can submit a scoped task without knowing its executor.
Independent logical actors advertise capabilities and decide whether to
accept a proposal. A rejected proposal can be reassigned while preserving
the goal and task IDs. No actor can acquire permission through acceptance
or reassignment. A three-actor synthetic scenario is sufficient to test
this logical cooperation, but not distributed fault tolerance.

## Requirements and architecture

Reuse CORE-003 contracts, MemoryActor, MemoryReadPolicy and Interaction.
Add a local runtime with a configuration-time registry of trusted actors,
exact capability/version discovery, and deterministic selection by actor
ID. Availability is decided by the candidate rather than inferred by
the registry. A request without executor identity becomes a bound Task
for each attempt; increment the proposal revision on reassignment.
There is no permanent coordinator actor; the runtime routes requests in
this reference process and does not decide goals or grant authorization.

Only an explicit pre-execution decline advances to another candidate.
Clarification, denial, success or failure ends dispatch; unavailable
after acceptance also stops. Never search for a more permissive policy
or automatically repeat a possibly executed operation. Exhaustion or no
candidate returns unavailable without fabricating an observation.
A fresh explicit request revision is required for refinement. The
runtime tracks the last consumed revision per task ID, including attempts
and requests with no candidates. Different goals or requesters cannot
reuse an existing task ID.

Record each submitted request, candidate list, full attempt traces,
structured outcomes and observations in a local in-memory journal.
The synthetic demo exports the journal automatically to a local JSON
file. No raw conversational input, model output or external logging
service is required. The journal is diagnostic, not crash-durable.

## Acceptance cases (defined before implementation)

| ID | Expected result |
|---|---|
| CORE-004-T01 | Discovery returns only actors advertising the exact capability version; deterministic ordering does not depend on registration order. |
| CORE-004-T02 | Three actors: first executor independently declines, second accepts and executes once after policy approval; same goal/task, new revision. |
| CORE-004-T03 | First candidate success stops selection; no other actor is invoked. |
| CORE-004-T04 | No candidates or all decline yields explicit unavailable; no provider calls. |
| CORE-004-T05 | Clarification stops dispatch; a higher revision can complete the same task. |
| CORE-004-T06 | Denial, invalid reply, stale authorization, callback failure or execution-time unavailability stops dispatch; no fallback to bypass policy or duplicate effects. |
| CORE-004-T07 | Invalid identity, stale revision or conflicting task ownership is rejected before callbacks. |
| CORE-004-T08 | Reassignment never reuses a prior authorization; the policy evaluates the exact accepted task. |
| CORE-004-T09 | Trace and exported journal retain each candidate, disposition, authorization, response and final structured observation or reason. |
| CORE-004-T10 | Existing CORE-003 tests remain passing; no hardware/model/network requirements. |

## Boundaries and resource budget

Python standard library only. Synchronous, single trusted process;
one bounded pass over registered candidates. No new external service,
real hardware provider, concurrent execution, dynamic registry updates,
LLM, transport, durable recovery or native language commitment.
The actor selection order is a deterministic test policy, not an
optimal scheduler. Memory monitoring remains only an illustrative workload.
No benchmark threshold or performance superiority claim is introduced.

## Development evidence and conclusion

The offline reference suite reported 46/46 passing tests: 19 new runtime
tests and 27 CORE-003 regression tests. The synthetic demo completed
with the following sequence:

- actor-b declined (`actor_unavailable`), revision 1.
- actor-c accepted, independently authorized, executed, returned
  `success` at revision 2.
- Both proposals retained the same goal and task identities.
- The fixture read returned 4294967296 bytes (4 GiB); this is not a
  measurement of MAXIOMEN.
- The local JSON journal captured both replies, policy trace, timestamps,
  result status and complete structured observation.

Reproduce on demand:

```text
python -B -m unittest discover -s tests -p "test_actor*.py" -v
python -B scripts/demo_actor_runtime.py
```

The demo creates a new file in the ignored `evidence/CORE-004/` directory.
It also prints the result and actual evidence path. No manual responses
are required. `last_revision` identifies the last proposal attempted in
a dispatch (or the submitted revision when no proposal was attempted);
a rejected replay does not reset the internal high-water mark.

Conclusion: the logical cooperation and fail-closed routing hypothesis is
supported by synthetic execution. Registry, journal and revision tracking
are volatile, and only trusted, synchronous actors are supported. The
journal export is not a write-ahead log. There is no proof of distributed
recovery, native hardware capability or performance scaling. Target
integration and pull request acceptance are pending.
