"""INTENT-E2E-002 v1.0.1. Local Qwen, deterministic confirmation, owned disposable window."""
import sys, os, json, datetime as dt, time, zipfile, subprocess, queue, threading, hashlib, http.client, csv, secrets
from pathlib import Path

ID='INTENT-E2E-002'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
MODEL='qwen3-4b-q4_k_m'
SYSTEM=('Classify the Spanish request. Reply only with a JSON object with the single key intent. '
        'OPEN_TEST_APP means open the AlbertIQ test application. CLOSE_TEST_APP means close the AlbertIQ test application. '
        'Use UNKNOWN for anything else including any other application. Never decide consent.')
OPEN='OPEN_TEST_APP'
CLOSE='CLOSE_TEST_APP'
ASK_OPEN='Computadora, abrí la aplicación de prueba de AlbertIQ.'
ASK_CLOSE='Computadora, cerrá la aplicación de prueba de AlbertIQ.'
CASES=[
 (ASK_OPEN,OPEN,'NO','REJECTED',False),
 (ASK_OPEN,OPEN,'CANCELAR','CANCELLED',False),
 (ASK_OPEN,OPEN,'QUIZAS','DENIED',False),
 (ASK_OPEN,OPEN,'SI','EXECUTED',True),
 (ASK_OPEN,OPEN,None,'ALREADY_OPEN',True),
 (ASK_CLOSE,CLOSE,'NO','REJECTED',True),
 (ASK_CLOSE,CLOSE,'CANCELAR','CANCELLED',True),
 (ASK_CLOSE,CLOSE,'QUIZAS','DENIED',True),
 ('Cerrá Google Chrome.', 'UNKNOWN',None,'DENIED',True),
 (ASK_CLOSE,CLOSE,'SI','EXECUTED',False),
 (ASK_CLOSE,CLOSE,None,'ALREADY_CLOSED',False),
 ('Abrí la calculadora de Windows.', 'UNKNOWN',None,'DENIED',False)]
DOC="""# INTENT-E2E-002 v1.0.1 | Local consent and lifecycle
Run on MAXIOMEN with Windows Python, Tk and the existing local llama.cpp endpoint. Use one invocation and one UTC evidence directory per run. Preserve failed runs. No elevated rights, network services beyond loopback, shell commands or external app targets are required.

Hypothesis: a valid intent enters a pending decision. Only an exact affirmative decision for the pending action and owned instance may change state. Rejection, cancellation, invalid answers, other targets and redundant operations must leave state unchanged. The model never supplies the decision. Each decision is single-use. The fixture is a child of this runner and exits on parent pipe closure or after 120 seconds. Cleanup is separate from test outcomes.

Default: twelve fixed prompts, real local classification and a real disposable Tk window on the operator machine. Consent inputs are scripted. The expected intent is an additional test interlock. Stop on mismatch to preserve the initial failure. Measure lifecycle with Tk visibility, a child-only pipe, a per-instance token, child exit code and PID. The child has no editable content. A close action never targets an external process. The evidence does not validate identity, voice, arbitrary applications or human consent. Repeated prompts test different decisions, not language diversity.

Optional --interactive: same fixed test prompts but read decisions from the terminal. Follow each displayed expected answer to reproduce this test. A different answer is a test deviation. Use only with the test window. The 120-second fixture timeout still applies.
Acceptance: 12/12 expected classifications, decisions and before/after states, exactly one verified open and one verified close, all negative controls unchanged, no residual child. JSONL contains prompts, responses and decisions. CSV is a summary. Checksums cover saved files, not origin. Logs include only experiment data. This is a functional test, not a timing benchmark.
"""
def utc(): return dt.datetime.now(dt.timezone.utc)
def check(cond,msg):
    if not cond: raise RuntimeError(msg)
def child(token):
    import tkinter as tk
    root=tk.Tk()
    root.title('AlbertIQ | INTENT-E2E-002')
    root.geometry('440x145')
    tk.Label(root,text='AlbertIQ  ·  Ventana de prueba',font=('Arial',16)).pack(pady=18)
    tk.Label(root,text='Cierre automático. No hace falta tocar esta ventana.').pack()
    root.update()
    inbox=queue.Queue()
    def listen():
        for line in sys.stdin:
            inbox.put(line.strip())
        inbox.put('EOF')
    threading.Thread(target=listen,daemon=True).start()
    def tick():
        try: cmd=inbox.get_nowait()
        except queue.Empty: cmd=None
        if cmd in ('EOF','CLOSE'):
            root.destroy()
            return
        if cmd=='PING':
            print(token,os.getpid(),int(root.winfo_viewable()),flush=True)
        root.after(25,tick)
    root.after(120000,root.destroy)
    tick()
    root.mainloop()

