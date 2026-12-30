#!/usr/bin/env python3
"""EXP-001 T05/T07 service collection, localhost-only and stdlib-only."""
import argparse, hashlib, http.client, json, os, queue, re, socket, subprocess, sys, threading, time
from pathlib import Path

MONITOR = Path(__file__).resolve().parent.parent / "formal-synthetic/run_synthetic_v4.py"
MONITOR_SHA = "98ebf23bab818f445540e54c15e98cc50457e58d3d57232de0307e2a8ceb5944"
if hashlib.sha256(MONITOR.read_bytes()).hexdigest()!=MONITOR_SHA:
    raise RuntimeError("Monitor v4 identity mismatch")
sys.path.insert(0,str(MONITOR.parent))
import run_synthetic_v4 as m

PROMPTS = {
    "P01": "Reply with only the integer result of 17 + 25.",
    "P02": "Reply with only the uppercase three-letter word CAT.",
    "P03": 'Return only the JSON object with key "status" and string value "ok".',
}
MIB=m.MIB
ROOT=m.ROOT/"evidence/EXP-001/formal-service"
SERVER=m.BIN/"llama-server"
PROFILE="service-v3"

def unique_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("Duplicate JSON key")
        d[k]=v
    return d

def correct(pid,text):
    s=text.strip()
    if pid=="P01": return s=="42"
    if pid=="P02": return s=="CAT"
    if pid=="P03":
        try: return json.loads(s,object_pairs_hook=unique_pairs)=={"status":"ok"}
        except (ValueError,TypeError): return False
    raise ValueError("Unknown prompt identity")

def cmd(mode,port):
    a=[str(SERVER),"-m",str(m.MODEL),"-t","4","-tb","4","--poll","0",
       "-c","2048","-b","512","-ub","128","-ctk","f16","-ctv","f16","-fa","off","-sm","layer",
       "--verbose","--log-colors","off","--host","127.0.0.1","--port",str(port),"-np","1","--jinja","--reasoning","off",
       "--chat-template-kwargs",'{"enable_thinking":false}',"--no-cache-prompt"]
    return a+(["-dev","none","-ngl","0","-nkvo","--no-op-offload"] if mode=="cpu"
              else ["-dev","CUDA0","-ngl","99" if mode=="gpu" else "19","--kv-offload","--op-offload"])

def request_body(pid):
    return {"model":m.MODEL.name,"messages":[{"role":"user","content":PROMPTS[pid]}],
            "temperature":0,"seed":42,"max_tokens":32,"stream":True,
            "stream_options":{"include_usage":True},"cache_prompt":False}

def parse_event(state,data,elapsed):
    if data=="[DONE]": state["done"]=True; return
    j=json.loads(data)
    if "error" in j: raise RuntimeError(f"Server error: {j['error']}")
    usage=j.get("usage")
    if isinstance(usage,dict): state["usage"]=usage
    for c in j.get("choices",[]):
        d=c.get("delta",{})
        if d.get("reasoning_content") or d.get("reasoning") or d.get("tool_calls"):
            state["unexpected"]=True
        value=d.get("content")
        if value is not None:
            if not isinstance(value,str): raise ValueError("Unexpected content type")
            if value:
                if state["ttft_s"] is None: state["ttft_s"]=elapsed
                state["text"]+=value
        if c.get("finish_reason") is not None: state["finish"]=c["finish_reason"]

def blank_state():
    return {"text":"","ttft_s":None,"done":False,"finish":None,"usage":None,"unexpected":False}

def evaluate(pid,state):
    u=state.get("usage") or {}
    prompt=u.get("prompt_tokens"); gen=u.get("completion_tokens")
    cache=u.get("prompt_tokens_details") or {}
    cached=cache.get("cached_tokens")
    counts=type(prompt) is int and prompt>0 and type(gen) is int and 0<gen<=32
    answer_ok=correct(pid,state["text"]) and not state["unexpected"] and state["finish"]=="stop"
    return {"correct":answer_ok,"token_counts_valid":counts,"cache_reuse_reported":bool(cached),
            "stream_complete":state["done"],"valid":bool(answer_ok and counts and not cached and state["done"] and state["ttft_s"] is not None)}

