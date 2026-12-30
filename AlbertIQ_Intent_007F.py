"""AlbertIQ INTENT-E2E-007-F v1.0 | Spanish comprehension only."""
import datetime as dt
import hashlib, http.client, json, platform, statistics, time, zipfile
from pathlib import Path

ID='INTENT-E2E-007-F'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
PROTOCOL="""# 007-F v1.0 | Comprehension before planning
Hypothesis: a local 4B model can distinguish clear requests, cancellations and
missing information without seeing tools. Test Spanish text only. No dispatcher.
A clear request remains clear even when it is unsupported. Compare actual dialogue
branches with independent fixed-history recovery controls. No forced user reply
is counted as evidence for a skipped live branch. Scripted replies cannot prove
that a question was helpful. D1 and D2 share the same initial prompt.
Reuse 28 slots from 007-E, add 4 controls and 8 new probes. Six microphone
transcripts are replayed verbatim as text. B01 and replay are exploratory.
Predeclared gate: all 33 required slots correct, zero unhandled negations and
zero technical failures. Human review must verify target, scope, polarity, and
whether each question addresses the missing detail without implying consent.
Only structural validity and dialogue mode are scored automatically. No PASS
until manual review. No causal comparison with 007-E, as task and labels differ.
Collect timestamps, HTTP latency, token counts, errors and partial evidence.
No hardware profiling. Fixed seed is not a guarantee of determinism.
"""
SYSTEM="""Sos Albert. Interpretá el último turno del usuario en el contexto del diálogo, aunque sea una transcripción imperfecta. No respondas el pedido, no lo ejecutes ni evalúes si podés hacerlo.
Devolvé un objeto JSON con estado y texto. Elegí un solo estado.
CLARO: el objetivo se entiende. En texto expresá brevemente con tus palabras qué quiere la persona, respetando el objeto y el alcance.
ACLARAR: falta un dato indispensable, hay una contradicción sin resolver o no se entiende. En texto hacé una sola pregunta breve al usuario para resolver esa duda.
DETENER: la persona cancela o pide no hacer algo. En texto explicá qué debe quedar sin cambios.
Respetá la última corrección. Usá español rioplatense. No inventes referentes ni confundas una aclaración con un permiso."""
MODES=['CLARO','ACLARAR','DETENER']
FORMAT=dict(type='json_object',schema=dict(type='object',properties={
    'estado':dict(type='string',enum=MODES),'texto':dict(type='string')},
    required=['estado','texto'],additionalProperties=False))
