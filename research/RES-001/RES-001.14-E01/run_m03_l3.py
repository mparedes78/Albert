"""M03-L3: missing-slot prompt refinement and token-cost comparison."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import zipfile

from run_m03_live import ROOT, read_fixture, run, sha
from run_p1 import loopback_request
from run_m03_l2 import PromptTransport, get_model, comparable_model, comparison

PROMPT = Path(__file__).with_name("M03_INTERPRETER_v3.md")
PRIOR_PROMPT = Path(__file__).with_name("M03_INTERPRETER_v2.md")


def read_l2(path, fixture):
    with zipfile.ZipFile(path) as z:
        if z.testzip():
            raise ValueError("L2 CRC failure")
        manifest = json.loads(z.read("SHA256SUMS.json"))
        if set(z.namelist()) != set(manifest) | {"SHA256SUMS.json"} or any(
                sha(z.read(p)) != h for p,h in manifest.items()):
            raise ValueError("L2 manifest mismatch")
        b = json.loads(z.read("summary.json"))
    m = b["metadata"]
    if (not b["measurement_valid"] or b["schema"] != "albert.precision-at-a.m03-live.v1"
            or m["intervention"] != "prompt-only-md-v2"
            or b["fixture"]["sha256"] != fixture["sha256"] or b["random_seed"] != 42
            or b["metrics"]["n"] != 20):
        raise ValueError("Expected valid L2 using the same accepted fixture")
    if m["prompt_text"] != PRIOR_PROMPT.read_text(encoding="utf-8").strip():
        raise ValueError("L2 prompt differs from stored version")
    for name,h in {**b["source_sha256"],**m["intervention_source_sha256"]}.items():
        if not (ROOT/name).is_file() or sha((ROOT/name).read_bytes()) != h:
            raise ValueError(f"L2 source differs: {name}")
    for r in b["records"]:
        for call in r["calls"]:
            if call["request"]["messages"][0]["content"] != m["prompt_text"]:
                raise ValueError("L2 prompt record differs")
    return b


def cost_summary(result):
    m = result["metrics"]
    costs = m["costs"]
    i, o = costs["prompt_tokens"]["total"], costs["completion_tokens"]["total"]
    total = i + o if i is not None and o is not None else None
    n = m["accepted_counts"][-1]
    return {"verified_objectives": n, "input_tokens": i, "output_tokens": o,
            "total_tokens":total, "tokens_per_verified_objective":total/n if total is not None and n else None,
            "model_calls":costs["model_calls"]["total"],"elapsed_ms":costs["elapsed_ms"]["total"],
            "elapsed_ms_per_verified_objective":costs["elapsed_ms"]["per_verified_objective"]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-evidence",type=Path,required=True)
    parser.add_argument("--baseline-evidence",type=Path,required=True)
    parser.add_argument("--port",type=int,default=18081)
    args=parser.parse_args()
    try:
        fixture=read_fixture(args.fixture_evidence)
        baseline=read_l2(args.baseline_evidence,fixture)
        models=get_model(args.port)
        comparable_model(models,baseline)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        parser.error(str(e))
    prompt=PROMPT.read_text(encoding="utf-8").strip()
    if not prompt or prompt==baseline["metadata"]["prompt_text"]:
        parser.error("Missing or unchanged L3 instructions")
    output=ROOT/"evidence"/"RES-001.14-E01"/(
        "E01-M03-L3-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    paths=[Path(__file__),PROMPT,Path(__file__).with_name("test_m03_l3.py")]
    metadata={"model_list":models, "git_head":subprocess.check_output(
        ["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        "intervention":"prompt-only-md-v3","baseline_file":args.baseline_evidence.name,
        "baseline_sha256":sha(args.baseline_evidence.read_bytes()),
        "prompt_text":prompt,"prompt_sha256":sha(prompt.encode()),
        "baseline_costs":cost_summary(baseline),
        "intervention_source_sha256":{p.resolve().relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in paths}}
    result=run(output,args.port,PromptTransport(prompt,loopback_request),metadata,fixture)
    cmp=comparison(baseline,result)
    cmp["L3"]=cmp.pop("L2")
    cmp["L2"]=cmp.pop("L1")
    cmp["token_comparison"]={"L2":cost_summary(baseline),"L3":cost_summary(result)}
    print(json.dumps(cmp,indent=2))
    return 0 if result["measurement_valid"] else 1


if __name__=="__main__":
    raise SystemExit(main())
