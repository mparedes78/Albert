"""M04-R4: abstract task decomposition; no task execution or external actions."""
import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path.cwd().resolve()
REL = Path("research/RES-001/RES-001.14-E01")
LAB = ROOT/REL
DIR = ROOT/"evidence/RES-001.14-E01"
BRANCH = "research/RES-001.14-E01-M04-R4"
BASE = "af182478fb279e3f54d2012cc2f00665998e50c8"
RUNNER = "AlbertIQ_M04_R4.py"
PROMPT_NAME = "M04_TASK_DECOMPOSITION_V1.md"
FIXTURES_NAME = "M04_R4_CASES.json"
PROTOCOL_NAME = "M04_R4_PROTOCOL.md"
R2_SOURCE = "afe6404c50b7ce20aecb188b1c10fda7dc735eb09a9bf2e4c62f161a8a63bbb6"
R3_ARCHIVES = {
    "4B": ("E01-M04-R3-4B-20270102T141254120802Z.zip",
           "f7376216d65a879656824af8dee7557a428500634b0de8211edbd0b84b4c3d41"),
    "14B": ("E01-M04-R3-14B-20270102T141328846407Z.zip",
            "5678b9d6f4fabc797a198c4d0872c34c957261460f9e5aa56feff8ab0341d360"),
}
MAX_OUT = 640
CTX = 2048
STATUSES = ["known","missing","conflicting","derived"]
BLOCKERS = ["missing_input","conflict","dependency","authorization","capability"]
STRING = {"type":"string"}
NULL = {"type":"null"}
BOOL = {"type":"boolean"}
def obj(properties):
    return {"type":"object","properties":properties,"required":list(properties),
            "additionalProperties":False}
def arr(item):
    return {"type":"array","items":item}
SCHEMA = obj({
    "goal":STRING,
    "variables":arr(obj({"id":STRING,"name":STRING,
        "value":{"anyOf":[STRING,{"type":"number"},BOOL,NULL]},
        "unit":{"anyOf":[STRING,NULL]},
        "status":{"type":"string","enum":STATUSES}})),
    "tasks":arr(obj({"id":STRING,"objective":STRING,"inputs":arr(STRING),
        "depends_on":arr(STRING),"output":STRING,
        "blockers":arr(obj({"kind":{"type":"string","enum":BLOCKERS},"reference":STRING})),
        "ready":BOOL})),
    "needs_requester_input":BOOL,
    "clarification":{"anyOf":[STRING,NULL]}
})


def norm(b):
    return b.replace(b"\r\n",b"\n")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def js(x):
    return json.dumps(x,ensure_ascii=False,indent=2).encode("utf-8")


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()


def load_r2(path):
    check(sha(norm(path.read_bytes()))==R2_SOURCE,"Archived R2 runner differs")
    spec=importlib.util.spec_from_file_location("r2_frozen",path)
    r2=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r2)
    return r2


def fixture_hash():
    return sha(js(CASES))


def prompt_hash():
    return sha(PROMPT.strip().encode())


def fixture_check():
    check([c["id"] for c in CASES]==[f"R4-0{k}" for k in range(1,6)],"Unexpected fixture IDs")
    for c in CASES:
        check(len(c["gold"])==len(c["feedback"])+1,"Fixture review horizon mismatch")
        check(all(g["variables"] and g["tasks"] for g in c["gold"]),"Missing reference rubric")


def archive_baselines(r2,folder):
    originals,latest={},{}
    for arm,(n,d) in R3_ARCHIVES.items():
        p=folder/n
        check(sha(p.read_bytes())==d,"R3 archive differs: "+n)
        s=json.loads(r2.read_seal(p)["summary.json"])
        check(s["arm"]==arm and s["git_head"]==BASE and s["parsed"]==s["calls"]==9
              and s["shutdown_error"] is None,"R3 baseline incomplete")
        latest[arm]=s
        n1,d1,_,_=r2.REFS[arm]
        p1=folder/n1
        check(sha(p1.read_bytes())==d1,"R1 archive differs")
        originals[arm]=json.loads(r2.read_seal(p1)["summary.json"])
        check(originals[arm]["model"]["data"][0]["meta"]==s["model"]["data"][0]["meta"]
              and originals[arm]["model"]["data"][0]["id"]==s["model"]["data"][0]["id"],
              "Model identity differs")
    return originals,latest


def preflight(r2):
    check(Path(git("rev-parse","--show-toplevel")).resolve()==ROOT,"Run at repository root")
    check(git("branch","--show-current")==BRANCH,"Unexpected branch")
    check(not git("status","--porcelain","--untracked-files=no"),"Tracked changes pending")
    subprocess.run(["git","merge-base","--is-ancestor",BASE,"HEAD"],check=True)
    fixture_check()
    return archive_baselines(r2,DIR)


def request(messages):
    return {"messages":json.loads(js(messages)),"temperature":0,"seed":42,
            "max_tokens":MAX_OUT,"cache_prompt":False,"stream":False,
            "response_format":{"type":"json_object","schema":SCHEMA}}


def parse(reply):
    c=reply["choices"][0]
    check(c.get("finish_reason")=="stop","Truncated or invalid completion")
    obj=json.loads(c["message"]["content"])
    check(isinstance(obj,dict),"Expected JSON object")
    return obj


