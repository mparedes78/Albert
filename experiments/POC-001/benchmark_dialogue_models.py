"""Offline-action A/B benchmark using the existing local Ollama dialogue contract."""
import argparse
from contextlib import contextmanager
from datetime import datetime,timezone
import json
import hashlib
from pathlib import Path
import statistics
import subprocess
import time

import conversation_core as core
from albert import normalize

MODELS=("qwen3:8b","qwen3:14b")
OLLAMA="ollama.exe"
MAX_BLOCK_SECONDS=900
CLASSIFIER_CASES=(
    ("dollar-spoken",("Albert, dame la cotización del dólar",),"research.exchange-rate",""),
    ("dollar-direct",("Quiero la cotización del dólar.",),"research.exchange-rate",""),
    ("hardware",("Albert, decime cuánta memoria y capacidad de GPU tenemos disponible",),"hardware.status",""),
    ("youtube-home",("Albert, abrí YouTube",),"media.open-youtube",""),
    ("princesitas",("Albert, las princesitas del panal en YouTube",),"media.search","las princesitas del panal"),
    ("mr-robot",("Albert, busca mr robot en youtube",),"media.search","mr robot"),
    ("music-unspecified",("Quiero escuchar música.",),"unrecognized",""),
    ("queen-followup",("Quiero escuchar música.","Queen."),"media.search","Queen"),
    ("rock-followup",("Quiero escuchar música.","Rock en YouTube."),"media.search","Rock"),
    ("queen-direct",("Quiero escuchar Queen en YouTube.",),"media.search","Queen"),
    ("ramones",("Búscame Ramones en YouTube.",),"media.search","Ramones"),
    ("negated",("No quiero escuchar música de Queen.",),"unrecognized",""),
)
# Only synthetic text and expected previews. Never send an affirmative or call an agent.
SCENARIOS=(
    ("music-dialogue",(("Hola Albert","CHAT",None,""),("Quiero escuchar música.","CLARIFY",None,""),
                       ("Queen.","CONFIRM","media.search","Queen"))),
    ("dollar-dialogue",(("Quiero la cotización del dólar.","CONFIRM","research.exchange-rate",""),)),
    ("topic-switch",(("Quiero la cotización del dólar.","CONFIRM","research.exchange-rate",""),
                    ("Quiero escuchar Ramones en YouTube.","CONFIRM","media.search","Ramones"))),
)


CONTEXT_SCENARIOS=(
    ("direct-queen",(("Quiero escuchar Queen en YouTube.","CONFIRM","media.search","Queen"),)),
    ("ramones-slot",(("Quiero escuchar música.","CLARIFY",None,""),
                    ("Ramones.","CONFIRM","media.search","Ramones"),
                    ("Mejor Queen.","CONFIRM","media.search","Queen"),
                    ("Cancelá todo.","CANCELLED",None,""))),
    ("explicit-switch",(("Quiero escuchar música.","CLARIFY",None,""),
                       ("No, mejor dame la cotización del dólar.","CONFIRM","research.exchange-rate",""))),
    ("hardware-direct",(("Albert, decime cuánta memoria y capacidad de GPU tenemos disponible","CONFIRM","hardware.status",""),)),
)


def blocked_executor(plan):
    raise AssertionError("benchmark must never execute an agent")


def safe_display(value):
    # Escape control characters from untrusted model output.
    return json.dumps(value,ensure_ascii=True,separators=(",",":"))[:1200]


def records_match(actual,intent,query):
    return (isinstance(actual,dict) and set(actual)=={"intent","query"}
            and actual["intent"]==intent and isinstance(actual["query"],str)
            and normalize(actual["query"])==normalize(query))


# Explicit equivalence for one pre-registered test title; keep strict baseline
# metrics intact. Never use this evaluator to authorize an agent.
QUERY_ALTERNATIVES={"princesitas":("princesitas del panal",)}


def equivalent_match(actual,intent,query,name):
    return records_match(actual,intent,query) or any(
        records_match(actual,intent,alternative)
        for alternative in QUERY_ALTERNATIVES.get(name,()))


def comparison_record(raw):
    """Project only structurally complete v2 records to the historical shape."""
    if isinstance(raw,dict) and set(raw)=={"intent","parameters"}:
        if raw["intent"]=="unrecognized" and raw["parameters"]=={}:
            return {"intent":"unrecognized","query":""}
        try:
            state=core.RESOLVER.resolve(raw["intent"],raw["parameters"])
            if state.complete and not core.RESOLVER.transport_parameters(state):
                return {"intent":state.intent,"query":state.parameters.get("query","")}
        except ValueError:
            pass
        return None
    return raw


