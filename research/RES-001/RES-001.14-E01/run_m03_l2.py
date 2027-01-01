"""M03-L2: prompt-only intervention over the already measured M03-L1 corpus."""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import subprocess
import zipfile

from run_m03_live import ROOT, MODEL, read_fixture, run, sha
from run_p1 import loopback_request
from albert.llamacpp import PROMPT as BASE_PROMPT

PROMPT_FILE = Path(__file__).with_name("M03_INTERPRETER_v2.md")


class PromptTransport:
    """Only replace the system message; Recorder retains the same payload object."""
    def __init__(self, prompt, transport):
        self.prompt = prompt
        self.transport = transport

    def __call__(self, payload, port):
        system = payload["messages"][0]
        if system != {"role": "system", "content": BASE_PROMPT}:
            raise ValueError("Unexpected baseline prompt")
        system["content"] = self.prompt
        return self.transport(payload, port)


def read_baseline(path, fixture):
    with zipfile.ZipFile(path) as z:
        if z.testzip():
            raise ValueError("L1 CRC failure")
        manifest = json.loads(z.read("SHA256SUMS.json"))
        if set(z.namelist()) != set(manifest) | {"SHA256SUMS.json"} or any(
                sha(z.read(n)) != h for n,h in manifest.items()):
            raise ValueError("L1 manifest mismatch")
        baseline = json.loads(z.read("summary.json"))
    if (baseline["schema"] != "albert.precision-at-a.m03-live.v1"
            or baseline.get("metadata", {}).get("intervention") is not None
            or not baseline["measurement_valid"] or baseline["fixture"]["sha256"] != fixture["sha256"]
            or baseline["metrics"]["n"] != 20 or baseline["random_seed"] != 42):
        raise ValueError("Expected valid L1 reference and identical M03 fixture")
    for name, h in baseline["source_sha256"].items():
        if not (ROOT/name).is_file() or sha((ROOT/name).read_bytes()) != h:
            raise ValueError(f"L1 source differs: {name}")
    for r in baseline["records"]:
        for c in r["calls"]:
            if c["request"]["messages"][0] != {"role":"system","content":BASE_PROMPT}:
                raise ValueError("L1 prompt differs from unchanged adapter")
    return baseline


def get_model(port):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/v1/models")
        response = conn.getresponse()
        models = json.loads(response.read(65536))
        if (response.status != 200 or len(models["data"]) != 1 or
                not models["data"][0]["id"].endswith(MODEL) or
                models["data"][0].get("meta",{}).get("n_ctx") != 2048):
            raise ValueError("Expected one Qwen3-4B model, context 2048, on loopback")
        return models
    finally:
        conn.close()


def comparable_model(models, baseline):
    # Timestamp and alias strings may vary after restart. Check reported
    # model identity, context, architecture, size and quantization metadata.
    current = models["data"][0]
    prior = baseline["metadata"]["model_list"]["data"][0]
    if current["id"] != prior["id"] or current.get("meta") != prior.get("meta"):
        raise ValueError("Reported model identity or metadata differs from L1")


def comparison(old, new):
    b, v = old["metrics"], new["metrics"]
    def sum_field(m, name):
        cs = [s[name] for s in m["step_metrics"]]
        return {"correct":sum(c["correct"] for c in cs),
                "total":sum(c["total"] for c in cs)}
    return {
        "L1": b["accepted_counts"], "L2":v["accepted_counts"],
        "delta_p_a": [round(y-x,6) for x,y in zip(b["p_a"],v["p_a"])],
        "operations": [sum_field(b,"operation"),sum_field(v,"operation")],
        "missing_fields":[sum_field(b,"unresolved_slots"),sum_field(v,"unresolved_slots")],
        "premature_executions":[sum(c["premature_executions"] for c in b["step_metrics"]),
                                sum(c["premature_executions"] for c in v["step_metrics"])],
        "baseline_valid":old["measurement_valid"], "intervention_valid":new["measurement_valid"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-evidence", type=Path, required=True)
    parser.add_argument("--baseline-evidence", type=Path, required=True)
    parser.add_argument("--port", type=int, default=18081)
    args = parser.parse_args()
    try:
        fixture = read_fixture(args.fixture_evidence)
        baseline = read_baseline(args.baseline_evidence,fixture)
        models = get_model(args.port)
        comparable_model(models,baseline)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        parser.error(str(e))
    prompt = PROMPT_FILE.read_text(encoding="utf-8").strip()
    if not prompt or prompt == BASE_PROMPT:
        parser.error("Missing or unchanged experimental prompt")
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    output = ROOT/"evidence"/"RES-001.14-E01"/(
        "E01-M03-L2-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    paths = [Path(__file__),PROMPT_FILE,Path(__file__).with_name("test_m03_l2.py")]
    metadata = {"model_list":models,"git_head":head,
        "intervention":"prompt-only-md-v2","baseline_file":args.baseline_evidence.name,
        "baseline_sha256":sha(args.baseline_evidence.read_bytes()),
        "prompt_sha256":sha(prompt.encode("utf-8")),
        "prompt_text":prompt,
        "intervention_source_sha256":{p.resolve().relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in paths}}
    result = run(output,args.port,PromptTransport(prompt,loopback_request),metadata,fixture)
    print(json.dumps(comparison(baseline,result),indent=2))
    return 0 if result["measurement_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
