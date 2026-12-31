"""CORE-004: bounded, synchronous discovery and cooperative dispatch."""
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path

from .contracts import (
    Actor, CapabilityRef, Executor, Goal, Observation, Outcome, Policy, Task,
    canonical_parameters, text,
)
from .interaction import Interaction, InteractionResult


@dataclass(frozen=True)
class TaskRequest:
    """A scoped task before an executor is selected."""

    id: str
    goal_id: str
    revision: int
    requester_id: str
    capability: CapabilityRef
    parameters: tuple[tuple[str, str], ...]

    def __post_init__(self):
        for value in (self.id, self.goal_id, self.requester_id):
            text(value, "request correlation ID")
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError("Invalid request revision")
        if not isinstance(self.capability, CapabilityRef):
            raise ValueError("Invalid capability reference")
        object.__setattr__(self, "parameters", canonical_parameters(self.parameters))

    def bind(self, executor_id: str, revision: int) -> Task:
        return Task(self.id, self.goal_id, revision, self.requester_id,
                    executor_id, self.capability, self.parameters)


@dataclass(frozen=True)
class DispatchReport:
    request: TaskRequest
    session_requester_id: str
    candidates: tuple[str, ...]
    attempts: tuple[InteractionResult, ...]
    outcome: Outcome
    reason: str
    last_revision: int
    started_at: datetime
    finished_at: datetime

    @property
    def observation(self) -> Observation | None:
        if self.outcome is Outcome.SUCCESS:
            return self.attempts[-1].result.observation
        return None


class ActorRuntime:
    """Local routing only. Executors decide; CORE-003 authorizes and executes."""

    def __init__(self, requesters: Iterable[Actor], executors: Iterable[Executor],
                 policy: Policy, clock: Callable[[], datetime] | None = None):
        requesters = tuple(requesters)
        executors = tuple(executors)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._interaction = Interaction(requesters, executors, policy, self._clock)
        self._requesters = frozenset(a.id for a in requesters)
        self._registry = tuple(sorted((e.actor for e in executors), key=lambda a: a.id))
        self._latest: dict[str, tuple[str, str, int]] = {}
        self._journal: list[DispatchReport] = []

    def discover(self, capability: CapabilityRef) -> tuple[Actor, ...]:
        return tuple(a for a in self._registry if capability in a.capabilities)

    @property
    def journal(self) -> tuple[DispatchReport, ...]:
        return tuple(self._journal)

    def submit(self, requester_id: str, goal: Goal, request: TaskRequest) -> DispatchReport:
        started = self._clock()
        attempts: list[InteractionResult] = []
        candidates: tuple[str, ...] = ()
        revision = request.revision

        def finish(outcome: Outcome, reason: str) -> DispatchReport:
            report = DispatchReport(request, requester_id, candidates, tuple(attempts),
                                    outcome, reason, revision, started, self._clock())
            self._journal.append(report)
            return report

        if (requester_id not in self._requesters
                or requester_id != goal.requester_id
                or requester_id != request.requester_id
                or request.goal_id != goal.id):
            return finish(Outcome.DENIED, "invalid_identity_or_correlation")

        previous = self._latest.get(request.id)
        if previous is not None and (previous[:2] != (goal.id, requester_id)
                                     or revision <= previous[2]):
            return finish(Outcome.DENIED, "stale_or_conflicting_request")

        def consume_revision():
            self._latest[request.id] = (goal.id, requester_id, revision)

        consume_revision()
        candidates = tuple(actor.id for actor in self.discover(request.capability))
        if not candidates:
            return finish(Outcome.UNAVAILABLE, "no_capable_actor")

        for index, actor_id in enumerate(candidates):
            revision = request.revision + index
            consume_revision()
            attempt = self._interaction.submit(requester_id, goal,
                                               request.bind(actor_id, revision))
            attempts.append(attempt)
            # Only an explicit decline before execution permits reassignment.
            if attempt.result.outcome is not Outcome.DECLINED:
                return finish(attempt.result.outcome, attempt.result.reason)
        return finish(Outcome.UNAVAILABLE, "all_candidates_declined")

    def write_journal(self, path: Path) -> None:
        """Export complete structured responses locally, without overwriting evidence."""
        def encode(value):
            if isinstance(value, datetime):
                return value.isoformat()
            raise TypeError(f"Unsupported journal type: {type(value).__name__}")

        data = {"schema": "albert.dispatch-journal.v1",
                "records": [asdict(report) for report in self._journal]}
        with path.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, default=encode, indent=2, ensure_ascii=False)
            stream.write("\n")
