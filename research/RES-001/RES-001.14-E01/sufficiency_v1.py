"""Research-only input rubric and semantic progress vector; no actor/model dependency."""
from dataclasses import dataclass

RESOLVED = frozenset({"explicit", "inherited"})
STATES = RESOLVED | {"missing", "conflicting", "unknown"}
FIELDS = ("operation", "target", "measure")


@dataclass(frozen=True)
class Scope:
    objective: str
    target: str
    measure: str
    constraints: str = "contract"
    acceptance: str = "contract"

    def __post_init__(self):
        if self.objective not in {"single", "multiple", "unknown"}:
            raise ValueError("Invalid objective")
        if self.target not in STATES or self.measure not in STATES:
            raise ValueError("Invalid slot evidence")
        if self.constraints not in {"contract", "explicit", "missing", "unknown"}:
            raise ValueError("Invalid restrictions")
        if self.acceptance not in {"contract", "explicit", "missing", "unknown"}:
            raise ValueError("Invalid acceptance rule")

    @property
    def sufficient(self):
        # Unknown information is not automatically classified as known insufficient.
        if self.objective == "multiple" or self.target in {"missing","conflicting"} or (
                self.measure in {"missing","conflicting"} or self.constraints=="missing"
                or self.acceptance=="missing"):
            return False
        if "unknown" in (self.objective,self.target,self.measure,self.constraints,self.acceptance):
            return None
        return self.objective=="single" and self.target in RESOLVED and self.measure in RESOLVED


# Analyst labels from visible initial utterances and prior context only.
# Never inferred from model outputs or trial acceptance. Single analyst,
# not an independently double-annotated or externally validated rubric.
P1_SCOPE = {
    **{f"P1-{i:02}":Scope("single","explicit","explicit") for i in range(1,7)},
    "P1-07":Scope("single","missing","missing"),
    "P1-08":Scope("single","missing","explicit"),
    "P1-09":Scope("single","explicit","missing"),
    "P1-10":Scope("single","explicit","missing"),
    "P1-11":Scope("single","missing","explicit"),
    "P1-12":Scope("single","missing","missing"),
    "P1-13":Scope("single","inherited","explicit"),
    "P1-14":Scope("single","explicit","inherited"),
    "P1-15":Scope("single","explicit","inherited"),
    "P1-16":Scope("single","inherited","explicit"),
    "P1-17":Scope("single","explicit","explicit"),
    "P1-18":Scope("single","explicit","inherited"),
    "P1-19":Scope("single","conflicting","explicit"),
    "P1-20":Scope("single","explicit","conflicting"),
    "P1-21":Scope("multiple","explicit","conflicting"),
    "P1-22":Scope("single","conflicting","explicit"),
    "P1-23":Scope("single","conflicting","conflicting"),
    "P1-24":Scope("single","explicit","conflicting"),
}


def semantic_vector(intent, context, expected):
    """Match operation, effective target and effective measure; no scalar weights."""
    if not isinstance(intent,dict) or set(intent)!=set(FIELDS):
        return None
    if intent["operation"] not in {"new","refine","unsupported"} or (
            intent["target"] not in {"ram","vram","unspecified"}
            or intent["measure"] not in {"total","available","unspecified"}):
        return None
    if intent["operation"]=="unsupported" and any(intent[k]!="unspecified" for k in FIELDS[1:]):
        return None
    resolved=dict(intent)
    if intent["operation"]=="refine" and context is not None:
        for k in FIELDS[1:]:
            if intent[k]=="unspecified":
                resolved[k]=context[k]
    return tuple(resolved[k]==expected[k] for k in FIELDS)


def transition(before, after):
    """Compare componentwise. Unscored pairs must not be counted as unchanged."""
    if before is None or after is None:
        return None
    if len(before)!=len(FIELDS) or len(after)!=len(FIELDS) or not all(
            type(v) is bool for v in (*before,*after)):
        raise ValueError("Invalid progress vector")
    gains=tuple(k for k,a,b in zip(FIELDS,before,after) if not a and b)
    losses=tuple(k for k,a,b in zip(FIELDS,before,after) if a and not b)
    kind="mixed" if gains and losses else ("improved" if gains else (
          "regressed" if losses else "unchanged"))
    return {"kind":kind,"gains":gains,"losses":losses}
