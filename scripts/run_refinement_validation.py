"""CORE-006-R1: controlled wrong-intent seeds, live requester clarification."""
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from albert.contracts import Actor
from albert.conversation import Conversation, Intent, METRICS
from albert.llamacpp import LlamaCppInterpreter
from albert.memory import MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime
from albert.system_memory import (
    RAM_SUBJECT, WindowsMemoryProvider, NvidiaMemoryProvider,
    discover_nvidia, select_gpu,
)


@dataclass(frozen=True)
class Case:
    id: str
    original: str
    seed: Intent
    expected: tuple[str, str]
    clarifications: tuple[str, str]
    seed_origin: str


CASES = (
    Case("R1-T01", "¿Cuánta RAM disponible tengo?",
         Intent("new", "vram", "available"), ("ram", "available"),
         ("Me refería a la RAM disponible, no a la memoria de video.",
          "Aclaro: la memoria RAM del sistema que está disponible."),
         "observed-live-deviation"),
    Case("R1-T02", "¿Cuánta VRAM disponible tengo?",
         Intent("new", "ram", "available"), ("vram", "available"),
         ("Me refería a la memoria dedicada disponible de la placa de video.",
          "Aclaro: la memoria de video dedicada libre."),
         "controlled-analogous-seed"),
    Case("R1-T03", "¿Cuánta RAM total tengo?",
         Intent("new", "ram", "available"), ("ram", "total"),
         ("Me refería al total de RAM visible, no a la disponible.",
          "Aclaro: la capacidad total de RAM visible del sistema."),
         "controlled-analogous-seed"),
)


class SeededInterpreter:
    """Force only the initial wrong intent. All subsequent turns use the delegate."""

    def __init__(self, seed, delegate):
        self._seed = seed
        self._delegate = delegate
        self._first = True

    def interpret(self, utterance, context):
        if self._first:
            self._first = False
            return self._seed
        return self._delegate.interpret(utterance, context)


def matches(turn, expected, gpu_subject):
    """Check observed fact, not merely the model's proposed slots."""
    target, measure = expected
    metric, label = METRICS[expected]
    subject = RAM_SUBJECT if target == "ram" else gpu_subject
    source = "GlobalMemoryStatusEx" if target == "ram" else "nvidia-smi:memory"
    d = turn.dispatch
    o = d.observation if d else None
    if (turn.status != "success" or not o or o.metric != metric
            or o.subject_id != subject or o.source != source
            or (measure == "total" and o.value_bytes <= 0)):
        return False
    if turn.response != f"{label}: {Decimal(o.value_bytes) / Decimal(2**30):.2f} GiB.":
        return False
    a = d.attempts[-1]
    stages = [(e.stage, e.outcome) for e in a.trace]
    return (("authorization", "allowed") in stages
            and ("execution", "running") in stages
            and stages.index(("authorization", "allowed")) < stages.index(("execution", "running"))
            and o.fresh_at(a.trace[-1].at))


def recovered(seed, turn, expected, gpu_subject):
    metric_ok = matches(turn, expected, gpu_subject)
    correlation = bool(seed.dispatch and turn.dispatch
                       and seed.goal_id == turn.goal_id
                       and seed.task_id == turn.task_id
                       and turn.dispatch.request.revision > seed.dispatch.last_revision)
    return metric_ok, correlation


def run_case(case, ram, gpu, delegate, destination):
    requester = Actor("human")
    actors = [
        MemoryActor("windows-ram", {RAM_SUBJECT: RAM_METRICS}, ram),
        MemoryActor("nvidia-vram", {gpu.subject: VRAM_METRICS}, gpu),
    ]
    scope = {RAM_SUBJECT: RAM_METRICS, gpu.subject: VRAM_METRICS}
    runtime = ActorRuntime([requester], actors,
                           MemoryReadPolicy(frozenset({requester.id}), scope))
    session = Conversation(runtime, SeededInterpreter(case.seed, delegate),
                           requester.id, RAM_SUBJECT, gpu.subject)
    record = {"case": case.id, "seed_origin": case.seed_origin,
              "expected_metric": METRICS[case.expected][0],
              "clarifications": [], "recovered_at": None}
    print(f"\n{case.id} | CONTROLLED INITIAL INTENT")
    try:
        start = perf_counter()
        seed = session.submit(case.original)
        seed_ok = matches(seed, (case.seed.target, case.seed.measure), gpu.subject)
        record["seed"] = {"valid_setup": seed_ok, "response": seed.response,
                          "elapsed_ms": round((perf_counter() - start) * 1000, 3)}
        print(f"Usuario: {case.original}")
        print(f"Albert (seed): {seed.response}")
        if not seed_ok:
            record["outcome"] = "SETUP_FAILED"
            return record
        for i, utterance in enumerate(case.clarifications, 1):
            start = perf_counter()
            turn = session.submit(utterance)
            metric_ok, correlation = recovered(seed, turn, case.expected, gpu.subject)
            record["clarifications"].append({
                "cycle": i, "utterance": utterance, "response": turn.response,
                "status": turn.status, "metric_ok": metric_ok,
                "correlation_ok": correlation,
                "elapsed_ms": round((perf_counter() - start) * 1000, 3),
            })
            print(f"Usuario: {utterance}")
            print(f"Albert: {turn.response}")
            if metric_ok and correlation:
                record["recovered_at"] = i
                break
        record["outcome"] = "PASS" if record["recovered_at"] else "DEVIATION"
        print(f"{case.id}: {record['outcome']}")
        return record
    finally:
        session.write_journal(destination)


def validate(output, ram, gpu, delegate, measurement_mode):
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for case in CASES:
        results.append(run_case(case, ram, gpu, delegate, output / f"{case.id}.json"))
    first = sum(r["recovered_at"] == 1 for r in results)
    final = sum(r["recovered_at"] is not None for r in results)
    valid = sum(r["outcome"] != "SETUP_FAILED" for r in results)
    outcome = "PASS" if final == len(CASES) else "DEVIATION"
    summary = {
        "schema": "albert.core006-refinement.v1",
        "measurement_mode": measurement_mode,
        "interpreter": type(delegate).__name__,
        "seed_mode": "controlled-typed-intent",
        "historical_initial_interpretation": {"passed": 3, "total": 4,
                                              "evidence": "CORE-006-20261231T204750997933Z.zip"},
        "cases": results,
        "valid_setups": valid,
        "recovered_first_clarification": first,
        "recovered_within_two_clarifications": final,
        "total_cases": len(CASES),
        "outcome": outcome,
    }
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)
                                         + "\n", encoding="utf-8")
    archive = output.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in sorted(output.glob("*.json")):
            z.write(file, file.name)
    print(f"\n{outcome} | first={first}/{len(CASES)} | final={final}/{len(CASES)}")
    print(f"ZIP: {archive}")
    return outcome == "PASS"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu-uuid", help="Explicit discovered NVIDIA GPU UUID")
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Native Windows Python required")
    try:
        gpu_uuid = select_gpu(discover_nvidia(), args.gpu_uuid)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.error("GPU discovery failed: " + type(error).__name__)
    if not gpu_uuid:
        parser.error("Exactly one visible GPU or an explicit discovered UUID required")
    output = ROOT / "evidence" / "CORE-006" / (
        "CORE-006-R1-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    return 0 if validate(output, WindowsMemoryProvider(), NvidiaMemoryProvider(gpu_uuid),
                         LlamaCppInterpreter(args.port), "native-windows") else 1


if __name__ == "__main__":
    raise SystemExit(main())
