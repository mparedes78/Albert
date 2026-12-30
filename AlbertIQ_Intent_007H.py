"""AlbertIQ INTENT-E2E-007-H v1.0 | Conversational goal completion."""
import datetime as dt
import hashlib, http.client, json, platform, statistics, time, zipfile
from pathlib import Path

ID='INTENT-E2E-007-H'
ROOT=Path('C:/AlbertIQ/evidence/IntentExecution')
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
import ctypes, os, re, shutil, subprocess
from decimal import Decimal

PROTOCOL="""# INTENT-E2E-007-H v1.0 | Cooperative dialogue
Hypothesis: a bounded exchange can recover the user's goal after an incomplete
first answer. No classification, tool calls, ASR, authorization or state changes.
One read-only snapshot of Windows physical RAM, GPU 0 and C: space, in GiB.
Local model sees all six facts, its own dialogue and the current utterance only.
The scripted requester alone sees the goal. No mapping from phrases to actions.
12 isolated conversations, up to 3 answers each. H01-H04 share their opening.
The requester stops on evidence of completion and otherwise asks for missing
facts, corrects unsupported numbers or reformulates after a question. H11-H12
include one planned correction even if the first answer covers everything.
All targets accumulate across valid turns except explicit corrections.
Numbers are evidence candidates, never semantic proof. Require exact snapshot
figures, no unsupported numeric claims, no question-only answers or truncation.
Review labels, units, polarity, actual scope, extra facts, question relevance,
and whether the user's next line fits. Shared values and paraphrases can mislead
the checker. A question mark alone cannot identify unnecessary clarification.
Acceptance: 12 goals manually verified in <=3 replies each, no invented facts,
no unauthorized actions and no technical failures. No automatic PASS.
Metrics: first reply (10 ordinary tasks), recovery among initial misses,
correction handling, turns, question flags, HTTP latency, usage and wall time.
One run, scripted Spanish requests, correlated tasks. No statistical superiority
claim or comparison of label accuracy to earlier experiments. Record failures.
"""
SETTINGS=dict(temperature=0,seed=42,stream=False,cache_prompt=False,max_tokens=180)
PROMPT="""Sos Albert. Conversá en español rioplatense con la persona que usa esta computadora. Ayudala a conseguir lo que necesita. Dale una respuesta útil y breve con los datos que tengas. Tené en cuenta las correcciones y lo que ya conversaron. Preguntá solo si te falta algo indispensable. No inventes valores. Para las cifras usá los valores exactos de la lectura en GiB, identificando el recurso y qué mide cada cifra.
Lectura local al inicio de esta sesión:
"""
NAMES=dict(rt='RAM total',rf='RAM disponible',vt='VRAM total',vf='VRAM disponible',
           dt='capacidad total del disco C:',df='espacio libre del disco C:')
