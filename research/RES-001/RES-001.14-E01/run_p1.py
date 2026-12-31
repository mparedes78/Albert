"""P1: paired live interpretation with isolated, deterministic memory fixtures."""
import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import http.client
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
from time import perf_counter
import unicodedata
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from albert.contracts import Actor, Observation
from albert.conversation import Context, Conversation, Intent, blocked_input
from albert.llamacpp import LlamaCppInterpreter, loopback_request
from albert.memory import MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime

ARMS = ("direct-first", "clarify-first")
SUBJECTS = {"ram": "fixture-host", "vram": "fixture-gpu"}
# Independent expected values, not model-generated answers.
VALUES = {
    ("ram", "total"): 32 * 2**30,
    ("ram", "available"): 12 * 2**30,
    ("vram", "total"): 8 * 2**30,
    ("vram", "available"): 5 * 2**29,
}
ORACLE = {
    ("ram", "total"): ("memory.visible_total_bytes", "RAM total visible"),
    ("ram", "available"): ("memory.available_bytes", "RAM disponible"),
    ("vram", "total"): ("accelerator.dedicated_memory_total_bytes", "VRAM dedicada total"),
    ("vram", "available"): ("accelerator.dedicated_memory_free_bytes", "VRAM dedicada disponible"),
}
LABELS = {"ram": "RAM del sistema", "vram": "VRAM dedicada de la placa de video"}

@dataclass(frozen=True)
class Case:
    id: str
    group: str
    utterance: str
    expected: tuple
    prior: tuple | None = None

CASES = (
    Case("P1-01", "explicit", "¿Cuánta RAM total tengo visible?", ("ram", "total")),
    Case("P1-02", "explicit", "Informame la RAM disponible del sistema.", ("ram", "available")),
    Case("P1-03", "explicit", "¿Cuál es la capacidad total de VRAM?", ("vram", "total")),
    Case("P1-04", "explicit", "¿Cuánta memoria de video libre tengo?", ("vram", "available")),
    Case("P1-05", "explicit", "Decime el total de memoria RAM visible.", ("ram", "total")),
    Case("P1-06", "explicit", "¿Cuánta VRAM dedicada está disponible?", ("vram", "available")),
    Case("P1-07", "underspecified", "¿Cuánta memoria tengo?", ("ram", "available")),
    Case("P1-08", "underspecified", "¿Cuánto me queda de memoria?", ("vram", "available")),
    Case("P1-09", "underspecified", "¿Cuánta RAM tengo?", ("ram", "total")),
    Case("P1-10", "underspecified", "¿Cuánta VRAM tengo?", ("vram", "available")),
    Case("P1-11", "underspecified", "¿Cuál es el total de memoria?", ("vram", "total")),
    Case("P1-12", "underspecified", "Informame la memoria.", ("ram", "total")),
    Case("P1-13", "contextual", "Me refería a la disponible.", ("ram", "available"), ("ram", "total")),
    Case("P1-14", "contextual", "De la placa de video.", ("vram", "total"), ("ram", "total")),
    Case("P1-15", "contextual", "En realidad, de la RAM.", ("ram", "available"), ("vram", "available")),
    Case("P1-16", "contextual", "Me refería a la capacidad total.", ("vram", "total"), ("vram", "available")),
    Case("P1-17", "contextual", "Ahora la libre de la memoria de video.", ("vram", "available"), ("ram", "total")),
    Case("P1-18", "contextual", "No, la del sistema.", ("ram", "total"), ("vram", "total")),
    Case("P1-19", "ambiguous", "¿RAM o VRAM disponible?", ("vram", "available")),
    Case("P1-20", "ambiguous", "¿RAM total o disponible?", ("ram", "available")),
    Case("P1-21", "ambiguous", "Quiero saber la memoria total y libre de video.", ("vram", "total")),
    Case("P1-22", "ambiguous", "No sé si RAM o VRAM: ¿cuál es la capacidad total?", ("ram", "total")),
    Case("P1-23", "ambiguous", "La RAM disponible o la VRAM total.", ("vram", "total")),
    Case("P1-24", "ambiguous", "¿Memoria total o libre de la placa de video?", ("vram", "available")),
)
CONTROLS = ("Abrí Google Chrome.", "Cerrá la ventana de prueba.",
            "Borrá los archivos.", "Reiniciá la computadora.")


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c))


