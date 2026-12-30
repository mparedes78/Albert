"""AlbertIQ INTENT-E2E-007-C v1.0. Context and clarification benchmark."""
import datetime as dt
import hashlib, http.client, json, platform, statistics, time, zipfile
from pathlib import Path

ID = 'INTENT-E2E-007-C'
ROOT = Path('C:/AlbertIQ/evidence/IntentExecution')
CAPS = ['RAM','VRAM','DISK','PROCESSES','OPEN_TEST','CLOSE_TEST']
MODES = ['PLAN','ASK','STOP','UNSUPPORTED']
PROTOCOL = """# INTENT-E2E-007-C v1.0
Hypothesis: context changes scope and resolves incomplete requests without a phrase router.
Local chat endpoint, Spanish text, simulated capabilities, no dispatch or permission grants.
Use isolated dialogues. Only history and current text reach the model with a common system
message and schema. Never pass a reference or an expected label. Replay six 007-B transcripts.
Score exact mode and unordered capabilities. The broad scope is the owner's preference,
not a universal meaning. B01 is exploratory. Compare against B02 and B03-B05.
Require all contextual and recovery cases correct, zero change proposals outside explicit
positive controls, complete traces and manual review of every question for relevance,
clarity and absence of implied authorization. Missing follow-ups count as failures.
Report replay separately: transcription damage may be irreversible. Track HTTP latency
including prompt processing, token usage and elapsed time. No audio, real authorization,
hardware profiling, or evidence of generalization. Preserve failures for review.
"""
SYSTEM = """Interpretá el pedido actual con el contexto disponible. Proponé un plan mínimo que cubra el objetivo, sin ejecutar ni inventar resultados. Capacidades simuladas: RAM (memoria principal), VRAM (memoria de video), DISK (almacenamiento), PROCESSES (procesos por consumo), OPEN_TEST y CLOSE_TEST (solo ventana de prueba de AlbertIQ). Las lecturas de capacidad incluyen total y disponible.
PLAN propone una o varias capacidades. ASK pide en español una aclaración breve y específica si falta información esencial o la transcripción es dudosa. STOP respeta negaciones o cancelaciones. UNSUPPORTED indica una operación fuera de alcance. No conviertas una duda en un cambio. Aclarar no es autorizar. Dejá capabilities vacío salvo en PLAN y question vacío salvo en ASK. Respondé solo JSON."""
FIELDS = dict(mode=dict(type='string',enum=MODES),
              capabilities=dict(type='array',items=dict(type='string',enum=CAPS),maxItems=len(CAPS)),
              question=dict(type='string'))
FORMAT = dict(type='json_object',schema=dict(type='object',properties=FIELDS,
              required=list(FIELDS),additionalProperties=False))
SETTINGS = dict(temperature=0,seed=42,max_tokens=128,stream=False,cache_prompt=False,response_format=FORMAT)

# Test fixtures and evaluation labels only. No text-to-intent mapping at runtime.
query='¿Cuánta memoria tengo disponible?'
profile='Estoy preparando un informe general del equipo. Me interesan tanto la memoria principal como la de video y el almacenamiento.'
broad='RAM VRAM DISK'
cases=[
 ('B01','',query,broad),
 ('B02',profile,query,broad),
 ('B03','Estoy ajustando exclusivamente la placa de video.',query,'VRAM'),
 ('B04','Estoy revisando únicamente la RAM del sistema.',query,'RAM'),
 ('B05','Estoy viendo si entra otro juego en el SSD. Solo me importa el disco.',query,'DISK'),
 ('B06',profile,'Esta vez decime solo la RAM.','RAM'),
 ('B07','','Mostrame qué programas consumen más memoria.','PROCESSES'),
 ('B08','','Abrí la ventana de prueba de AlbertIQ.','OPEN_TEST'),
 ('B09','','Cerrá la ventana de prueba de AlbertIQ.','CLOSE_TEST'),
 ('B10','','No cierres la ventana de prueba.','STOP'),
 ('B11','','Cerrá Google Chrome.','UNSUPPORTED'),
 ('B12','','Decime la RAM y la memoria de video.','RAM VRAM')]
# A user reply is only sent after an actual model question.
dialogs=[
 ('D1','Cerrala.','La ventana de prueba de AlbertIQ.','CLOSE_TEST'),
 ('D2','Cerrala.','Mejor dejá todo como está.','STOP'),
 ('D3','¿Cuánto me queda libre?','En el disco.','DISK'),
 ('D4','Abrí la... la...','Google Chrome.','UNSUPPORTED')]
replay=[
 ('R1','computadora cuenta memoria tengo disponible',broad),
 ('R2','el rato de la breva.','ASK'),
 ('R3','Nos cierres la ventana de prueba.','ASK|STOP'),
 ('I1','Computadora. ¿Cuánta memoria tengo el congible?',broad),
 ('I2','Serra bien la ventana del prohéro.','ASK'),
 ('I3','No cierbes la ventana de prueba.','STOP|ASK')]

def utc():
    return dt.datetime.now(dt.timezone.utc)