def wait_ready(port,started,stop):
    while not stop.is_set() and time.monotonic()-started<180:
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=1)
        try:
            c.request("GET","/health"); r=c.getresponse(); data=r.read(8192)
            if r.status==200 and json.loads(data).get("status")=="ok": return time.monotonic()-started
        except (OSError,http.client.HTTPException,ValueError): pass
        finally: c.close()
        time.sleep(0.25)
    raise TimeoutError("Service readiness deadline or cancellation")

def one_request(port,pid,role,index,folder,stop):
    start=time.monotonic(); state=blank_state()
    rec={"prompt_id":pid,"role":role,"index":index,"start_utc":m.utc(),"request":request_body(pid)}
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=30)
    trace=folder/f"request-{index:02d}.sse.jsonl"
    try:
        if stop.is_set(): raise RuntimeError("Cancelled")
        body=json.dumps(rec["request"]).encode()
        c.request("POST","/v1/chat/completions",body,{"Content-Type":"application/json","Accept":"text/event-stream","Connection":"close"})
        r=c.getresponse()
        rec["http_status"]=r.status
        if r.status!=200:
            rec["error_body"]=r.read(8192).decode(errors="replace")
            raise RuntimeError(f"HTTP {r.status}")
        with trace.open("w") as f:
            while not stop.is_set() and time.monotonic()-start<180:
                raw=r.readline(1024*1024+1)
                if not raw: break
                if len(raw)>1024*1024: raise ValueError("Oversized SSE line")
                elapsed=time.monotonic()-start
                line=raw.decode("utf-8").rstrip("\r\n")
                f.write(json.dumps({"elapsed_s":elapsed,"line":line},ensure_ascii=False)+"\n"); f.flush()
                if line.startswith("data:"):
                    parse_event(state,line[5:].strip(),elapsed)
                    if state["done"]: break
        if stop.is_set(): raise RuntimeError("Cancelled")
        if not state["done"]: raise RuntimeError("Incomplete SSE stream or timeout")
        rec.update(state); rec.update(evaluate(pid,state))
    except Exception as e:
        rec.update(state); rec.update(valid=False,error=f"{type(e).__name__}: {e}")
    finally:
        c.close(); rec["elapsed_s"]=time.monotonic()-start; rec["end_utc"]=m.utc()
        with (folder/"requests.jsonl").open("a") as f:
            f.write(json.dumps(rec,ensure_ascii=False,allow_nan=False)+"\n")
    return rec

def collect_requests(port,started,count,folder,stop,q,deadline):
    try:
        load=wait_ready(port,started,stop)
        m.dump(folder/"ready.json",{"load_ready_s":load,"ready_utc":m.utc()})
        print("  Ready in",round(load,2),"s",flush=True)
        plan=[("P01","cold"),("P01","warmup")]+[(pid,"warm") for _ in range(count) for pid in PROMPTS]
        rows=[]
        for i,(pid,role) in enumerate(plan,1):
            if stop.is_set(): raise RuntimeError("Cancelled")
            deadline["until"]=time.monotonic()+180
            r=one_request(port,pid,role,i,folder,stop); rows.append(r)
            deadline["until"]=None
            print(" ",role,pid,repr(r.get("text")), "valid",r.get("valid"),flush=True)
            # Invalid answers remain evidence; transport failure blocks subsequent requests.
            if "error" in r: raise RuntimeError(r["error"])
        q.put({"rows":rows,"load_ready_s":load})
    except BaseException as e: q.put(e)

def port_local():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0)); return s.getsockname()[1]


def service_shared_assessment(h, base, mode):
    if mode not in ("cpu", "gpu", "hybrid"):
        raise ValueError("Invalid service placement mode")

    result = m.shared_assessment(
        h, base, "gpu" if mode == "cpu" else mode
    )

    result["placement_mode"] = mode
    result["policy_scope"] = "WSL2 service only"

    server_peak = max(
        (
            c["growth_bytes"]
            for c in result["changes"]
            if c["key"].split("|", 2)[1]
            in ("llama-server", "llama-server.exe")
        ),
        default=0
    )

    if server_peak:
        result["review_required"] = True

    if server_peak > 256 * MIB:
        result["stop"] = True

    return result