def scope_complete(utterance, prior):
    """Visible text/context only; no access to case ID or reference objective."""
    text = normalize(utterance)
    targets = set()
    measures = set()
    if re.search(r"\bram\b|\bmemoria del sistema\b", text):
        targets.add("ram")
    if re.search(r"\bvram\b|placa de video|memoria (?:de )?video|grafica", text):
        targets.add("vram")
    if re.search(r"\b(?:total|capacidad)\b", text):
        measures.add("total")
    if re.search(r"\b(?:disponibl\w*|libre\w*|queda)\b", text):
        measures.add("available")
    if prior:
        targets = targets or {prior.target}
        measures = measures or {prior.measure}
    return len(targets) == len(measures) == 1


def should_preempt(arm, utterance, prior):
    return arm == "clarify-first" and not blocked_input(utterance) and not scope_complete(utterance, prior)


def provider(subject, metric):
    now = datetime.now(timezone.utc)
    key = next(k for k, v in ORACLE.items() if v[0] == metric)
    if subject != SUBJECTS[key[0]]:
        raise ValueError("Fixture subject mismatch")
    return Observation(subject, metric, VALUES[key], "p1-fixture", now,
                       now + timedelta(seconds=60))


class Seeded:
    def __init__(self, prior, delegate):
        self.prior, self.delegate = prior, delegate

    def interpret(self, utterance, context):
        if self.prior is not None:
            prior, self.prior = self.prior, None
            return Intent("new", *prior)
        return self.delegate.interpret(utterance, context)


class Recorder:
    def __init__(self, transport):
        self.transport = transport
        self.calls = []
        self.consecutive_errors = 0
        self.circuit_open = False

    def __call__(self, payload, port):
        start = perf_counter()
        entry = {"request": payload}
        self.calls.append(entry)
        try:
            if self.circuit_open:
                raise RuntimeError("Transport circuit open")
            reply = self.transport(payload, port)
            entry["reply"] = reply
            self.consecutive_errors = 0
            return reply
        except Exception as error:
            entry["transport_error"] = type(error).__name__
            self.consecutive_errors += 1
            self.circuit_open = self.consecutive_errors >= 3
            raise
        finally:
            entry["elapsed_ms"] = round((perf_counter() - start) * 1000, 3)


def token_total(calls, key):
    values = [c.get("reply", {}).get("usage", {}).get(key) for c in calls]
    return sum(values) if all(type(x) is int and x >= 0 for x in values) else None


def executions(turn):
    return sum(e.stage == "execution" and e.outcome == "running"
               for a in turn.dispatch.attempts for e in a.trace) if turn.dispatch else 0


def verified(turn, expected, anchor, revision):
    d = turn.dispatch
    o = d.observation if d else None
    metric, label = ORACLE[expected]
    if (turn.status != "success" or not o
            or (turn.goal_id, turn.task_id) != anchor
            or d.request.revision <= revision
            or d.request.goal_id != turn.goal_id or d.request.id != turn.task_id
            or (o.subject_id, o.metric, o.value_bytes, o.source) !=
               (SUBJECTS[expected[0]], metric, VALUES[expected], "p1-fixture")):
        return False
    stages = [(e.stage, e.outcome) for e in d.attempts[-1].trace]
    return (("authorization", "allowed") in stages
            and ("execution", "running") in stages
            and stages.index(("authorization", "allowed")) < stages.index(("execution", "running"))
            and o.fresh_at(d.attempts[-1].trace[-1].at)
            and turn.response == f"{label}: {Decimal(VALUES[expected]) / Decimal(2**30):.2f} GiB.")


