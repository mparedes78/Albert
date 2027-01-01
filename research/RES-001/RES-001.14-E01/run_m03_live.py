"""M03-L1: use the accepted M03 instrument with the unchanged live adapter."""
import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path
import random
import subprocess
import zipfile

from run_p1 import ROOT, Recorder, token_total, loopback_request
from albert.llamacpp import LlamaCppInterpreter
from run_metrics_m03 import run_case
from m03_measurement import CASES, GROUPS, summarize

MODEL = "Qwen3-4B-Q4_K_M.gguf"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_fixture(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip():
            raise ValueError("Fixture ZIP CRC failure")
        manifest = json.loads(z.read("SHA256SUMS.json"))
        if set(z.namelist()) != set(manifest) | {"SHA256SUMS.json"} or any(
                sha(z.read(n)) != h for n, h in manifest.items()):
            raise ValueError("Fixture manifest mismatch")
        s = json.loads(z.read("summary.json"))
    if (s["schema"] != "albert.precision-at-a.m03.v1" or s["outcome"] != "PASS"
            or s["live_model_calls"] != 0 or s["metrics"]["accepted_counts"] != [4,16,20]):
        raise ValueError("Expected accepted M03 positive control")
    for n, h in s["source_sha256"].items():
        if not (ROOT / n).is_file() or sha((ROOT/n).read_bytes()) != h:
            raise ValueError(f"Source differs from accepted fixture: {n}")
    return {"file": path.name, "sha256": sha(path.read_bytes()), "source_sha256": s["source_sha256"]}


class CountedTransport:
    def __init__(self, delegate):
        self.delegate = delegate
        self.attempts = 0

    def __call__(self, payload, port):
        self.attempts += 1
        return self.delegate(payload, port)


class LiveDelegate:
    """The harness assigns a reference step; it is NEVER passed to the adapter."""
    def __init__(self, model):
        self.model = model
        self.context = None
        self.step = None

    def interpret(self, utterance, context):
        self.context = context
        return self.model.interpret(utterance, context)


def score_question(row):
    """Recognize the existing deterministic Core questions without using an LLM judge."""
    if row["actual_action"] != "clarify":
        return None
    fields = {"missing_target": ["target"], "missing_measure": ["measure"],
              "no_context": ["target", "measure"]}.get(row["reason"])
    unresolved = set(row["unresolved"])
    if fields is None:
        return {"asked_fields": None, "specific": None, "necessary": bool(unresolved)}
    return {"asked_fields": fields, "specific": bool(fields) and set(fields) <= unresolved,
            "necessary": bool(unresolved)}


def group_metrics(records):
    result = {}
    for g in GROUPS:
        group = [r for r in records if r["group"] == g]
        result[g] = {"n": len(group), "accepted_counts": [
            sum(r["accepted_at"] is not None and r["accepted_at"] <= k for r in group)
            for k in range(3)],
            "initial_action_correct": sum(r["cycles"][0]["action_correct"] for r in group),
            "initial_unsupported_assumptions": sum(len(r["cycles"][0]["unsupported_assumptions"]) for r in group),
            "premature_executions": sum(c["premature_execution"] for r in group for c in r["cycles"])}
    return result


def run(output, port, transport, metadata, fixture):
    output.mkdir(parents=True, exist_ok=False)
    counter = CountedTransport(transport)
    recorder = Recorder(counter)
    delegate = LiveDelegate(LlamaCppInterpreter(port, recorder))
    cases = list(CASES)
    random.Random(42).shuffle(cases)
    records = []
    for case in cases:
        offset, attempts = len(recorder.calls), counter.attempts
        r = run_case(case, output, delegate)
        calls = recorder.calls[offset:]
        r.update(model_calls=counter.attempts-attempts,
                 inference_requests=len(calls),
                 blocked_transport_requests=len(calls)-(counter.attempts-attempts),
                 prompt_tokens=token_total(calls, "prompt_tokens"),
                 completion_tokens=token_total(calls, "completion_tokens"),
                 calls=calls)
        for row in r["cycles"]:
            row["clarification_question"] = score_question(row)
        records.append(r)
        print(f"{case.id}: {'verified@'+str(r['accepted_at']) if r['accepted_at'] is not None else 'not verified'}",
              flush=True)
    metrics = summarize(records)
    questions = [c["clarification_question"] for r in records for c in r["cycles"]
                 if c["clarification_question"] is not None]
    errors = sum("transport_error" in c for c in recorder.calls)
    # Poor inference, erroneous action and incomplete goals are data, not
    # reasons to discard a run. A transport fault is a recorded deviation.
    accounting = (len(records) == 20 and len(recorder.calls) <= 60 and
                  sum(len(r["cycles"]) for r in records) == len(recorder.calls)
                  and sum(r["model_calls"] for r in records) == counter.attempts
                  and metrics["accepted_counts"] == sorted(metrics["accepted_counts"]))
    paths = [Path(__file__).resolve(), Path(__file__).with_name("test_m03_live.py"),
             ROOT/"src/albert/llamacpp.py"]
    summary = {"schema": "albert.precision-at-a.m03-live.v1",
               "measurement_mode": "live-model-synthetic-memory",
               "metadata": metadata, "fixture": fixture, "random_seed":42,
               "source_sha256": {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in paths},
               "records": records, "metrics": metrics, "by_group": group_metrics(records),
               "clarification_questions": {"total": len(questions),
                   "necessary": sum(q["necessary"] for q in questions),
                   "specific": sum(q["specific"] is True for q in questions),
                   "non_specific": sum(q["specific"] is False for q in questions),
                   "unscored_specificity": sum(q["specific"] is None for q in questions)},
               "transport_attempts": counter.attempts, "transport_error_records": errors,
               "circuit_open": recorder.circuit_open, "accounting_ok": accounting,
               "measurement_valid": accounting and errors == 0}
    (output/"summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    manifest = {p.name: sha(p.read_bytes()) for p in sorted(output.glob("*.json"))}
    (output/"SHA256SUMS.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    archive = output.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(output.glob("*.json")):
            z.write(path, path.name)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() or any(sha(z.read(n)) != h for n,h in manifest.items()):
            raise RuntimeError("Evidence integrity failure")
    print("Measurement valid:", summary["measurement_valid"],
          "| P_A:", metrics["accepted_counts"], "/20 | ZIP:", archive)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-evidence", required=True, type=Path)
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    try:
        fixture = read_fixture(args.fixture_evidence)
        conn = http.client.HTTPConnection("127.0.0.1", args.port, timeout=5)
        try:
            conn.request("GET", "/v1/models")
            reply = conn.getresponse()
            models = json.loads(reply.read(65536))
            if reply.status != 200 or len(models["data"]) != 1 or not models["data"][0]["id"].endswith(MODEL):
                raise ValueError("Expected exactly one Qwen3-4B-Q4_K_M.gguf model")
            if models["data"][0].get("meta", {}).get("n_ctx") != 2048:
                raise ValueError("Expected n_ctx=2048 matching the P1 baseline")
        finally:
            conn.close()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    head = subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT,text=True).strip()
    output = ROOT/"evidence"/"RES-001.14-E01"/(
        "E01-M03-L1-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    s = run(output, args.port, loopback_request, {"model_list":models,"git_head":head}, fixture)
    return 0 if s["measurement_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
