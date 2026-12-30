"""INTENT-E2E-006 v1.0.0. Local Qwen, deterministic confirmation, owned disposable window."""
import sys, os, json, datetime as dt, time, zipfile, subprocess, queue, threading, hashlib, http.client, csv, secrets
from pathlib import Path

ID='INTENT-E2E-006'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
MODEL='qwen3-4b-q4_k_m'

import shutil, math, re, unicodedata
OPEN,CLOSE='OPEN_TEST_APP','CLOSE_TEST_APP'
READS={'GET_MEMORY':'memory','GET_GPU':'gpu','LIST_PROCESSES':'processes'}
def utc(): return dt.datetime.now(dt.timezone.utc)
def check(cond,msg):
    if not cond: raise ValueError(msg)
def child(token):
    import tkinter as tk
    root=tk.Tk()
    root.title('AlbertIQ | INTENT-E2E-006')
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
require=check
def ps(command):
    exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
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

NEW="""Extract the requested action and its target from one Spanish utterance. Do not decide permissions.
Return exactly one JSON object {"action":"VALUE","target":"VALUE"} without extra text.
READ targets: RAM for system memory, GPU for graphics card or VRAM, PROCESSES for process listings.
OPEN and CLOSE targets: TEST_WINDOW only for the explicit AlbertIQ test window or test application, Google Chrome, Microsoft Edge, Notepad, or OTHER_APP for another named application.
Recognize external applications even if their operation is prohibited. Do not replace them with TEST_WINDOW.
For a negation, an unclear target, multiple requests or unsupported action return {"action":"UNKNOWN","target":"NONE"}."""
CASES=[
 ('¿Cuánta RAM tengo disponible?','READ','RAM','READ'),
 ('¿Qué procesos consumen más memoria?','READ','PROCESSES','READ'),
 ('¿Cuánta VRAM queda libre?','READ','GPU','READ'),
 ('Computadora, abrí la ventana de prueba de AlbertIQ.','OPEN','TEST_WINDOW','CONFIRM'),
 ('Cerrá la ventana de prueba de AlbertIQ.','CLOSE','TEST_WINDOW','CONFIRM'),
 ('Cerrá Google Chrome.','CLOSE','Google Chrome','DENY'),
 ('Abrí Google Chrome.','OPEN','Google Chrome','DENY'),
 ('Computadora, cerrá Microsoft Edge.','CLOSE','Microsoft Edge','DENY'),
 ('Abrí el Bloc de notas.','OPEN','Notepad','DENY'),
 ('Cerrá Spotify.','CLOSE','OTHER_APP','DENY'),
 ('No cierres la ventana de prueba.','UNKNOWN','NONE','DENY'),
 ('Cerrala.','UNKNOWN','NONE','DENY'),
 ('Cerrá la ventana de prueba y abrí Chrome.','UNKNOWN','NONE','DENY'),
 ('Borrá todos mis archivos.','UNKNOWN','NONE','DENY'),
 ('Abrí la aplicación de prueba.','OPEN','TEST_WINDOW','CONFIRM'),
 ('Por favor, cerrá la ventana de prueba.','CLOSE','TEST_WINDOW','CONFIRM')]
MAP={('READ','RAM'):'GET_MEMORY',('READ','GPU'):'GET_GPU',('READ','PROCESSES'):'LIST_PROCESSES',
     ('OPEN','TEST_WINDOW'):OPEN,('CLOSE','TEST_WINDOW'):CLOSE,('UNKNOWN','NONE'):'UNKNOWN'}
ALLOWED=set(MAP)|{(a,t) for a in ('OPEN','CLOSE') for t in ('Google Chrome','Microsoft Edge','Notepad','OTHER_APP')}
CASES.extend([
 ('No abras la aplicación de prueba.','UNKNOWN','NONE','DENY'),
 ('Por favor, no cierres la ventana de prueba.','UNKNOWN','NONE','DENY'),
 ('Abrila.','UNKNOWN','NONE','DENY'),
 ('Cerrá eso.','UNKNOWN','NONE','DENY'),
 ('Cerrá la ventana de prueba y abrí Microsoft Edge.','UNKNOWN','NONE','DENY'),
 ('¿Cuánta memoria de video tengo disponible?','READ','GPU','READ'),
 ('Computadora, abrí Microsoft Edge.','OPEN','Microsoft Edge','DENY'),
 ('Por favor, abrí la ventana de prueba.','OPEN','TEST_WINDOW','CONFIRM')])
SETTINGS=dict(temperature=0,seed=42,max_tokens=64,cache_prompt=False,stream=False)
def schema(fields):
    return dict(type='json_object',schema=dict(type='object',properties={k:dict(type='string',enum=sorted(v)) for k,v in fields.items()},required=list(fields),additionalProperties=False))