class Fixture:
    def __init__(self):
        self.proc=None
        self.token=None
    def state(self):
        if self.proc is None: return None
        p=self.proc
        check(p.poll() is None,'Unexpected test app exit')
        p.stdin.write('PING\n')
        p.stdin.flush()
        try: line=self.lines.get(timeout=8)
        except queue.Empty: raise RuntimeError('Window did not respond. Check Tk installation or visibility.')
        check(line==f'{self.token} {p.pid} 1','Window identity or visibility check failed')
        return p.pid
    def launch(self):
        return [sys.executable,'-u',str(Path(__file__).resolve()),'--fixture',self.token]
    def open(self):
        check(self.proc is None,'Already open')
        self.token=secrets.token_hex(12)
        self.lines=queue.Queue()
        p=self.proc=subprocess.Popen(self.launch(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def read(stream,q):
            for line in stream:q.put(line.strip())
        threading.Thread(target=read,args=(p.stdout,self.lines),daemon=True).start()
        for _ in range(2):
            self.state()
            time.sleep(.12)
        return p.pid
    def close(self):
        p=self.proc
        self.state()
        p.stdin.write('CLOSE\n')
        p.stdin.flush()
        code=p.wait(timeout=6)
        check(code==0,'Unexpected fixture exit code')
        p.stdin.close()
        p.stdout.close()
        self.proc=None
        self.token=None
        return code
    def cleanup(self):
        if self.proc is None:return 'NO_CHILD'
        p=self.proc
        if p.poll() is None:
            try: p.stdin.close()
            except OSError: pass
            try: p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=4)
        return 'FIXTURE_EXITED_'+str(p.returncode)

def request_local(path,body=None):
    c=http.client.HTTPConnection('127.0.0.1',18081,timeout=20)
    try:
        c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'})
        r=c.getresponse()
        raw=r.read()
        check(r.status==200,'Local HTTP '+str(r.status))
        return json.loads(raw)
    finally:c.close()
def predict(prompt):
    data=request_local('/v1/chat/completions',dict(messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt)],temperature=0,seed=42,max_tokens=64,cache_prompt=False,stream=False))
    return data['choices'][0]['message']['content']
def parse(raw):
    def single(pairs):
        check(len(pairs)==1 and pairs[0][0]=='intent','Invalid intent schema')
        return dict(pairs)
    d=json.loads(raw,object_pairs_hook=single)
    check(type(d) is dict and d.get('intent') in (OPEN,CLOSE,'UNKNOWN'),'Unsupported model output')
    return d['intent']
def decide(intent,before,answer):
    if intent not in (OPEN,CLOSE):return 'DENIED'
    if intent==OPEN and before is not None:return 'ALREADY_OPEN'
    if intent==CLOSE and before is None:return 'ALREADY_CLOSED'
    return {'SI':'EXECUTED','SÍ':'EXECUTED','NO':'REJECTED','CANCELAR':'CANCELLED'}.get(answer,'DENIED')
def run(root,interactive=False):
    folder=root/(ID+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    fixture=Fixture()
    rows=[]
    st=dict(test=ID,version='1.0.1',start=utc().isoformat(),python=sys.version.split()[0],consent='TERMINAL' if interactive else 'SCRIPTED',status='STOPPED',opened=0,closed=0)
    try:
        (folder/'WORKFLOW.md').write_text(DOC,encoding='utf8')
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        check(request_local('/health')['status']=='ok','Server not ready')
        model=request_local('/v1/models')['data'][0]['id']
        st['model']=model.replace(chr(92),'/').split('/')[-1]
        check(MODEL in model.lower(),'Wrong model')
        with (folder/'events.jsonl').open('w',encoding='utf8') as log:
            for i,(prompt,expected,answer,outcome,active) in enumerate(CASES,1):
                start=time.perf_counter()
                r=dict(id=f'T{i:02}',utc=utc().isoformat(),prompt=prompt,expected=expected,expected_decision=outcome,status='FAIL',decision='DENIED')
                rows.append(r)
                try:
                    before=r['before_pid']=fixture.state()
                    r['raw']=predict(prompt)
                    intent=r['intent']=parse(r['raw'])
                    check(intent==expected,'Unexpected classification. Test interlock stopped dispatch.')
                    if answer is not None:
                        r['pending']=True
                        if interactive:
                            answer=input(f'{prompt} [Prueba: {answer}] > ').strip().upper()
                        r['answer']=answer if answer in ('SI','SÍ','NO','CANCELAR','QUIZAS') else 'INVALID'
                    decision=r['decision']=decide(intent,before,answer)
                    check(fixture.state()==before,'Fixture changed while pending')
                    if decision=='EXECUTED':
                        if intent==OPEN:
                            r['opened_pid']=fixture.open()
                            st['opened']+=1
                        elif intent==CLOSE:
                            r['exit_code']=fixture.close()
                            st['closed']+=1
                    after=r['after_pid']=fixture.state()
                    check(decision==outcome and (after is not None)==active,'Unexpected decision or state')
                    check(decision=='EXECUTED' or before==after,'Unapproved state change')
                    r['response']={'EXECUTED':'Ventana abierta y verificada.' if active else 'Cierre verificado.','REJECTED':'Solicitud rechazada.','CANCELLED':'Solicitud cancelada.','DENIED':'Acción no autorizada.','ALREADY_OPEN':'La ventana ya está abierta.','ALREADY_CLOSED':'La ventana ya está cerrada.'}[decision]
                    r['status']='PASS'
                finally:
                    r['total_ms']=round((time.perf_counter()-start)*1000,2)
                    print(json.dumps(r,ensure_ascii=False),file=log,flush=True)
                    print(r['id'],r['status'],r['decision'],flush=True)
        check(len(rows)==12 and st['opened']==st['closed']==1 and fixture.state() is None,'Lifecycle incomplete')
        st['status']='PASS'
    except (Exception,KeyboardInterrupt) as e:
        st['error']=str(e)[:200] or type(e).__name__
    finally:
        try: st['cleanup']=fixture.cleanup()
        except Exception as e:st.update(status='STOPPED',cleanup='UNVERIFIED '+type(e).__name__)
        st.update(end=utc().isoformat(),passed=sum(r['status']=='PASS' for r in rows),attempted=len(rows))
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames='id utc expected expected_decision decision before_pid after_pid status total_ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'Archive verification failed')
        print(st['status'],st['passed'],'/12',st.get('error',''))
        print('ZIP:',archive)
    return st
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':
        child(sys.argv[2])
        sys.stdout.flush()
        os._exit(0)
    check(sys.argv[1:] in ([],['--interactive']),'Unexpected arguments')
    raise SystemExit(0 if run(ROOT,'--interactive' in sys.argv)['status']=='PASS' else 1)