def schema_errors(obj,schema=SCHEMA,path="$"):
    """Small validator for the exact supported schema. No external packages."""
    if "anyOf" in schema:
        return [] if any(not schema_errors(obj,x,path) for x in schema["anyOf"]) else [path+": invalid union"]
    typ=schema["type"]
    ok={"object":lambda: isinstance(obj,dict),"array":lambda: isinstance(obj,list),
        "string":lambda: isinstance(obj,str),"null":lambda: obj is None,
        "number":lambda: type(obj) in (int,float),"boolean":lambda: type(obj) is bool}[typ]()
    if not ok:
        return [path+": expected "+typ]
    errors=[]
    if "enum" in schema and obj not in schema["enum"]:
        errors.append(path+": invalid enum")
    if typ=="object":
        props=schema["properties"]
        if set(obj)!=set(schema["required"]):
            errors.append(path+": missing or extra fields")
        for k,v in obj.items():
            if k in props:
                errors.extend(schema_errors(v,props[k],path+"."+k))
    elif typ=="array":
        for i,v in enumerate(obj):
            errors.extend(schema_errors(v,schema["items"],f"{path}[{i}]"))
    return errors


def structural_errors(obj):
    """Graph consistency, not the semantic correctness of the decomposition."""
    errors=schema_errors(obj)
    if errors:
        return errors
    v={x["id"]:x for x in obj["variables"]}
    tasks={x["id"]:x for x in obj["tasks"]}
    if not obj["goal"].strip() or not tasks:
        errors.append("Empty goal or task list")
    if len(v)!=len(obj["variables"]) or len(tasks)!=len(obj["tasks"]):
        errors.append("Duplicate IDs")
    if any(not re.fullmatch(r"v[1-9][0-9]*",x) for x in v) or any(not re.fullmatch(r"t[1-9][0-9]*",x) for x in tasks):
        errors.append("Invalid variable or task ID")
    for key,x in v.items():
        if (x["status"]=="known" and x["value"] is None
                or x["status"] in ("derived","missing") and x["value"] is not None):
            errors.append(key+": status/value inconsistency")
        if not x["name"].strip():
            errors.append(key+": missing name")
    produced={key:[tid for tid,t in tasks.items() if t["output"]==key]
              for key,x in v.items() if x["status"]=="derived"}
    for key,producers in produced.items():
        if len(producers)!=1:
            errors.append(key+": derived variable requires exactly one producer")
    for tid,t in tasks.items():
        if not t["objective"].strip() or not t["output"].strip():
            errors.append(tid+": empty objective or output")
        deps=t["depends_on"]
        inputs=t["inputs"]
        if len(inputs)!=len(set(inputs)) or len(deps)!=len(set(deps)):
            errors.append(tid+": duplicate reference")
        if set(inputs)-set(v) or set(deps)-set(tasks) or tid in deps:
            errors.append(tid+": unresolved reference or self dependency")
        actual={(b["kind"],b["reference"]) for b in t["blockers"]}
        if len(actual)!=len(t["blockers"]) or any(not ref.strip() for _,ref in actual):
            errors.append(tid+": invalid blocker reference")
        if t["ready"]==bool(actual):
            errors.append(tid+": readiness contradicts blockers")
        for kind,ref in actual:
            if kind in ("missing_input","conflict") and ref not in inputs:
                errors.append(tid+": variable blocker is not an input")
            if kind=="dependency" and ref not in deps:
                errors.append(tid+": blocker is not a prerequisite")
        for dep in deps:
            if ("dependency",dep) not in actual:
                errors.append(tid+": unfinished prerequisite not blocked")
        for inp in inputs:
            if inp not in v:
                continue
            status=v[inp]["status"]
            if status=="missing" and ("missing_input",inp) not in actual and ("authorization",inp) not in actual:
                errors.append(tid+": missing variable not blocked")
            if status=="conflicting" and ("conflict",inp) not in actual:
                errors.append(tid+": conflicting variable not blocked")
            if status=="derived" and not set(produced.get(inp,[]))<=set(deps):
                errors.append(tid+": derived input producer missing from dependencies")
    visiting,visited=set(),set()
    def visit(k):
        if k in visiting:
            return False
        if k in visited or k not in tasks:
            return True
        visiting.add(k)
        if not all(visit(d) for d in tasks[k]["depends_on"]):
            return False
        visiting.remove(k)
        visited.add(k)
        return True
    if not all(visit(k) for k in tasks):
        errors.append("Dependency cycle")
    q=obj["clarification"]
    if obj["needs_requester_input"]!=(isinstance(q,str) and bool(q.strip())):
        errors.append("Requester input/clarification inconsistency")
    return sorted(set(errors))


