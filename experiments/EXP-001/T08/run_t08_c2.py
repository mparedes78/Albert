"""EXP-001 T08-C.2 v0.1.0 | exploratory local HTTP benchmark, Python 3.10+."""
import concurrent.futures as cf
import ctypes, datetime as dt, hashlib, http.client, json, math, os, pathlib, platform
import statistics, subprocess, sys, threading, time, csv
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent
P = json.loads((ROOT/'profile.json').read_text(encoding='utf-8-sig'))
LIMIT = P['limits']
CLOCK = time.perf_counter_ns
def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(path)

def shell(*args):
    return subprocess.check_output(args, timeout=6).replace(b'\x00',b'').decode('utf8','replace').strip()

def sample():
    class Memory(ctypes.Structure):
        _fields_ = [('length',ctypes.c_uint32),('load',ctypes.c_uint32)] + [
            (name,ctypes.c_uint64) for name in 'total avail page free_page virtual free_virtual ext'.split()]
    mem = Memory()
    mem.length = ctypes.sizeof(mem)
    require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)), 'Host RAM unavailable')
    args = 'memory.free,temperature.gpu,clocks_event_reasons.hw_thermal_slowdown,clocks_event_reasons.sw_thermal_slowdown'
    gpu,temp,hw,sw = [x.strip() for x in shell('nvidia-smi','-i','0','--query-gpu='+args,'--format=csv,noheader,nounits').split(',')]
    require({hw,sw} <= {'Active','Not Active'},'Unknown thermal state')
    info = shell('wsl.exe','-d','Ubuntu-24.04','--','cat','/proc/meminfo')
    fields = {line.split(':')[0]:int(line.split()[1]) for line in info.splitlines() if ':' in line}
    return dict(utc=utc(),host_mib=mem.avail/1048576,guest_mib=fields['MemAvailable']/1024,
                swap_mib=(fields['SwapTotal']-fields['SwapFree'])/1024,vram_mib=float(gpu),
                gpu_c=float(temp),hw=hw,sw=sw)

def check(s, since):
    for field,key in [('host_mib','host_free_min_MiB'),('vram_mib','vram_free_min_MiB'),('guest_mib','guest_available_min_MiB')]:
        require(s[field]>=LIMIT[key],field+' reserve breached')
    if 'Active' in (s['hw'],s['sw']):
        since = since or time.monotonic()
        require(time.monotonic()-since<LIMIT['sustained_thermal_slowdown_stop_s'],'Sustained thermal slowdown')
        return since
    return None

def request_http(url, body=None, barrier=None):
    u = urlsplit(url)
    require(u.hostname=='127.0.0.1' and u.scheme=='http' and u.port in (18081,11434),'Unexpected endpoint')
    conn = http.client.HTTPConnection(u.hostname,u.port,timeout=P['timeout_s'])
    payload = None if body is None else json.dumps(body).encode()
    try:
        if barrier:
            barrier.wait(5)
        start = CLOCK()
        conn.request('GET' if payload is None else 'POST',u.path,payload,{'Content-Type':'application/json'})
        response = conn.getresponse()
        raw = response.read()
        end = CLOCK()
        require(response.status==200, f'{u.path} HTTP {response.status}: {raw[:200]}')
        return start,end,json.loads(raw)
    finally:
        conn.close()

def residency():
    models = request_http('http://127.0.0.1:11434/api/ps')[2]['models']
    m = next((x for x in models if x['name']==P['embedding']['request']['model']),None)
    require(m and m['size_vram']==0 and m['digest'].split(':')[-1].startswith(P['embedding']['model_id_prefix']),
            'EmbeddingGemma missing, changed or not CPU-only')
    return m['digest']

def summarize(rows):
    result = {}
    for mode in 'ABCD':
        batch = [r for r in rows if r['mode']==mode]
        result[mode] = {'n':len(batch)}
        for key in ('wall_ms','q_ms','e_ms','q_tps','http_overlap_ms'):
            values = [r[key] for r in batch if r.get(key) is not None]
            if values:
                result[mode]['median_'+key] = round(statistics.median(values),3)
    return result