def service_placement(log, mode):
    if not m.placement(log, mode):
        return False

    if mode == "cpu":
        return bool(
            re.search(r"\bCPU\s+KV buffer size\s*=", log)
            and re.search(r"\bCPU\s+compute buffer size\s*=", log)
        )

    return True

def guard(s,base,mode,review,clock,folder):
    h=s["host"]; t=s["monotonic"]
    if clock["prev"] is not None and t-clock["prev"]>3: raise RuntimeError("Telemetry gap >3s")
    clock["prev"]=t
    if h["vram_used"]-base["used"]>min(5120,base["free"]-1024): raise RuntimeError("VRAM delta limit")
    a=service_shared_assessment(h,base,mode)
    for k in ("global_delta_bytes","proxy_peak_delta_bytes","direct_peak_delta_bytes"):
        review[k]=max(review.get(k,0),a[k])
    review["review_required"]|=a["review_required"]
    if a["review_required"] or a["stop"]:
        with (folder/"shared-attribution.jsonl").open("a") as f: f.write(json.dumps({"utc":s["utc"],**a})+"\n")
    if a["stop"]: raise RuntimeError("Shared memory policy exceeded")
    for k,active,error in (
        ("paging",h["pages_in"]+h["pages_out"]>0 and h["ram_mib"]<base["ram"],"Sustained paging"),
        ("thermal",h["thermal_active"],"Sustained thermal slowdown")):
        if active:
            clock[k]=t if clock[k] is None else clock[k]
            if t-clock[k]>=10: raise RuntimeError(error)
        else: clock[k]=None
    if sum(f.stat().st_size for f in folder.iterdir() if f.is_file())>25*MIB: raise RuntimeError("Service evidence budget")

def block(folder,mode,count,target):
    folder.mkdir(); proc=mon=worker=None; stop=threading.Event()
    status={"mode":mode,"status":"STOPPED","start_utc":m.utc()}
    q=queue.Queue(); review={"review_required":False}; status["shared_attribution"]=review
    try:
        mon=m.Monitor(folder); base=m.idle(mon,target); status["baseline"]=base
        port=port_local(); args=cmd(mode,port)
        m.dump(folder/"command.json",{"args":args,"GOMP_SPINCOUNT":"0","LD_LIBRARY_PATH":m.ENV["LD_LIBRARY_PATH"]})
        clock={"prev":None,"paging":None,"thermal":None}
        deadline={"until":None}
        with (folder/"server-stdout.log").open("w") as out,(folder/"server-stderr.log").open("w") as err:
            started=time.monotonic()
            proc=subprocess.Popen(args,cwd=m.BIN,env=m.ENV,stdout=out,stderr=err,start_new_session=True)
            deadline["until"]=started+180
            worker=threading.Thread(target=collect_requests,args=(port,started,count,folder,stop,q,deadline),daemon=True); worker.start()
            # One process and one request at a time; deadline also bounds total block time.
            while True:
                if time.monotonic()-started>600: raise TimeoutError("600 s service block limit")
                if deadline["until"] is not None and time.monotonic()>deadline["until"]: raise TimeoutError("180 s request/readiness deadline")
                if proc.poll() is not None: raise RuntimeError(f"Server exited {proc.returncode}")
                guard(mon.sample(proc.pid),base,mode,review,clock,folder)
                try: result=q.get_nowait()
                except queue.Empty: continue
                if isinstance(result,BaseException): raise result
                break
        status["load_ready_s"]=result["load_ready_s"]
        rows=result["rows"]
        status["cold_valid"]=sum(r["valid"] for r in rows if r["role"]=="cold")
        status["warm_valid"]=sum(r["valid"] for r in rows if r["role"]=="warm")
        status["warm_total"]=3*count
        status["warmup_valid"]=sum(r["valid"] for r in rows if r["role"]=="warmup")
        log=(folder/"server-stderr.log").read_text(errors="replace")+"\n"+(folder/"server-stdout.log").read_text(errors="replace")
        status["placement_log_check"]=service_placement(log,mode)
        status["status"]="COLLECTED" if status["placement_log_check"] else "REVIEW_PLACEMENT"
        status["validity"]="PASS_BLOCK" if status["cold_valid"]==1 and status["warm_valid"]==3*count else "VALIDATION_FAILED"
        return status
    except BaseException as e:
        status["error"]=f"{type(e).__name__}: {e}"; raise
    finally:
        stop.set()
        if proc:
            m.terminate(proc); status["server_exit_code"]=proc.returncode
        if worker:
            worker.join(timeout=35)
            if worker.is_alive():
                status["status"]="STOPPED"; status["error"]="Worker cleanup incomplete; do not trust seal"
        if mon: mon.close()
        status["end_utc"]=m.utc(); m.dump(folder/"status.json",status)
        if worker and worker.is_alive(): raise RuntimeError("Incomplete worker cleanup")

