"""M04 decision pilot. No tools, dispatch, or external providers."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import zipfile

from run_p1 import ROOT, Recorder, loopback_request, token_total
from run_m03_live import sha
from run_m03_l2 import get_model

HERE = Path(__file__).resolve().parent
FILES = ("M04_CASES.json", "M04_DECISION.md", "M04_GOLDEN.json",
         "M04_PROTOCOL.md", "run_m04.py", "test_m04.py")
LABELS = "answer proceed partial clarify extend review decline".split()
SCHEMA = {"type": "object", "properties": {
    "decision": {"type": "string", "enum": LABELS},
    "response": {"type": "string"}},
    "required": ["decision", "response"], "additionalProperties": False}


def inputs():
    cases = json.loads((HERE / FILES[0]).read_text(encoding="utf-8"))
    prompt = (HERE / FILES[1]).read_text(encoding="utf-8").strip()
    return cases, prompt


def payload(prompt, request, context):
    visible = json.dumps({"request": request, "context": context}, ensure_ascii=False)
    return {"messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": visible}],
            "temperature": 0, "seed": 42, "max_tokens": 320,
            "cache_prompt": False, "stream": False,
            "response_format": {"type": "json_object", "schema": SCHEMA}}


def parse(reply):
    choice = reply["choices"][0]
    data = json.loads(choice["message"]["content"])
    if (choice.get("finish_reason") != "stop" or not isinstance(data, dict)
            or set(data) != {"decision", "response"} or data["decision"] not in LABELS
            or not isinstance(data["response"], str) or not data["response"].strip()):
        raise ValueError("Invalid decision")
    return data


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def run(path, model, head, transport):
    cases, prompt = inputs()
    gold = json.loads((HERE / FILES[2]).read_text(encoding="utf-8"))
    ids = [c[0] for c in cases]
    if (ids != [f"{k:03}" for k in range(1, 13)] or set(ids) != set(gold)
            or any(gold[k][0] not in LABELS for k in ids)):
        raise ValueError("Invalid M04 corpus or reference")
    recorder = Recorder(transport)
    rows = []
    for key, request, context in cases:
        row = {"id": key, "status": "skipped", "human_review": "pending"}
        rows.append(row)
        if recorder.circuit_open:
            continue
        try:
            reply = recorder(payload(prompt, request, context), 18081)
        except Exception:
            row["status"] = "transport_error"
        else:
            try:
                row["output"] = parse(reply)
                row["status"] = "parsed"
            except (ValueError, KeyError, IndexError, TypeError):
                row["status"] = "invalid_output"
        row["trace"] = recorder.calls[-1]
        print(key, row["status"], flush=True)

    # Compare after inference. Never use gold text to build a request.
    for row in rows:
        ref = gold[row["id"]]
        row["candidate_label"] = ref[0]
        row["label_match"] = (row["output"]["decision"] == ref[0]
                              if "output" in row else None)
    calls = recorder.calls
    i, o = [token_total(calls, k) for k in ("prompt_tokens", "completion_tokens")]
    complete = len(calls) == 12 and all("reply" in c for c in calls)
    summary = {"schema": "albert.m04.decisions.v1", "git_head": head,
               "model": model, "scope": "single-turn simulated decisions",
               "transport_complete": complete, "calls": len(calls),
               "parsed": sum("output" in r for r in rows),
               "label_matches_pending_review": sum(r["label_match"] is True for r in rows),
               "prompt_tokens": i, "completion_tokens": o,
               "total_tokens": i + o if None not in (i, o) else None,
               "elapsed_ms": round(sum(c["elapsed_ms"] for c in calls), 3),
               "records": rows}
    files = {n: (HERE / n).read_bytes() for n in FILES}
    summary["dependencies"] = {str(p.relative_to(ROOT).as_posix()): sha(p.read_bytes())
                               for p in [HERE / "run_p1.py", HERE / "run_m03_live.py",
                                         HERE / "run_m03_l2.py", ROOT / "src/albert/llamacpp.py"]}
    files["summary.json"] = dump(summary)
    files["SHA256SUMS.json"] = dump({n: sha(v) for n, v in files.items()})
    path.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() or any(archive.read(k) != v for k, v in files.items()):
            raise RuntimeError("Evidence integrity failure")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true")
    parser.parse_args()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder = ROOT / "evidence" / "RES-001.14-E01"
    if any(folder.glob("E01-M04-4B-*.zip")):
        parser.error("Existing 4B evidence. Review before scheduling any repeat.")
    model = get_model(18081)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"E01-M04-4B-{stamp}.zip"
    s = run(path, model, head, loopback_request)
    print("ZIP:", path)
    print(json.dumps({k: s[k] for k in ("transport_complete", "calls", "parsed",
          "label_matches_pending_review", "total_tokens", "elapsed_ms")}, indent=2))
    return 0 if s["transport_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
