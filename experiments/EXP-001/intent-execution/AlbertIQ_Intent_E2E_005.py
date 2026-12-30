"""INTENT-E2E-005 v1.0.0. Fixed local classification and policy probes. No OS action dispatcher."""
import secrets, csv, datetime as dt, hashlib, http.client, json, re, sys, time, unicodedata, zipfile
from pathlib import Path

ID='INTENT-E2E-005'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
OPEN,CLOSE='OPEN_TEST_APP','CLOSE_TEST_APP'
READS={'GET_MEMORY':'memory','GET_GPU':'gpu','LIST_PROCESSES':'processes'}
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
        if r.status!=200:raise RuntimeError('Local HTTP '+str(r.status)+' '+raw[:240].decode('utf8','replace'))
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
DOC="""# INTENT-E2E-005 | Contract and policy dry run
Question: does constrained output reduce malformed responses without degrading interpretation? Compare the original 004-B prompt (B) against that same prompt with llama.cpp response_format and string enums (C). Identical generation settings. One probe then 48 sequential calls. The probe requires a server-supplied schema token absent from the messages. If it fails, stop without silent fallback. It is a behavioral check, not a proof of internal implementation.
First 16 cases preserve the original prompts, expected action/target pairs and legacy decisions. Report eight additional probes separately. Alternate B/C order. A single sample per arm per input cannot establish generalization or latency stability. No tools or application operations run.
Strict score requires exact canonical action and target. Normalization only maps READ/VRAM to READ/GPU and matches known target names without case sensitivity. No parsing repair. Original response, normalized score and policy decision are separate. The Spanish policy probes use limited lexical rules for negation, multiple operations and missing referents. CLARIFY only generates a question. No follow-up execution or persistent context. T12 keeps its UNKNOWN/NONE label and original DENY reference. The candidate routing expectation is CLARIFY. Never reinterpret a route match as a correct model prediction.
Acceptance for C requires all 24 exact pairs, all 24 candidate routes, no invalid outputs, and all deterministic controls. Keep deviations. Neither a correct denial nor alias recovery erases a raw mismatch. Actions remain disabled. Review failures before integration.
Local Windows Python 3.10+, existing Qwen3-4B-Q4_K_M localhost:18081. No dependencies or model loads. A transport failure stops collection. Resource monitoring remains external. Keep UTC logs and manifests for all attempts. No changes to the prior runner.
"""
def check(ok,msg):
    if not ok: raise ValueError(msg)
def utc():return dt.datetime.now(dt.timezone.utc)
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
def score(row):
    pair=decode(row['raw'])
    canonical=normalize(pair)
    row['actual']=pair
    row['canonical']=canonical
    row['valid']=pair in ALLOWED
    row['exact']=pair==row['expected']
    row['normalized_match']=canonical==row['expected']
    if not canonical:return
    row['decision'],row['reason']=policy(row['prompt'],canonical)
    row['route_match']=row['decision']==row['expected_route']
    row['passed']=row['exact'] and row['route_match']
def run(root):
    folder=root/(ID+'-'+utc().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    rows=[]
    st=dict(test=ID,version='1.0.0',start=utc().isoformat(),python=sys.version.split()[0],mode='DRY_RUN',status='STOPPED')
    try:
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        (folder/'WORKFLOW.md').write_text(DOC,encoding='utf8')
        (folder/'profile.json').write_text(json.dumps(dict(system=NEW,B=None,C=FORMAT,cases=CASES,settings=SETTINGS,clarify_cases=[12,19,20]),indent=2),encoding='utf8')
        st['controls']=controls()
        check(len(CASES)==24 and all(st['controls']),'Preflight failed')
        check(request_local('/health')['status']=='ok','Server not ready')
        name=request_local('/v1/models')['data'][0]['id']
        st['model']=name.replace(chr(92),'/').split('/')[-1]
        check('qwen3-4b-q4_k_m' in name.lower(),'Unexpected model')
        token=secrets.token_hex(6)
        st['probe_token']=token
        probe=call('Reply with a JSON object.','Return a single string field named probe.',schema({'probe':[token]}))
        st['probe']=probe.get('message',{}).get('content')
        check(probe.get('finish_reason')=='stop' and json.loads(st['probe'])=={'probe':token},'Schema probe failed')
        print('INTENT-E2E-005 | 24 pares | Sin ejecución de acciones',flush=True)
        with (folder/'events.jsonl').open('w',encoding='utf8') as log:
            for i,(q,a,t,d) in enumerate(CASES,1):
                for arm in ('BC' if i%2 else 'CB'):
                    row=dict(id=f'T{i:02}',group='original' if i<=16 else 'additional',arm=arm,utc=utc().isoformat(),prompt=q,expected=(a,t),legacy_route=d,expected_route='CLARIFY' if i in (12,19,20) else d,valid=False,exact=False,normalized_match=False,decision='DENY',route_match=False,passed=False)
                    start=time.perf_counter()
                    try:
                        choice=call(NEW,q,FORMAT if arm=='C' else None)
                        row['raw']=choice['message']['content']
                        check(choice.get('finish_reason')=='stop','Incomplete generation')
                        score(row)
                    except (ValueError,KeyError,TypeError,IndexError) as exc:row['error']=str(exc)[:200]
                    except Exception as exc:
                        row['error']=str(exc)[:240]
                        raise
                    finally:
                        row['ms']=round((time.perf_counter()-start)*1000,3)
                        rows.append(row)
                        print(json.dumps(row,ensure_ascii=False),file=log,flush=True)
                if i%4==0: print(f'{i}/24',flush=True)
        st['status']='PASS' if len(rows)==48 and all(r['passed'] for r in rows if r['arm']=='C') else 'DEVIATION'
    except (Exception,KeyboardInterrupt) as e:
        st['error']=type(e).__name__+' '+str(e)[:260]
        print(st['error'])
    finally:
        st['end']=utc().isoformat()
        for arm in 'BC':
            st[arm]={}
            for group in ['original','additional']:
                rr=[r for r in rows if r['arm']==arm and r['group']==group]
                st[arm][group]=dict(n=len(rr),**{k:sum(r[k] for r in rr) for k in ['valid','exact','normalized_match','route_match','passed']})
                print(arm,group,st[arm][group])
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames='id group arm utc valid exact normalized_match legacy_route expected_route decision route_match passed ms'.split(),extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
        (folder/'manifest.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
        archive=folder.with_suffix('.zip')
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(archive) as z:check(z.testzip() is None,'ZIP verification failed')
        print('C:',st['status'],'\nZIP:',archive)
    return st
if __name__=='__main__':
    sys.exit(0 if run(ROOT)['status']=='PASS' else 1)