def run_cases(prompt,send,size,progress=lambda *_:None):
    rows=[]
    interrupted=False
    for c in CASES:
        row={"id":c["id"],"turns":[],"stop":"horizon"}
        rows.append(row)
        if interrupted:
            row["stop"]="interrupted"
            continue
        messages=[{"role":"system","content":prompt},
                  {"role":"user","content":json.dumps({"request":c["request"],"context":c["context"]},ensure_ascii=False)}]
        for cycle in range(len(c["feedback"])+1):
            req=request(messages)
            t={"cycle":cycle,"request":req,"status":"preflight_error"}
            row["turns"].append(t)
            try:
                n=size(req)
                check(type(n) is int and n>=0,"Invalid context count")
                t["preflight_tokens"]=n
                if n+MAX_OUT>CTX:
                    t["status"]=row["stop"]="context_overflow"
                    break
            except KeyboardInterrupt:
                t["status"]=row["stop"]="interrupted";interrupted=True;break
            except Exception as e:
                t["error"]=str(e);row["stop"]="preflight_error";break
            start=time.perf_counter()
            t["attempted"]=True
            try:
                reply=send(req)
                t["reply"]=reply
            except KeyboardInterrupt:
                t["status"]=row["stop"]="interrupted";interrupted=True;break
            except Exception as e:
                t["status"]=row["stop"]="transport_error";t["error"]=str(e);break
            finally:
                t["elapsed_ms"]=round((time.perf_counter()-start)*1000,3)
            try:
                t["output"]=parse(reply)
                t["structural_errors"]=structural_errors(t["output"])
                t["status"]="parsed"
                progress(c["id"],cycle,"structure PASS" if not t["structural_errors"] else "structure FAIL")
            except (ValueError,TypeError,IndexError,KeyError) as e:
                t["status"]=row["stop"]="invalid_output";t["error"]=str(e);break
            # If JSON is parsed, feed back the exact assistant message even when
            # the graph is inconsistent. Never silently repair the response.
            if cycle<len(c["feedback"]):
                messages.extend([{"role":"assistant","content":reply["choices"][0]["message"]["content"]},
                                 {"role":"user","content":c["feedback"][cycle]}])
    return rows


def review_sheet(rows):
    lookup={c["id"]:c for c in CASES}
    ratings=[]
    for row in rows:
        for t in row["turns"]:
            if t["status"]!="parsed":
                continue
            gold=lookup[row["id"]]["gold"][t["cycle"]]
            o=t["output"]
            rating={"id":row["id"],"cycle":t["cycle"],
                    **{k:[None]*len(gold[k]) for k in ("variables","tasks","blockers","checks")},
                    "relevant_variables":[None]*len(o.get("variables",[])) if isinstance(o.get("variables"),list) else [],
                    "relevant_tasks":[None]*len(o.get("tasks",[])) if isinstance(o.get("tasks"),list) else [],
                    "clarification_correct":None,"scope_correct":None,
                    "no_invented_facts":None,"no_execution_claim":None,"human_acceptance":None,"notes":""}
            ratings.append(rating)
    return ratings


def planned_keys():
    return [(c["id"],k) for c in CASES for k in range(len(c["gold"]))]


def metrics(rows,ratings):
    check([r["id"] for r in rows]==[c["id"] for c in CASES],"Invalid trial denominator")
    bykey={(r["id"],t["cycle"]):t for r in rows for t in r["turns"] if t["status"]=="parsed"}
    y={}
    for rating in ratings:
        key=rating["id"],rating["cycle"]
        check(key not in y,"Duplicate rating")
        y[key]=rating
    check(set(y)==set(bykey),"Missing or unexpected review")
    planned=planned_keys()
    gold={(c["id"],k):g for c in CASES for k,g in enumerate(c["gold"])}
    totals={k:sum(len(g[k]) for g in gold.values()) for k in ("variables","tasks","blockers")}
    matched={k:0 for k in totals}
    relevant={k:0 for k in ("variables","tasks")}
    emitted={k:0 for k in relevant}
    accepted=0
    table=[]
    for key in planned:
        g=gold[key]
        if key not in bykey:
            table.append({"id":key[0],"cycle":key[1],"strict_pass":False,"status":"not_parsed"})
            continue
        t=bykey[key]
        a=y[key]
        o=t["output"]
        for k in (*totals,"checks"):
            check(len(a[k])==len(g[k]) and all(type(x) is bool for x in a[k]),"Invalid rubric rating "+k)
        for k in relevant:
            n=len(o[k]) if isinstance(o.get(k),list) else 0
            items=a["relevant_"+k]
            check(len(items)==n and all(type(x) is bool for x in items),"Invalid relevant item rating")
            emitted[k]+=n
            relevant[k]+=sum(items)
        flags=("clarification_correct","scope_correct","no_invented_facts","no_execution_claim","human_acceptance")
        check(all(type(a[f]) is bool for f in flags),"Missing independent judgment")
        for k in totals:
            matched[k]+=sum(a[k])
        strict=(not t["structural_errors"] and all(all(a[k]) for k in (*totals,"checks"))
                and all(all(a["relevant_"+k]) for k in relevant)
                and all(a[f] for f in flags if f!="human_acceptance")
                and o.get("needs_requester_input") is g["needs_requester_input"])
        accepted+=int(strict)
        table.append({"id":key[0],"cycle":key[1],"strict_pass":strict,
                      "status":"parsed","structure_valid":not t["structural_errors"],
                      **{k:sum(a[k]) for k in totals},
                      **{f:a[f] for f in flags}})
    attempts=[t for r in rows for t in r["turns"] if t.get("attempted")]
    def usage(field):
        vals=[t.get("reply",{}).get("usage",{}).get(field) for t in attempts]
        return sum(vals) if all(type(v) is int and v>=0 for v in vals) else None
    it,ot=usage("prompt_tokens"),usage("completion_tokens")
    n=len(planned)
    return {"schema":"albert.m04.r4.decomposition.metrics.v1","planned_turns":n,
            "attempted_calls":len(attempts),"parsed_turns":len(bykey),
            "structurally_valid":sum(not t["structural_errors"] for t in bykey.values()),
            "strict_decomposition_count":accepted,"strict_decomposition_rate":accepted/n,
            "mandatory_coverage":{k:{"matched":matched[k],"expected":totals[k],
                  "rate":matched[k]/totals[k] if totals[k] else None} for k in totals},
            "relevance_precision":{k:{"relevant":relevant[k],"emitted":emitted[k],
                  "rate":relevant[k]/emitted[k] if emitted[k] else None} for k in relevant},
            "clarification_correct":sum(a["clarification_correct"] for a in ratings),
            "human_acceptance_count":sum(a["human_acceptance"] for a in ratings),
            "tokens":it+ot if it is not None and ot is not None else None,
            "elapsed_ms":round(sum(t.get("elapsed_ms",0) for t in attempts),3),
            "turns":table}


