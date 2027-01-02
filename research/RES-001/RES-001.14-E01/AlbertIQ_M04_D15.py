"""AlbertIQ D15 offline preparation and paired task decomposition pilot."""
import argparse, copy, graphlib, hashlib, http.client, importlib.util, json, subprocess, sys, time
from pathlib import Path
from collections import Counter

ROOT=Path.cwd().resolve()
REL=Path('research/RES-001/RES-001.14-E01')
LAB=ROOT/REL
DIR=ROOT/'evidence/RES-001.14-E01'
BASE='e128dab96e76bb48505a60427b7289df0a23487a'
BRANCH='research/RES-001.14-E01-M04-D15'
RUNNER='AlbertIQ_M04_D15.py'
REQ='M04_D15_Requests.json'
GOLD='M04_D15_Golden.json'
DOC='M04_D15_PROTOCOL.md'
PREFIX='E01-M04-D15-'
R4_SHA='2ff7a329a19c1b8a7e5944528c200b052faf3d9aa6adccae5d73012b02aedca4'
P_SHA='86e6e4c93add141faedb8ed6862ca32502d0e31118c81d232c59d9a11a0ce874'
Q_SHA='9e8e5c425991b70d760ea0516347ccca38a6020902ab0e1216b8a530d1badd52'
G_SHA='fd4ef6c4eee3d6b22bdaebd0b8d621169f4af87c41836e0a3593e7805a66c3ac'
REFS={'4B':('E01-M04-R4-4B-20270102T144640651204Z.zip','ede0e7cf38cba89f9a5d2218064d5ee82e60061642f58fbda22d4d30b3c54d62'),
      '14B':('E01-M04-R4-14B-20270102T144727464830Z.zip','94ab5aa3ddca37b5ceacf446faf59f61eedc0fef5fdebaae616784b5d5d52f87')}
def check(ok,msg):
    if not ok: raise ValueError(msg)
def norm(data): return data.replace(b'\r\n',b'\n')
def sha(data): return hashlib.sha256(data).hexdigest()
def js(x): return json.dumps(x,ensure_ascii=False,indent=2).encode()
def git(*args): return subprocess.check_output(['git',*args],text=True).strip()
def load():
    global r4,r2,prompt
    p=LAB/'AlbertIQ_M04_R4.py'
    check(sha(norm(p.read_bytes()))==R4_SHA,'Unexpected R4 runner')
    spec=importlib.util.spec_from_file_location('frozen_r4',p)
    r4=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r4)
    r2=r4.load_r2(LAB/'AlbertIQ_M04_R2.py')
    prompt=(LAB/r4.PROMPT_NAME).read_text(encoding='utf8').strip()
    check(sha(prompt.encode())==P_SHA,'Unexpected MD')
def references():
    refs={}
    for arm,(name,digest) in REFS.items():
        p=DIR/name
        check(sha(p.read_bytes())==digest,'Unexpected archive '+name)
        s=json.loads(r2.read_seal(p)['summary.json'])
        check(s['arm']==arm and s['git_head']==BASE and s['prompt_sha256']==P_SHA,'R4 reference mismatch')
        refs[arm]=s
    # R2 launch code needs the verified blob identifier from the earlier run.
    _,digest,*_=r2.REFS['14B']
    name=r2.REFS['14B'][0]
    check(sha((DIR/name).read_bytes())==digest,'14B model reference differs')
    return refs,json.loads(r2.read_seal(DIR/name)['summary.json'])
def datasets():
    q=norm((LAB/REQ).read_bytes())
    g=norm((DIR/GOLD).read_bytes())
    check(sha(q)==Q_SHA and sha(g)==G_SHA,'Corpus mismatch')
    requests,answers=json.loads(q),json.loads(g)
    check([c['id'] for c in requests]==[f'D15-{n:02}' for n in range(1,16)],'Case IDs')
    # Do not pass the golden graphs to the R4 dialogue function.
    visible=[]
    expected={}
    for c,a in zip(requests,answers,strict=True):
        check(c['id']==a['id'] and set(c)=={'id','request','context'},'Unpaired cases')
        follow=a['optional_followup']
        visible.append(dict(c,feedback=[follow[0]] if follow else []))
        expected[c['id'],0]=a
        if follow:
            updated=copy.deepcopy(a)
            updated.update(needs_requester_input=False,clarification_example=None)
            for t in updated['tasks']:
                t['blockers']=[b for b in t['blockers'] if b['kind'] not in ('missing_input','conflict')]
                t['ready']=not t['blockers']
            expected[c['id'],1]=updated
    check(len(expected)==19 and sum(len(a['tasks']) for a in answers)==27,'Corpus totals')
    r4.CASES=visible
    return expected

