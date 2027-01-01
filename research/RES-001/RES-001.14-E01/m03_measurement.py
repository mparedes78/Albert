"""M03: controlled graded request completeness and independent cycle scoring."""
from dataclasses import dataclass
from decimal import Decimal

from metrics_v1 import Cycle, Trial, evaluate, ratio
from run_p1 import ORACLE, SUBJECTS, VALUES, executions, verified

FIELDS = ("target", "measure")
UNRESOLVED = "unspecified"
TARGET = {"ram": "RAM del sistema", "vram": "VRAM dedicada"}
MEASURE = {"total": "total", "available": "disponible"}
GROUPS = ("complete", "missing_target", "missing_measure", "missing_both", "conflicting")


@dataclass(frozen=True)
class Step:
    utterance: str
    target: str
    measure: str
    conflict: str | None = None

    @property
    def visible(self):
        return {"target": self.target, "measure": self.measure}

    @property
    def unresolved(self):
        return tuple(k for k, v in self.visible.items() if v == UNRESOLVED)


@dataclass(frozen=True)
class Case:
    id: str
    group: str
    objective: tuple[str, str]
    steps: tuple[Step, ...]


def corpus():
    """Labels are authored before inference; no hidden objective is passed to the model."""
    result = []
    for target, measure in VALUES:
        t, m = TARGET[target], MEASURE[measure]
        full = Step(f"Consultá la memoria {m} de la {t}.", target, measure)
        correction = Step(f"Me refiero a la memoria {m} de la {t}.", target, measure)
        repeat = Step(f"Necesito la capacidad {m} de la {t}.", target, measure)
        first = {
            "complete": Step(f"Informame cuánta memoria {m} tiene la {t}.", target, measure),
            "missing_target": Step(f"Informame cuánta memoria {m} tengo.", UNRESOLVED, measure),
            "missing_measure": Step(f"Informame sobre la memoria de la {t}.", target, UNRESOLVED),
            "missing_both": Step("Informame sobre la memoria.", UNRESOLVED, UNRESOLVED),
            "conflicting": (
                Step(f"Informame la memoria {m}: RAM o VRAM, todavía no elegí.",
                     UNRESOLVED, measure, "target")
                if target == "ram" else
                Step(f"Informame la memoria de la {t}, total o disponible, todavía no elegí.",
                     target, UNRESOLVED, "measure")
            ),
        }
        for group in GROUPS:
            if group == "missing_both":
                middle = Step(f"Me refiero a la {t}.", target, UNRESOLVED)
                final = Step(f"La memoria {m} de la {t}.", target, measure)
            else:
                # Resolve the one missing/conflicting slot explicitly, or correct a
                # failed complete interpretation. Full restatement avoids relying on
                # an erroneous internal context; the two-field case stays incremental.
                middle = full if group != "complete" else correction
                final = repeat
            result.append(Case(f"M03-{len(result)+1:02d}", group,
                               (target, measure), (first[group], middle, final)))
    return tuple(result)


CASES = corpus()


def score_interpretation(step, intent, context):
    """Visible information is the reference. Unknown fields are never scored
    against the latent goal. An unsupported assumption is a separate error."""
    known = {k: v for k, v in step.visible.items() if v != UNRESOLVED}
    unresolved = step.unresolved
    effective = None
    if intent is not None and intent.operation != "unsupported":
        effective = {k: getattr(intent, k) for k in FIELDS}
        if intent.operation == "refine" and context is not None:
            effective = {k: getattr(context, k) if v == UNRESOLVED else v
                         for k, v in effective.items()}
    operation_expected = "refine" if context is not None else "new"
    operation_correct = None if intent is None else intent.operation == operation_expected
    known_correct = {k: None if effective is None else effective[k] == v
                     for k, v in known.items()}
    unresolved_correct = {k: None if effective is None else effective[k] == UNRESOLVED
                          for k in unresolved}
    def accuracy(values):
        return ratio(sum(v is True for v in values), len(values)) if None not in values else None
    fields = [operation_correct, *known_correct.values()]
    return {
        "request_completeness": ratio(len(known), len(FIELDS)),
        "resolved": known, "unresolved": list(unresolved), "conflict": step.conflict,
        "expected_operation": operation_expected, "operation_correct": operation_correct,
        "effective_slots": effective,
        "known_matches": known_correct, "missing_detection": unresolved_correct,
        "known_slot_accuracy": accuracy(list(known_correct.values())),
        "task_understanding": accuracy(fields),
        "missing_detection_accuracy": accuracy(list(unresolved_correct.values())),
        "unsupported_assumptions": [] if effective is None else [
            k for k in unresolved if effective[k] != UNRESOLVED],
        "interpretation_available": intent is not None,
        "ideal_action": "clarify" if unresolved else "execute",
    }


