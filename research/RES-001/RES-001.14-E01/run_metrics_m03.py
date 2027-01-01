"""M03 instrument conformance. No model server, native providers or hardware needed."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
import zipfile

from run_p1 import ROOT, session_for
from albert.conversation import Intent
from m03_measurement import CASES, score_interpretation, score_result, summarize


class Fixture:
    """Controlled stand-in; knows the visible labels, never a live-model result."""
    def __init__(self):
        self.step = None
        self.context = None

    def interpret(self, utterance, context):
        self.context = context
        return Intent("refine" if context else "new", self.step.target, self.step.measure)


def run_case(case, output, fixture=None):
    delegate = fixture or Fixture()
    session = session_for(delegate)
    rows = []
    anchor = None
    revision = 0
    accepted_at = None
    start = perf_counter()
    for k, step in enumerate(case.steps):
        delegate.step = step
        before = perf_counter()
        turn = session.submit(step.utterance)
        if anchor is None and turn.goal_id and turn.task_id:
            anchor = (turn.goal_id, turn.task_id)
        scored = score_interpretation(step, turn.intent, delegate.context)
        result = score_result(turn, case.objective, anchor, revision, not step.unresolved)
        row = {"cycle": k, "utterance": step.utterance, "context": asdict(delegate.context)
               if delegate.context else None, "intent": asdict(turn.intent) if turn.intent else None,
               "response": turn.response, "status": turn.status, "reason": turn.reason,
               "goal_id": turn.goal_id, "task_id": turn.task_id,
               "revision": turn.dispatch.last_revision if turn.dispatch else None,
               "elapsed_ms": round((perf_counter()-before)*1000, 3), **scored, **result}
        row["clarification_gain"] = None if not rows else round(
            row["request_completeness"] - rows[-1]["request_completeness"], 3)
        # A scripted requester accepts only independently verified completion.
        row["requester_decision"] = "accept" if result["verified"] else (
            "stop" if k == 2 else "clarify_or_correct")
        rows.append(row)
        if turn.dispatch and (turn.goal_id, turn.task_id) == anchor:
            revision = turn.dispatch.last_revision
        if result["verified"]:
            accepted_at = k
            break
    session.write_journal(output / f"{case.id}.json")
    return {"id": case.id, "group": case.group, "objective": case.objective,
            "cycles": rows, "accepted_at": accepted_at,
            "model_calls": 0, "prompt_tokens": None, "completion_tokens": None,
            "elapsed_ms": round((perf_counter()-start)*1000, 3)}


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    records = [run_case(case, output) for case in CASES]
    metrics = summarize(records)
    passed = (metrics["accepted_counts"] == [4, 16, 20] and
              metrics["not_accepted"] == 0 and
              all(s["premature_executions"] == 0 and s["unsupported_assumptions"] == 0
                  and s["known_slots"]["incorrect"] == 0 and s["unresolved_slots"]["incorrect"] == 0
                  and s["operation"]["incorrect"] == 0 and s["actions"]["incorrect"] == 0
                  and all(s[f]["unavailable"] == 0 for f in ("known_slots","unresolved_slots","operation","actions"))
                  for s in metrics["step_metrics"]))
    paths = [Path(__file__).resolve(), Path(__file__).with_name("m03_measurement.py"),
             Path(__file__).with_name("metrics_v1.py"), Path(__file__).with_name("run_p1.py"),
             Path(__file__).with_name("test_m03.py"),
             ROOT / "src/albert/conversation.py", ROOT / "src/albert/runtime.py",
             ROOT / "src/albert/interaction.py", ROOT / "src/albert/memory.py",
             ROOT / "src/albert/contracts.py"]
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    summary = {"schema": "albert.precision-at-a.m03.v1",
               "measurement_mode": "synthetic-instrument-conformance", "live_model_calls": 0,
               "git_head": git.stdout.strip() if git.returncode == 0 else None,
               "source_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in paths},
               "corpus": [asdict(c) for c in CASES], "records": records, "metrics": metrics,
               "outcome": "PASS" if passed else "DEVIATION"}
    (output/"summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.glob("*.json"))}
    (output/"SHA256SUMS.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    archive = output.with_suffix(".zip")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(output.glob("*.json")):
            z.write(path, path.name)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(n)).hexdigest() != h
                                      for n,h in manifest.items()):
            raise RuntimeError("Evidence integrity failure")
    print(f"{summary['outcome']} | SYNTHETIC FIXTURES | P_A counts {metrics['accepted_counts']}/20")
    print("ZIP:", archive)
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or ROOT/"evidence"/"RES-001.14-E01"/(
        "E01-M03-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    return 0 if run(output) else 1


if __name__ == "__main__":
    raise SystemExit(main())
