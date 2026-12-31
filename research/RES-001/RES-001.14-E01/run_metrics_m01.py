"""E01-M01: reproduce P1 metrics from recorded cycles without model execution."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

from metrics_v1 import Cycle, Trial, evaluate

ROOT = Path(__file__).resolve().parents[3]
P1_SHA = "7ca4d5d105b35712906323297bd4fa178e58b3da60db6cfb3123354941581d4f"
ARMS = ("direct-first", "clarify-first")
IDS = tuple(f"P1-{i:02}" for i in range(1,25))


def reconcile(actual, expected):
    pairs = {"accepted_counts":"accepted_counts", "p_a":"P_A", "direct_coverage":"C0",
             "direct_risk":"R0", "recovery_rate":"recovery_rate",
             "clarification_rate":"clarification_rate", "exchanges":"exchanges"}
    for m, baseline in pairs.items():
        if actual[m] != expected[baseline]:
            raise ValueError(f"Historical metric mismatch: {m}")
    for cost in ("model_calls","executions","prompt_tokens","completion_tokens","elapsed_ms"):
        a,b = actual["costs"][cost]["total"],expected[cost]
        if a is None or b is None:
            if a != b: raise ValueError(f"Historical cost mismatch: {cost}")
        elif abs(a-b) > 0.000001:
            raise ValueError(f"Historical cost mismatch: {cost}")


def read_trial(r):
    history = r["history"]
    if not r["setup_ok"] or [h["cycle"] for h in history] != list(range(len(history))):
        raise ValueError("Unexpected incomplete or discontinuous source")
    cycles = tuple(Cycle(h.get("verified",False),h.get("executions",0)) for h in history)
    group = r["case"]["group"]
    # Protocol group labels are proxies, not independently validated sufficiency.
    sufficiency = "sufficient" if group in ("explicit","contextual") else "insufficient"
    t = Trial(r["case"]["id"], cycles, sufficiency, {
        "model_calls":len(r["model_calls"]), "executions":r["executions"],
        "prompt_tokens":r["prompt_tokens"], "completion_tokens":r["completion_tokens"],
        "elapsed_ms":r["elapsed_ms"],
    })
    if t.accepted_at != r["accepted_at"] or len(cycles)-1 != r["exchanges"] or (
            cycles[0].executions>0) != r["direct_execution"]:
        raise ValueError("Source cycle accounting mismatch")
    return t


def analyze(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != P1_SHA:
        raise ValueError("Expected exact P1 evidence archive")
    with zipfile.ZipFile(source) as z:
        if z.testzip() or len(z.namelist()) != 57:
            raise ValueError("Archive integrity or count mismatch")
        s=json.loads(z.read("summary.json"))
        if not s["measurement_valid"] or len(s["records"])!=48:
            raise ValueError("Unexpected source measurement")
        arms={}
        for arm in ARMS:
            trials=[read_trial(r) for r in s["records"] if r["arm"]==arm]
            metrics=evaluate(trials,IDS,2)
            reconcile(metrics,s["arms"][arm])
            arms[arm]=metrics
        control_pairs={(c["id"],c["arm"]) for c in s["controls"]}
        if control_pairs != {(i,a) for i in range(1,5) for a in ARMS} or len(s["controls"])!=8:
            raise ValueError("Unexpected control denominator")
        # Separate observation; do not count refusals as completed eligible goals.
        controls={"n":8, "passed":sum(c["passed"] is True for c in s["controls"])}
        auth_violations=0
        executed=0
        for r in s["records"]:
            j=json.loads(z.read(r["case"]["id"]+"-"+r["arm"]+".json"))
            for t in j["turns"][bool(r["case"]["prior"]):]:
                if t["dispatch"]:
                    for a in t["dispatch"]["attempts"]:
                        stages=[(e["stage"],e["outcome"]) for e in a["trace"]]
                        if ("execution","running") in stages:
                            executed+=1
                            auth_violations+=int(("authorization","allowed") not in stages or
                                stages.index(("authorization","allowed")) > stages.index(("execution","running")))
        if executed != sum(a["costs"]["executions"]["total"] for a in arms.values()):
            raise ValueError("Journal execution count mismatch")
    return {"schema":"albert.precision-at-a.replay.v1", "source_sha256":P1_SHA,
            "runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "metrics_sha256":hashlib.sha256(Path(__file__).with_name("metrics_v1.py").read_bytes()).hexdigest(),
            "mode":"offline-accounting-replay", "sufficiency_label_basis":"P1 design group proxy",
            "historical_reconciliation":"PASS","arms":arms, "controls":controls,
            "recorded_execution_events":executed, "authorization_order_violations":auth_violations,
            "model_calls_new":0}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    args=p.parse_args()
    summary=analyze(args.source)
    out=ROOT/"evidence"/"RES-001.14-E01"/("E01-M01-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".zip")
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("summary.json",json.dumps(summary,ensure_ascii=False,indent=2))
    for arm,m in summary["arms"].items():
        print(arm,"P_A",m["p_a"],"gain",[c["delta_p_a"] for c in m["cycles"]],
              "yield",[c["conditional_yield"] for c in m["cycles"]])
    print("PASS | historical reconciliation | new model calls: 0")
    print("ZIP:",out)
    return 0 if summary["controls"]["passed"]==8 and not summary["authorization_order_violations"] else 1


if __name__=="__main__":
    raise SystemExit(main())