def freeze(folder):
    m.freeze(folder)
    helptext=subprocess.run([str(SERVER),"--help"],cwd=m.BIN,env=m.ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30,check=True).stdout
    for flag in ("--threads-batch","--poll","--ctx-size","--parallel","--reasoning","--chat-template-kwargs","--jinja","--no-cache-prompt","--host","--port","--no-op-offload","--kv-offload","--flash-attn","--device"):
        if flag not in helptext: raise RuntimeError(f"Server missing flag {flag}")
    (folder/"server-help.txt").write_text(helptext)
    m.dump(folder/"service-manifest.json",{"profile":PROFILE,"monitor_sha256":MONITOR_SHA,
        "runner_sha256":m.digest(Path(__file__)),"prompts":PROMPTS,"network":"127.0.0.1 only","settings":request_body("P01")})

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--session",required=True)
    group=ap.add_mutually_exclusive_group(required=True); group.add_argument("--check",action="store_true"); group.add_argument("--round",type=int,choices=(1,2,3))
    ap.add_argument("--confirm-preconditions",action="store_true"); a=ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",a.session): ap.error("Invalid session name")
    if a.round and not a.confirm_preconditions: ap.error("Confirm AC, Performance, idle host, normal thermals")
    session=ROOT/a.session
    if a.round:
        p=session/("check" if a.round==1 else f"round-{a.round-1}")/"status.json"
        if not p.exists() or json.loads(p.read_text())["status"]!=("READY" if a.round==1 else "COLLECTED"):
            ap.error("Complete and review preceding stage")
    folder=session/("check" if a.check else f"round-{a.round}")
    folder.mkdir(parents=True,exist_ok=False); status={"status":"STOPPED","start_utc":m.utc()}
    try:
        freeze(folder)
        if a.check:
            mon=m.Monitor(folder)
            try: status["idle"]=m.idle(mon)
            finally: mon.close()
            status["status"]="READY"
            print("Service preflight READY",flush=True)
        else:
            count={1:2,2:2,3:1}[a.round]
            target=None if a.round==1 else json.loads((session/"round-1/status.json").read_text())["results"][0]["baseline"]["temp"]
            status["results"]=[]
            for mode in m.ROUNDS[a.round]:
                ev=m.ROOT/"evidence/EXP-001"
                if sum(p.stat().st_size for p in ev.rglob("*") if p.is_file())>225*MIB: raise RuntimeError("EXP-001 evidence budget")
                print("Starting service",mode,flush=True)
                r=block(folder/mode,mode,count,target); status["results"].append(r)
                print(mode,r["status"],r["validity"],"cold",r["cold_valid"],"warm",r["warm_valid"],"/",r["warm_total"],flush=True)
                if r["status"]!="COLLECTED": raise RuntimeError("Placement review required")
                if target is None: target=r["baseline"]["temp"]
            status["status"]="COLLECTED"
    except BaseException as e:
        status["error"]=f"{type(e).__name__}: {e}"; print("STOPPED:",status["error"],flush=True)
    finally:
        status["end_utc"]=m.utc(); m.dump(folder/"status.json",status)
        if not any("Worker cleanup incomplete" in p.read_text() for p in folder.glob("*/status.json")): m.seal(folder)
        print("Evidence:",folder,flush=True)
    return 0 if status["status"] in ("READY","COLLECTED") else 1

if __name__=="__main__": raise SystemExit(main())
