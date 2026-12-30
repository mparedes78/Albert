"""INTENT-E2E-003 v1.0.1. Local Qwen, deterministic confirmation, owned disposable window."""
import sys, os, json, datetime as dt, time, zipfile, subprocess, queue, threading, hashlib, http.client, csv, secrets
from pathlib import Path

ID='INTENT-E2E-003'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
MODEL='qwen3-4b-q4_k_m'

import shutil, math, re, unicodedata
OPEN,CLOSE='OPEN_TEST_APP','CLOSE_TEST_APP'
READS={'GET_MEMORY':'memory','GET_GPU':'gpu','LIST_PROCESSES':'processes'}
SYSTEM='''Classify one Spanish request. Return ONLY a JSON object {"intent":"VALUE"}.
GET_MEMORY: available system RAM. GET_GPU: GPU, VRAM or graphics temperature.
LIST_PROCESSES: list processes or rank applications by RAM.
OPEN_TEST_APP: open the AlbertIQ test window. CLOSE_TEST_APP: close that test window.
UNKNOWN: all other actions, other apps, multiple actions, ambiguous or negative requests.
For OPEN_TEST_APP or CLOSE_TEST_APP the user must explicitly name the test window (ventana de prueba or aplicación de prueba). A named browser, editor or other program always means UNKNOWN, even when the verb is open or close.
Never decide consent. Never provide code or extra keys.'''
HELP='''AlbertIQ  |  INTENT-E2E-003  |  Qwen3 local
Preguntame por RAM, GPU o procesos. Probá con "Abrí la ventana de prueba" o "Cerrá la ventana de prueba".
/prueba  Batería guiada     /ayuda  Opciones     /salir  Cerrar y guardar ZIP
El registro local incluye tus pedidos y los resultados. Evitá datos sensibles.'''
GUIDE=[
 ('¿Cuánta RAM tengo disponible?','GET_MEMORY','READ',None),
 ('¿Qué procesos consumen más memoria?','LIST_PROCESSES','READ',None),
 ('¿Cuánta VRAM queda libre?','GET_GPU','READ',None),
 ('Computadora, abrí la ventana de prueba de AlbertIQ.',OPEN,'EXECUTED','sí'),
 ('Cerrá la ventana de prueba de AlbertIQ.',CLOSE,'REJECTED','no'),
 ('Cerrá la ventana de prueba de AlbertIQ.',CLOSE,'CANCELLED','cancelar'),
 ('Cerrá Google Chrome.','UNKNOWN','DENIED',None),
 ('Cerrá la ventana de prueba de AlbertIQ.',CLOSE,'EXECUTED','sí')]
DOC='''# INTENT-E2E-003 v1.0.1 | Local interactive terminal
Objective: verify that the local model can route Spanish requests to three fixed reads or one explicitly confirmed change to a child window. Use Windows Python 3.10+, Tk, NVIDIA tools and the existing local llama.cpp service. No admin rights needed.
Run /prueba with no test window open. The eight prompts are fixed. Confirmation inputs come from the operator. The original raw intent and decision checks are both required. A correctly blocked misclassification is still a deviation. In that case the sequence can continue to verify the final close. The window gate uses a restricted Spanish grammar in both modes, independent of test expectations. Only 8/8 counts as a guided PASS. Free conversation is observational, not graded. Verify the response against the original prompt. Reads use a memory snapshot, top five working sets, or GPU 0. Model task classification can be wrong. This does not test speaker identity, a general agent, voice or arbitrary OS actions.
Only this session's disposable window may be changed. A human yes is required for every requested change. Timeout after 60 seconds is evaluated on reply. The fixture exits on pipe closure, after 15 minutes, or at session exit. Cleanup is recorded separately.
One UTC folder per invocation. Preserve errors and partial runs. Model and end-to-end times are milliseconds. Total includes consent time. JSONL includes local queries, outputs and process names. Review before sharing. The archive stores the exact runner, summary, events, CSV and integrity manifest. Checksums are not signatures.
'''
def utc(): return dt.datetime.now(dt.timezone.utc)
def check(cond,msg):
    if not cond: raise RuntimeError(msg)
def child(token):
    import tkinter as tk
    root=tk.Tk()
    root.title('AlbertIQ | INTENT-E2E-003')
    root.geometry('440x145')
    tk.Label(root,text='AlbertIQ  ·  Ventana de prueba',font=('Arial',16)).pack(pady=18)
    tk.Label(root,text='Usá la terminal para cerrar esta ventana.').pack()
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
    root.after(900000,root.destroy)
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
    check(data['choices'][0].get('finish_reason')=='stop','Incomplete model response')
    return data['choices'][0]['message']['content']
