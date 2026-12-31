"""CORE-005: scripted conversation by default; optional live loopback interpretation."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from albert.contracts import Actor, Observation
from albert.conversation import Conversation, Intent
from albert.llamacpp import LlamaCppInterpreter
from albert.memory import MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime

DIALOGUE = (
    ("Computadora, ¿cuánta memoria tengo?", Intent("new", "ram", "total")),
    ("Me refería a la disponible en la placa de video.", Intent("refine", "vram", "available")),
    ("Cerrá Google Chrome.", None),
)


class FixtureInterpreter:
    def interpret(self, utterance, context):
        for phrase, intent in DIALOGUE:
            if utterance == phrase and intent is not None:
                return intent
        return Intent("unsupported", "unspecified", "unspecified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-model", action="store_true",
                        help="Use an already running local llama.cpp service; readings are still synthetic")
    parser.add_argument("--port", type=int, default=18081)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    output = args.output or ROOT / "evidence" / "CORE-005" / (
        now.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        parser.error("Evidence file already exists")
    scope = {"fixture-host": RAM_METRICS, "fixture-gpu": VRAM_METRICS}

    def provider(subject, metric):
        values = {
            "memory.visible_total_bytes": 32 * 2**30,
            "memory.available_bytes": 12 * 2**30,
            "accelerator.dedicated_memory_total_bytes": 8 * 2**30,
            "accelerator.dedicated_memory_free_bytes": 5 * 2**29,
        }
        at = datetime.now(timezone.utc)
        return Observation(subject, metric, values[metric], "synthetic-fixture",
                           at, at + timedelta(seconds=10))

    requester = Actor("human")
    runtime = ActorRuntime([requester], [
        MemoryActor("actor-b", scope, provider, lambda: False),
        MemoryActor("actor-c", scope, provider),
    ], MemoryReadPolicy(frozenset({requester.id}), scope))
    interpreter = LlamaCppInterpreter(args.port) if args.live_model else FixtureInterpreter()
    session = Conversation(runtime, interpreter, requester.id, "fixture-host", "fixture-gpu")
    print("CORE-005 | SYNTHETIC READINGS | " +
          ("LIVE LOCAL INTERPRETER" if args.live_model else "SCRIPTED INTERPRETER"))
    try:
        for utterance, _ in DIALOGUE:
            print(f"Usuario: {utterance}")
            turn = session.submit(utterance)
            print(f"Albert: {turn.response}")
    finally:
        session.write_journal(output)
        print(f"Journal: {output}")
    expected = ["RAM total visible: 32.00 GiB.", "VRAM dedicada disponible: 2.50 GiB.",
                "No ejecuté ninguna acción."]
    turns = session.turns
    passed = ([turn.response for turn in turns] == expected
              and turns[0].goal_id == turns[1].goal_id
              and turns[0].task_id == turns[1].task_id
              and turns[2].dispatch is None)
    print("PASS" if passed else "DEVIATION")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