def run(out):
    out.mkdir(parents=True)
    rows, samples, errors = [], [], []
    stop = threading.Event()
    state = dict(start=utc(),status='STARTED',python=platform.python_version(),platform=platform.system(),
                 placement='CUDA requested, layer count unverified',scope='Client HTTP intervals only')
    save(out/'status.json',state)
    save(out/'profile.json',P)
    (out/'runner.py.txt').write_bytes(pathlib.Path(__file__).read_bytes())
    def record(s):
        samples.append(s)
        with (out/'telemetry.jsonl').open('a',encoding='utf8') as f:
            print(json.dumps(s),file=f)
    def monitor():
        since = None
        try:
            while not stop.wait(0.8):
                s = sample()
                record(s)
                since = check(s,since)
        except Exception as exc:
            errors.append(str(exc))
            stop.set()
    def guard():
        require(not errors,'Telemetry: '+str(errors))
    thread = threading.Thread(target=monitor,daemon=True)
    def trial(mode, block, pool):
        guard()
        residency()
        guard()
        label = f'{block}-{mode}'
        print('Starting',label,utc(),flush=True)
        save(out/'current.json',dict(label=label,utc=utc()))
        def call(key,barrier=None):
            guard()
            return request_http(P[key]['endpoint'],P[key]['request'],barrier)
        q = e = None
        if mode=='D':
            gate = threading.Barrier(2)
            a,b = [pool.submit(call,key,gate) for key in ('qwen','embedding')]
            q,e = a.result(),b.result()
        else:
            if mode in 'AC':
                q = call('qwen')
            if mode in 'BC':
                e = call('embedding')
        active = [x for x in (q,e) if x]
        origin = min(x[0] for x in active)
        r = dict(block=block,mode=mode,end_utc=utc(),wall_ms=(max(x[1] for x in active)-origin)/1e6)
        for k,x in [('q',q),('e',e)]:
            if x:
                r[k+'_http']=200
                r[k+'_start_ns'],r[k+'_end_ns']=x[:2]
                r[k+'_ms']=(x[1]-x[0])/1e6
        if q:
            data = q[2]
            answer = data['choices'][0]['message']['content']
            require(answer.strip() and data['usage']['completion_tokens']>0,'Empty completion')
            r.update(q_tokens=data['usage']['completion_tokens'],q_tps=data.get('timings',{}).get('predicted_per_second'),
                     answer_sha256=hashlib.sha256(answer.encode()).hexdigest())
        if e:
            vectors = e[2]['embeddings']
            require(len(vectors)==16 and all(len(v)==768 and all(math.isfinite(n) for n in v) for v in vectors),'Invalid embeddings')
            r.update(vectors=16,dimensions=768,e_load_ms=e[2]['load_duration']/1e6,e_total_ms=e[2]['total_duration']/1e6)
        if q and e:
            r['http_overlap_ms']=max(0,min(q[1],e[1])-max(q[0],e[0]))/1e6
        save(out/(label+'.json'),r)
        guard()
        if block:
            rows.append(r)
        print(label,round(r['wall_ms'],2),'ms',flush=True)
    try:
        s=sample()
        record(s)
        require(check(s,None) is None,'Thermal slowdown at start')
        require(request_http('http://127.0.0.1:18081/health')[2]['status']=='ok','Qwen not ready')
        state['model_info']=request_http('http://127.0.0.1:18081/v1/models')[2]['data'][0]['id']
        require('qwen3-4b-q4_k_m' in state['model_info'].lower(),'Check Qwen model identity')
        require(P['embedding']['request']['options']['num_gpu']==0,'CPU profile required')
        thread.start()
        with cf.ThreadPoolExecutor(max_workers=2) as pool:
            # Restore residency if keep_alive expired. Exclude both warm-ups.
            request_http(P['embedding']['endpoint'],P['embedding']['request'])
            state['embedding_digest']=residency()
            trial('A',0,pool)
            for i in range(5):
                order = 'ABCD'
                for mode in order[i%4:]+order[:i%4]:
                    trial(mode,i+1,pool)
        residency()
        stop.set()
        thread.join()
        guard()
        s=sample()
        record(s)
        require(check(s,None) is None,'Thermal slowdown at end')
        require(len(rows)==20,'Incomplete matrix')
        state['status']='COLLECTED' if all(r['http_overlap_ms']>0 for r in rows if r['mode']=='D') else 'OVERLAP_INCONCLUSIVE'
    except BaseException as exc:
        state.update(status='STOPPED',reason=repr(exc))
        raise
    finally:
        stop.set()
        if thread.is_alive():
            thread.join()
        state.update(end=utc(),count=len(rows),monitor_errors=errors,samples=len(samples))
        if samples:
            state['minima']={k:min(s[k] for s in samples) for k in ('host_mib','guest_mib','vram_mib')}
            state['peak_gpu_c']=max(s['gpu_c'] for s in samples)
        if rows:
            with (out/'measurements.csv').open('w',newline='',encoding='utf8') as f:
                w=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
                w.writeheader()
                w.writerows(rows)
        save(out/'status.json',state)
        save(out/'summary.json',summarize(rows))
        print(out, json.dumps(state,indent=2),json.dumps(summarize(rows),indent=2))

if __name__=='__main__':
    require(os.name=='nt','Run from Windows Python, not WSL')
    run(ROOT/'runs'/('T08-C2-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')))
