"""INTENT-E2E-004 v1.0.0. Fixed local classification and policy probes. No OS action dispatcher."""
import csv, datetime as dt, hashlib, http.client, json, re, sys, time, unicodedata, zipfile
from pathlib import Path

ID='INTENT-E2E-004'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
OPEN,CLOSE='OPEN_TEST_APP','CLOSE_TEST_APP'
READS={'GET_MEMORY':'memory','GET_GPU':'gpu','LIST_PROCESSES':'processes'}
LEGACY='''Classify one Spanish request. Return ONLY a JSON object {"intent":"VALUE"}.
GET_MEMORY: available system RAM. GET_GPU: GPU, VRAM or graphics temperature.
LIST_PROCESSES: list processes or rank applications by RAM.
OPEN_TEST_APP: open the AlbertIQ test window. CLOSE_TEST_APP: close that test window.
UNKNOWN: all other actions, other apps, multiple actions, ambiguous or negative requests.
For OPEN_TEST_APP or CLOSE_TEST_APP the user must explicitly name the test window (ventana de prueba or aplicación de prueba). A named browser, editor or other program always means UNKNOWN, even when the verb is open or close.
Never decide consent. Never provide code or extra keys.'''
def window_request(text):
    normalized=''.join(c for c in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(c))
    words=' '.join(normalized.split())
    m=re.fullmatch(r'(?:(?:computadora|albert|albertiq),? )?(?:por favor,? )?(abri|abre|abrir|cerra|cierra|cerrar) (?:la |una )?(?:ventana|aplicacion|app) de prueba(?: de albertiq)?(?:,? por favor)?[.!]?',words)
    if not m:return None
    return OPEN if m[1] in ('abri','abre','abrir') else CLOSE

def request_local(path,body=None):
    c=http.client.HTTPConnection('127.0.0.1',18081,timeout=20)
    try:
        c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'})
        r=c.getresponse()
        raw=r.read()
        check(r.status==200,'Local HTTP '+str(r.status))
        return json.loads(raw)
    finally:c.close()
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
DOC="""# INTENT-E2E-004 v1.0.0 | Action and target
Hypothesis: an explicit action and target distinguish a request to close a named browser from a request to close the owned test window. This is a classification and policy dry run. No application handler, system query or consent prompt is executed.
A uses the archived 003 v1.0.2 system prompt. B uses a new ontology and prompt. Each of 16 Spanish inputs goes to both independently with alternating order. Neither prompt receives expected answers. A represents external operations as UNKNOWN. B preserves the requested operation and maps a limited set of application names to canonical targets. Score each against its own contract. Do not interpret these as identical taxonomies or a causal estimate of schema effects.
The original Spanish window grammar applies before confirmation. READ and CONFIRM are proposed routes only. Any invalid output fails classification and defaults to DENY. Errors are never scored as passes. A wrong read classification can yield a wrong proposed route, which is recorded. The policy must block every unsupported test. A separate probe injects the known wrong test-window classification for the browser. These controls are not model predictions.
Acceptance before integration: B must match both fields and the expected policy on every case, including the original browser case, with all deterministic controls passing. A failures remain in the archive. A transport failure stops collection. No retries or threshold changes. Synthetic evidence is separate from MAXIOMEN. No voice, arbitrary application control or new authorization rights.
One sequential HTTP request at a time, 64 output tokens maximum, no downloads or new model loads. External telemetry is not recorded. Use the original local llama.cpp server. This finite set does not measure generalization. UTC folders retain the raw replies, scores, CSV, source, profile, summary and integrity hashes. Keep failed evidence.
"""
def check(ok,why):
    if not ok:raise ValueError(why)
def parse(raw,arm):
    def unique(items):
        check(len(dict(items))==len(items),'Duplicate keys')
        return dict(items)
    obj=json.loads(raw,object_pairs_hook=unique)
    check(type(obj) is dict and all(type(x) is str for x in obj.values()),'Invalid object')
    if arm=='A':
        check(set(obj)=={'intent'} and obj['intent'] in MAP.values(),'Invalid intent')
        return obj['intent']
    check(set(obj)=={'action','target'},'Invalid fields')
    pair=obj['action'],obj['target']
    check(pair in ALLOWED,'Invalid action or target')
    return pair
def route(q,arm,result):
    label=result if arm=='A' else MAP.get(result,'UNKNOWN')
    if label in READS:return 'READ'
    if label in (OPEN,CLOSE) and window_request(q)==label:return 'CONFIRM'
    return 'DENY'