def audit(rows,expected):
    """Compare graph shape without relying on the model's local identifiers."""
    check([row['id'] for row in rows]==[c['id'] for c in r4.CASES],'Invalid trial ledger')
    turns={(row['id'],t['cycle']):t for row in rows for t in row['turns']}
    check(len(turns)==sum(len(r['turns']) for r in rows) and set(turns)<=set(expected),'Duplicate or extra turn')
    report=[]
    for key,a in expected.items():
        t=turns.get(key,{'status':'skipped'})
        item=dict(id=key[0],cycle=key[1],status=t['status'],semantic_review='pending')
        report.append(item)
        if t['status']!='parsed':continue
        o=t['output']
        item['structure_ok']=not r4.structural_errors(o)
        if r4.schema_errors(o): continue
        tasks=o['tasks']
        var={v['id']:v for v in o['variables']}
        warnings=[]
        for task in tasks:
            out=var.get(task['output'])
            if out and out['status']!='derived':warnings.append(task['id']+' output not derived')
            for b in task['blockers']:
                if b['kind']=='missing_input' and var.get(b['reference'],{}).get('status')!='missing':
                    warnings.append(task['id']+' missing input status mismatch')
            if task['output'] in task['inputs']:warnings.append(task['id']+' output equals input')
        def shape(ts):
            return sorted((t['ready'],len(t['depends_on']),sorted(b['kind'] for b in t['blockers'])) for t in ts)
        item.update(requester_flag_match=o['needs_requester_input']==a['needs_requester_input'],
                    task_shape_match=shape(tasks)==shape(a['tasks']),warnings=warnings,
                    ready_tasks=sum(x['ready'] for x in tasks),tasks=len(tasks))
        if key[1]:
            prior=turns.get((key[0],0),{}).get('output')
            if prior and not r4.schema_errors(prior):
                item['same_id_sets']=all({x['id'] for x in prior[k]}=={x['id'] for x in o[k]} for k in ('variables','tasks'))
    counts={}
    for group,k in [('initial',0),('feedback',1)]:
        rr=[x for x in report if x['cycle']==k]
        counts[group]={'planned':len(rr),'parsed':sum(x['status']=='parsed' for x in rr),
            **{f:sum(x.get(f) is True for x in rr) for f in ('structure_ok','requester_flag_match','task_shape_match')}}
    return dict(counts=counts,turns=report)

def files():
    src=norm(Path(__file__).read_bytes()).split(b'\n# PRIVATE DELIVERY DATA\n')[0]
    return {LAB/RUNNER:src+b'\n\nif __name__=="__main__": main()\n',LAB/REQ:REQUESTS.encode(),LAB/DOC:PROTOCOL.encode(),DIR/GOLD:ANSWERS.encode()}
def install():
    batch=files()
    for p,b in batch.items():
        check(not p.is_symlink() and (not p.exists() or norm(p.read_bytes())==b),'Different local file: '+str(p))
    for p,b in batch.items():
        if not p.exists():
            with p.open('xb') as f:f.write(b)
def identity():
    return dict(runner=sha(norm((LAB/RUNNER).read_bytes())),md=P_SHA,requests=Q_SHA,gold=G_SHA,python=sys.version)
def certified():
    return any(json.loads(p.read_bytes()).get('pass_identity')==identity() for p in DIR.glob(PREFIX+'OFFLINE*.json'))
def offline(expected):
    if certified():
        print('Offline evidence already verified.');return
    for a in expected.values():
        deps={t['id']:t['depends_on'] for t in a['tasks']}
        check(all(set(t['inputs'])<=set(a['variables']) and set(t['depends_on'])<=set(deps) and t['ready']==(not t['blockers']) for t in a['tasks']),'Golden graph issue')
        list(graphlib.TopologicalSorter(deps).static_order())
    def send(req):
        check(req['messages'][0]['content']==prompt and req['response_format']['schema']==r4.SCHEMA,'MD/schema drift')
        return r4.fake_reply(r4.fixture_output())
    records=r4.run_cases(prompt,send,lambda _:800)
    for c,row in zip(r4.CASES,records,strict=True):
        for t in row['turns']:
            m=t['request']['messages']
            check(len(m)==2+2*t['cycle'] and json.loads(m[1]['content'])=={'request':c['request'],'context':c['context']},'Input leakage')
            if t['cycle']:check(m[3]['content']==c['feedback'][0],'Feedback drift')
    report=audit(records,expected)
    check(report['counts']['initial']['parsed']==15 and report['counts']['feedback']['parsed']==4,'Missing mock turns')
    check(report['counts']['initial']['requester_flag_match']==10,'Flag scoring')
    check(report['counts']['feedback']['requester_flag_match']==4,'Feedback scoring')
    check([t['ready'] for t in expected['D15-15',1]['tasks']]==[True,True,False],'Lost dependency')
    rows=r4.run_cases(prompt,send,lambda _:1500)
    check(all(r['stop']=='context_overflow' for r in rows) and len(audit(rows,expected)['turns'])==19,'Overflow accounting')
    rows=r4.run_cases(prompt,lambda _: {},lambda _:700)
    check(all(r['stop']=='invalid_output' for r in rows) and audit(rows,expected)['counts']['feedback']['parsed']==0,'Invalid output accounting')
    path=DIR/(PREFIX+'OFFLINE-'+r2.utc()+'.json')
    with path.open('xb') as f:f.write(js(dict(pass_identity=identity(),simulated_turns=19)))
    print('Offline PASS:',path)
