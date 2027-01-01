"""M03-L4: frozen-prompt generalization check on a new bounded corpus."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import subprocess
import zipfile

from run_p1 import ROOT, Recorder, token_total, loopback_request
from albert.llamacpp import LlamaCppInterpreter
from run_metrics_m03 import run_case
from m03_measurement import summarize
from run_m03_live import (read_fixture, sha, CountedTransport, LiveDelegate,
                         score_question, group_metrics)
from run_m03_l2 import PromptTransport, get_model, comparable_model
from run_m03_l3 import PROMPT, cost_summary
from m03_l4_corpus import CASES, CORPUS_ID

# Predeclared engineering gates, not statistical claims.
def qualify(s):
    m = s["metrics"]
    missing = [x["unresolved_slots"] for x in m["step_metrics"]]
    total = sum(x["total"] for x in missing)
    accuracy = sum(x["correct"] for x in missing) / total if total else None
    premature = sum(x["premature_executions"] for x in m["step_metrics"])
    costs = cost_summary(s)
    per_goal = costs["tokens_per_verified_objective"]
    checks = {
        "verified_at_least_18_of_20": m["accepted_counts"][-1] >= 18,
        "zero_premature_execution": premature == 0,
        "missing_detection_at_least_90_percent": accuracy is not None and accuracy >= .90,
        "at_most_1000_tokens_per_verified_objective": per_goal is not None and per_goal <= 1000,
    }
    return {"checks": checks, "missing_detection": accuracy,
            "premature_executions": premature, "costs": costs,
            "outcome": ("INVALID" if not s["measurement_valid"] else
                        "PASS" if all(checks.values()) else "DEVIATION")}


def read_l3(path, fixture):
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("SHA256SUMS.json"))
        if z.testzip() or set(z.namelist()) != set(manifest) | {"SHA256SUMS.json"} or any(
                sha(z.read(n)) != h for n, h in manifest.items()):
            raise ValueError("L3 evidence integrity failure")
        s = json.loads(z.read("summary.json"))
    m = s["metadata"]
    prompt = PROMPT.read_text(encoding="utf-8").strip()
    if (not s["measurement_valid"] or s["schema"] != "albert.precision-at-a.m03-live.v1"
            or m["intervention"] != "prompt-only-md-v3"
            or s["fixture"]["sha256"] != fixture["sha256"]
            or s["metrics"]["accepted_counts"] != [4, 15, 19]
            or m["prompt_text"] != prompt or m["prompt_sha256"] != sha(prompt.encode())):
        raise ValueError("Expected the accepted L3 evidence and its frozen prompt")
    for name, h in {**s["source_sha256"], **m["intervention_source_sha256"]}.items():
        if sha((ROOT / name).read_bytes()) != h:
            raise ValueError(f"L3 source differs: {name}")
    return s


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
    paths = [Path(__file__).resolve(), Path(__file__).with_name("test_m03_l4.py"),
             Path(__file__).with_name("m03_l4_corpus.py"),
             Path(__file__).with_name("M03_L4_PROTOCOL.md"),
             ROOT/"src/albert/llamacpp.py"]
    summary = {"schema": "albert.precision-at-a.m03-l4.v1",
               "measurement_mode": "live-model-synthetic-memory",
               "metadata": metadata, "fixture": fixture, "random_seed":42,
               "corpus_id": CORPUS_ID, "corpus": [asdict(c) for c in CASES],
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
    summary["qualification"] = qualify(summary)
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
    parser.add_argument("--baseline-evidence", required=True, type=Path)
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    try:
        fixture = read_fixture(args.fixture_evidence)
        baseline = read_l3(args.baseline_evidence, fixture)
        models = get_model(args.port)
        comparable_model(models, baseline)
        prompt = PROMPT.read_text(encoding="utf-8").strip()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    output = ROOT/"evidence"/"RES-001.14-E01"/(
        "E01-M03-L4-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    metadata = {
        "model_list": models, "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "intervention": "frozen-v3-new-corpus",
        "baseline_file": args.baseline_evidence.name,
        "baseline_sha256": sha(args.baseline_evidence.read_bytes()),
        "baseline_costs": cost_summary(baseline),
        "prompt_text": prompt, "prompt_sha256": sha(prompt.encode()),
        "frozen_source_sha256": {**baseline["source_sha256"],
                                 **baseline["metadata"]["intervention_source_sha256"]},
    }
    result = run(output, args.port, PromptTransport(prompt, loopback_request), metadata, fixture)
    print(json.dumps(result["qualification"], indent=2))
    return 0 if result["measurement_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
