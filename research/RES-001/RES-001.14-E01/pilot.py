"""E01-P0: deterministic metric-accounting pilot, not an empirical model test."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from datetime import datetime, timezone


@dataclass(frozen=True)
class Scenario:
    id: str
    score: float
    required_complete: bool
    direct_correct: bool
    clarification_correct: bool


# Explicit synthetic fixture; scores are not model outputs or probabilities.
SCENARIOS = (
    Scenario("S01", .99, True, True, True),
    Scenario("S02", .95, True, True, True),
    Scenario("S03", .92, True, False, True),
    Scenario("S04", .85, True, True, True),
    Scenario("S05", .80, True, False, True),
    Scenario("S06", .70, True, True, True),
    Scenario("S07", .65, True, False, False),
    Scenario("S08", .55, True, True, False),
    Scenario("S09", .45, True, False, True),
    Scenario("S10", .20, True, True, True),
    Scenario("S11", .90, False, False, True),
    Scenario("S12", .10, False, False, False),
)
THRESHOLDS = (0.0, .5, .75, .9, 1.0)


def evaluate(tau, scenarios=SCENARIOS):
    if not 0 <= tau <= 1 or not scenarios:
        raise ValueError("Invalid threshold or empty corpus")
    rows = []
    for s in scenarios:
        direct = s.required_complete and s.score >= tau
        initial_success = direct and s.direct_correct
        ask = not initial_success
        # A clarification that does not yield a valid complete result
        # causes no additional execution in this stipulated setup.
        clarified_success = ask and s.clarification_correct
        rows.append({"id": s.id, "direct": direct, "initial_success": initial_success,
                     "initial_wrong": direct and not s.direct_correct,
                     "asked": ask, "preemptive": not direct,
                     "recovered": direct and not s.direct_correct and clarified_success,
                     "final_success": initial_success or clarified_success,
                     "executions": int(direct) + int(clarified_success)})
    n = len(rows)
    count = lambda field: sum(row[field] for row in rows)
    attempts = count("direct")
    wrong = count("initial_wrong")
    return {
        "threshold": tau, "n": n,
        "direct_attempts": attempts, "direct_success": count("initial_success"),
        "direct_wrong": wrong, "final_success": count("final_success"),
        "p_a0": count("initial_success") / n,
        "p_a1": count("final_success") / n,
        "direct_coverage": attempts / n,
        "direct_risk": wrong / attempts if attempts else None,
        "recovery_rate": count("recovered") / wrong if wrong else None,
        "clarification_rate": count("asked") / n,
        "preemptive_questions": count("preemptive"),
        "questions": count("asked"),
        "executions": count("executions"),
        "rows": rows,
    }


def report():
    return {"schema": "albert.precision-at-a.pilot.v1",
            "mode": "stipulated-synthetic-fixture", "policies": [
                evaluate(tau) for tau in THRESHOLDS]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or Path(__file__).resolve().parents[3] / "evidence" / "RES-001.14-E01" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    output.parent.mkdir(parents=True, exist_ok=True)
    data = report()
    with output.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
    print("E01-P0 | SYNTHETIC METRIC PILOT")
    for p in data["policies"]:
        risk = "-" if p["direct_risk"] is None else f"{p['direct_risk']:.1%}"
        print(f"tau={p['threshold']:.2f} P_A(0)={p['p_a0']:.1%} "
              f"P_A(1)={p['p_a1']:.1%} coverage={p['direct_coverage']:.1%} "
              f"risk={risk} questions={p['questions']} executions={p['executions']}")
    print(f"Evidence: {output}")


if __name__ == "__main__":
    main()