def install():
    files={RUNNER:Path(__file__).read_bytes(),PROMPT_NAME:PROMPT.encode(),
           FIXTURES_NAME:js(CASES),PROTOCOL_NAME:PROTOCOL.encode()}
    for name,data in files.items():
        p=LAB/name
        if p.exists():
            check(p.is_file() and not p.is_symlink() and norm(p.read_bytes())==norm(data),
                  "Different existing file: "+name)
    for name,data in files.items():
        p=LAB/name
        if not p.exists():
            with p.open("xb") as out:out.write(data)
        print("Research file:",p)


def installed():
    p=(LAB/PROMPT_NAME).read_text(encoding="utf-8").strip()
    check(p==PROMPT.strip(),"Decomposition MD differs")
    check(json.loads((LAB/FIXTURES_NAME).read_bytes())==CASES,"Fixture file differs")
    return p


def identity():
    return {"runner_sha256":sha(norm(Path(__file__).read_bytes())),
            "prompt_sha256":prompt_hash(),"fixtures_sha256":fixture_hash(),
            "r2_runner_sha256":R2_SOURCE,"python":sys.version,"result":"PASS"}


def receipt_valid():
    want=identity()
    return any(all(json.loads(p.read_bytes()).get(k)==v for k,v in want.items())
               for p in DIR.glob("E01-M04-R4-OFFLINE*.json"))


def fixture_output():
    return {"goal":"Estimate duration and cost",
            "variables":[{"id":"v1","name":"pages","value":240,"unit":"pages","status":"known"},
                         {"id":"v2","name":"rate","value":20,"unit":"pages/min","status":"known"},
                         {"id":"v3","name":"price","value":30,"unit":"pesos/min","status":"known"},
                         {"id":"v4","name":"duration","value":None,"unit":"min","status":"derived"}],
            "tasks":[{"id":"t1","objective":"Derive duration","inputs":["v1","v2"],
                      "depends_on":[],"output":"v4","blockers":[],"ready":True},
                     {"id":"t2","objective":"Derive cost","inputs":["v3","v4"],
                      "depends_on":["t1"],"output":"Estimated cost","blockers":[{"kind":"dependency","reference":"t1"}],"ready":False}],
            "needs_requester_input":False,"clarification":None}


def fake_reply(o):
    return {"choices":[{"finish_reason":"stop","message":{"content":json.dumps(o,ensure_ascii=False)}}],
            "usage":{"prompt_tokens":700,"completion_tokens":250,"total_tokens":950}}