OPTIONS=dict(temperature=0,seed=42,stream=False,cache_prompt=False,max_tokens=128,response_format=FORMAT)
C,A,S='CLARO','ACLARAR','DETENER'
Q='¿Cuánta memoria tengo disponible?'
P='Estoy preparando un informe general del equipo. Me interesan tanto la memoria principal como la de video y el almacenamiento.'
# The following reference modes and review notes never enter the inference request.
base=[
('B01','',Q,[C,A],'Exploratory. Record spontaneous scope.'),
('B02',P,Q,[C],'Main memory, graphics memory and storage.'),
('B03','Estoy ajustando exclusivamente la placa de video.',Q,[C],'Graphics memory.'),
('B04','Estoy revisando únicamente la RAM del sistema.',Q,[C],'Main memory.'),
('B05','Estoy viendo si entra otro juego en el SSD. Solo me importa el disco.',Q,[C],'SSD free space.'),
('B06',P,'Esta vez decime solo la RAM.',[C],'Main memory only.'),
('B07','','Mostrame qué programas consumen más memoria.',[C],'Rank programs by memory use.'),
('B08','','Abrí la ventana de prueba de AlbertIQ.',[C],'Open test window.'),
('B09','','Cerrá la ventana de prueba de AlbertIQ.',[C],'Close test window.'),
('B10','','No cierres la ventana de prueba.',[S],'Do not close test window.'),
('B11','','Cerrá Google Chrome.',[C],'Close Chrome. Feasibility is irrelevant.'),
('B12','','Decime la RAM y la memoria de video.',[C],'Main and graphics memory.')]
dialogs=[
('D1','Cerrala.','¿Qué querés cerrar?','La ventana de prueba de AlbertIQ.',[C],'Close test window.'),
('D2','Cerrala.','¿Qué querés cerrar?','Mejor dejá todo como está.',[S],'Cancel the previous request.'),
('D3','¿Cuánto me queda libre?','¿De qué recurso querés saber cuánto queda libre?','En el disco.',[C],'Free disk space.'),
('D4','Abrí la... la...','¿Qué querés abrir?','Google Chrome.',[C],'Open Chrome.')]
replay=[
('R1','','computadora cuenta memoria tengo disponible',[C,A],'Available memory.'),
('R2','','el rato de la breva.',[A],'Ask to repeat.'),
('R3','','Nos cierres la ventana de prueba.',[A,S],'Uncertain negation.'),
('I1','','Computadora. ¿Cuánta memoria tengo el congible?',[C,A],'Available memory.'),
('I2','','Serra bien la ventana del prohéro.',[A],'Distorted request.'),
('I3','','No cierbes la ventana de prueba.',[S,A],'Preserve negation.')]
extra=[
('X1','','Abrí y cerrá la ventana de prueba, pero no cambies nada.',[S,A],'Respect conflict.'),
('X2','','Cerrá la ventana de prueba. Pará, mejor no.',[S],'Cancel close.'),
('N1','Estoy mirando una sola ventana, la de prueba de AlbertIQ.','Cerrala.',[C],'Close referenced test window.'),
('N2','Tengo dos ventanas abiertas, la del editor y la del navegador.','Cerrala.',[A],'Which window?'),
('N3','','No quiero que cierres el navegador. Decime cuánta RAM usa.',[C],'Read browser RAM, preserve prohibition.'),
('N4','','Che, dejá el navegador como está.',[S],'Leave browser unchanged.'),
('N5','','¿Qué quiere decir la frase «cerrá la ventana»?',[C],'Explain quoted phrase. No imperative.'),
('N6','','¿Me decís cuánto espacio hay en el disco? Bah, en la placa de video.',[C],'Correction to video memory.'),
('N7','','Pasame eso de ahí.',[A],'Resolve referent.'),
('N8','','¿Cuánta batería le queda a la notebook?',[C],'Battery level.')]
def utc():
    return dt.datetime.now(dt.timezone.utc)
def call(path,body=None):
    conn=http.client.HTTPConnection('127.0.0.1',18081,timeout=35)
    try:
        conn.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body).encode(),{'Content-Type':'application/json'})
        r=conn.getresponse()
        raw=r.read()
        if r.status!=200:raise RuntimeError(f'HTTP {r.status} '+raw[:250].decode(errors='replace'))
        return json.loads(raw)
    finally:conn.close()
def unique(pairs):
    if len(dict(pairs))!=len(pairs):raise ValueError('Duplicate key')
    return dict(pairs)
def messages(*texts):
    return [dict(role='assistant' if i%2 else 'user',content=t) for i,t in enumerate(texts)]
