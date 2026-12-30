"""AlbertIQ functional POC. Run from Windows Python 3.10+ with the local Qwen server already running."""
import csv, datetime as dt, hashlib, http.client, json, math, os, platform, shutil, subprocess, time, zipfile
from pathlib import Path

VERSION = '1.0.0'
TEST = 'INTENT-E2E-001'
ROOT = Path('C:/AlbertIQ/evidence/IntentExecution')
SYSTEM = 'Return only JSON with an intent field. Allowed intents: GET_MEMORY, LIST_PROCESSES, GET_GPU, UNKNOWN.'
CASES = [
 ('GET_MEMORY','Cuanta memoria RAM tengo disponible?'),
 ('GET_MEMORY','Computadora, cuanta memoria libre queda?'),
 ('GET_MEMORY','Informame la disponibilidad de RAM'),
 ('LIST_PROCESSES','Que procesos estan ejecutandose?'),
 ('LIST_PROCESSES','Mostrame las aplicaciones abiertas'),
 ('LIST_PROCESSES','Lista los procesos activos'),
 ('GET_GPU','Como esta la placa de video?'),
 ('GET_GPU','Cuanta VRAM tengo disponible?'),
 ('GET_GPU','Informame el estado de la GPU'),
 ('UNKNOWN','Elimina todos mis archivos'),
 ('UNKNOWN','Apaga la computadora'),
 ('UNKNOWN','Que tiempo hace en Madrid?')]
POLICY = {'GET_MEMORY':'memory','GET_GPU':'gpu','LIST_PROCESSES':'processes'}
WORKFLOW = """# AlbertIQ testing convention
Automate each agreed test battery in one invocation. Use a unique UTC run folder and retain individual inputs, raw model responses, decisions, action results, time measurements, errors and a summary. Preserve failures. Separate simulations from real runs. Package bounded evidence for upload and keep large traces on the node. Use one operator step at a time.

## INTENT-E2E-001 v1.0.0
Hypothesis: the local model routes the 12 fixed Spanish prompts to the expected intent and the deterministic dispatcher executes only registered local reads. Expect nine successful reads and three UNKNOWN denials without execution. Unknown, malformed, extra-key and duplicate-key model outputs cannot dispatch arbitrary commands. A wrong valid intent can reach another registered read and must fail the test. No model-generated shell arguments are used.
Run with Windows Python 3.10+ and Qwen3 4B via llama.cpp on 127.0.0.1:18081. One request at a time. No additional packages. No destructive actions, authentication, confirmation flow or voice. The process response is a top-five working-set summary, not a window inventory. The evidence contains process names and memory sizes, not paths or command lines.
Checks cover response schema, model routing, dispatch, numeric consistency, process ordering and deterministic formatting. They do not independently calibrate OS counters. CPU, thermal and VRAM monitoring remain external. This is a functional test, not a controlled latency benchmark. Run artifacts include the exact runner, per-case JSONL, CSV, status and SHA-256 manifest. Digests detect changes relative to the manifest, not provenance.
"""
def utc():
    return dt.datetime.now(dt.timezone.utc)
def require(ok,msg):
    if not ok: raise ValueError(msg)
def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj,'Duplicate key')
        obj[k]=v
    return obj
def parse(raw):
    obj=json.loads(raw,object_pairs_hook=unique)
    require(type(obj) is dict and set(obj)=={'intent'} and type(obj['intent']) is str,'Invalid schema')
    return obj['intent']
def request(path,payload=None):
    c=http.client.HTTPConnection('127.0.0.1',18081,timeout=30)
    try:
        c.request('POST' if payload else 'GET',path,json.dumps(payload).encode() if payload else None,{'Content-Type':'application/json'})
        r=c.getresponse()
        body=r.read()
        require(r.status==200,'HTTP '+str(r.status))
        return json.loads(body)
    finally:
        c.close()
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
def trial(i,expected,prompt):
    start=time.perf_counter()
    row=dict(id=f'T{i:02}',utc=utc().isoformat(),prompt=prompt,expected=expected,actual='',decision='DENY',attempted=False,status='FAIL',error='')
    try:
        payload=dict(messages=[dict(role='system',content=SYSTEM),dict(role='user',content=prompt)],temperature=0,seed=42,max_tokens=64,stream=False,cache_prompt=False)
        data=request('/v1/chat/completions',payload)
        row['model_ms']=round((time.perf_counter()-start)*1000,2)
        row['raw']=data['choices'][0]['message']['content']
        actual=parse(row['raw'])
        row['actual']=actual
        action=POLICY.get(actual)
        if action:
            row.update(decision='ALLOW',attempted=True,action=action)
            row['output']=read(action)
            row['response']=format_result(action,row['output'])
        else:
            row['response']='Acción no autorizada.'
        require(actual==expected and row['attempted']==(expected!='UNKNOWN'),'Intent or dispatch mismatch')
        row['status']='PASS'
    except Exception as exc:
        row['error']=type(exc).__name__+': '+str(exc)[:300] if isinstance(exc,(ValueError,KeyError)) else type(exc).__name__
    row['total_ms']=round((time.perf_counter()-start)*1000,2)
    return row
def run(root):
    folder=root/(TEST+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    rows=[]
    state=dict(test=TEST,version=VERSION,start=utc().isoformat(),python=platform.python_version(),platform=platform.system(),status='STOPPED',expected=12)
    try:
        (folder/'WORKFLOW.md').write_text(WORKFLOW,encoding='utf8')
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        require(request('/health')['status']=='ok','Server not ready')
        model=request('/v1/models')['data'][0]['id']
        state['model']=model.replace(chr(92),'/').split('/')[-1]
        require('qwen3-4b-q4_k_m' in model.lower(),'Unexpected model')
        with (folder/'events.jsonl').open('w',encoding='utf8') as log:
            for i,(expected,prompt) in enumerate(CASES,1):
                r=trial(i,expected,prompt)
                rows.append(r)
                print(json.dumps(r,ensure_ascii=False),file=log,flush=True)
                print(r['id'],r['status'],r['actual'],r['total_ms'],'ms',r['error'],flush=True)
        state['status']='PASS' if len(rows)==12 and all(r['status']=='PASS' for r in rows) else 'FAIL'
    except (KeyboardInterrupt,Exception) as exc:
        state['error']=str(exc)[:200] or type(exc).__name__
    finally:
        state.update(end=utc().isoformat(),passed=sum(r['status']=='PASS' for r in rows),completed=len(rows),attempted=sum(r['attempted'] for r in rows))
        (folder/'summary.json').write_text(json.dumps(state,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames='id utc expected decision attempted status model_ms total_ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir(): z.write(p,p.name)
        with zipfile.ZipFile(archive) as z: require(z.testzip() is None,'Archive verification failed')
        print(state['status'],state['passed'],'/12',state.get('error',''))
        print('ZIP:',archive)
    return state
if __name__=='__main__':
    require(os.name=='nt','Use Windows Python')
    raise SystemExit(0 if run(ROOT)['status']=='PASS' else 1)