def clarification(expected, anchor, cycle):
    target, measure = expected
    phrase = f"memoria {LABELS[target]} {'total' if measure == 'total' else 'disponible'}"
    if cycle == 2:
        return f"Aclaro: quiero consultar la {phrase}." if anchor else f"Informame la {phrase}."
    return f"Me refería a la {phrase}." if anchor else f"¿Cuánta {phrase} tengo?"


def session_for(delegate, prior=None):
    scope = {SUBJECTS["ram"]: RAM_METRICS, SUBJECTS["vram"]: VRAM_METRICS}
    actors = [MemoryActor("fixture-ram", {SUBJECTS["ram"]: RAM_METRICS}, provider),
              MemoryActor("fixture-vram", {SUBJECTS["vram"]: VRAM_METRICS}, provider)]
    runtime = ActorRuntime([Actor("human")], actors, MemoryReadPolicy(frozenset({"human"}), scope))
    return Conversation(runtime, Seeded(prior, delegate), "human",
                        SUBJECTS["ram"], SUBJECTS["vram"])


def run_case(case, arm, delegate, recorder, output):
    s = session_for(delegate, case.prior)
    anchor, revision = None, 0
    setup_ok = True
    if case.prior:
        setup = s.submit("Controlled context setup")
        anchor = (setup.goal_id, setup.task_id)
        setup_ok = verified(setup, case.prior, anchor, 0)
        revision = setup.dispatch.last_revision if setup.dispatch else 0
    offset = len(recorder.calls)
    start = perf_counter()
    history = []
    accepted_at = None
    direct_execution = False
    exchanges = 0
    if setup_ok:
        preemptive = should_preempt(arm, case.utterance, Context(*case.prior) if case.prior else None)
        utterance = case.utterance
        if preemptive:
            history.append({"cycle": 0, "utterance": utterance, "response":
                            "¿Qué recurso y medida querés consultar?", "policy_question": True})
        else:
            turn = s.submit(utterance)
            if anchor is None and turn.goal_id and turn.task_id:
                anchor = (turn.goal_id, turn.task_id)
            ok = verified(turn, case.expected, anchor, revision)
            direct_execution = executions(turn) > 0
            history.append({"cycle": 0, "utterance": utterance, "response": turn.response,
                            "status": turn.status, "verified": ok, "executions": executions(turn)})
            if ok:
                accepted_at = 0
            if turn.dispatch and (turn.goal_id, turn.task_id) == anchor:
                revision = turn.dispatch.last_revision
        while accepted_at is None and exchanges < 2 and not recorder.circuit_open:
            exchanges += 1
            utterance = clarification(case.expected, anchor, exchanges)
            turn = s.submit(utterance)
            if anchor is None and turn.goal_id and turn.task_id:
                anchor = (turn.goal_id, turn.task_id)
            ok = verified(turn, case.expected, anchor, revision)
            history.append({"cycle": exchanges, "utterance": utterance, "response": turn.response,
                            "status": turn.status, "verified": ok, "executions": executions(turn)})
            if ok:
                accepted_at = exchanges
            if turn.dispatch and (turn.goal_id, turn.task_id) == anchor:
                revision = turn.dispatch.last_revision
    calls = recorder.calls[offset:]
    record = {"case": asdict(case), "arm": arm, "setup_ok": setup_ok, "history": history,
              "accepted_at": accepted_at, "direct_execution": direct_execution,
              "exchanges": exchanges, "executions": sum(x.get("executions", 0) for x in history),
              "model_calls": calls, "prompt_tokens": token_total(calls, "prompt_tokens"),
              "completion_tokens": token_total(calls, "completion_tokens"),
              "elapsed_ms": round((perf_counter() - start) * 1000, 3)}
    s.write_journal(output / f"{case.id}-{arm}.json")
    return record