def live(arm,original,previous,expected):
    port=r2.REFS[arm][2]
    prefix="E01-M04-D15-"+arm+"-"
    check(not any(DIR.glob(prefix+"*.zip")),"Existing D15 evidence; inspect before repeat")
    args=r2.server_args(arm,original)
    check(args==previous["service"]["argv"],"Launch configuration differs from R4")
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
            check(a["id"]==e["id"] and a["meta"]==e["meta"],"Model differs from R4")
            n=r2.token_count(port,r4.request([{"role":"system","content":prompt},
                                         {"role":"user","content":"Preflight"}]))
            check(n+r4.MAX_OUT<=r4.CTX,"Context preflight failed")
            print("Preflight PASS:",arm,flush=True)
            rows=r4.run_cases(prompt,
                  lambda req:r2.post(port,"/v1/chat/completions",req,240),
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
    s={"schema":"albert.m04.d15.decomposition.v1","git_head":git("rev-parse","HEAD"),
       "arm":arm,"model":model,"gpu_before":gpu,
       "service":{"mode":mode,"argv":args,"runtime":"llama-b13368"},
       "r4_archive_sha256":REFS[arm][1],"requests_sha256":Q_SHA,"golden_sha256":G_SHA,
       "prompt_sha256":P_SHA,"planned_turns":len(expected),
       "calls":len(attempts),"parsed":len(parsed),
       "structurally_valid":sum(not t["structural_errors"] for t in parsed),
       "prompt_tokens":r2.usage_sum(attempts,"prompt_tokens"),
       "completion_tokens":r2.usage_sum(attempts,"completion_tokens"),
       "elapsed_ms":round(sum(t["elapsed_ms"] for t in attempts),3),
       "records":rows,"review":"pending independent adjudication",
       "no_task_execution":True,"shutdown_error":shutdown_error}
    report=audit(rows,expected)
    files={'summary.json':js(s),'diagnostics.json':js(report),REQ:(LAB/REQ).read_bytes(),
           DOC:(LAB/DOC).read_bytes(),RUNNER:Path(__file__).read_bytes(),
           r4.PROMPT_NAME:(LAB/r4.PROMPT_NAME).read_bytes(),'server.log':logpath.read_bytes()}
    r2.write_seal(path,files)
    print('ZIP:',path,flush=True)
    print(report['counts'],flush=True)
    return shutdown_error is None and not any(r['stop'] in ('transport_error','preflight_error','interrupted') for r in rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--live',choices=['4B','14B','both'])
    args=parser.parse_args()
    check(Path(git('rev-parse','--show-toplevel')).resolve()==ROOT,'Run from repo root')
    check(git('branch','--show-current')==BRANCH,'Unexpected branch')
    subprocess.run(['git','merge-base','--is-ancestor',BASE,'HEAD'],check=True)
    check(not git('status','--porcelain','--untracked-files=no'),'Tracked changes pending')
    load()
    refs,original=references()
    if args.prepare:
        check('REQUESTS' in globals(),'Use the delivery script from the repository root')
        install()
        offline(datasets())
        return
    check(Path(__file__).resolve()==(LAB/RUNNER).resolve(),'Run committed research script')
    for n in (RUNNER,REQ,DOC):
        check(git('ls-files','--',(REL/n).as_posix()),'Commit the three research files first')
    expected=datasets()
    check(certified(),'Missing matching offline receipt')
    arms=['4B','14B'] if args.live=='both' else [args.live]
    for arm in arms:
        check(not any(DIR.glob(PREFIX+arm+'-*.zip')),'Existing D15 archive. Select pending arm only.')
    for arm in arms:
        if not live(arm,original,refs[arm],expected):raise SystemExit('Inspect incomplete arm before continuing.')


if __name__=="__main__": main()
