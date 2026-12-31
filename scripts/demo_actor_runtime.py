"""CORE-004 synthetic demonstration; records all structured responses locally."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from albert.contracts import Actor, Goal, Observation, Outcome
from albert.memory import MEMORY, MemoryActor, MemoryReadPolicy
from albert.runtime import ActorRuntime, TaskRequest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New journal file; never overwritten")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output or ROOT / "evidence" / "CORE-004" / f"{stamp}.json"
    metric = "memory.available_bytes"
    scope = {"synthetic-host": frozenset({metric})}

    def provider(subject, name):
        return Observation(subject, name, 4 * 2**30, "synthetic-fixture",
                           now, now + timedelta(seconds=10))

    requester = Actor("actor-a")
    unavailable = MemoryActor("actor-b", scope, provider, lambda: False)
    available = MemoryActor("actor-c", scope, provider)
    runtime = ActorRuntime([requester], [available, unavailable],
                           MemoryReadPolicy(frozenset({requester.id}), scope),
                           lambda: now)
    goal = Goal("demo-goal", requester.id, "Read synthetic memory")
    request = TaskRequest("demo-task", goal.id, 1, requester.id,
                          MEMORY.ref, (("subject", "synthetic-host"), ("metric", metric)))
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        parser.error("The evidence destination already exists")
    report = runtime.submit(requester.id, goal, request)
    runtime.write_journal(output)
    print("CORE-004 | SYNTHETIC DEMONSTRATION")
    for attempt in report.attempts:
        print(f"{attempt.result.task.executor_id}:")
        for event in attempt.trace:
            print(f"  {event.stage}: {event.outcome} ({event.reason})")
    print(f"Final: {report.outcome.value} ({report.reason})")
    if report.observation:
        print(f"Fixture observation: {report.observation.value_bytes} bytes")
    print(f"Journal: {output}")
    return 0 if report.outcome is Outcome.SUCCESS else 1


if __name__ == "__main__":
    raise SystemExit(main())