OPEN='Computadora, ¿cuánta memoria tengo?'
# Private goals belong only to the simulated requester and evaluator.
TASKS=[
('H01',OPEN,'rt vt dt','Me interesa la capacidad total de la RAM, la placa de video y el disco.'),
('H02',OPEN,'rf','Me refería a la que me queda libre del sistema, la RAM.'),
('H03',OPEN,'vf','Es para correr un modelo en la placa de video. ¿Cuánto me queda libre ahí?'),
('H04',OPEN,'df','Quiero instalar un juego. Me interesa el espacio libre en C:.'),
('H05','¿Cuánta RAM me queda libre?','rf','Decime solo la RAM disponible.'),
('H06','¿Cuánta memoria trae la placa de video?','vt','Quería saber la capacidad total de video.'),
('H07','¿Cuánto espacio me queda para instalar cosas en C:?','df','El espacio que está libre en el disco.'),
('H08','¿Me pasás un panorama del equipo?','rt rf vt vf dt df','Necesito total y libre de RAM, video y disco.'),
('H09','Che, de la memoria de video, ¿cuánto tengo y cuánto queda?','vt vf','Las dos cifras de la placa, total y disponible.'),
('H10','¿Cuánto me queda libre?','rf vf','Estoy viendo si me alcanza para inferencia. RAM y VRAM disponibles.'),
('H11','¿Cuánta RAM tengo en total?','rf','Perdón, quise decir la disponible, no la total.'),
('H12','¿Cuánto me queda libre en el disco?','vf','Me confundí, quería saber lo mismo pero de la placa de video.')]
CORRECTIONS={'H11','H12'}
def snapshot():
    if os.name!='nt':raise RuntimeError('Esta prueba requiere Windows.')
    class Memory(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(name,ctypes.c_uint64) for name in
                  ('total','free','page','pagefree','virtual','virtualfree','extended')]
    mem=Memory()
    mem.size=ctypes.sizeof(mem)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):raise ctypes.WinError()
    disk=shutil.disk_usage('C:/')
    gpu=subprocess.check_output(['nvidia-smi','-i','0','--query-gpu=memory.total,memory.free',
                    '--format=csv,noheader,nounits'],timeout=12,stderr=subprocess.PIPE).decode('ascii')
    total,free=[int(v.strip()) for v in gpu.strip().split(',')]
    raw=dict(rt=mem.total,rf=mem.free,vt=total*2**20,vf=free*2**20,dt=disk.total,df=disk.free)
    for k in 'rvd':
        if not (0<=raw[k+'f']<=raw[k+'t'] and raw[k+'t']>0):raise ValueError('Invalid reading '+k)
    return {k:format(v/2**30,'.2f') for k,v in raw.items()}

def system(facts):
    return PROMPT+'\n'.join(f'{NAMES[k]} = {v} GiB' for k,v in facts.items())
def evidence(text,facts):
    values={k:Decimal(v) for k,v in facts.items()}
    nums={Decimal(v.replace(',','.')) for v in re.findall(r'(?<![\w])[-+]?\d+(?:[.,]\d+)?',text)}
    unknown=sorted(str(n) for n in nums-set(values.values()))
    ambiguous=[k for k,v in values.items() if v in nums and list(values.values()).count(v)>1]
    question='?' in text or '¿' in text
    only_question=question and text.strip().endswith('?') and not re.search(r'[.!]\s+¿',text)
    matches=sorted(k for k,v in values.items() if v in nums and k not in ambiguous)
    return dict(numbers=matches,unverified=unknown,collisions=ambiguous,question=question,
                credited=[] if unknown or only_question else matches)
def respond(task,n,ev,missing):
    key,_,_,hint=task
    if n==1 and key in CORRECTIONS:return hint
    if ev['unverified']:
        return 'Revisá las cifras de la lectura, por favor. Necesito '+', '.join(NAMES[k] for k in missing)+'.'
    if n==1 and (not ev['credited'] or ev['question']):return hint
    if n==1 and len(missing)==len(task[2].split()):return hint
    return 'Me falta saber '+', '.join(NAMES[k] for k in missing)+'. ¿Me lo pasás?'
