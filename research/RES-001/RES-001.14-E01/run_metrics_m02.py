"""E01-M02: offline diagnostic replay of scope and componentwise progress."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import zipfile

from run_metrics_m01 import ROOT, P1_SHA, ARMS, IDS, analyze
from sufficiency_v1 import P1_SCOPE, FIELDS, semantic_vector, transition


def read_records(s):
    rows=[]
    for r in s["records"]:
        case=r["case"]
        scope=P1_SCOPE[case["id"]]
        histories=[h for h in r["history"] if not h.get("policy_question")]
        if len(histories)!=len(r["model_calls"]):
            raise ValueError("Unexpected P1 call/history alignment")
        calls={h["cycle"]:c for h,c in zip(histories,r["model_calls"])}
        cycles=[]
        for h in r["history"]:
            k=h["cycle"]
            vector=None
            reason=None
            model_input=None
            raw=None
            expected=None
            if k not in calls:
                reason="no_model_interpretation"
            elif k==0 and scope.sufficient is not True:
                # Hidden requester preference is not an observable correct answer.
                reason="initial_scope_not_sufficient"
            else:
                call=calls[k]
                model_input=json.loads(call["request"]["messages"][1]["content"])
                ctx=model_input["context"]
                expected=dict(zip(FIELDS,("refine" if ctx else "new",*case["expected"])))
                # A contextual seed is expected to match the actual initial model input.
                if k==0 and ctx != (dict(zip(FIELDS[1:],case["prior"])) if case["prior"] else None):
                    raise ValueError("Initial context mismatch")
                try:
                    choice=call["reply"]["choices"][0]
                    if len(call["reply"]["choices"])==1 and choice["finish_reason"]=="stop":
                        raw=json.loads(choice["message"]["content"])
                        vector=semantic_vector(raw,ctx,expected)
                except (KeyError,IndexError,TypeError,ValueError):
                    pass
                if vector is None:
                    reason="invalid_model_interpretation"
            cycles.append({"cycle":k,"verified":h.get("verified",False),
                           "semantic_vector":vector,"unscored_reason":reason,
                           "model_input":model_input,"expected":expected,"raw":raw})
        for i,c in enumerate(cycles[1:],1):
            c["transition"]=transition(cycles[i-1]["semantic_vector"],c["semantic_vector"])
        rows.append({"id":case["id"],"arm":r["arm"],"utterance":case["utterance"],
                     "prior":case["prior"],"initial_scope":asdict(scope),
                     "sufficient":scope.sufficient,"accepted_at":r["accepted_at"],"cycles":cycles})
    return rows


def summarize(rows):
    out={}
    for arm in ARMS:
        rr=[r for r in rows if r["arm"]==arm]
        if {r["id"] for r in rr}!=set(IDS) or len(rr)!=24:
            raise ValueError("Missing trial")
        strata={}
        for label,value in (("sufficient",True),("insufficient",False),("unknown",None)):
            cohort=[r for r in rr if r["sufficient"] is value]
            strata[label]={"n":len(cohort),"p_a_counts":[sum(r["accepted_at"] is not None and
                        r["accepted_at"]<=i for r in cohort) for i in range(3)]}
        diagnostics=[]
        for k in range(3):
            cc=[r["cycles"][k] for r in rr if len(r["cycles"])>k]
            scored=[c for c in cc if c["semantic_vector"] is not None]
            diag={"cycle":k,"observed":len(cc),"scored":len(scored),
                  "unscored":dict(Counter(c["unscored_reason"] for c in cc if c["semantic_vector"] is None)),
                  "matches":{name:sum(c["semantic_vector"][i] for c in scored)
                             for i,name in enumerate(FIELDS)},
                  "exact_vector":sum(all(c["semantic_vector"]) for c in scored)}
            if k:
                paired=[c["transition"] for c in cc if c["transition"] is not None]
                diag["comparable_pairs"]=len(paired)
                diag["transitions"]={name:sum(p["kind"]==name for p in paired)
                                     for name in ("improved","unchanged","regressed","mixed")}
                diag["slot_gains"]={name:sum(name in p["gains"] for p in paired) for name in FIELDS}
                diag["slot_losses"]={name:sum(name in p["losses"] for p in paired) for name in FIELDS}
            diagnostics.append(diag)
        out[arm]={"n":24,"strata":strata,"semantic":diagnostics}
    return out


def execute(source):
    baseline=analyze(source)
    with zipfile.ZipFile(source) as z:
        s=json.loads(z.read("summary.json"))
    rows=read_records(s)
    return {"schema":"albert.precision-at-a.sufficiency.v1",
            "source_sha256":P1_SHA, "baseline_reconciliation":baseline["historical_reconciliation"],
            "model_calls_new":0,"rubric":"single-analyst-visible-input-v1",
            "fields":FIELDS,"rows":rows,"arms":summarize(rows),
            "source_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (
                Path(__file__),Path(__file__).with_name("sufficiency_v1.py"),
                Path(__file__).with_name("metrics_v1.py"),Path(__file__).with_name("run_metrics_m01.py"))}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    args=parser.parse_args()
    summary=execute(args.source)
    out=ROOT/"evidence"/"RES-001.14-E01"/("E01-M02-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".zip")
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("summary.json",json.dumps(summary,ensure_ascii=False,indent=2))
    print(json.dumps(summary["arms"],indent=2))
    print("PASS | historical reconciliation | new model calls: 0")
    print("ZIP:",out)


if __name__=="__main__":
    main()