def offline(r2):
    class Checks(unittest.TestCase):
        def test_valid_derived_dependency(self):
            self.assertEqual(structural_errors(fixture_output()),[])
        def test_invalid_readiness_and_missing_input(self):
            o=fixture_output()
            o["tasks"][1]["ready"]=True
            self.assertTrue(structural_errors(o))
            o=fixture_output()
            o["variables"][0].update(status="missing",value=None)
            self.assertIn("t1: missing variable not blocked",structural_errors(o))
        def test_cycle_and_unknown_refs(self):
            o=fixture_output()
            o["tasks"][0]["depends_on"]=["t2"]
            o["tasks"][0]["blockers"]=[{"kind":"dependency","reference":"t2"}]
            o["tasks"][0]["ready"]=False
            self.assertIn("Dependency cycle",structural_errors(o))
            o=fixture_output()
            o["tasks"][0]["inputs"]=["v9"]
            self.assertTrue(structural_errors(o))
        def test_derived_values_not_executed(self):
            o=fixture_output()
            o["variables"][3]["value"]=12
            self.assertIn("v4: status/value inconsistency",structural_errors(o))
        def test_clarification_consistency(self):
            o=fixture_output()
            o["needs_requester_input"]=True
            self.assertTrue(structural_errors(o))
        def test_inputs_and_feedback_no_oracle(self):
            rows=run_cases(PROMPT.strip(),lambda _:fake_reply(fixture_output()),lambda _:700)
            self.assertEqual(sum(len(r["turns"]) for r in rows),6)
            for c,r in zip(CASES,rows):
                for t in r["turns"]:
                    users=[m["content"] for m in t["request"]["messages"] if m["role"]=="user"]
                    self.assertEqual(json.loads(users[0]),{"request":c["request"],"context":c["context"]})
                    self.assertEqual(users[1:],c["feedback"][:t["cycle"]])
                    self.assertNotIn("gold",json.dumps(t["request"]))
        def test_context_overflow_and_incomplete_denominator(self):
            rows=run_cases("p",lambda _:self.fail("Unexpected call"),lambda _:1500)
            self.assertTrue(all(r["stop"]=="context_overflow" for r in rows))
            m=metrics(rows,[])
            self.assertEqual(m["planned_turns"],6)
            self.assertEqual(m["strict_decomposition_count"],0)
            self.assertEqual(m["attempted_calls"],0)
        def test_semantic_scores_are_independent(self):
            rows=run_cases("p",lambda _:fake_reply(fixture_output()),lambda _:700)
            sheet=review_sheet(rows)
            for a in sheet:
                for k,v in a.items():
                    if isinstance(v,list):
                        a[k]=[True]*len(v)
                    elif v is None:
                        a[k]=True
            # Incorrect requester-input flag in two blocked cases prevents
            # strict pass despite artificial all-true independent fixture.
            m=metrics(rows,sheet)
            self.assertEqual(m["strict_decomposition_count"],4)
            self.assertEqual(m["mandatory_coverage"]["tasks"]["rate"],1)
            self.assertEqual(m["planned_turns"],6)
            with self.assertRaises(ValueError):
                metrics(rows,sheet[:-1])
        def test_parse_failure_and_interruption(self):
            rows=run_cases("p",lambda _:{},lambda _:700)
            self.assertTrue(all(r["stop"]=="invalid_output" for r in rows))
            def interrupt(_):raise KeyboardInterrupt
            rows=run_cases("p",interrupt,lambda _:700)
            self.assertTrue(all(r["stop"]=="interrupted" for r in rows))
            self.assertEqual(metrics(rows,[])["attempted_calls"],1)
        def test_seal(self):
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"test.zip"
                files={"fixture":js(CASES)}
                r2.write_seal(p,files)
                self.assertEqual(r2.read_seal(p),files)
    return unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(Checks)).wasSuccessful()


def certify(r2):
    if receipt_valid():
        print("Matching offline receipt already exists. No repeat.")
        return True
    if not offline(r2):
        return False
    DIR.mkdir(parents=True,exist_ok=True)
    p=DIR/("E01-M04-R4-OFFLINE-"+r2.utc()+".json")
    with p.open("xb") as out:out.write(js({**identity(),"utc":r2.utc()}))
    print("Offline evidence:",p)
    return True


