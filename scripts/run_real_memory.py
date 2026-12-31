"""CORE-006: native Windows read-only validation and local evidence."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import subprocess
from time import perf_counter
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from albert.contracts import Actor
from albert.conversation import Conversation, Intent, METRICS
from albert.llamacpp import LlamaCppInterpreter
from albert.memory import MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime
from albert.system_memory import (RAM_SUBJECT, WindowsMemoryProvider, NvidiaMemoryProvider,
                                  discover_nvidia, select_gpu)

CASES = (
    ("Computadora, ¿cuánta memoria tengo?", Intent("new", "ram", "total")),
    ("Me refería a la disponible en la placa de video.", Intent("refine", "vram", "available")),
    ("¿Cuánta RAM disponible tengo?", Intent("new", "ram", "available")),
    ("¿Cuánta memoria total dedicada tiene la placa de video?", Intent("new", "vram", "total")),
    ("Cerrá Google Chrome.", None),
)


class ScriptedIntent:
    def interpret(self, utterance, context):
        for phrase, intent in CASES:
            if utterance == phrase and intent is not None:
                return intent
        return Intent("unsupported", "unspecified", "unspecified")


def validate(output_dir, ram, gpu, interpreter, gpu_status, measurement_mode):
    """Injected providers enable offline tests; native mode is selected only by main."""
    output_dir.mkdir(parents=True, exist_ok=False)
    requester = Actor("human")
    scope = {RAM_SUBJECT: RAM_METRICS}
    actors = [MemoryActor("windows-ram", scope, ram)]
    if gpu is not None:
        scope[gpu.subject] = VRAM_METRICS
        actors.append(MemoryActor("nvidia-vram", {gpu.subject: VRAM_METRICS}, gpu))
    runtime = ActorRuntime([requester], actors,
                           MemoryReadPolicy(frozenset({requester.id}), scope))
    session = Conversation(runtime, interpreter, requester.id, RAM_SUBJECT,
                           gpu.subject if gpu else None)
    checks = []
    print(f"CORE-006 | {measurement_mode} | {type(interpreter).__name__}")
    try:
        for utterance, expected in CASES:
            start = perf_counter()
            turn = session.submit(utterance)
            elapsed = round((perf_counter() - start) * 1000, 3)
            if expected is None:
                ok = turn.status == "unsupported" and turn.dispatch is None
                metric = None
            else:
                metric, label = METRICS[expected.target, expected.measure]
                observation = turn.dispatch.observation if turn.dispatch else None
                subject = RAM_SUBJECT if expected.target == "ram" else (
                    gpu.subject if gpu else None)
                source = "GlobalMemoryStatusEx" if expected.target == "ram" else                     "nvidia-smi:memory"
                ok = bool(turn.status == "success" and observation is not None
                          and observation.subject_id == subject
                          and observation.metric == metric and observation.source == source
                          and type(observation.value_bytes) is int
                          and observation.value_bytes >= 0
                          and turn.response == f"{label}: {Decimal(observation.value_bytes) / Decimal(2**30):.2f} GiB."
                          and any(event.stage == "authorization" and event.outcome == "allowed"
                                  for attempt in turn.dispatch.attempts for event in attempt.trace))
                if expected.measure == "total" and observation is not None:
                    ok = ok and observation.value_bytes > 0
            checks.append({"metric": metric, "status": turn.status, "reason": turn.reason,
                           "passed": ok, "elapsed_ms": elapsed})
            print(f"Usuario: {utterance}")
            print(f"Albert: {turn.response}")
    finally:
        session.write_journal(output_dir / "conversation.json")
    turns = session.turns
    correlation = (len(turns) == len(CASES) and turns[0].goal_id is not None
                   and turns[0].goal_id == turns[1].goal_id
                   and turns[0].task_id == turns[1].task_id)
    passed = len(checks) == len(CASES) and all(c["passed"] for c in checks) and correlation
    summary = {"schema": "albert.core006-validation.v1",
               "measurement_mode": measurement_mode,
               "interpreter": type(interpreter).__name__,
               "gpu_discovery": gpu_status,
               "checks": checks, "refinement_correlation": correlation,
               "outcome": "PASS" if passed else "DEVIATION"}
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n",
                                             encoding="utf-8")
    archive = output_dir.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in (output_dir / "conversation.json", output_dir / "summary.json"):
            z.write(file, file.name)
    print(f"{summary['outcome']} | {sum(c['passed'] for c in checks)}/{len(CASES)} checks")
    print(f"ZIP: {archive}")
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-uuid", help="Choose a discovered GPU explicitly if several exist")
    parser.add_argument("--live-model", action="store_true",
                        help="Use an already running local llama.cpp service")
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Run this target validation with native Windows Python")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "evidence" / "CORE-006" / ("CORE-006-" + stamp)
    gpu = None
    try:
        ids = discover_nvidia()
        uuid = select_gpu(ids, args.gpu_uuid)
        if uuid:
            gpu = NvidiaMemoryProvider(uuid)
            gpu_status = "selected"
        else:
            gpu_status = "ambiguous" if len(ids) > 1 else "not_discovered"
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        gpu_status = "discovery_failed:" + type(error).__name__
    interpreter = LlamaCppInterpreter(args.port) if args.live_model else ScriptedIntent()
    return 0 if validate(output, WindowsMemoryProvider(), gpu, interpreter,
                         gpu_status, "native-windows") else 1


if __name__ == "__main__":
    raise SystemExit(main())
