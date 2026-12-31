"""First bounded capability; the measurement provider is injected."""
from collections.abc import Callable, Mapping
from .contracts import (
    Actor, AuthorizationDecision, Capability, CapabilityRef, Disposition,
    Goal, Observation, Outcome, Reply, Result, Task,
)

MEMORY = Capability(
    CapabilityRef("system.memory.observe", 1), "read_only",
    ("subject", "metric"), "memory.observation.v1",
)
RAM_METRICS = frozenset({
    "memory.visible_total_bytes", "memory.available_bytes",
})
VRAM_METRICS = frozenset({
    "accelerator.dedicated_memory_total_bytes",
    "accelerator.dedicated_memory_free_bytes",
})
METRICS = RAM_METRICS | VRAM_METRICS


def freeze_scope(scope: Mapping[str, frozenset[str]]) -> dict[str, frozenset[str]]:
    result = {subject: frozenset(metrics) for subject, metrics in scope.items()}
    if any(not isinstance(subject, str) or not subject.strip()
           or not metrics or not metrics <= METRICS
           or (bool(metrics & RAM_METRICS) and bool(metrics & VRAM_METRICS))
           for subject, metrics in result.items()):
        raise ValueError("Invalid memory subject scope")
    return result


def validate(task: Task, scope: Mapping[str, frozenset[str]]) -> tuple[Disposition, str]:
    if task.capability != MEMORY.ref:
        return Disposition.DECLINED, "unsupported_capability"
    params = task.arguments()
    if set(params) - set(MEMORY.parameters):
        return Disposition.DECLINED, "unsupported_parameter"
    if set(params) != set(MEMORY.parameters):
        return Disposition.NEEDS_CLARIFICATION, "subject_and_metric_required"
    if params["metric"] not in scope.get(params["subject"], frozenset()):
        return Disposition.DECLINED, "unsupported_subject_or_metric"
    return Disposition.ACCEPTED, "supported_read_only_request"


class MemoryActor:
    """Deterministic executor with independently evaluated availability."""

    def __init__(self, actor_id: str, scope: Mapping[str, frozenset[str]],
                 provider: Callable[[str, str], Observation],
                 available: Callable[[], bool] = lambda: True):
        self.actor = Actor(actor_id, (MEMORY.ref,))
        self._scope = freeze_scope(scope)
        self._provider = provider
        self._available = available

    def consider(self, task: Task) -> Reply:
        disposition, reason = validate(task, self._scope)
        if task.executor_id != self.actor.id:
            disposition, reason = Disposition.DECLINED, "wrong_executor"
        elif disposition is Disposition.ACCEPTED and self._available() is not True:
            disposition, reason = Disposition.DECLINED, "actor_unavailable"
        return Reply(task, disposition, reason)

    def execute(self, task: Task) -> Result:
        # The interaction boundary must first authorize the accepted proposal.
        # Recheck capability/availability; never invoke an unrelated provider.
        reply = self.consider(task)
        if reply.disposition is not Disposition.ACCEPTED:
            return Result(task, Outcome.UNAVAILABLE, reply.reason)
        params = task.arguments()
        observation = self._provider(params["subject"], params["metric"])
        return Result(task, Outcome.SUCCESS, "observation_returned", observation)


class MemoryReadPolicy:
    """Independent local allowlist. Actor capability claims never grant access."""

    def __init__(self, requester_ids: frozenset[str],
                 scope: Mapping[str, frozenset[str]]):
        self._requester_ids = frozenset(requester_ids)
        self._scope = freeze_scope(scope)

    def decide(self, requester: Actor, goal: Goal, executor: Actor,
               task: Task, reply: Reply) -> AuthorizationDecision:
        allowed = (
            requester.id in self._requester_ids
            and requester.id == goal.requester_id == task.requester_id
            and goal.id == task.goal_id
            and executor.id == task.executor_id
            and MEMORY.ref in executor.capabilities
            and MEMORY.effect == "read_only"
            and reply.task == task
            and reply.disposition is Disposition.ACCEPTED
            and validate(task, self._scope)[0] is Disposition.ACCEPTED
        )
        return AuthorizationDecision(task, allowed, "allowed_read" if allowed else
                                     "outside_authorized_scope")