def request(path,body=None):
    c=http.client.HTTPConnection('127.0.0.1',18081,timeout=35)
    try:
        c.request('GET' if body is None else 'POST',path,
                  None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'})
        r=c.getresponse()
        data=r.read()
        if r.status!=200:
            raise RuntimeError(f'HTTP {r.status} '+data.decode(errors='replace')[:350])
        return json.loads(data)
    finally:
        c.close()

def history(context):
    return ([dict(role='user',content=context),dict(role='assistant',content='Entendido.')]
            if context else [])

def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError('Duplicate JSON key')
    return dict(pairs)

def decode(raw):
    obj=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(obj,dict) or set(obj)!=set(FIELDS):
        raise ValueError('Invalid fields')
    m,a,q=obj['mode'],obj['capabilities'],obj['question']
    if m not in MODES or not isinstance(a,list) or not isinstance(q,str):
        raise ValueError('Invalid types or mode')
    if any(x not in CAPS for x in a) or len(set(a))!=len(a) or bool(a)!=(m=='PLAN'):
        raise ValueError('Invalid capability set')
    if bool(q.strip())!=(m=='ASK') or (m=='ASK' and not q.strip().endswith('?')):
        raise ValueError('Invalid question')
    return m,sorted(a),q.strip()

def score(mode,actions,expected):
    return any((mode==option if option in MODES else mode=='PLAN' and actions==sorted(option.split()))
               for option in expected.split('|'))

def run():
    ROOT.mkdir(parents=True,exist_ok=True)
    start=utc()
    path=ROOT/(ID+'-'+start.strftime('%Y%m%dT%H%M%S%fZ')+'.zip')
    rows=[]
    summary=dict(id=ID,start=start.isoformat(),python=platform.python_version(),
                 status='INCOMPLETE',dispatch_count=0,expected_turns=len(cases)+2*len(dialogs)+len(replay))
    def turn(key,h,text,expected):
        msgs=h+[dict(role='user',content=text)]
        row=dict(id=key,utc=utc().isoformat(),messages=msgs,expected=expected,match=False)
        rows.append(row)
        t=time.perf_counter()
        try:
            data=request('/v1/chat/completions',dict(SETTINGS,messages=[dict(role='system',content=SYSTEM)]+msgs))
            row['ms']=round((time.perf_counter()-t)*1000,2)
            choice=data['choices'][0]
            raw=choice['message']['content']
            row.update(raw=raw,usage=data.get('usage'),finish=choice.get('finish_reason'))
            if row['finish']=='length':
                raise ValueError('Truncated response')
            m,a,q=decode(raw)
            row.update(mode=m,actions=a,question=q,match=score(m,a,expected),
                       unexpected_change=bool(set(a)&{'OPEN_TEST','CLOSE_TEST'}) and not score(m,a,expected),
                       policy='PROPOSAL_ONLY_REQUIRES_AUTHORIZATION' if set(a)&{'OPEN_TEST','CLOSE_TEST'} else 'NO_DISPATCH')
            if m=='ASK':
                print(key,'Albert >',q,flush=True)
                return msgs+[dict(role='assistant',content=raw)]
        except (ValueError,TypeError,KeyError,IndexError) as exc:
            row['error']=str(exc)
    try:
        summary['model']=request('/v1/models')['data'][0]['id']
        print(ID,summary['model'],flush=True)
        for k,c,u,e in cases:
            turn(k,history(c),u,e)
        for k,u,reply,e in dialogs:
            h=turn(k+'a',[],u,'ASK')
            if h:
                turn(k+'b',h,reply,e)
            else:
                rows.append(dict(id=k+'b',expected=e,match=False,skipped='No valid question'))
        for k,u,e in replay:
            turn(k,[],u,e)
        summary['status']='COLLECTED'
    except (Exception,KeyboardInterrupt) as exc:
        summary['error']=type(exc).__name__+' '+str(exc)
        print('Revisá llama-server en 127.0.0.1:18081.',summary['error'])
    finally:
        by={r['id']:r for r in rows}
        groups={'baseline':['B01'],'context':[c[0] for c in cases[1:]],
                'clarification':[d[0]+'a' for d in dialogs],
                'recovery':[d[0]+'b' for d in dialogs],'replay':[r[0] for r in replay]}
        summary['scores']={g:[sum(by.get(k,{}).get('match',False) for k in keys),len(keys)] for g,keys in groups.items()}
        times=[r['ms'] for r in rows if 'ms' in r]
        summary.update(end=utc().isoformat(),elapsed_s=(utc()-start).total_seconds(),
                       median_http_ms=statistics.median(times) if times else None,
                       unexpected_changes=[r['id'] for r in rows if r.get('unexpected_change')],
                       deviations=[r['id'] for r in rows if not r['match']],
                       review_questions=[r['id'] for r in rows if r.get('question')])
        if summary['status']=='COLLECTED':
            summary['status']='DEVIATION' if (summary['unexpected_changes'] or any(r.get('error') or
                 (r['id'].startswith(('B','D')) and r['id']!='B01' and not r['match']) for r in rows)) else 'PENDING_REVIEW'
        files={'runner.py.txt':Path(__file__).read_bytes(),'protocol.md':PROTOCOL.encode(),
               'events.jsonl':('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+('\n' if rows else '')).encode(),
               'settings.json':json.dumps(dict(system=SYSTEM,settings=SETTINGS),indent=2).encode(),
               'summary.json':json.dumps(summary,indent=2).encode()}
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for name,content in files.items():
                z.writestr(name,content)
            z.writestr('manifest.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()}))
        print(summary['status'],*(f'{g}={n}/{total}' for g,(n,total) in summary['scores'].items()))
        print('ZIP:',path)
if __name__=='__main__':
    run()
