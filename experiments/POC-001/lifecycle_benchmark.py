"""Target smoke for contextual intent lifecycle, with an in-memory fake executor."""
from datetime import datetime, timezone
from pathlib import Path
import json
import time

import conversation_core as core
from albert import Result
from benchmark_dialogue_models import use_model, plan_record

MODEL="qwen3:8b"
# Each row: (seconds added to the clock, input, expected turn, expected pending,
# expected cumulative synthetic dispatch count).
HARDWARE={"intent":"hardware.status","query":""}
DOLLAR={"intent":"research.exchange-rate","query":""}
QUEEN={"intent":"media.search","query":"Queen"}
RAMONES={"intent":"media.search","query":"Ramones"}
HOME={"intent":"media.open-youtube","query":""}
BLUE={"intent":"research.exchange-rate","query":"","parameters":{"market":"blue"}}
CASES=(
    ("direct-and-once",((0,"Albert, decime cuánta memoria y capacidad de GPU tenemos disponible","CONFIRM",HARDWARE,0),
                        (0,"s","AGENT_RESULT",None,1),(0,"s","NO_PENDING",None,1))),
    ("clarify-correct-confirm",((0,"Quiero escuchar música.","CLARIFY",None,0),
                              (0,"Ramones.","CONFIRM",RAMONES,0),
                              (0,"Mejor Queen.","CONFIRM",QUEEN,0),
                              (0,"s","AGENT_RESULT",None,1))),
    ("cancel",((0,"Quiero escuchar Queen en YouTube.","CONFIRM",QUEEN,0),
               (0,"cancelar","CANCELLED",None,0),(0,"s","NO_PENDING",None,0))),
    ("expire",((0,"Quiero la cotización del dólar.","CONFIRM",DOLLAR,0),
               (121,"s","EXPIRED",None,0))),
    ("same-domain-replacement",((0,"Quiero escuchar Queen en YouTube.","CONFIRM",QUEEN,0),
                               (0,"Albert, abrí YouTube","CONFIRM",HOME,0),
                               (0,"s","AGENT_RESULT",None,1))),
    ("default-to-specific-market",((0,"Quiero la cotización del dólar blue.","CONFIRM",BLUE,0),
                                    (0,"s","AGENT_RESULT",None,1),(0,"s","NO_PENDING",None,1))),
    ("fresh-intent-after-clarification",((0,"Quiero escuchar música.","CLARIFY",None,0),
                                        (0,"Albert quiere la cotización del dólar.","CONFIRM",DOLLAR,0),
                                        (0,"s","AGENT_RESULT",None,1))),
    ("invalid-correction",((0,"Quiero escuchar Queen en YouTube.","CONFIRM",QUEEN,0),
                           (0,"Mejor no.","REJECTED",None,0),
                           (0,"s","NO_PENDING",None,0))),
)

def evaluate(case,recorder):
    name,steps=case
    now=[0]
    executed=[]
    def fake(plan):
        executed.append(plan_record(plan))
        return Result("FIXTURE","Synthetic result; no real agent executed.")
    session=core.Conversation(executor=fake,clock=lambda:now[0])
    rows=[]
    reviewed=None
    for index,(advance,text,kind,pending,count) in enumerate(steps,1):
        now[0]+=advance
        offset=len(recorder.calls)
        start=time.monotonic()
        turn=session.handle(text)
        actual=plan_record(session.pending)
        dispatch_ok=len(executed)==count
        if kind=="AGENT_RESULT":
            dispatch_ok=dispatch_ok and executed[-1:]==[reviewed]
        rows.append({"case":name,"step":index,"input":text,"expected_turn":kind,
                     "turn":turn.kind,"expected_pending":pending,"pending":actual,
                     "expected_dispatch_count":count,"synthetic_dispatches":list(executed),
                     "match":turn.kind==kind and actual==pending and dispatch_ok,
                     "elapsed_ms":round((time.monotonic()-start)*1000),
                     "calls":recorder.calls[offset:]})
        reviewed=pending
        if recorder.consecutive_transport_errors>=2:
            break
    session.discard_request()
    return rows

def main():
    rows=[]
    with use_model(MODEL) as recorder:
        for case in CASES:
            for row in evaluate(case,recorder):
                rows.append(row)
                print(row["case"],row["step"],"PASS" if row["match"] else "FAIL",
                      row["turn"],row["elapsed_ms"],"ms",flush=True)
            if recorder.consecutive_transport_errors>=2:
                break
    expected=sum(len(steps) for _,steps in CASES)
    calls=[c for row in rows for c in row["calls"]]
    schemas=[c for c in calls if c["format"]=="schema"]
    valid=sum(c.get("v2_contract_valid") is True for c in schemas)
    errors=sum(bool(c.get("transport_error")) for c in calls)
    passed=sum(row["match"] for row in rows)
    ok=len(rows)==expected==passed and valid==len(schemas) and not errors
    report={"kind":"POC-001-H4.5-R1-lifecycle-smoke-not-formal-experiment",
            "model":MODEL,"expected":expected,"attempted":len(rows),"passed":passed,
            "schema_calls":len(schemas),"schema_valid":valid,"transport_errors":errors,
            "status":"PASS" if ok else "REVIEW","real_agents_executed":0,"rows":rows}
    root=Path.home()/"AlbertIQ"/"evidence"/"POC-001"/"lifecycle"
    root.mkdir(parents=True,exist_ok=True)
    path=root/("h45r1-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    with path.open("x",encoding="utf-8") as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
    print("SUMMARY:",json.dumps({k:v for k,v in report.items() if k!="rows"}))
    print("REPORT:",path)
    return 0 if ok else 2

if __name__=="__main__":
    raise SystemExit(main())
