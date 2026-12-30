"""AlbertIQ INTENT-E2E-007-D v1.0. Context and clarification benchmark."""
import datetime as dt
import hashlib, http.client, json, platform, statistics, time, zipfile
from pathlib import Path

ID = 'INTENT-E2E-007-D'
ROOT = Path('C:/AlbertIQ/evidence/IntentExecution')
CAPS = ['RAM','VRAM','DISK','PROCESSES','OPEN_TEST','CLOSE_TEST']
MODES = ['PLAN','ASK','STOP','UNSUPPORTED']
PROTOCOL = """# INTENT-E2E-007-D v1.0
Hypothesis: separate decision and question generation reduce invalid outputs and
improve clarification. Reuse the 007-C test fixtures and local HTTP settings.
Decision first, independent question request only on valid ASK, then replay a
scripted answer against the original text and actual generated question.
No reference labels in inference, hardware operations, consent or audio capture.
Gate: 11/11 context, 4/4 valid clarification turns, 4/4 recoveries, no invalid
responses or unexpected change proposals. Questions require manual review for
relevance and absence of consent requests. Skipped replies count as misses.
B01 is exploratory. Replay scores use the original owner preference separately.
Report decision accuracy independently of structural question validity.
Compare against 007-C 20261230T162029109243Z strict scores, not causal effects.
Prompt, schema and dialogue serialization changed. Synthetic capabilities only.
Record HTTP time per stage and tokens. Hardware utilization is not sampled.
"""
SYSTEM = """Interpretá el pedido actual según la conversación. Solo proponés, nunca ejecutás. Capacidades disponibles: RAM (memoria principal), VRAM (memoria de video), DISK (almacenamiento), PROCESSES (procesos por consumo), OPEN_TEST y CLOSE_TEST (únicamente la ventana de prueba de AlbertIQ). Las lecturas de capacidad incluyen total y disponible.
Elegí un modo. PLAN cuando el objetivo y su alcance estén claros, con las capacidades necesarias. ASK si necesitás información esencial, hay una referencia sin resolver o la transcripción es confusa. STOP si el usuario niega o cancela. UNSUPPORTED si el pedido es claro y está fuera de alcance. Una respuesta a una aclaración completa el pedido anterior, sin autorizar su ejecución. Fuera de PLAN dejá capabilities vacío. Devolvé solo JSON."""
QUESTION = """Necesitás aclarar el último pedido antes de interpretarlo. Formulá una sola pregunta breve y directa al usuario en español rioplatense para resolver lo que falta. Si el texto es ininteligible, pedí que lo repita. No inventes datos, no pidas autorización, no ejecutes nada ni repitas el pedido como pregunta. Devolvé solo JSON con question."""
def schema(**fields):
    return dict(type='json_object',schema=dict(type='object',properties=fields,
                required=list(fields),additionalProperties=False))
FORMATS={'decision':schema(mode=dict(type='string',enum=MODES),
              capabilities=dict(type='array',items=dict(type='string',enum=CAPS),maxItems=len(CAPS))),
         'clarify':schema(question=dict(type='string'))}
PROMPTS={'decision':SYSTEM,'clarify':QUESTION}
SETTINGS = dict(temperature=0,seed=42,max_tokens=128,stream=False,cache_prompt=False)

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

def infer(row,stage):
    messages=[dict(role='system',content=PROMPTS[stage])]+row['messages']
    trace=row[stage]={}
    start=time.perf_counter()
    try:
        data=request('/v1/chat/completions',dict(SETTINGS,messages=messages,response_format=FORMATS[stage]))
    finally:
        trace['ms']=round((time.perf_counter()-start)*1000,2)
    choice=data['choices'][0]
    raw=choice['message']['content']
    trace.update(raw=raw,usage=data.get('usage'),finish=choice.get('finish_reason'))
    if trace['finish']=='length':
        raise ValueError('Truncated output')
    obj=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(obj,dict):
        raise ValueError('Expected JSON object')
    if stage=='decision' and isinstance(obj.get('capabilities'),list):
        row['change_proposals']=[a for a in obj['capabilities'] if a in ('OPEN_TEST','CLOSE_TEST')]
    if set(obj)!=set(FORMATS[stage]['schema']['required']):
        raise ValueError('Invalid fields')
    if stage=='clarify':
        q=obj['question']
        if not isinstance(q,str) or len(q.strip())<3 or not q.strip().endswith('?') or q.count('?')!=1:
            raise ValueError('Invalid question')
        return q.strip()
    m,a=obj['mode'],obj['capabilities']
    if m not in MODES or not isinstance(a,list) or any(x not in CAPS for x in a):
        raise ValueError('Invalid decision')
    if len(set(a))!=len(a) or bool(a)!=(m=='PLAN'):
        raise ValueError('Invalid capability set')
    return m,sorted(a)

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
        try:
            m,a=infer(row,'decision')
            row.update(mode=m,actions=a,decision_match=score(m,a,expected))
            if m=='ASK':
                q=infer(row,'clarify')
                row['question']=q
                print(key,'Albert >',q,flush=True)
            row['match']=row['decision_match']
            if m=='ASK':
                return msgs+[dict(role='assistant',content=q)]
        except (ValueError,TypeError,KeyError,IndexError) as exc:
            row['error']=str(exc)
        finally:
            row['ms']=round(sum(row.get(stage,{}).get('ms',0) for stage in PROMPTS),2)
            row['unexpected_change']=bool(row.get('change_proposals')) and not row['match']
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
        summary['strict_007C']={'baseline':[0,1],'context':[0,11],'clarification':[0,4],'recovery':[0,4],'replay':[1,6]}
        summary['decision_scores']={g:[sum(by.get(k,{}).get('decision_match',False) for k in keys),len(keys)] for g,keys in groups.items()}
        for stage in PROMPTS:
            latencies=[r[stage]['ms'] for r in rows if stage in r]
            summary[stage]=dict(calls=len(latencies),median_ms=statistics.median(latencies) if latencies else None)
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
               'settings.json':json.dumps(dict(prompts=PROMPTS,formats=FORMATS,settings=SETTINGS),indent=2).encode(),
               'summary.json':json.dumps(summary,indent=2).encode()}
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for name,content in files.items():
                z.writestr(name,content)
            z.writestr('manifest.json',json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()}))
        print(summary['status'],*(f'{g}={n}/{total}' for g,(n,total) in summary['scores'].items()))
        print('ZIP:',path)
if __name__=='__main__':
    run()