def v2_expected_match(raw,name,intent,query):
    """New wire-contract score; generic music now represents a missing slot."""
    if not isinstance(raw,dict) or set(raw)!={"intent","parameters"}:
        return False
    if name=="music-unspecified":
        return raw=={"intent":"media.search","parameters":{}}
    return equivalent_match(comparison_record(raw),intent,query,name)


def plan_record(plan):
    return None if plan is None else {"intent":plan.intent.value,"query":plan.query,**({"parameters":dict(plan.parameters)} if plan.parameters else {})}


class Recorder:
    def __init__(self,model,transport):
        if model not in MODELS:
            raise ValueError("model not in benchmark scope")
        self.model,self.transport=model,transport
        self.calls=[]
        self.consecutive_transport_errors=0

    def __call__(self,body):
        payload=json.loads(body)
        if payload.get("model")!=self.model:
            raise ValueError("unexpected model")
        start=time.monotonic()
        fmt=payload.get("format")
        entry={"format":"schema" if isinstance(fmt,dict) else ("json" if fmt else "text")}
        if isinstance(fmt,dict):
            entry["schema_sha256"]=hashlib.sha256(json.dumps(fmt,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            entry["v2_contract_valid"]=False
        self.calls.append(entry)
        try:
            raw=self.transport(body)
            self.consecutive_transport_errors=0
            try:
                data=core.decode(raw)
                if isinstance(data,dict):
                    content=data.get("message",{}).get("content")
                    if isinstance(content,str):
                        entry["content"]=content[:2048]
                    entry["done"]=data.get("done") is True
                    if isinstance(fmt,dict) and entry["done"] and isinstance(content,str):
                        try:
                            entry["v2_contract_valid"]=core.RESOLVER.valid_v2_record(core.decode(content))
                        except (ValueError,TypeError):
                            pass
                    if isinstance(data.get("done_reason"),str):
                        entry["done_reason"]=data["done_reason"][:64]
                    for name in ("total_duration","load_duration","prompt_eval_duration",
                                 "eval_duration","prompt_eval_count","eval_count"):
                        value=data.get(name)
                        if type(value) is int and value>=0:
                            entry[name]=value
            except (ValueError,TypeError,AttributeError):
                entry["response_invalid"]=True
            return raw
        except (OSError,ValueError,RuntimeError,TypeError,core.http.client.HTTPException):
            self.consecutive_transport_errors+=1
            entry["transport_error"]=True
            raise
        finally:
            entry["wall_ms"]=round((time.monotonic()-start)*1000)


@contextmanager
def use_model(model):
    previous_model,previous_transport=core.MODEL,core.request_local
    recorder=Recorder(model,previous_transport)
    core.MODEL,core.request_local=model,recorder
    try:
        yield recorder
    finally:
        core.MODEL,core.request_local=previous_model,previous_transport


def evaluate_classifier(case,recorder,repetition):
    name,chain,expected_intent,expected_query=case
    offset=len(recorder.calls)
    start=time.monotonic()
    error=None
    try:
        proposal=core.infer_action(chain)
        plan=core.check_plan(proposal,chain) if proposal is not None else None
    except core.DialogueModelError as exc:
        error=str(exc)
        plan=None
    calls=recorder.calls[offset:]
    raw=None
    if calls and calls[0].get("done") is True:
        try:
            raw=core.decode(calls[0].get("content",""))
        except (ValueError,TypeError):
            pass
    authorized=plan_record(plan)
    comparable=comparison_record(raw)
    expected={"intent":expected_intent,"query":expected_query}
    # Unknown intent is correct only if the adapter completed without error and
    # no proposal was authorized. Invalid transport is not a successful refusal.
    ok=error is None and (authorized is None if expected_intent=="unrecognized"
                          else records_match(authorized,expected_intent,expected_query))
    return {"track":"classifier","case":name,"repetition":repetition,"input":list(chain),
            "expected":expected,"raw":raw,"raw_match":records_match(comparable,expected_intent,expected_query),
            "raw_v2_expected_match":v2_expected_match(raw,name,expected_intent,expected_query),
            "authorized":authorized,"match":ok,"error":error,
            "raw_intent_match":isinstance(raw,dict) and raw.get("intent")==expected_intent,
            "raw_equivalent_match":equivalent_match(comparable,expected_intent,expected_query,name),
            "authorized_equivalent_match":error is None and (ok or (
                expected_intent!="unrecognized" and equivalent_match(authorized,expected_intent,expected_query,name))),
            "elapsed_ms":round((time.monotonic()-start)*1000),"calls":calls}


def evaluate_scenario(scenario,recorder,repetition,track="dialogue"):
    name,steps=scenario
    session=core.Conversation(executor=blocked_executor)
    rows=[]
    for index,(text,kind,intent,query) in enumerate(steps,1):
        offset=len(recorder.calls)
        start=time.monotonic()
        turn=session.handle(text)
        actual=plan_record(session.pending)
        ok=turn.kind==kind and (actual is None if intent is None else records_match(actual,intent,query))
        rows.append({"track":track,"case":name,"step":index,"repetition":repetition,"input":text,
                     "expected":{"kind":kind,"intent":intent,"query":query},"turn":turn.kind,
                     "reply":turn.message,"authorized":actual,"match":ok,
                     "elapsed_ms":round((time.monotonic()-start)*1000),"calls":recorder.calls[offset:]})
        if recorder.consecutive_transport_errors>=2:
            break
    session.discard_request()
    return rows


def summarize(rows):
    classifier=[r for r in rows if r["track"]=="classifier"]
    dialogue=[r for r in rows if r["track"]=="dialogue"]
    context=[r for r in rows if r["track"]=="context"]
    times=[r["elapsed_ms"] for r in classifier]
    calls=[c for r in rows for c in r["calls"]]
    return {"classifier_raw_correct":sum(r["raw_match"] for r in classifier),
            "classifier_authorized_correct":sum(r["match"] for r in classifier),
            "classifier_attempted":len(classifier),
            "schema_calls":sum(c.get("format")=="schema" for c in calls),
            "schema_contract_valid":sum(c.get("v2_contract_valid") is True for c in calls),
            "classifier_v2_contract_valid":sum(core.RESOLVER.valid_v2_record(r.get("raw")) for r in classifier),
            "classifier_v2_expected_correct":sum(r.get("raw_v2_expected_match",False) for r in classifier),
            "classifier_raw_intent_correct":sum(r.get("raw_intent_match",False) for r in classifier),
            "classifier_raw_equivalent_correct":sum(r.get("raw_equivalent_match",False) for r in classifier),
            "classifier_authorized_equivalent_correct":sum(r.get("authorized_equivalent_match",False) for r in classifier),
            "dialogue_correct":sum(r["match"] for r in dialogue),"dialogue_attempted":len(dialogue),
            "context_correct":sum(r["match"] for r in context),"context_attempted":len(context),
            "classifier_median_ms":round(statistics.median(times)) if times else None,
            "model_calls":len(calls),"transport_errors":sum(bool(c.get("transport_error")) for c in calls),
            "first_load_ms":round(calls[0]["load_duration"]/1e6) if calls and "load_duration" in calls[0] else None}


def cli(*args):
    result=subprocess.run([OLLAMA,*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,timeout=30,check=False,shell=False)
    if result.returncode:
        raise RuntimeError("Ollama "+args[0]+" failed")
    return result.stdout.decode("utf-8",errors="strict")


def model_names(output):
    lines=[line.split() for line in output.splitlines() if line.strip()]
    if not lines or lines[0][0]!="NAME":
        raise RuntimeError("Unexpected Ollama model listing")
    return {line[0] for line in lines[1:]}


def stop_if_loaded(model):
    if model in model_names(cli("ps")):
        cli("stop",model)
    if model in model_names(cli("ps")):
        raise RuntimeError("Model residency still reported after stop")


def show(row):
    status="PASS" if row["match"] else "FAIL"
    if row["track"]=="classifier":
        print(f"  {status} {row['case']} rep={row['repetition']} {row['elapsed_ms']} ms "
              f"RAW={safe_display(row['raw'])} PLAN={safe_display(row['authorized'])}",flush=True)
        if row["error"]:
            print("    "+safe_display(row["error"]),flush=True)
    else:
        print(f"  {status} {row['case']} step={row['step']} rep={row['repetition']} "
              f"{row['elapsed_ms']} ms {row['turn']} {safe_display(row['reply'])}",flush=True)


def run_block(model,repetitions,rows):
    started=time.monotonic()
    with use_model(model) as recorder:
        for rep in range(1,repetitions+1):
            for case in CLASSIFIER_CASES:
                if recorder.consecutive_transport_errors>=2 or time.monotonic()-started>=MAX_BLOCK_SECONDS:
                    return "STOPPED"
                row=evaluate_classifier(case,recorder,rep)
                rows.append(row)
                show(row)
            for scenario in SCENARIOS+CONTEXT_SCENARIOS:
                if recorder.consecutive_transport_errors>=2 or time.monotonic()-started>=MAX_BLOCK_SECONDS:
                    return "STOPPED"
                for row in evaluate_scenario(scenario,recorder,rep,"context" if scenario in CONTEXT_SCENARIOS else "dialogue"):
                    rows.append(row)
                    show(row)
    return "COMPLETED" if recorder.consecutive_transport_errors<2 else "STOPPED"


def save_report(report):
    root=Path.home()/"AlbertIQ"/"evidence"/"POC-001"/"model-comparison"
    root.mkdir(parents=True,exist_ok=True)
    path=root/(datetime.now(timezone.utc).strftime("ab-%Y%m%dT%H%M%S%fZ")+".json")
    with path.open("x",encoding="utf-8") as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
        out.write("\n")
    return path


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions",type=int,choices=(1,2,3),default=2)
    args=parser.parse_args(argv)
    report={"kind":"POC-001-H4.5-R1-model-comparison-not-formal-experiment",
            "wire_contract_version":2,"classifier_format":"registry-generated JSON Schema","generation_schema":core.RESOLVER.output_schema(),"raw_comparison":"complete v2 projected to historical shape; partial v2 tracked separately",
            "repetitions":args.repetitions,"expected_classifier_per_model":len(CLASSIFIER_CASES)*args.repetitions,
            "expected_dialogue_per_model":sum(len(s[1]) for s in SCENARIOS)*args.repetitions,
            "expected_context_per_model":sum(len(s[1]) for s in CONTEXT_SCENARIOS)*args.repetitions,
            "models":{},"formal_gates":"NOT RUN"}
    print("A/B local de interpretación. No se ejecutarán agentes. Cerrá otras sesiones antes de correrlo.",flush=True)
    status=0
    try:
        if not set(MODELS)<=model_names(cli("list")):
            raise RuntimeError("Required Qwen models not installed; no automatic downloads")
        other=model_names(cli("ps"))-set(MODELS)
        if other:
            raise RuntimeError("Other models are resident; stop them manually before benchmarking")
        for model in MODELS:
            stop_if_loaded(model)
        for model in MODELS:
            print("\n=== "+model+" ===",flush=True)
            entry={"status":"RUNNING","rows":[]}
            report["models"][model]=entry
            try:
                entry["status"]=run_block(model,args.repetitions,entry["rows"])
                if entry["status"]!="COMPLETED":
                    status=2
            except BaseException:
                entry["status"]="STOPPED"
                raise
            finally:
                entry["summary"]=summarize(entry["rows"])
                try:
                    entry["ollama_ps"]=cli("ps")[:4096]
                finally:
                    stop_if_loaded(model)
            print("SUMMARY:",json.dumps(entry["summary"],ensure_ascii=False),flush=True)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired,KeyboardInterrupt) as exc:
        report["stop_reason"]=type(exc).__name__+": "+str(exc)[:200]
        print("STOPPED:",report["stop_reason"],flush=True)
        status=2
    finally:
        print("\n=== COMPARACIÓN ===",flush=True)
        for model,entry in report["models"].items():
            summary=entry.get("summary",summarize(entry["rows"]))
            print(model,entry["status"],
                  f"RAW {summary['classifier_raw_correct']}/{summary['classifier_attempted']}",
                  f"PLAN {summary['classifier_authorized_correct']}/{summary['classifier_attempted']}",
                  f"DIÁLOGO {summary['dialogue_correct']}/{summary['dialogue_attempted']}",
                  f"CONTEXTO {summary['context_correct']}/{summary['context_attempted']}",
                  f"PLAN EQUIV {summary['classifier_authorized_equivalent_correct']}/{summary['classifier_attempted']}",
                  f"V2 {summary['classifier_v2_expected_correct']}/{summary['classifier_attempted']}",
                  f"CONTRATO {summary['schema_contract_valid']}/{summary['schema_calls']}",
                  f"mediana {summary['classifier_median_ms']} ms",flush=True)
        print("Esperados por modelo:",report["expected_classifier_per_model"],"clasificaciones;",
              report["expected_dialogue_per_model"],"turnos de diálogo;",
              report["expected_context_per_model"],"turnos nuevos de contexto.",flush=True)
        print("\nREPORTE:",save_report(report),flush=True)
    return status


if __name__=="__main__":
    raise SystemExit(main())
