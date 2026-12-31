"""Immutable, in-process Actor Interaction v1 contracts."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Protocol


def text(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty text")


def utc(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise ValueError(f"{name} must be a UTC-aware timestamp")


@dataclass(frozen=True)
class CapabilityRef:
    id: str
    version: int

    def __post_init__(self):
        text(self.id, "capability ID")
        if type(self.version) is not int or self.version < 1:
            raise ValueError("Invalid capability version")


@dataclass(frozen=True)
class Capability:
    ref: CapabilityRef
    effect: str
    parameters: tuple[str, ...]
    result_type: str

    def __post_init__(self):
        if not isinstance(self.ref, CapabilityRef):
            raise ValueError("Invalid capability reference")
        text(self.effect, "effect class")
        text(self.result_type, "result type")
        if not isinstance(self.parameters, tuple):
            raise ValueError("Parameter names must be immutable")
        for name in self.parameters:
            text(name, "parameter name")
        if len(set(self.parameters)) != len(self.parameters):
            raise ValueError("Duplicate parameter name")


@dataclass(frozen=True)
class Actor:
    """Identity and claimed capabilities; neither grants authority."""
    id: str
    capabilities: tuple[CapabilityRef, ...] = ()

    def __post_init__(self):
        text(self.id, "actor ID")
        if not isinstance(self.capabilities, tuple) or any(
            not isinstance(ref, CapabilityRef) for ref in self.capabilities
        ):
            raise ValueError("Invalid capability references")
        if len(set(self.capabilities)) != len(self.capabilities):
            raise ValueError("Duplicate capability references")


@dataclass(frozen=True)
class Goal:
    id: str
    requester_id: str
    desired_outcome: str

    def __post_init__(self):
        text(self.id, "goal ID")
        text(self.requester_id, "requester ID")
        text(self.desired_outcome, "desired outcome")


def canonical_parameters(parameters: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    if not isinstance(parameters, tuple):
        raise ValueError("Parameters must be immutable")
    for pair in parameters:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Invalid parameter pair")
        text(pair[0], "parameter name")
        text(pair[1], "parameter value")
    if len({key for key, _ in parameters}) != len(parameters):
        raise ValueError("Duplicate parameter key")
    return tuple(sorted(parameters))


@dataclass(frozen=True)
class Task:
    id: str
    goal_id: str
    revision: int
    requester_id: str
    executor_id: str
    capability: CapabilityRef
    parameters: tuple[tuple[str, str], ...]

    def __post_init__(self):
        for value in (self.id, self.goal_id, self.requester_id, self.executor_id):
            text(value, "task correlation ID")
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError("Invalid task revision")
        if not isinstance(self.capability, CapabilityRef):
            raise ValueError("Invalid capability reference")
        object.__setattr__(self, "parameters", canonical_parameters(self.parameters))

    def arguments(self) -> dict[str, str]:
        return dict(self.parameters)


class Disposition(str, Enum):
    ACCEPTED = "accepted"
    DECLINED = "declined"
    NEEDS_CLARIFICATION = "needs_clarification"


@dataclass(frozen=True)
class Reply:
    task: Task
    disposition: Disposition
    reason: str

    def __post_init__(self):
        if not isinstance(self.task, Task) or not isinstance(self.disposition, Disposition):
            raise ValueError("Invalid actor reply")
        text(self.reason, "disposition reason")


@dataclass(frozen=True)
class AuthorizationDecision:
    task: Task
    allowed: bool
    reason: str

    def __post_init__(self):
        if not isinstance(self.task, Task) or type(self.allowed) is not bool:
            raise ValueError("Invalid authorization decision")
        text(self.reason, "authorization reason")


@dataclass(frozen=True)
class Observation:
    subject_id: str
    metric: str
    value_bytes: int
    source: str
    observed_at: datetime
    valid_until: datetime
    unit: str = "bytes"

    def __post_init__(self):
        text(self.subject_id, "subject")
        text(self.metric, "metric")
        text(self.source, "source")
        if type(self.value_bytes) is not int or self.value_bytes < 0:
            raise ValueError("Expected a non-negative integer byte value")
        if self.unit != "bytes":
            raise ValueError("Expected bytes")
        utc(self.observed_at, "observed_at")
        utc(self.valid_until, "valid_until")
        if self.valid_until <= self.observed_at:
            raise ValueError("Invalid freshness interval")

    def fresh_at(self, at: datetime) -> bool:
        utc(at, "evaluation time")
        return self.observed_at <= at < self.valid_until


class Outcome(str, Enum):
    SUCCESS = "success"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"
    DENIED = "denied"
    DECLINED = "declined"
    NEEDS_CLARIFICATION = "needs_clarification"


@dataclass(frozen=True)
class Result:
    task: Task
    outcome: Outcome
    reason: str
    observation: Observation | None = None

    def __post_init__(self):
        if not isinstance(self.task, Task) or not isinstance(self.outcome, Outcome):
            raise ValueError("Invalid result")
        text(self.reason, "result reason")
        if self.outcome is Outcome.SUCCESS:
            if not isinstance(self.observation, Observation):
                raise ValueError("Success requires an observation")
        elif self.observation is not None:
            raise ValueError("Unsuccessful result cannot carry a value")


@dataclass(frozen=True)
class Trace:
    task: Task
    stage: str
    outcome: str
    reason: str
    at: datetime

    def __post_init__(self):
        if not isinstance(self.task, Task):
            raise ValueError("Invalid trace correlation")
        for value in (self.stage, self.outcome, self.reason):
            text(value, "trace field")
        utc(self.at, "trace time")


class Executor(Protocol):
    """Trusted local actor implementation; consideration must be effect-free."""
    actor: Actor

    def consider(self, task: Task) -> Reply: ...
    def execute(self, task: Task) -> Result: ...


class Policy(Protocol):
    def decide(self, requester: Actor, goal: Goal, executor: Actor,
               task: Task, reply: Reply) -> AuthorizationDecision: ...