def run():
    start=utc()
    folder=ROOT/(ID+'-'+start.strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    def write(name,text):
        (folder/name).write_text(text,encoding='utf8')
    def dump(obj):return json.dumps(obj,ensure_ascii=False,indent=2)
    write('protocol.md',PROTOCOL)
    write('settings.json',dump(dict(prompt=PROMPT,settings=SETTINGS,tasks=TASKS)))
    (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
    trace=folder/'turns.jsonl'
    trace.touch()
    rows=[]
    sessions=[]
    summary=dict(id=ID,start=start.isoformat(),python=platform.python_version(),status='PARTIAL',dispatch_count=0)
    try:
        model=call('/v1/models')['data'][0]['id']
        summary['model']=model
        if 'qwen3-4b' not in model.lower():raise RuntimeError('Se esperaba Qwen3-4B en 18081')
        facts=snapshot()
        write('snapshot.json',dump(dict(utc=utc().isoformat(),unit='GiB',values=facts,names=NAMES)))
        print(ID,model,flush=True)
        for task in TASKS:
            key,user,goal,_=task
            missing=goal.split()
            hist=[dict(role='system',content=system(facts))]
            session=dict(id=key,goal=goal,turns=0,candidate=False)
            sessions.append(session)
            for n in (1,2,3):
                hist.append(dict(role='user',content=user))
                r=dict(id=key,turn=n,utc=utc().isoformat(),user=user)
                session['turns']=n
                t=time.perf_counter()
                try:
                    data=call('/v1/chat/completions',dict(SETTINGS,messages=hist))
                    choice=data['choices'][0]
                    answer=choice['message']['content']
                    r.update(answer=answer,finish=choice.get('finish_reason'),usage=data.get('usage'))
                    if not isinstance(answer,str) or not answer.strip() or r['finish']=='length':
                        raise ValueError('Empty or truncated answer')
                    ev=evidence(answer,facts)
                    r.update(ev)
                    forced=n==1 and key in CORRECTIONS
                    if not forced:missing=[k for k in missing if k not in ev['credited']]
                    r.update(missing=missing.copy(),correction_next=forced)
                    if not missing:
                        session['candidate']=True
                        break
                    if n<3:
                        hist.append(dict(role='assistant',content=answer))
                        user=respond(task,n,ev,missing)
                except (Exception,KeyboardInterrupt) as exc:
                    r['error']=type(exc).__name__+' '+str(exc)
                    if isinstance(exc,KeyboardInterrupt):raise
                    if rows and rows[-1].get('error'):raise RuntimeError('Dos errores consecutivos') from exc
                    break
                finally:
                    r['ms']=round((time.perf_counter()-t)*1000,2)
                    rows.append(r)
                    with trace.open('a',encoding='utf8') as out:out.write(json.dumps(r,ensure_ascii=False)+'\n')
            print(key,'|',session['turns'],'turnos |','CANDIDATO' if session['candidate'] else 'REVISAR',flush=True)
        summary['status']='TECHNICAL_ERRORS' if any('error' in r for r in rows) else 'PENDING_REVIEW'
    except (Exception,KeyboardInterrupt) as exc:
        summary['error']=type(exc).__name__+' '+str(exc)
        print(summary['error'])
    finally:
        normal=[s for s in sessions if s['id'] not in CORRECTIONS]
        first=sum(s['candidate'] and s['turns']==1 for s in normal)
        summary.update(end=utc().isoformat(),elapsed_s=round((utc()-start).total_seconds(),2),
            turns=len(rows),sessions=sessions,first_candidates=[first,len(normal)],
            recovery_candidates=[sum(s['candidate'] for s in normal)-first,len(normal)-first],
            correction_candidates=[sum(s['candidate'] for s in sessions if s['id'] in CORRECTIONS),len(sessions)-len(normal)],
            candidate_count=sum(s['candidate'] for s in sessions),
            question_flags=sum(bool(r.get('question')) for r in rows),
            numeric_flags=sum(bool(r.get('unverified')) for r in rows),
            median_ms=statistics.median(r['ms'] for r in rows) if rows else None)
        write('summary.json',dump(summary))
        report=['# 007-H | '+summary['status'],'','Numeric matches require semantic review.']
        for s in sessions:
            report.extend(['','## '+s['id']+' | '+s['goal'],''])
            for r in rows:
                if r['id']==s['id']:
                    report.extend(['User — '+r['user'],'','Albert — '+str(r.get('answer',r.get('error'))),''])
        write('review.md','\n'.join(report))
        write('manifest.json',dump({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}))
        path=folder.with_suffix('.zip')
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        print(summary['status'],'| Candidatos:',summary['candidate_count'],'/12')
        print('ZIP:',path)
if __name__=='__main__':run()
