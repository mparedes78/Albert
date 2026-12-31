"""Minimal single-process proposal/disposition/authorization/result exchange."""
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone

from .contracts import (
    Actor, AuthorizationDecision, Disposition, Executor, Goal, Outcome, Policy,
    Reply, Result, Task, Trace,
)


@dataclass(frozen=True)
class InteractionResult:
    result: Result
    trace: tuple[Trace, ...]


class Interaction:
    """A trusted local boundary, not a sandbox or a distributed scheduler."""

    def __init__(self, requesters: Iterable[Actor], executors: Iterable[Executor],
                 policy: Policy, clock: Callable[[], datetime] | None = None):
        configured_requesters = tuple(requesters)
        configured_executors = tuple(executors)
        self._requesters = {a.id: a for a in configured_requesters}
        self._executors = {a.actor.id: a for a in configured_executors}
        if (len(self._requesters) != len(configured_requesters)
                or len(self._executors) != len(configured_executors)):
            raise ValueError("Duplicate actor identity")
        for actor_id in self._requesters.keys() & self._executors.keys():
            if self._requesters[actor_id] != self._executors[actor_id].actor:
                raise ValueError("Conflicting actor descriptor")
        self._policy = policy
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._latest: dict[str, Task] = {}

    def submit(self, requester_id: str, goal: Goal, task: Task) -> InteractionResult:
        """Session-supplied trusted requester identity; proposed text grants no identity."""
        events: list[Trace] = []

        def record(stage: str, outcome: str, reason: str):
            events.append(Trace(task, stage, outcome, reason, self._clock()))

        def finish(outcome: Outcome, reason: str) -> InteractionResult:
            record("result", outcome.value, reason)
            return InteractionResult(Result(task, outcome, reason), tuple(events))

        record("proposal", "received", "task_proposed")
        requester = self._requesters.get(requester_id)
        executor = self._executors.get(task.executor_id)
        if (requester is None or executor is None
                or requester.id != goal.requester_id
                or requester.id != task.requester_id or goal.id != task.goal_id):
            return finish(Outcome.DENIED, "invalid_identity_or_correlation")
        previous = self._latest.get(task.id)
        if previous is not None and (
            previous.goal_id != task.goal_id
            or previous.requester_id != task.requester_id
            or task.revision <= previous.revision
        ):
            return finish(Outcome.DENIED, "stale_or_conflicting_proposal")
        self._latest[task.id] = task

        try:
            reply = executor.consider(task)
            if not isinstance(reply, Reply) or reply.task != task:
                return finish(Outcome.DENIED, "invalid_actor_reply")
            record("disposition", reply.disposition.value, reply.reason)
            if reply.disposition is Disposition.DECLINED:
                return finish(Outcome.DECLINED, reply.reason)
            if reply.disposition is Disposition.NEEDS_CLARIFICATION:
                return finish(Outcome.NEEDS_CLARIFICATION, reply.reason)

            decision = self._policy.decide(requester, goal, executor.actor, task, reply)
            if not isinstance(decision, AuthorizationDecision) or decision.task != task:
                record("authorization", "denied", "invalid_or_stale_decision")
                return finish(Outcome.DENIED, "invalid_or_stale_decision")
            record("authorization", "allowed" if decision.allowed else "denied",
                   decision.reason)
            if not decision.allowed:
                return finish(Outcome.DENIED, decision.reason)
        except Exception:
            # A failed actor/policy callback must never cause an execution.
            return finish(Outcome.FAILED, "actor_or_policy_failed")

        record("execution", "running", "authorized_task")
        try:
            result = executor.execute(task)
            if not isinstance(result, Result) or result.task != task:
                return finish(Outcome.FAILED, "invalid_result")
            if result.outcome is Outcome.SUCCESS:
                observation = result.observation
                params = task.arguments()
                if (observation is None or observation.subject_id != params.get("subject")
                        or observation.metric != params.get("metric")):
                    return finish(Outcome.FAILED, "observation_does_not_match_task")
                if not observation.fresh_at(self._clock()):
                    return finish(Outcome.UNAVAILABLE, "observation_not_current")
            elif result.outcome not in {Outcome.UNAVAILABLE, Outcome.FAILED}:
                return finish(Outcome.FAILED, "invalid_execution_outcome")
            record("result", result.outcome.value, result.reason)
            return InteractionResult(result, tuple(events))
        except Exception:
            return finish(Outcome.FAILED, "execution_failed")