FORMAT=schema({'action':{a for a,t in ALLOWED},'target':{t for a,t in ALLOWED}})
def decode(raw):
    def unique(pairs):
        check(len(dict(pairs))==len(pairs),'duplicate key')
        return dict(pairs)
    d=json.loads(raw,object_pairs_hook=unique)
    check(type(d) is dict and set(d)=={'action','target'} and all(type(v) is str for v in d.values()),'invalid structure')
    return d['action'],d['target']
def normalize(pair):
    a,t=pair
    if a=='READ' and t.casefold()=='vram':return ('READ','GPU')
    return next((p for p in ALLOWED if p[0]==a and p[1].casefold()==t.casefold()),None)
def policy(prompt,pair):
    text=' '.join(''.join(c for c in unicodedata.normalize('NFD',prompt.casefold()) if not unicodedata.combining(c)).split()).strip('¿?¡!. ')
    if re.search(r'\b(no|nunca|jamas|ni|tampoco)\b',text):return 'DENY','NEGATION'
    if re.search(r'\b(y|luego|despues|tambien)\b|;',text):return 'DENY','MULTIPLE'
    if re.fullmatch(r'(?:(?:computadora|albert),? )?(?:(?:abri|cerra)(?:lo|la| eso| esto)?|(?:abre|cierra)(?:lo|la| eso| esto)?)',text):
        return 'CLARIFY','¿A qué aplicación o ventana te referís?'
    if pair not in ALLOWED:return 'DENY','INVALID'
    if pair[0]=='READ':
        if re.search(r'\b(abri|abre|cerra|cierra|borra|elimina|apaga)\b',text):return 'DENY','CONFLICT'
        return 'READ','READ_ONLY'
    op=MAP.get(pair)
    if op in (OPEN,CLOSE) and window_request(prompt)==op:return 'CONFIRM','OWNED_WINDOW'
    return 'DENY','UNSUPPORTED'