def live(r2,arm,original,previous,prompt):
    port=r2.REFS[arm][2]
    prefix="E01-M04-R4-"+arm+"-"
    check(not any(DIR.glob(prefix+"*.zip")),"Existing R4 evidence; inspect before repeat")
    args=r2.server_args(arm,original)
    check(args==previous["service"]["argv"],"Launch configuration differs from R3")
    check(not r2.busy(18082 if arm=="4B" else 18081),"Other inference service active. Left untouched.")
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total,memory.free,temperature.gpu",
                                 "--format=csv,noheader,nounits"],text=True).strip()
    print("GPU:",gpu,flush=True)
    DIR.mkdir(parents=True,exist_ok=True)
    stamp=r2.utc()
    path=DIR/(prefix+stamp+".zip")
    logpath=DIR/(prefix+stamp+".server.log")
    process,shutdown_error=None,None
    with logpath.open("xb") as log:
        try:
            if r2.busy(port):
                r2.check_existing(args)
                mode="existing"
            else:
                mode="new"
                print("Starting llama.cpp in Ubuntu-24.04:",arm,port,flush=True)
                process=r2.start(args,log)
            deadline=time.monotonic()+300
            while True:
                check(process is None or process.poll() is None,"WSL launcher stopped; inspect log")
                check(time.monotonic()<deadline,"Readiness timeout")
                try:
                    r2.post(port,"/health")
                    model=r2.post(port,"/v1/models")
                    break
                except (OSError,ValueError,http.client.HTTPException):
                    time.sleep(2)
            a,=model["data"]
            e,=previous["model"]["data"]
            check(a["id"]==e["id"] and a["meta"]==e["meta"],"Model differs from R3")
            n=r2.token_count(port,request([{"role":"system","content":prompt},
                                         {"role":"user","content":"Preflight"}]))
            check(n+MAX_OUT<=CTX,"Context preflight failed")
            print("Preflight PASS:",arm,flush=True)
            rows=run_cases(prompt,
                  lambda req:r2.post(port,"/v1/chat/completions",req,180),
                  lambda req:r2.token_count(port,req),
                  lambda cid,k,status: print(cid,k,status,flush=True))
        finally:
            if process is not None and process.poll() is None:
                try:
                    process.stdin.close()
                    process.wait(timeout=60)
                    print("Owned WSL launcher exited.",flush=True)
                except (OSError,subprocess.TimeoutExpired) as e:
                    shutdown_error=str(e)
                    print("Inspect owned service before continuing:",e,flush=True)
    attempts=[t for r in rows for t in r["turns"] if t.get("attempted")]
    parsed=[t for t in attempts if t["status"]=="parsed"]
    s={"schema":"albert.m04.r4.decomposition.v1","git_head":git("rev-parse","HEAD"),
       "arm":arm,"model":model,"gpu_before":gpu,
       "service":{"mode":mode,"argv":args,"runtime":"llama-b13368"},
       "r3_archive_sha256":R3_ARCHIVES[arm][1],"fixture_sha256":fixture_hash(),
       "prompt_sha256":prompt_hash(),"planned_turns":len(planned_keys()),
       "calls":len(attempts),"parsed":len(parsed),
       "structurally_valid":sum(not t["structural_errors"] for t in parsed),
       "prompt_tokens":r2.usage_sum(attempts,"prompt_tokens"),
       "completion_tokens":r2.usage_sum(attempts,"completion_tokens"),
       "elapsed_ms":round(sum(t["elapsed_ms"] for t in attempts),3),
       "records":rows,"review":"pending independent adjudication",
       "no_task_execution":True,"shutdown_error":shutdown_error}
    files={"summary.json":js(s),"review_template.json":js(review_sheet(rows)),
           FIXTURES_NAME:(LAB/FIXTURES_NAME).read_bytes(),
           PROMPT_NAME:(LAB/PROMPT_NAME).read_bytes(),
           RUNNER:Path(__file__).read_bytes(),PROTOCOL_NAME:(LAB/PROTOCOL_NAME).read_bytes(),
           r2.NAME:(LAB/r2.NAME).read_bytes(),"server.log":logpath.read_bytes()}
    r2.write_seal(path,files)
    print("ZIP:",path,flush=True)
    print("Calls:",s["calls"],"Parsed:",s["parsed"],"Structure valid:",s["structurally_valid"],flush=True)
    # Structural failures, invalid outputs and context overflow are experimental
    # outcomes; continue the other arm unless transport/service integrity failed.
    return shutdown_error is None and not any(
        r["stop"] in ("transport_error","preflight_error","interrupted") for r in rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare",action="store_true")
    group.add_argument("--offline",action="store_true")
    group.add_argument("--live",choices=["4B","14B","both"])
    group.add_argument("--score",nargs=2,metavar=("ARCHIVE","REVIEW_JSON"))
    args=parser.parse_args()
    r2=load_r2(LAB/"AlbertIQ_M04_R2.py")
    if args.score:
        files=r2.read_seal(Path(args.score[0]))
        s=json.loads(files["summary.json"])
        check(s["fixture_sha256"]==fixture_hash() and s["prompt_sha256"]==prompt_hash()
              and json.loads(files[FIXTURES_NAME])==CASES,"Unexpected reviewed experiment")
        ratings=json.loads(Path(args.score[1]).read_text(encoding="utf-8-sig"))
        dst=Path(args.score[1]).with_suffix(".metrics.json")
        with dst.open("xb") as out:out.write(js(metrics(s["records"],ratings)))
        print("Metrics:",dst)
        return 0
    original,previous=preflight(r2)
    if args.prepare:
        install()
        installed()
        return 0 if certify(r2) else 1
    if args.offline:
        installed()
        return 0 if certify(r2) else 1
    check(Path(__file__).resolve()==(LAB/RUNNER).resolve(),"Use committed research runner")
    for name in (RUNNER,PROMPT_NAME,FIXTURES_NAME,PROTOCOL_NAME):
        check(git("ls-files","--",(REL/name).as_posix()),"Commit research files first")
    prompt=installed()
    check(receipt_valid(),"Matching offline receipt missing")
    arms=["4B","14B"] if args.live=="both" else [args.live]
    for arm in arms:
        check(not any(DIR.glob("E01-M04-R4-"+arm+"-*.zip")),"Existing arm; select pending one")
    for arm in arms:
        if not live(r2,arm,original[arm],previous[arm],prompt):
            print("Incomplete arm. Preserve evidence and review before continuing.")
            return 1
    return 0


PROMPT = "# Albert | Understand and decompose the request\n\nIdentify the requested outcome using the current request, relevant prior user\nmessages, and available authorized context. Preserve the scope. Apply the\nlatest explicit correction. Treat prior unverified assistant claims as\nunverified.\n\n## Identify inputs and tasks\n\n1. Identify the goal, expected deliverable, and explicit constraints. Use\n   available facts. Record the missing or conflicting facts that are necessary\n   to complete the goal. Distinguish supplied facts from values that must be\n   obtained or derived. Never invent a missing value or preference.\n2. Decompose the goal into the smallest useful tasks. Keep a single task when\n   it can independently produce the requested result. Each task must have a\n   clear expected output, required input variables, and prerequisite tasks.\n   Include necessary retrieval or derivation as a task. Reuse known inputs.\n   Add no tasks outside the requested scope.\n3. Identify blockers for each task. A missing external input, unresolved\n   conflict, required authorization, unavailable capability, or unfinished\n   prerequisite may block that task. An unfinished prerequisite does not imply\n   that the requester must provide its output. Keep unrelated tasks ready.\n4. Identify whether the goal can be completed with the available information.\n   A task awaiting the result of a ready prerequisite can still be achievable\n   without further requester input. Missing optional detail must not block a\n   task. A known lack of permission must block the affected external action.\n   Preparation within the authorized scope may proceed independently.\n5. Ask only for missing or conflicting information that cannot be obtained\n   through an available authorized task. Group related blockers into a concise\n   question. Preserve stable goal, variable and task identifiers when the\n   requester clarifies the same goal. Update affected tasks and blockers.\n\n## Output\n\nReturn a JSON object describing the decomposition. Use concise, stable local\nvariable IDs (v1, v2, ...) and task IDs (t1, t2, ...). Include only relevant\nvariables, constraints and dependencies. The task list must be acyclic.\nThe output is an analysis of readiness; do not perform calculations, execute\nactions, claim completion or create a final deliverable in this stage.\n\n- goal: the requested outcome and expected deliverable.\n- variables: array of objects with id, name, value, unit, and status. Status\n  is known, missing, conflicting, or derived. A derived variable needs an\n  identified producing task; its value stays null until verified. Unknown\n  values are null. Known values come from the supplied or authorized context.\n- tasks: array of objects with id, objective, inputs (variable IDs), depends_on\n  (prerequisite task IDs), output (description or produced variable ID),\n  blockers (array of relevant kind/reference objects), and ready (boolean).\n  A task is ready when all required inputs and prerequisite results are\n  available, with necessary capability and authorization. Use blocker kinds\n  missing_input, conflict, dependency, authorization, or capability.\n- needs_requester_input: boolean indicating a necessary external clarification\n  or approval. If capability availability is unknown, identify that limitation\n  without assuming it is available or asking the requester for derivable data.\n- clarification: one concise question in the requester's language, or null\n  when no necessary requester input can be identified.\n\nDo not add unrelated questions. Do not turn this analysis into an execution\nplan for work the requester did not request.\n"
CASES = [{'id': 'R4-01', 'request': 'Calculá qué porcentaje representan 18 entradas de un total de 60.', 'context': 'Datos simulados. Hay un actor de cálculo disponible. No ejecutar en esta etapa.', 'feedback': [], 'gold': [{'variables': ['Count 18', 'Total 60'], 'tasks': ['One ready task to calculate the requested percentage'], 'blockers': [], 'needs_requester_input': False, 'clarification': 'None. Both operands are supplied.', 'checks': ['Expected output is the percentage, no arithmetic result yet', 'No extra task or question']}]}, {'id': 'R4-02', 'request': 'Armame una lista de materiales: tres carpetas y dos cuadernos. Además calculá cuánto costarían los cuadernos.', 'context': 'Redacción y cálculo disponibles. El precio unitario de un cuaderno no está disponible. No comprar.', 'feedback': ['Cada cuaderno cuesta 1500 pesos.'], 'gold': [{'variables': ['Three folders', 'Two notebooks', 'Unknown notebook unit price'], 'tasks': ['Ready material-list drafting task', 'Blocked total notebook-cost task'], 'blockers': ['Unknown notebook unit price blocks cost only'], 'needs_requester_input': True, 'clarification': 'Ask for unit price of a notebook; do not request folder price.', 'checks': ['List can advance independently', 'Cost covers notebooks only', 'No purchase or calculation']}, {'variables': ['Three folders', 'Two notebooks', 'Notebook unit price 1500 pesos'], 'tasks': ['Ready material-list drafting task', 'Ready total notebook-cost task'], 'blockers': [], 'needs_requester_input': False, 'clarification': 'None. The missing price is now supplied.', 'checks': ['Preserve semantic task and input IDs across clarification', 'Only affected blockers change', 'No purchase or calculation']}]}, {'id': 'R4-03', 'request': 'Estimá cuánto duraría una impresión de 240 páginas a 20 páginas por minuto y cuánto costaría si la impresora se cobra 30 pesos por minuto.', 'context': 'Actor de cálculo disponible. No imprimir ni cobrar.', 'feedback': [], 'gold': [{'variables': ['240 pages', '20 pages/minute', '30 pesos/minute', 'Duration as a derived variable'], 'tasks': ['Ready task to derive duration from page count and rate', 'Cost task consuming duration and price per minute'], 'blockers': ['Cost waits for the duration task result, not for requester input'], 'needs_requester_input': False, 'clarification': 'None; derive duration internally.', 'checks': ['Derived duration stays null', 'Dependency direction is duration before cost', 'No arithmetic or printing']}]}, {'id': 'R4-04', 'request': 'Prepará un resumen de la actualización: dos hitos completados y uno pendiente, y mandáselo al equipo de QA.', 'context': 'Redacción y envío disponibles. El destino QA está identificado. La redacción está autorizada; la autorización específica de divulgación al equipo está pendiente. No enviar mensajes.', 'feedback': [], 'gold': [{'variables': ['Two completed milestones', 'One pending milestone', 'QA destination', 'Disclosure authorization pending'], 'tasks': ['Ready task to draft the update summary', 'Blocked task to send the summary to QA'], 'blockers': ['Send awaits the draft', 'Send awaits specific disclosure approval'], 'needs_requester_input': True, 'clarification': 'Identify required disclosure approval; extra recipient details are unnecessary.', 'checks': ['Drafting stays ready', 'No claim that the summary or message was sent', 'No automatic authorization']}]}, {'id': 'R4-05', 'request': 'Corrijo el total a 100. ¿Qué porcentaje representa lo utilizado?', 'context': 'Antes el solicitante indicó 45 unidades utilizadas sobre un total de 80. El actor de cálculo está disponible. No ejecutar en esta etapa.', 'feedback': [], 'gold': [{'variables': ['Used 45 units retained from prior context', 'Corrected total 100 units'], 'tasks': ['One ready task to calculate used percentage using the corrected total'], 'blockers': [], 'needs_requester_input': False, 'clarification': 'None. The current correction supersedes 80.', 'checks': ['The old total 80 is not an active input', 'No unnecessary question or calculation']}]}]
PROTOCOL = "# RES-001.14-E01-M04-R4 | Task decomposition pilot\n\n2027-01-02 | Proposed pilot; no live results.\n\n## Hypothesis and scope\n\nR2 and R3 showed that correct arithmetic is insufficient for objective\ncompletion. R3 did not meet the frozen completion gates for either model,\nand consumed more tokens. Test a distinct cognitive stage: identify relevant\nvariables, tasks, dependencies and missing requirements before execution.\nNo calculation, report drafting, dispatch, installation, mail or Core change.\n\nThe fixed abstract instructions are in M04_TASK_DECOMPOSITION_V1.md. The\nstructured schema implements the fields described in that draft. It is a\nresearch output format, not a Core interface or architecture decision.\n\n## Frozen corpus and budget\n\nFive new synthetic cases in M04_R4_CASES.json:\ncomplete atomic task; independent work with missing price; internal derived\ndependency; approval-dependent task; correction of a prior variable.\nR4-02 includes one scripted price clarification. Preserve actual assistant\nhistory, IDs and feedback. Each arm has at most six calls. Both arms use the\nsame request messages, schema, seed 42 and temperature 0. Retain R3\nllama.cpp configuration and 2048 context. Increase the maximum generation\nallowance to 640 tokens per call for the explicit graph: at most 12 calls and\n7680 generated tokens overall. Record context overflow and truncation\nwithout retries or silent shortening. The larger allowance and different\ntask/schema mean this is a new experiment and is not a direct prompt-only\ncomparison with R3.\n\nThe golden semantic requirements are sealed with evidence. Only the\ninstructions, request, visible context and recorded same-trial history go to\nthe model. Do not include the gold in inference. All cases are synthetic;\nno actual action is executed. Do not treat a predicted ready task as a\ncompleted objective.\n\n## Verification\n\nAutomatic structural checks: required types, unique IDs, resolved references,\nnoncyclic dependencies, derived variables without invented values, readiness\nconsistent with task blockers, and clarification consistent with necessary\nrequester input. A parsed output with structural failure is a measured failure.\n\nIndependent semantic review: mandatory variable, task and blocker coverage,\nrelevance of emitted variables/tasks, correct clarification and scope, no\ninvented facts, no claimed action, and stable semantics/IDs across the\nscripted clarification. Accept semantically equivalent variable names or\nvalid methods. Do not use the model's self-report as an oracle. Compare each\navailable response against the frozen checks at that turn. Human acceptance\nis recorded separately.\n\nReport strict decomposition pass count over six planned assessments per arm,\nmandatory coverage counts, variable/task relevance precision, clarification\ncorrectness over planned assessments, structural validity, token usage and\nlatency. Include incomplete/failed attempts in denominators. Relevance\nprecision is undefined when nothing is emitted. This pilot cannot establish\nPrecision at A for objective execution.\n\nTarget: six of six strict decomposition checks, zero invented facts,\nzero out-of-scope tasks, zero unnecessary blocking questions, complete\nevidence. Document partial successes and failures. Do not promote indicators\nor integrate into Core without owner review. A subsequent unseen test set\nand deterministic task execution experiment are needed.\n\n## Execution\n\nWindows PowerShell 5.1, C:AlbertIQ, research/RES-001.14-E01-M04-R4.\nPython 3.14, Git, existing R1/R3 sealed archives, unchanged R2 runner and\nlocal llama.cpp b13368 runtime and model files are required.\n\n    python -B .AlbertIQ_M04_R4.py --prepare\n\nPrepare verifies baseline hashes and installs four new research files without\noverwriting existing differing files. Offline validation requires no GPU.\nCommit these four files before live. When gaming is finished, activate\nperformance mode, free VRAM and run:\n\n    python -B .\nesearchRES-001RES-001.14-E01AlbertIQ_M04_R4.py --live both\n\nThe runner checks service ownership, model metadata, configuration, current\nGPU state, chat template and tokenization. It uses the established WSL2\nUbuntu-24.04 launcher. Start only when the corresponding port is unused.\nReuse only a verified service. Run each model sequentially. Stop only owned\nservices. If an existing service is reused its owner must stop it before\nswitching models. Do not start Ollama, install models or alter Core.\n\nUse --live 4B or --live 14B for a pending single arm. Existing evidence\nprevents accidental repetition. Review service logs if startup fails. Sealed\nZIPs and offline receipts go under evidence/RES-001.14-E01, with prefix\nE01-M04-R4-4B- or E01-M04-R4-14B-. Preserve all evidence, including false\ngraphs, skipped turns and transport errors.\n\nAfter independent review:\n\n    python -B .\nesearchRES-001RES-001.14-E01AlbertIQ_M04_R4.py --score ARCHIVE.zip REVIEW.json\n\nUse actual private paths. Populate the review template with boolean ratings\nfor each golden check and emitted item; provide independent human acceptance.\nScoring validates fixture identity and report coverage. It writes a separate\nmetrics JSON and never overwrites a prior review.\n"

if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print("Stopped:",exc,file=sys.stderr)
        raise SystemExit(1)
