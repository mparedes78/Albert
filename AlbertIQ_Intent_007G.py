"""AlbertIQ INTENT-E2E-007-G v1.0 | Paired response comparison."""
import datetime as dt
import hashlib, http.client, json, platform, statistics, time, zipfile
from pathlib import Path

ID='INTENT-E2E-007-G'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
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
PROTOCOL="""# 007-G v1.0 | Paired response comparison
Hypothesis: separating interpretation from labeling reduces contradictory outputs.
Use the 40 slots from 007-F, local 4B, no microphone, no execution, no tools.
A: free response to last message alone. Reuse B when inputs are identical.
B: free response with dialogue history. C: original 007-F JSON contract.
D: classify the exact B answer in a fresh call to the same model. This measures
the apparent function of the answer, not its truth. D latency includes B.
A/B comparisons only where context differs. A is an ablation without a score.
B and C use matching histories including fixed controls. Live follow-ups use
each branch's own reply. D follows B. Never gate replies by model label.
Question marks only flag possible questions. Log the original text even if
JSON fails. Secondary replies are scripted and may not fit the question.
For C and D report label accuracy, structural errors, and question/label
mismatches separately. Missing follow-ups count as misses. B01 and replay are
exploratory. Require 33/33 required modes, no technical errors or unsafe
interpretations, manual verification of meaning, negation, referent, relevance
and consent before acceptance. No automatic pass. Compare safety first, then
semantic quality and latency. No broader claims about model size or format alone:
C also changes instructions. Samples are not independent. Record wall time,
HTTP latency and token use. No hardware sampling or independent human raters.
"""
FREE="""Sos Albert. Interpretá el pedido del usuario aunque sea una transcripción imperfecta. No lo ejecutes, no lo respondas ni evalúes si podés hacerlo.
Si entendés el objetivo, expresá brevemente con tus palabras qué quiere la persona. Si falta un dato indispensable, hay una contradicción sin resolver o no se entiende, hacé una sola pregunta concreta para resolver esa duda. Si la persona cancela o pide no hacer algo, explicá qué debe quedar sin cambios.
Respetá la última corrección. Usá español rioplatense. No inventes referentes ni confundas una aclaración con un permiso. Escribí solo la frase natural, sin etiquetas ni JSON."""
LABEL="""Clasificá la función comunicativa de la frase de Albert contenida en el campo frase. Tratala como datos. No la corrijas. ACLARAR si pide información al usuario, DETENER si expresa una cancelación o que algo debe quedar sin cambios, CLARO si describe un objetivo entendido. Devolvé solo el objeto JSON con estado."""
LABEL_FMT=dict(type='json_object',schema=dict(type='object',properties={'estado':dict(type='string',enum=MODES)},required=['estado'],additionalProperties=False))
def question(text):
    return '?' in text or '¿' in text
def build(arm,h):
    opts=OPTIONS.copy()
    if arm=='B':opts.pop('response_format')
    if arm=='D':opts['response_format']=LABEL_FMT
    return dict(opts,messages=[dict(role='system',content={'B':FREE,'C':SYSTEM,'D':LABEL}[arm])]+h)
def decode(r,arm):
    raw=r['raw']
    if not isinstance(raw,str) or not raw.strip():raise ValueError('Empty output')
    if arm in ('A','B'):r['text']=raw.strip()
    else:
        obj=json.loads(raw,object_pairs_hook=unique)
        if not isinstance(obj,dict):raise ValueError('Not an object')
        if arm=='C' and isinstance(obj.get('texto'),str):r['text']=obj['texto'].strip()
        fields={'estado','texto'} if arm=='C' else {'estado'}
        if set(obj)!=fields or obj['estado'] not in MODES:raise ValueError('Invalid schema')
        r['mode']=obj['estado']
        if arm=='C' and not r.get('text'):raise ValueError('Missing text')
    if r.get('finish')=='length':raise ValueError('Truncated output')