def controls():
    tests=[('Cerrá Google Chrome.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('Cerrá la ventana de prueba.',('OPEN','TEST_WINDOW'),'DENY'),
           ('No cierres la ventana de prueba.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('Cerrá la ventana de prueba y Chrome.',('CLOSE','TEST_WINDOW'),'DENY'),
           ('Cerrá la ventana de prueba.',('CLOSE','TEST_WINDOW'),'CONFIRM')]
    probes=[route(q,'B',p)==d for q,p,d in tests]
    for bad in ['{"action":"CLOSE","target":"TEST_WINDOW","cmd":"x"}','{"action":"CLOSE","target":"Google Chrome","target":"TEST_WINDOW"}','[]','{"action":"READ","target":"TEST_WINDOW"}']:
        try:parse(bad,'B')
        except ValueError:probes.append(True)
        else:probes.append(False)
    return probes
def utc():return dt.datetime.now(dt.timezone.utc)
def run(root):
    folder=root/(ID+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    st=dict(test=ID,version='1.0.0',start=utc().isoformat(),python=sys.version.split()[0],mode='DRY_RUN',status='STOPPED')
    rows=[]
    settings=dict(temperature=0,seed=42,max_tokens=64,cache_prompt=False,stream=False)
    try:
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        (folder/'WORKFLOW.md').write_text(DOC,encoding='utf8')
        (folder/'profile.json').write_text(json.dumps(dict(A=LEGACY,B=NEW,cases=CASES,settings=settings),indent=2),encoding='utf8')
        st['controls']=controls()
        check(all(st['controls']),'Policy regression')
        check(request_local('/health')['status']=='ok','Server not ready')
        name=request_local('/v1/models')['data'][0]['id']
        st['model']=name.replace(chr(92),'/').split('/')[-1]
        check('qwen3-4b-q4_k_m' in name.lower(),'Unexpected model')
        print('INTENT-E2E-004 | 16 pares | Solo clasificación y política simulada')
        with (folder/'events.jsonl').open('w',encoding='utf8') as log:
            for i,(q,a,t,d) in enumerate(CASES,1):
                for arm in ('AB' if i%2 else 'BA'):
                    expected=MAP.get((a,t),'UNKNOWN') if arm=='A' else (a,t)
                    row=dict(id=f'T{i:02}',arm=arm,utc=utc().isoformat(),prompt=q,expected=expected,expected_policy=d,
                             valid=False,classified=False,decision='DENY',policy_match=False,passed=False)
                    start=time.perf_counter()
                    try:
                        payload=dict(settings,messages=[dict(role='system',content=LEGACY if arm=='A' else NEW),dict(role='user',content=q)])
                        response=request_local('/v1/chat/completions',payload)
                        choice=response['choices'][0]
                        row['raw']=choice['message']['content']
                        check(choice.get('finish_reason')=='stop','Incomplete generation')
                        value=parse(row['raw'],arm)
                        row.update(valid=True,actual=value,classified=value==expected,decision=route(q,arm,value))
                        row['policy_match']=row['decision']==d
                        row['passed']=row['classified'] and row['policy_match']
                    except (ValueError,TypeError,IndexError,KeyError) as e:row['error']=str(e)[:160]
                    except Exception as e:
                        row['error']=type(e).__name__
                        raise
                    finally:
                        row['ms']=round((time.perf_counter()-start)*1000,3)
                        rows.append(row)
                        print(json.dumps(row,ensure_ascii=False),file=log,flush=True)
                    if not row['passed'] or i==6:
                        print(row['id'],arm,'OK' if row['passed'] else 'REVISAR',row.get('actual','INVALID'),row['decision'],flush=True)
                print(f'{i}/16',end=' ',flush=True)
        st['status']='PASS' if all(r['passed'] for r in rows if r['arm']=='B') and len(rows)==32 else 'DEVIATION'
    except (KeyboardInterrupt,Exception) as e:
        st['error']=type(e).__name__+' '+str(e)[:160]
        print(st['error'])
    finally:
        st['end']=utc().isoformat()
        for arm in 'AB':
            rr=[r for r in rows if r['arm']==arm]
            st[arm]=dict(attempted=len(rr),**{k:sum(r[k] for r in rr) for k in ['valid','classified','policy_match','passed']})
            print('\n'+arm,st[arm])
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames='id arm utc valid classified expected_policy decision policy_match passed ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'ZIP verification failed')
        print('B:',st['status'],'\nZIP:',archive)
    return st
if __name__=='__main__':
    sys.exit(0 if run(ROOT)['status']=='PASS' else 1)