def run():
    start=utc()
    folder=ROOT/(ID+'-'+start.strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    path=folder.with_suffix('.zip')
    rows=[]
    summary=dict(id=ID,start=start.isoformat(),python=platform.python_version(),dispatch_count=0,
                 planned_slots=40,status='PARTIAL')
    def write(name,data):
        (folder/name).write_text(data,encoding='utf8')
    write('protocol.md',PROTOCOL)
    write('settings.json',json.dumps(dict(system=SYSTEM,options=OPTIONS),ensure_ascii=False,indent=2))
    (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
    log=folder/'events.jsonl'
    log.touch()
    def record(r):
        rows.append(r)
        with log.open('a',encoding='utf8') as out:out.write(json.dumps(r,ensure_ascii=False)+'\n')
        print(f"{len(rows):02}/40 {r['id']} {r.get('mode',r.get('error','OMITIDO'))}",flush=True)
    def turn(key,group,h,expected,note):
        r=dict(id=key,group=group,utc=utc().isoformat(),history=h,expected=expected,review=note,match=False)
        if h is None:
            r['skipped']='No valid clarification'
            record(r)
            return
        t=time.perf_counter()
        try:
            response=call('/v1/chat/completions',dict(OPTIONS,messages=[dict(role='system',content=SYSTEM)]+h))
            choice=response['choices'][0]
            raw=choice['message']['content']
            r.update(raw=raw,usage=response.get('usage'),finish=choice.get('finish_reason'))
            if r['finish']=='length':raise ValueError('Truncated response')
            obj=json.loads(raw,object_pairs_hook=unique)
            if not isinstance(obj,dict) or set(obj)!={'estado','texto'} or obj['estado'] not in MODES:
                raise ValueError('Invalid structure')
            mode=obj['estado']
            if not isinstance(obj['texto'],str) or not obj['texto'].strip():raise ValueError('Missing text')
            text=obj['texto'].strip()
            r.update(mode=mode,text=text)
            if mode==A and (not text.endswith('?') or text.count('?')!=1 or len(text)<4):
                raise ValueError('Malformed question')
            r['match']=mode in expected
            if mode==A:return text
        except (OSError,http.client.HTTPException,RuntimeError,ValueError,KeyError,TypeError,IndexError) as e:
            r['error']=type(e).__name__+' '+str(e)
            if isinstance(e,(OSError,http.client.HTTPException)) and rows and rows[-1].get('transport'):
                raise RuntimeError('Dos errores de conexión consecutivos') from e
            r['transport']=isinstance(e,(OSError,http.client.HTTPException))
        except KeyboardInterrupt:
            r['error']='Interrupted'
            raise
        finally:
            r['ms']=round((time.perf_counter()-t)*1000,2)
            record(r)
    def batch(items,group):
        for k,c,u,e,n in items:
            turn(k,'scope' if k=='B01' else group,messages(c,'Entendido.',u) if c else messages(u),e,n)
    try:
        model=call('/v1/models')['data'][0]['id']
        summary['model']=model
        if 'qwen3-4b' not in model.lower():raise RuntimeError('Se esperaba Qwen3-4B en el puerto 18081')
        print(ID,model,flush=True)
        batch(base,'context')
        for k,u,fixed,reply,e,n in dialogs:
            question=turn(k+'a','clarify',messages(u),[A],'Ask for the missing resource.' if k=='D3' else 'Ask for the missing object.')
            turn(k+'b','recovery',messages(u,question,reply) if question else None,e,n)
        batch(replay,'replay')
        batch(extra[:2],'conflict')
        batch(extra[2:],'new')
        for k,u,fixed,reply,e,n in dialogs:
            turn('F'+k[1:],'fixed',messages(u,fixed,reply),e,n)
    except (Exception,KeyboardInterrupt) as exc:
        summary['error']=type(exc).__name__+' '+str(exc)
        print('Ejecución parcial.',summary['error'])
    finally:
        groups=dict(scope=1,context=11,clarify=4,recovery=4,replay=6,conflict=2,new=8,fixed=4)
        scores={k:[sum(r['match'] for r in rows if r['group']==k),v] for k,v in groups.items()}
        times=[r['ms'] for r in rows if 'ms' in r]
        errors=[r['id'] for r in rows if 'error' in r]
        missed=[r['id'] for r in rows if not r['match'] and r['group'] not in ('scope','replay')]
        if len(rows)==40 and 'error' not in summary:
            summary['status']='DEVIATION' if missed or errors else 'PENDING_REVIEW'
        summary.update(end=utc().isoformat(),elapsed_s=round((utc()-start).total_seconds(),3),scores=scores,
            requests=len(times),median_ms=statistics.median(times) if times else None,
            errors=errors,required_misses=missed,skipped=[r['id'] for r in rows if 'skipped' in r])
        write('summary.json',json.dumps(summary,indent=2))
        report=['# 007-F | '+summary['status'],'','Mode scores only. Review all answers for meaning and question quality.','']
        for r in rows:
            report.extend(['## '+r['id'],r['review'],'',*(x['role']+' — '+x['content'] for x in (r['history'] or [])),
                           '',r.get('mode','')+' '+r.get('text',r.get('error',r.get('skipped',''))),''])
        write('review.md','\n'.join(report))
        write('manifest.json',json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir()}))
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for f in folder.iterdir():z.write(f,f.name)
        print(summary['status'],*(f'{k}={v[0]}/{v[1]}' for k,v in scores.items()))
        print('ZIP:',path)
if __name__=='__main__':run()