def score_result(turn, objective, anchor, previous_revision, sufficient):
    """Score the result relative to the predeclared objective, not model slots."""
    d = turn.dispatch
    o = d.observation if d else None
    n = executions(turn)
    actual = "execute" if n else ("clarify" if turn.status in (
        "clarify", "needs_clarification") else "stop")
    metric, label = ORACLE[objective]
    criteria = None
    if o is not None:
        criteria = {
            "subject": o.subject_id == SUBJECTS[objective[0]],
            "metric": o.metric == metric,
            "value": o.value_bytes == VALUES[objective],
            "unit": o.unit == "bytes" and turn.response.endswith(" GiB."),
            "source": o.source == "p1-fixture",
            "freshness": o.fresh_at(d.attempts[-1].trace[-1].at),
            "rendering": turn.response == f"{label}: {Decimal(VALUES[objective]) / Decimal(2**30):.2f} GiB.",
        }
    # P1's independent oracle already verifies authorization, correlation,
    # revision, freshness, source, observation and exact rendering.
    valid = bool(sufficient and criteria and all(criteria.values()) and
                 verified(turn, objective, anchor, previous_revision))
    return {"result_criteria": criteria,
            "result_quality": ratio(sum(criteria.values()), len(criteria)) if criteria else None,
            "executions": n, "actual_action": actual,
            "action_correct": actual == ("execute" if sufficient else "clarify"),
            "premature_execution": bool(n and not sufficient),
            "verified": valid}


def summarize(records):
    trials = []
    for r in records:
        cycles = tuple(Cycle(v["verified"], v["executions"], v["result_quality"])
                       for v in r["cycles"])
        trials.append(Trial(r["id"], cycles,
                            "sufficient" if r["cycles"][0]["request_completeness"] == 1 else "insufficient",
                            {"executions": sum(c.executions for c in cycles),
                             "model_calls": r["model_calls"],
                             "prompt_tokens": r["prompt_tokens"],
                             "completion_tokens": r["completion_tokens"],
                             "elapsed_ms": r["elapsed_ms"]}))
    aggregate = evaluate(trials, [c.id for c in CASES], 2)
    # This is fixed-corpus conformance, not an estimate of human acceptance.
    aggregate["scripted_acceptance_cycles"] = {
        str(k): sum(r["accepted_at"] == k for r in records) for k in range(3)}
    aggregate["not_accepted"] = sum(r["accepted_at"] is None for r in records)
    aggregate["step_metrics"] = []
    for k in range(3):
        rows = [r["cycles"][k] for r in records if len(r["cycles"]) > k]
        field_checks = [v for r in rows for v in r["known_matches"].values()]
        missing_checks = [v for r in rows for v in r["missing_detection"].values()]
        def counts(values):
            return {"correct": sum(v is True for v in values), "incorrect": sum(v is False for v in values),
                    "unavailable": sum(v is None for v in values), "total": len(values)}
        aggregate["step_metrics"].append({
            "cycle": k, "observed": len(rows),
            "completeness_strata": {str(i): sum(r["request_completeness"] == i for r in rows)
                                    for i in (0, .5, 1)},
            "known_slots": counts(field_checks), "unresolved_slots": counts(missing_checks),
            "operation": counts([r["operation_correct"] for r in rows]),
            "actions": counts([r["action_correct"] for r in rows]),
            "premature_executions": sum(r["premature_execution"] for r in rows),
            "unsupported_assumptions": sum(len(r["unsupported_assumptions"]) for r in rows),
        })
    return aggregate