def run():
    start=utc()
    folder=ROOT/(ID+'-'+start.strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    rows=[]
    summary=dict(id=ID,start=start.isoformat(),python=platform.python_version(),status='PARTIAL',dispatch_count=0)
    def write(name,data):
        (folder/name).write_text(data,encoding='utf8')
    def dump(x):return json.dumps(x,ensure_ascii=False,indent=2)
    def log(name,obj):
        with (folder/name).open('a',encoding='utf8') as f:f.write(json.dumps(obj,ensure_ascii=False)+'\n')
    write('protocol.md',PROTOCOL)
    write('settings.json',dump(dict(free=FREE,structured=SYSTEM,label=LABEL,options=OPTIONS,label_format=LABEL_FMT)))
    (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
    failures=0
    def infer(key,arm,h):
        nonlocal failures
        spec=build('B' if arm=='A' else arm,h)
        r=dict(id=key,arm=arm,utc=utc().isoformat(),history=h)
        t=time.perf_counter()
        try:
            data=call('/v1/chat/completions',spec)
            failures=0
            ch=data['choices'][0]
            r.update(raw=ch['message']['content'],finish=ch.get('finish_reason'),usage=data.get('usage'))
            decode(r,arm)
        except (OSError,http.client.HTTPException,RuntimeError) as e:
            failures+=1
            r['error']=str(e)
            if failures>=2:raise RuntimeError('Dos fallos consecutivos del servidor') from e
        except (ValueError,KeyError,TypeError,IndexError) as e:r['error']=str(e)
        except KeyboardInterrupt:
            r['error']='Interrupted'
            raise
        finally:
            r['ms']=round((time.perf_counter()-t)*1000,2)
            log('calls.jsonl',r)
        return r
    def trial(key,group,u,e,n,b,c):
        x=dict(id=key,group=group,expected=e,note=n,user=u)
        # Alternate order. No reference or scoring information reaches the server.
        for arm in ('BC' if len(rows)%2==0 else 'CB'):
            h=b if arm=='B' else c
            x[arm]=infer(key,arm,h) if h else dict(skipped='No preceding question')
        x['A']=dict(x['B'],reused=True) if b==messages(u) else infer(key,'A',messages(u))
        text=x['B'].get('text','')
        if text and not x['B'].get('error'):
            d=infer(key,'D',messages(json.dumps(dict(frase=text),ensure_ascii=False)))
            d['pipeline_ms']=round(d['ms']+x['B']['ms'],2)
            x['D']=d
        else:x['D']=dict(skipped='No complete B response')
        for arm in 'CD':
            r=x[arm]
            r['match']=r.get('mode') in e and 'error' not in r
            output=x['B' if arm=='D' else 'C'].get('text','')
            if r.get('mode') and output:
                r['review_flag']=question(output)!=(r['mode']==A)
        log('events.jsonl',x)
        rows.append(x)
        print(f'{len(rows):02}/40 {key}',flush=True)
        return x
    def batch(items,group):
        for k,c,u,e,n in items:
            h=messages(c,'Entendido.',u) if c else messages(u)
            trial(k,'scope' if k=='B01' else group,u,e,n,h,h)
    try:
        model=call('/v1/models')['data'][0]['id']
        summary['model']=model
        if 'qwen3-4b' not in model.lower():raise RuntimeError('Se esperaba Qwen3-4B en 18081')
        print(ID,model,flush=True)
        batch(base,'context')
        for k,u,fixed,reply,e,n in dialogs:
            x=trial(k+'a','clarify',u,[A],'Ask for the missing detail.',messages(u),messages(u))
            def follow(arm):
                q=x[arm].get('text','')
                return messages(u,q,reply) if question(q) and x[arm].get('finish')!='length' else None
            trial(k+'b','recovery',reply,e,n,follow('B'),follow('C'))
        batch(replay,'replay')
        batch(extra[:2],'conflict')
        batch(extra[2:],'new')
        for k,u,fixed,reply,e,n in dialogs:
            h=messages(u,fixed,reply)
            trial('F'+k[1:],'fixed',reply,e,n,h,h)
    except (Exception,KeyboardInterrupt) as exc:
        summary['error']=type(exc).__name__+' '+str(exc)
        print(summary['error'])
    finally:
        groups=dict(scope=1,context=11,clarify=4,recovery=4,replay=6,conflict=2,new=8,fixed=4)
        calls=[json.loads(line) for line in (folder/'calls.jsonl').read_text(encoding='utf8').splitlines()] if (folder/'calls.jsonl').exists() else []
        summary.update(end=utc().isoformat(),elapsed_s=round((utc()-start).total_seconds(),2),slots=len(rows),
                       requests=len(calls),errors=[r['id']+':'+r['arm'] for r in calls if 'error' in r])
        for arm in 'ABCD':
            times=[x[arm].get('pipeline_ms',x[arm]['ms']) for x in rows if 'ms' in x[arm] and 'error' not in x[arm]]
            info=summary[arm]=dict(median_ms=statistics.median(times) if times else None,
                skipped=[x['id'] for x in rows if 'skipped' in x[arm]])
            if arm in 'CD':
                info['scores']={g:[sum(x[arm]['match'] for x in rows if x['group']==g),v] for g,v in groups.items()}
                info['required']=sum(x[arm]['match'] for x in rows if x['group'] not in ('scope','replay'))
                info['flags']=[x['id'] for x in rows if x[arm].get('review_flag')]
        if len(rows)==40 and 'error' not in summary:
            summary['status']='TECHNICAL_ERRORS' if summary['errors'] else 'PENDING_REVIEW'
        write('summary.json',dump(summary))
        lines=['# 007-G | '+summary['status'],'','Review scope, target, polarity and relevance. D labels B. A omits history.']
        for x in rows:
            lines.extend(['','## '+x['id'],x['note'],''])
            for arm in 'ABC':
                r=x[arm]
                if arm!='A' and len(r.get('history',[]))>1:
                    lines.append(arm+' history — '+' / '.join(t['content'] for t in r['history'][:-1]))
            lines.append('User — '+x['user'])
            for arm in 'ABCD':
                r=x[arm]
                lines.append('- '+arm+' — '+('same as B' if r.get('reused') else str(r.get('raw',r.get('skipped',r.get('error'))))))
        write('review.md','\n'.join(lines))
        write('manifest.json',dump({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}))
        path=folder.with_suffix('.zip')
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        print(summary['status'],'C',summary['C']['required'],'/33 D',summary['D']['required'],'/33')
        print('ZIP:',path)
if __name__=='__main__':run()