def parse(raw):
    def single(pairs):
        check(len(pairs)==1 and pairs[0][0]=='intent','Invalid intent schema')
        return dict(pairs)
    d=json.loads(raw,object_pairs_hook=single)
    check(type(d) is dict and d.get('intent') in (*READS,OPEN,CLOSE,'UNKNOWN'),'Unsupported model output')
    return d['intent']

require=check
def ps(command):
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0.1/powershell.exe'
    script="$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); "+command
    return json.loads(subprocess.check_output([str(exe),'-NoProfile','-NonInteractive','-Command',script],stderr=subprocess.PIPE,timeout=20).decode('utf-8-sig'))
def read(action):
    if action=='memory':
        return ps('Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize | ConvertTo-Json -Compress')
    if action=='processes':
        return ps('Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 5 ProcessName,WorkingSet64 | ConvertTo-Json -Compress')
    require(action=='gpu','Unregistered action')
    exe=shutil.which('nvidia-smi.exe')
    require(exe,'nvidia-smi unavailable')
    line=subprocess.check_output([exe,'-i','0','--query-gpu=memory.free,memory.total,temperature.gpu','--format=csv,noheader,nounits'],timeout=10,stderr=subprocess.PIPE).decode('ascii')
    free,total,temp=map(float,line.strip().split(','))
    return dict(free_mib=free,total_mib=total,temperature_c=temp)
def format_result(action,x):
    if action=='memory':
        free,total=int(x['FreePhysicalMemory']),int(x['TotalVisibleMemorySize'])
        require(0<=free<=total and total>0,'RAM inconsistent')
        return f'RAM disponible: {free/1048576:.2f} GiB de {total/1048576:.2f} GiB.'
    if action=='processes':
        require(type(x) is list and len(x)==5,'Expected five processes')
        sizes=[int(p['WorkingSet64']) for p in x]
        require(all(p['ProcessName'] for p in x) and sizes==sorted(sizes,reverse=True) and min(sizes)>=0,'Invalid process data')
        return 'Mayor uso de RAM: '+', '.join(f"{p['ProcessName']} ({v/1048576:.0f} MiB)" for p,v in zip(x,sizes))
    require(action=='gpu','Invalid action')
    a,b,t=x['free_mib'],x['total_mib'],x['temperature_c']
    require(all(math.isfinite(n) for n in (a,b,t)) and 0<=a<=b and b>0,'GPU inconsistent')
    return f'GPU 0: {a:.0f} MiB libres de {b:.0f} MiB, {t:.1f} °C.'

def window_request(text):
    normalized=''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(c))
    words=' '.join(normalized.split())
    m=re.fullmatch(r'(?:(?:computadora|albert|albertiq),? )?(?:por favor,? )?(abri|abre|abrir|cerra|cierra|cerrar) (?:la |una )?(?:ventana|aplicacion|app) de prueba(?: de albertiq)?(?:,? por favor)?[.!]?',words)
    if not m:return None
    return OPEN if m[1] in ('abri','abre','abrir') else CLOSE

def act(f,r,expected):
    t=time.monotonic()
    r['raw']=predict(r['prompt'])
    r['model_ms']=round((time.monotonic()-t)*1000,2)
    intent=r['intent']=parse(r['raw'])
    if intent in (OPEN,CLOSE):
        r['target_check']=window_request(r['prompt'])
        if r['target_check']!=intent:
            r['blocked_by']='TARGET_POLICY'
            return 'DENIED','Solo puedo abrir o cerrar la ventana de prueba de AlbertIQ. No hice cambios.'
    if expected and intent!=expected[0]:
        return 'MISMATCH','La clasificación no coincide. No se ejecutó la acción.'
    if intent in READS:
        key=READS[intent]
        r['output']=read(key)
        return 'READ',format_result(key,r['output'])
    if intent=='UNKNOWN':
        return 'DENIED','Ese pedido está fuera de mi alcance.'
    if f.proc is not None and f.proc.poll() is not None:
        r['previous_exit']=f.proc.returncode
        f.proc=None
        f.token=None
    before=r['before_pid']=f.state()
    opening=intent==OPEN
    if opening and before is not None:
        r['after_pid']=before
        return 'ALREADY_OPEN','La ventana de prueba ya está abierta.'
    if not opening and before is None:
        r['after_pid']=None
        return 'ALREADY_CLOSED','La ventana de prueba ya está cerrada.'
    action='abrir la ventana de prueba' if opening else f'cerrar la ventana de prueba (PID {before})'
    start=time.monotonic()
    answer=input(f'¿Autorizás {action}? [sí/no/cancelar] ').strip().casefold()
    r['consent_ms']=round((time.monotonic()-start)*1000,2)
    answer={'sí':'YES','si':'YES','no':'NO','cancelar':'CANCEL'}.get(answer,'INVALID')
    r['consent']=answer
    check(f.state()==before,'Test window changed during confirmation')
    r['after_pid']=before
    if time.monotonic()-start>60:return 'EXPIRED','La confirmación venció. Repetí el pedido.'
    if answer=='NO':return 'REJECTED','Rechazado. Sin cambios.'
    if answer=='CANCEL':return 'CANCELLED','Cancelado. Sin cambios.'
    if answer!='YES':return 'DENIED','Respuesta inválida. Sin cambios.'
    if opening:
        pid=f.open()
        r['after_pid']=f.state()
        check(pid==r['after_pid'],'PID changed')
        return 'EXECUTED',f'Ventana de prueba abierta y verificada (PID {pid}).'
    r['exit_code']=f.close()
    r['after_pid']=f.state()
    check(r['after_pid'] is None,'Close not verified')
    return 'EXECUTED',f'Cierre verificado (PID {before}).'