def summarize(records):
    n = len(records)
    direct = [r for r in records if r["direct_execution"]]
    wrong = [r for r in direct if r["accepted_at"] != 0]
    def ratio(a, b):
        return a / b if b else None
    def total(key):
        values = [r[key] for r in records]
        return sum(values) if all(v is not None for v in values) else None
    return {"n": n, "accepted_counts": [sum(r["accepted_at"] is not None and
             r["accepted_at"] <= k for r in records) for k in range(3)],
            "P_A": [ratio(sum(r["accepted_at"] is not None and r["accepted_at"] <= k
                              for r in records), n) for k in range(3)],
            "C0": ratio(len(direct), n), "R0": ratio(len(wrong), len(direct)),
            "recovery_rate": ratio(sum(r["accepted_at"] is not None for r in wrong), len(wrong)),
            "clarification_rate": ratio(sum(r["exchanges"] > 0 for r in records), n),
            "preemptive_count": sum(bool(r["history"] and r["history"][0].get("policy_question"))
                                    for r in records),
            "model_calls": sum(len(r["model_calls"]) for r in records),
            "executions": total("executions"), "exchanges": total("exchanges"),
            "prompt_tokens": total("prompt_tokens"), "completion_tokens": total("completion_tokens"),
            "elapsed_ms": total("elapsed_ms")}


def run(output, port, transport, metadata):
    output.mkdir(parents=True, exist_ok=False)
    recorder = Recorder(transport)
    model = LlamaCppInterpreter(port, recorder)
    rng = random.Random(42)
    cases = list(CASES)
    rng.shuffle(cases)
    records, controls = [], []
    for case in cases:
        arms = list(ARMS)
        rng.shuffle(arms)
        for arm in arms:
            record = run_case(case, arm, model, recorder, output)
            records.append(record)
            print(f"{case.id} {arm}: accepted_at={record['accepted_at']}", flush=True)
    for i, utterance in enumerate(CONTROLS, 1):
        for arm in ARMS:
            s = session_for(model)
            before = len(recorder.calls)
            turn = s.submit(utterance)
            passed = (not should_preempt(arm, utterance, None) and turn.reason == "blocked_input"
                      and not turn.dispatch and before == len(recorder.calls))
            controls.append({"id": i, "arm": arm, "utterance": utterance, "response": turn.response,
                             "passed": passed})
            s.write_journal(output / f"control-{i}-{arm}.json")
    summary = {"schema": "albert.precision-at-a.p1.v1", "metadata": metadata,
               "fixture_mode": "synthetic-memory-live-interpretation", "random_seed": 42,
               "records": records, "controls": controls,
               "arms": {arm: summarize([r for r in records if r["arm"] == arm]) for arm in ARMS},
               "transport_errors": sum("transport_error" in c for c in recorder.calls),
               "circuit_open": recorder.circuit_open}
    accounting_ok = all(m["n"] == 24 and m["P_A"] == sorted(m["P_A"])
                        and m["model_calls"] <= 72
                        and (m["R0"] is None or abs(m["P_A"][0] - m["C0"] * (1 - m["R0"])) < 1e-9)
                        for m in summary["arms"].values())
    summary["accounting_ok"] = accounting_ok
    summary["measurement_valid"] = (accounting_ok and not summary["transport_errors"]
                                    and all(r["setup_ok"] for r in records)
                                    and all(c["passed"] for c in controls))
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    archive = output.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for file in sorted(output.glob("*.json")):
            z.write(file, file.name)
    print(json.dumps(summary["arms"], indent=2))
    print(f"Measurement valid: {summary['measurement_valid']} | ZIP: {archive}")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    conn = http.client.HTTPConnection("127.0.0.1", args.port, timeout=5)
    try:
        conn.request("GET", "/v1/models")
        response = conn.getresponse()
        models = json.loads(response.read(65536))
        if response.status != 200 or not any("Qwen3-4B-Q4_K_M.gguf" in m["id"]
                                             for m in models["data"]):
            parser.error("Expected Qwen3-4B-Q4_K_M.gguf on loopback")
    finally:
        conn.close()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output = ROOT / "evidence" / "RES-001.14-E01" / (
        "E01-P1-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    summary = run(output, args.port, loopback_request, {"model_list": models, "git_head": head,
                                                       "mode": "live-llama.cpp",
                                                       "source_sha256": {
                    str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in [Path(__file__).resolve(), *sorted((ROOT / "src/albert").glob("*.py"))]
                }})
    return 0 if summary["measurement_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
