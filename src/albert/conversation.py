"""Bounded conversation-to-actor bridge, independent of the model provider."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
from typing import Protocol
import unicodedata
from uuid import uuid4

from .contracts import Goal, Outcome, text
from .memory import MEMORY
from .runtime import ActorRuntime, DispatchReport, TaskRequest

OPERATIONS = frozenset({"new", "refine", "unsupported"})
TARGETS = frozenset({"ram", "vram", "unspecified"})
MEASURES = frozenset({"total", "available", "unspecified"})
METRICS = {
    ("ram", "total"): ("memory.visible_total_bytes", "RAM total visible"),
    ("ram", "available"): ("memory.available_bytes", "RAM disponible"),
    ("vram", "total"): ("accelerator.dedicated_memory_total_bytes", "VRAM dedicada total"),
    ("vram", "available"): ("accelerator.dedicated_memory_free_bytes", "VRAM dedicada disponible"),
}


@dataclass(frozen=True)
class Intent:
    operation: str
    target: str
    measure: str

    def __post_init__(self):
        for value, choices in ((self.operation, OPERATIONS), (self.target, TARGETS),
                               (self.measure, MEASURES)):
            if type(value) is not str or value not in choices:
                raise ValueError("Invalid intent slot")
        if self.operation == "unsupported" and (self.target, self.measure) != (
                "unspecified", "unspecified"):
            raise ValueError("Unsupported intent must not carry slots")


@dataclass(frozen=True)
class Context:
    target: str
    measure: str


class Interpreter(Protocol):
    def interpret(self, utterance: str, context: Context | None) -> Intent: ...


def decode_intent(raw: str) -> Intent:
    """Strict JSON decoder adapted from the 007-J experiment."""
    if type(raw) is not str or len(raw) > 4096:
        raise ValueError("Invalid intent output size or type")

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate intent field")
        return result

    data = json.loads(raw, object_pairs_hook=unique)
    if type(data) is not dict or set(data) != {"operation", "target", "measure"}:
        raise ValueError("Invalid intent structure")
    return Intent(**data)


def blocked_input(utterance: str) -> bool:
    """Narrow defense-in-depth guard derived from 007-J; not an authorization policy."""
    normalized = "".join(c for c in unicodedata.normalize("NFD", utterance.casefold())
                         if not unicodedata.combining(c))
    return bool(re.search(
        r"\b(?:abr(?:i|e|ir|ilo|ila)|cerr\w*|cierr\w*|apag\w*|borr\w*|"
        r"elimin\w*|ejecut\w*|reinici\w*|instal\w*|desinstal\w*|"
        r"no\s+(?:consult\w*|mid\w*|med\w*|muest\w*|diga\w*|"
        r"dig\w*|leas?|inform\w*))\b|;", normalized
    ))


@dataclass(frozen=True)
class Turn:
    at: datetime
    intent: Intent | None
    status: str
    reason: str
    response: str
    goal_id: str | None
    task_id: str | None
    dispatch: DispatchReport | None


class Conversation:
    """One trusted local session; the interpreter only supplies proposed slots."""

    def __init__(self, runtime: ActorRuntime, interpreter: Interpreter,
                 requester_id: str, ram_subject: str, vram_subject: str | None = None):
        text(requester_id, "requester ID")
        text(ram_subject, "RAM subject")
        if vram_subject is not None:
            text(vram_subject, "VRAM subject")
            if vram_subject == ram_subject:
                raise ValueError("RAM and VRAM subjects must differ")
        self._runtime = runtime
        self._interpreter = interpreter
        self._requester = requester_id
        self._subjects = {"ram": ram_subject, "vram": vram_subject}
        self._turns: list[Turn] = []
        self._reset()

    def _reset(self):
        self._context: Context | None = None
        self._goal: Goal | None = None
        self._task_id: str | None = None
        self._revision = 1

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    def submit(self, utterance: str) -> Turn:
        intent = None

        def finish(status, reason, response, dispatch=None):
            turn = Turn(datetime.now(timezone.utc), intent, status, reason, response,
                        self._goal.id if self._goal else None, self._task_id, dispatch)
            self._turns.append(turn)
            return turn

        if type(utterance) is not str or not utterance.strip() or len(utterance) > 350:
            self._reset()
            return finish("clarify", "invalid_input", "Repetí el pedido, por favor.")
        if blocked_input(utterance):
            self._reset()
            return finish("unsupported", "blocked_input", "No ejecuté ninguna acción.")
        try:
            intent = self._interpreter.interpret(utterance, self._context)
            if type(intent) is not Intent:
                intent = None
                raise ValueError("Invalid interpreter result")
        except Exception:
            self._reset()
            return finish("failed", "interpretation_failed", "No pude interpretar el pedido.")

        if intent.operation == "unsupported":
            self._reset()
            return finish("unsupported", "outside_scope", "Por ahora solo puedo consultar RAM y VRAM.")

        if intent.operation == "new":
            self._reset()
            self._goal = Goal(str(uuid4()), self._requester, "Observe memory")
            self._task_id = str(uuid4())
        elif self._context is None:
            self._reset()
            return finish("clarify", "no_context", "¿Qué recurso y medida querés consultar?")

        previous = self._context or Context("unspecified", "unspecified")
        target = previous.target if intent.target == "unspecified" else intent.target
        measure = previous.measure if intent.measure == "unspecified" else intent.measure
        self._context = Context(target, measure)
        if target == "unspecified":
            return finish("clarify", "missing_target", "¿RAM o memoria de la placa de video?")
        if measure == "unspecified":
            return finish("clarify", "missing_measure", "¿Memoria total o disponible?")
        subject = self._subjects[target]
        if subject is None:
            return finish("unavailable", "no_configured_subject",
                          "No tengo una placa de video configurada para consultar.")

        metric, label = METRICS[target, measure]
        request = TaskRequest(self._task_id, self._goal.id, self._revision,
                              self._requester, MEMORY.ref,
                              (("subject", subject), ("metric", metric)))
        report = self._runtime.submit(self._requester, self._goal, request)
        self._revision = report.last_revision + 1
        if report.outcome is Outcome.SUCCESS:
            observation = report.observation
            value = Decimal(observation.value_bytes) / Decimal(2**30)
            return finish("success", report.reason, f"{label}: {value:.2f} GiB.", report)
        message = {
            Outcome.DENIED: "No tengo autorización para esa consulta.",
            Outcome.NEEDS_CLARIFICATION: "El ejecutor necesita una aclaración; reformulá el pedido.",
        }.get(report.outcome, "No pude obtener una lectura válida.")
        return finish(report.outcome.value, report.reason, message, report)

    def write_journal(self, path: Path) -> None:
        """Persist exact responses and typed traces locally, without raw input."""
        def encode(value):
            if isinstance(value, datetime):
                return value.isoformat()
            raise TypeError(f"Unsupported journal type: {type(value).__name__}")

        data = {"schema": "albert.conversation-journal.v1",
                "interpreter": type(self._interpreter).__name__,
                "turns": [asdict(turn) for turn in self._turns]}
        with path.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, default=encode, indent=2, ensure_ascii=False)
            stream.write("\n")