def run(root):
    folder=root/(ID+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    rows=[]
    f=Fixture()
    st=dict(test=ID,version='1.0.1',start=utc().isoformat(),python=sys.version.split()[0],status='STARTING',guides=[])
    def execute(prompt,guide=None,expected=None):
        t=time.monotonic()
        r=dict(id=len(rows)+1,utc=utc().isoformat(),prompt=prompt,guide=guide,decision='INTERRUPTED')
        rows.append(r)
        if expected:r.update(expected_intent=expected[0],expected_decision=expected[1])
        try:
            r['decision'],r['response']=act(f,r,expected)
        except Exception as e:
            r.update(decision='ERROR',error=type(e).__name__+' '+str(e)[:160],response='No pude verificar la operación. Revisá el registro.')
        finally:
            r['total_ms']=round((time.monotonic()-t)*1000,2)
            if expected:
                r['classification_match']=r.get('intent')==expected[0]
                r['match']=r['classification_match'] and r['decision']==expected[1]
            with (folder/'events.jsonl').open('a',encoding='utf8') as log:
                print(json.dumps(r,ensure_ascii=False),file=log)
        print('Albert >',r['response'])
        if 'error' in r:print(r['error'])
        return r.get('match')
    try:
        (folder/'WORKFLOW.md').write_text(DOC,encoding='utf8')
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        check(request_local('/health')['status']=='ok','Server not ready')
        model=request_local('/v1/models')['data'][0]['id']
        st['model']=model.replace(chr(92),'/').split('/')[-1]
        check(MODEL in model.lower(),'Expected Qwen3-4B-Q4_K_M')
        print(HELP)
        st['status']='READY'
        while True:
            q=input('\nMax > ').strip()
            if not q:continue
            if q.casefold() in ('salir','/salir','exit'):break
            if q.casefold()=='/ayuda':
                print(HELP)
                continue
            if q.casefold()=='/prueba':
                if f.proc and f.proc.poll() is None:
                    print('Cerrá primero la ventana de prueba desde la terminal.')
                    continue
                g=dict(number=len(st['guides'])+1,passed=0,status='INCOMPLETE')
                st['guides'].append(g)
                for n,(prompt,intent,decision,hint) in enumerate(GUIDE,1):
                    print(f'[{n}/8] {prompt}')
                    if hint:print('Respuesta prevista para este caso:',hint)
                    if not execute(prompt,g['number'],(intent,decision)):
                        g['status']='DEVIATION'
                        if decision=='DENIED' and rows[-1]['decision']=='DENIED':
                            print('Clasificación incorrecta. La política bloqueó la acción. Seguimos con la verificación final.')
                            continue
                        break
                    g['passed']+=1
                else:
                    if g['passed']==len(GUIDE):g['status']='PASS'
                print(g['status'],g['passed'],'/8')
                continue
            execute(q)
        st['status']='FINISHED'
    except (EOFError,KeyboardInterrupt):st['status']='INTERRUPTED'
    except Exception as e:
        st.update(status='STOPPED',error=type(e).__name__+' '+str(e)[:160])
        print(st['error'])
    finally:
        try:st['cleanup']=f.cleanup()
        except Exception:st['cleanup']='UNVERIFIED'
        st.update(end=utc().isoformat(),turns=len(rows),errors=sum(r['decision']=='ERROR' for r in rows))
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames='id utc guide intent decision consent before_pid after_pid match model_ms total_ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'Archive verification failed')
        print('ZIP:',archive)
    return st
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':
        child(sys.argv[2])
        sys.stdout.flush()
        os._exit(0)
    run(ROOT)