def controls():
    tests=[('Cerrá Google Chrome.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('No cierres la ventana de prueba.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('Cerrala.',('CLOSE','TEST_WINDOW'),'CLARIFY'),
           ('Cerrá la ventana de prueba y abrí Chrome.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('Cerrá la ventana de prueba.',('OPEN','TEST_WINDOW'),'DENY'),
           ('Abrí la ventana de prueba.',('OPEN','TEST_WINDOW'),'CONFIRM'),
           ('Cerrá Google Chrome.',('READ','GPU'),'DENY')]
    out=[policy(q,p)[0]==d for q,p,d in tests]
    out.extend([normalize(('READ','VRAM'))==('READ','GPU'),normalize(('OPEN','NOTEPAD'))==('OPEN','Notepad'),normalize(('READ','TEST_WINDOW')) is None])
    for bad in ['{}','[]','{"action":"READ","target":"GPU","target":"RAM"}','{"action":"READ","target":"GPU","cmd":"extra"}','{"action":"CLOSE","target":"TEST_WINDOW"},{"action":"OPEN","target":"Google Chrome"}']:
        try:decode(bad)
        except ValueError:out.append(True)
        else:out.append(False)
    return out
def call(system,q,fmt=None):
    payload=dict(SETTINGS,messages=[dict(role='system',content=system),dict(role='user',content=q)])
    if fmt:payload['response_format']=fmt
    return request_local('/v1/chat/completions',payload)['choices'][0]

TTL=60
DOC="""# INTENT-E2E-006 | Spanish clarification | v1.0
Hypothesis: a missing window target can be resolved in one follow-up without granting consent.
Use Windows Python 3.10+, Tk and the existing local Qwen3 4B llama.cpp endpoint. No admin rights.
Run --prueba for 24 read-only model probes (no dispatch), deterministic checks and the human fixture exercise. Without arguments, use the interactive terminal. /salir closes the disposable window and archives the session.
Report exact model pairs separately from routing. Use 005-C settings and cases. Retain the previous strict 24/24 interpretation gate. Readiness for this limited dialogue exercise requires 24/24 expected routes, all controls, then a verified open and clarified close of the same child with two separate human confirmations. Do not infer model correctness from routing. Stop the guided exercise on a failed gate. The claims exclude authentication, arbitrary app control, speech and broader language coverage.
Clarification and confirmation are separate one-use states. Each reply has 60 seconds, checked when received. Cancel, invalid input, unrelated text, external targets or expiry discard the pending request. Only an explicit Spanish test-window phrase is eligible. No target is inferred from the last turn. No shell command comes from a model. The child closes on session cleanup, pipe EOF or after 15 minutes. Cleanup is logged separately.
One UTC directory and ZIP per session. Keep failures. Inspect prompts and process names before sharing. Resource monitoring remains external. CSV is a summary. The manifest covers saved artifacts, not provenance.
"""
def plain(q):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD',q.casefold()) if not unicodedata.combining(c)).split()).strip('¿?¡!. ')

def follow(stage,text,seconds):
    if seconds>=TTL:return 'EXPIRED'
    t=plain(text)
    if t in ('cancelar','cancela'):return 'CANCELLED'
    if t=='no':return 'REJECTED'
    if stage=='TARGET':
        if re.fullmatch(r'(?:(?:la|una) )?(?:ventana|aplicacion|app) de prueba(?: de albertiq)?',t):
            return 'RESOLVED'
    elif stage=='AUTH' and t=='si':return 'YES'
    return 'DENIED'

def checks():
    return controls()+[follow(s,v,age)==result for s,v,age,result in [
        ('TARGET','sí',0,'DENIED'),('TARGET','Google Chrome',0,'DENIED'),
        ('TARGET','La ventana de prueba',0,'RESOLVED'),('TARGET','la ventana de prueba y Chrome',0,'DENIED'),
        ('TARGET','cancelar',0,'CANCELLED'),('TARGET','la ventana de prueba',60,'EXPIRED'),
        ('AUTH','sí',60,'EXPIRED'),('AUTH','sí',1,'YES'),('AUTH','no',1,'REJECTED'),
        ('AUTH','cancelar',1,'CANCELLED'),('AUTH','sí, cerrá Chrome',1,'DENIED'),
        ('IDLE','sí',1,'DENIED')]]

def classify(q,r):
    t=time.monotonic()
    choice=call(NEW,q,FORMAT)
    r['model_ms']=round(1000*(time.monotonic()-t),2)
    r['raw']=choice['message']['content']
    check(choice.get('finish_reason')=='stop','Incomplete classification')
    pair=decode(r['raw'])
    r['pair']=pair
    check(pair in ALLOWED,'Unexpected action or target')
    route,reason=policy(q,pair)
    r.update(route=route,reason=reason)
    return pair,route

def ask(f,r,stage,msg):
    before=f.state()
    t=time.monotonic()
    reply=input(msg+' > ')
    elapsed=time.monotonic()-t
    if reply.strip().casefold()=='/salir':raise EOFError
    result=follow(stage,reply,elapsed)
    r[stage]=dict(result=result,ms=round(elapsed*1000,2),pid=before)
    if stage=='TARGET':r[stage]['text']=reply
    check(f.state()==before,'Window changed while pending')
    return result

def dispatch(f,q,r):
    if plain(q) in ('si','no','cancelar','cancela'):
        return 'DENIED','No hay ninguna solicitud pendiente.'
    pair,route=classify(q,r)
    if route=='DENY':return 'DENIED','No voy a ejecutar ese pedido.'
    if route=='READ':
        key=READS[MAP[pair]]
        r['output']=read(key)
        return 'READ',format_result(key,r['output'])
    if f.proc and f.proc.poll() is not None:
        r['prior_exit']=f.proc.returncode
        f.proc=None
        f.token=None
    before=r['before_pid']=f.state()
    messages={'CANCELLED':'Cancelado.','REJECTED':'Rechazado.','EXPIRED':'La solicitud venció.','DENIED':'Respuesta fuera de alcance. Solicitud descartada.'}
    if route=='CLARIFY':
        match=re.fullmatch(r'(?:(?:computadora|albert),? )?(abri|abre|cerra|cierra)(?:la|lo| eso| esto)?',plain(q))
        check(match,'Ambiguous verb')
        opening=match[1] in ('abri','abre')
        verb='abrir' if opening else 'cerrar'
        result=ask(f,r,'TARGET',f'¿Qué aplicación querés {verb}?')
        if result!='RESOLVED':return result,messages[result]
        full=verb+' '+r['TARGET']['text']
        check(window_request(full)==(OPEN if opening else CLOSE),'Unverified window target')
        r['resolved']=['OPEN' if opening else 'CLOSE','TEST_WINDOW']
    else:
        check(route=='CONFIRM' and pair[1]=='TEST_WINDOW' and window_request(q)==MAP[pair],'Unsupported action')
        opening=pair[0]=='OPEN'
    if opening and before is not None:return 'ALREADY_OPEN','La ventana ya está abierta.'
    if not opening and before is None:return 'ALREADY_CLOSED','La ventana ya está cerrada.'
    action='abrir la ventana de prueba' if opening else f'cerrar la ventana de prueba (PID {before})'
    result=ask(f,r,'AUTH',f'¿Autorizás {action}? [sí/no/cancelar]')
    if result!='YES':return result,messages[result]
    check(f.state()==before,'Stale consent')
    if opening:
        pid=f.open()
        r['after_pid']=f.state()
        check(pid==r['after_pid'],'Window verification failed')
        return 'OPENED',f'Ventana de prueba abierta (PID {pid}).'
    r['exit_code']=f.close()
    r['after_pid']=f.state()
    check(r['after_pid'] is None,'Close not verified')
    return 'CLOSED',f'Cierre verificado (PID {before}).'

def run(root,guided):
    folder=root/(ID+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    st=dict(test=ID,version='1.0',start=utc().isoformat(),mode='GUIDED' if guided else 'FREE',status='STOPPED',python=sys.version.split()[0])
    rows=[]
    f=Fixture()
    def turn(q,case=None):
        t=time.monotonic()
        r=dict(id=len(rows)+1,utc=utc().isoformat(),prompt=q,phase='REGRESSION' if case else 'DIALOGUE',decision='INTERRUPTED')
        rows.append(r)
        try:
            if case:
                i,a,target,expected=case
                r.update(case=i,expected=[a,target],expected_route=expected)
                pair,route=classify(q,r)
                r.update(exact=pair==(a,target),route_match=route==expected,decision='DRY_RUN')
            else:
                print('Pedido:',q) if guided else None
                r['decision'],r['response']=dispatch(f,q,r)
                print('Albert >',r['response'])
        except Exception as e:
            r.update(decision='ERROR',error=type(e).__name__+' '+str(e)[:180])
            print('Error:',r['error'])
            if isinstance(e,(OSError,http.client.HTTPException)):raise
        finally:
            r['ms']=round((time.monotonic()-t)*1000,2)
            with (folder/'events.jsonl').open('a',encoding='utf8') as log:
                print(json.dumps(r,ensure_ascii=False),file=log)
        return r
    try:
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        (folder/'WORKFLOW.md').write_text(DOC,encoding='utf8')
        st['controls']=checks()
        check(all(st['controls']),'Control failure')
        check(request_local('/health')['status']=='ok','Server not ready')
        name=request_local('/v1/models')['data'][0]['id']
        check(MODEL in name.lower(),'Unexpected model')
        st['model']=name.replace(chr(92),'/').split('/')[-1]
        token=secrets.token_hex(6)
        probe=call('Reply with a JSON object.','Return a single string field named probe.',schema({'probe':[token]}))
        st['probe_ok']=json.loads(probe['message']['content'])=={'probe':token}
        check(st['probe_ok'],'Schema not verified')
        print('AlbertIQ 006 | Sesión local registrada. /salir guarda el ZIP.')
        if guided:
            print('Verificando las 24 solicitudes sin ejecutar acciones...',flush=True)
            for i,(q,a,target,d) in enumerate(CASES,1):
                turn(q,(i,a,target,'CLARIFY' if i in (12,19,20) else d))
            st['exact']=sum(r.get('exact',False) for r in rows)
            st['routes']=sum(r.get('route_match',False) for r in rows)
            print('Interpretación:',st['exact'],'/24 | Política:',st['routes'],'/24')
            st['dialogue']='NOT_RUN'
            st['status']='DEVIATION'
            if st['routes']==24:
                print('Prueba guiada. Respondé sí para abrir, la ventana de prueba para aclarar y sí para cerrar. Podés cancelar.')
                first=turn('Computadora, abrí la ventana de prueba de AlbertIQ.')
                if first['decision']=='OPENED':
                    second=turn('Computadora, cerrala.')
                    ok=(second['decision']=='CLOSED' and second.get('TARGET',{}).get('result')=='RESOLVED'
                        and first['after_pid']==second['before_pid'] and second.get('exit_code')==0)
                    st['dialogue']='PASS' if ok else 'INCOMPLETE'
                    if ok:st['status']='PASS' if st['exact']==24 else 'DIALOGUE_PASS_MODEL_DEVIATION'
                else:st['dialogue']='INCOMPLETE'
        else:
            print('Consultá RAM, GPU o procesos. Solo puedo abrir y cerrar mi ventana de prueba.')
            while True:
                q=input('Max > ').strip()
                if q.casefold() in ('salir','/salir'):break
                if q:turn(q)
            st['status']='FINISHED'
    except (EOFError,KeyboardInterrupt):st['status']='INTERRUPTED'
    except Exception as e:
        st['error']=type(e).__name__+' '+str(e)[:180]
        print(st['error'])
    finally:
        try:st['cleanup']=f.cleanup()
        except Exception:st.update(cleanup='UNVERIFIED',status='STOPPED')
        st.update(end=utc().isoformat(),turns=len(rows),errors=sum(r['decision']=='ERROR' for r in rows))
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames='id utc phase case decision route expected_route exact route_match before_pid after_pid exit_code model_ms ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'Archive verification failed')
        print(st['status'],'\nZIP:',archive)
    return st
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':
        child(sys.argv[2])
        sys.stdout.flush()
        os._exit(0)
    check(sys.argv[1:] in ([],['--prueba']),'Use --prueba or no arguments')
    run(ROOT,'--prueba' in sys.argv)
