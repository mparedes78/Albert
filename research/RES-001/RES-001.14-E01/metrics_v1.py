"""Model-independent Precision at A accounting; independent oracle inputs."""
from dataclasses import dataclass
from math import isfinite
from typing import Mapping

SCHEMA = "albert.precision-at-a.metrics.v1"
COST_UNITS = {
    "model_calls": "count", "executions": "count", "prompt_tokens": "tokens",
    "completion_tokens": "tokens", "elapsed_ms": "ms",
    "energy_j": "joules", "bytes_exchanged": "bytes",
}


@dataclass(frozen=True)
class Cycle:
    """Cycle zero is the initial decision; later cycles are completed exchanges."""
    verified: bool
    executions: int
    # Optional independent ordinal/rubric score, not model self-confidence.
    quality: float | None = None

    def __post_init__(self):
        if type(self.verified) is not bool or type(self.executions) is not int or self.executions < 0:
            raise ValueError("Invalid cycle")
        if self.quality is not None and (type(self.quality) not in (int, float)
                or not isfinite(self.quality) or not 0 <= self.quality <= 1):
            raise ValueError("Quality must be a finite value in [0, 1]")


@dataclass(frozen=True)
class Trial:
    id: str
    cycles: tuple[Cycle, ...]
    sufficiency: str  # separately scored at initial request: sufficient/insufficient/unknown
    costs: Mapping[str, int | float | None]

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id or not isinstance(self.cycles, tuple) or not self.cycles:
            raise ValueError("Missing trial ID or initial cycle")
        if any(not isinstance(c, Cycle) for c in self.cycles):
            raise ValueError("Invalid cycles")
        if self.sufficiency not in {"sufficient", "insufficient", "unknown"}:
            raise ValueError("Invalid sufficiency")
        if set(self.costs) - set(COST_UNITS):
            raise ValueError("Unknown cost unit")
        for k, value in self.costs.items():
            if value is not None:
                if type(value) not in (int, float) or not isfinite(value) or value < 0:
                    raise ValueError("Invalid cost")
                if COST_UNITS[k] in {"count", "tokens", "bytes"} and type(value) is not int:
                    raise ValueError("Discrete cost must be integer")
        if self.costs.get("executions") is not None and self.costs["executions"] != sum(c.executions for c in self.cycles):
            raise ValueError("Execution evidence mismatch")

    @property
    def accepted_at(self):
        # An invalidated acceptance is not retained in the cumulative metric.
        # Only the final uninterrupted verified stretch counts as durable.
        if not self.cycles[-1].verified:
            return None
        k = len(self.cycles) - 1
        while k > 0 and self.cycles[k - 1].verified:
            k -= 1
        return k


def ratio(a, b):
    return a / b if b else None


def evaluate(trials, expected_ids, horizon):
    """Strict declared denominator. Unknown costs and undefined ratios are null."""
    trials, expected_ids = tuple(trials), tuple(expected_ids)
    if type(horizon) is not int or horizon < 0 or not expected_ids:
        raise ValueError("Invalid budget or denominator")
    if len(set(expected_ids)) != len(expected_ids):
        raise ValueError("Duplicate expected IDs")
    ids = [t.id for t in trials]
    if len(set(ids)) != len(ids) or set(ids) != set(expected_ids):
        raise ValueError("Missing, unexpected or duplicate trial")
    if any(len(t.cycles) > horizon + 1 for t in trials):
        raise ValueError("Clarification budget exceeded")
    n = len(trials)
    final = sum(t.accepted_at is not None for t in trials)
    accepted_counts = [sum(t.accepted_at is not None and t.accepted_at <= k for t in trials)
                       for k in range(horizon + 1)]
    direct = [t for t in trials if t.cycles[0].executions > 0]
    wrong_direct = [t for t in direct if t.accepted_at != 0]
    if any(t.accepted_at == 0 and not t.cycles[0].executions for t in trials):
        raise ValueError("Verified initial completion without execution: unsupported in this v1")
    by_cycle = []
    for k in range(1, horizon + 1):
        attempted = [t for t in trials if len(t.cycles) > k
                     and (t.accepted_at is None or t.accepted_at >= k)]
        gains = accepted_counts[k] - accepted_counts[k - 1]
        if gains > len(attempted):
            raise ValueError("Inconsistent clarification gain")
        # Quality stagnation is measured only with two independent rubric scores.
        scored = [t for t in attempted if t.cycles[k-1].quality is not None
                  and t.cycles[k].quality is not None]
        stalled = sum(t.cycles[k].quality <= t.cycles[k-1].quality
                      and not t.cycles[k].verified for t in scored)
        by_cycle.append({
            "cycle": k, "newly_verified": gains, "delta_p_a": ratio(gains, n),
            "unresolved_exchanges": len(attempted),
            "conditional_yield": ratio(gains, len(attempted)),
            "without_new_verified_completion": len(attempted) - gains,
            "quality_scored_exchanges": len(scored),
            "quality_stagnation_count": stalled if scored else None,
            "quality_stagnation_rate": ratio(stalled, len(scored)),
        })
    strata = {}
    for label in ("sufficient", "insufficient", "unknown"):
        group = [t for t in trials if t.sufficiency == label]
        strata[label] = {"n": len(group), "verified": sum(t.accepted_at is not None for t in group),
                         "p_a": [ratio(sum(t.accepted_at is not None and t.accepted_at <= k
                                           for t in group), len(group)) for k in range(horizon+1)]}
    costs = {}
    for name, unit in COST_UNITS.items():
        values = [t.costs.get(name) for t in trials]
        known = [v for v in values if v is not None]
        total = sum(known) if len(known) == n else None
        costs[name] = {"unit":unit, "known_trials":len(known), "total":total,
                       "per_verified_objective":ratio(total, final) if total is not None else None}
    return {
        "schema": SCHEMA, "n": n, "horizon": horizon, "accepted_counts": accepted_counts,
        "p_a": [ratio(i,n) for i in accepted_counts], "direct_coverage":ratio(len(direct),n),
        "direct_risk":ratio(len(wrong_direct),len(direct)),
        "autonomous_zero_exchange":ratio(accepted_counts[0],n),
        "recovery_rate":ratio(sum(t.accepted_at is not None for t in wrong_direct),len(wrong_direct)),
        "clarification_rate":ratio(sum(len(t.cycles)>1 for t in trials),n),
        "exchanges":sum(len(t.cycles)-1 for t in trials),
        "invalidated_trials":sum(any(a.verified and not b.verified
                                    for a,b in zip(t.cycles,t.cycles[1:])) for t in trials),
        "sufficiency_coverage":ratio(sum(t.sufficiency!="unknown" for t in trials),n),
        "sufficiency_strata":strata, "cycles":by_cycle, "costs":costs,
    }
