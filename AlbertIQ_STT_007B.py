"""INTENT-E2E-007-B | Offline Spanish microphone test, Windows x64, Python 3.10+."""
import ctypes as c, datetime as dt, hashlib, json, os, re, subprocess, tempfile, time
import unicodedata, wave, zipfile, sys, math, array
from pathlib import Path
ROOT=Path("C:/AlbertIQ")
MODEL_HASH='60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe'
FILES={'ggml-base.dll': '8d39c07aa87336605b9f635a620dca54717a05ee469a0a8360a98548c13f79f0', 'ggml-cpu-alderlake.dll': 'ad8f82b0844638d32ae3430164253c2959c6ced3df91dfe537bf4a4659a78192', 'ggml-cpu-cannonlake.dll': 'ee77279108cabd969f343d59e1b276cd4865e253fd9a95ff2964a3ffc8deb1e1', 'ggml-cpu-cascadelake.dll': '5fc36128c3fd4bdd9695a15a6fb107f0ddae8dfdfff5ebeb2c164cb86fab6c44', 'ggml-cpu-haswell.dll': '4f73242546d21ac9d969d7f0b65b59425b6735f200a282217e4bcdb1241b7412', 'ggml-cpu-icelake.dll': '0c81fb0c1eb667d16704db6769746452204765948e0acccf5a4ac0c24d48de87', 'ggml-cpu-sandybridge.dll': '7359322839c10611644a5f4905ae2bf94727f0d75199f7952c0156bbc07428a4', 'ggml-cpu-skylakex.dll': '1677c24c9dfc47e78af1a23151c39d7275198bc6195c6d3c6b303ab845527d48', 'ggml-cpu-sse42.dll': '12750ca1f363f89aac65897eec07e263f529fd4935d0ee12922663c7904b95e2', 'ggml-cpu-x64.dll': 'c693e520294a5c4c664676d32a5adbd4dd4afc737abd7f722299833d46807ad1', 'ggml.dll': '854b3c776bf7b5dfe12dc64206a81fece241582d49adff87346b934e1f006361', 'llama.dll': '17b4ba358feaf56560c89842ad8466af79bd34101e2e5e66d0dac069f4b648c2', 'parakeet.dll': 'b6eee996231ea539416e252b84504930231d3dcf7a86df5d89e1ed25b3fd4dfa', 'SDL2.dll': 'de23db1694a3c7a4a735e7ecd3d214b2023cc2267922c6c35d30c7fc7370d677', 'whisper-cli.exe': '5d6dfed3346283b7deda6059540903c9fcffb438bdb9691dbbef8703215e74ab', 'whisper.dll': '9b97c86cc0980bf630c673916b2ab7a3f8f591bc8ed59361210d21d111b61e79'}
PHRASES=['Computadora, ¿cuánta memoria tengo disponible?', 'Cerrá la ventana de prueba.', 'No cierres la ventana de prueba.']
DURATION=6
U,W,P=c.c_uint32,c.c_uint16,c.c_void_p
class Format(c.Structure):
    _pack_=1
    _fields_=[('tag',W),('channels',W),('rate',U),('bps',U),('align',W),('bits',W),('extra',W)]
class Header(c.Structure):
    _fields_=[('data',P),('length',U),('recorded',U),('user',P),('flags',U),('loops',U),('next',P),('reserved',P)]
class Caps(c.Structure):
    _fields_=[('mid',W),('pid',W),('version',U),('name',c.c_wchar*32),('formats',U),('channels',W),('reserved',W)]
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def now():return dt.datetime.now(dt.timezone.utc)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def winmm():
    require(sys.platform=='win32' and c.sizeof(Header)==48 and c.sizeof(Format)==18 and c.sizeof(Caps)==80,'Se requiere Windows x64')
    lib=c.WinDLL('winmm.dll')
    for name,args in dict(GetNumDevs=[],GetDevCapsW=[c.c_size_t,P,U],Open=[P,U,P,P,P,U],PrepareHeader=[P,P,U],AddBuffer=[P,P,U],Start=[P],Reset=[P],UnprepareHeader=[P,P,U],Close=[P],GetErrorTextW=[U,P,U]).items():
        fn=getattr(lib,'waveIn'+name)
        fn.argtypes=args
        fn.restype=U
    return lib
def ok(lib,code):
    if code:
        text=c.create_unicode_buffer(256)
        lib.waveInGetErrorTextW(code,text,256)
        raise RuntimeError(f'WinMM {code}: {text.value}')
def choose(lib):
    devices={}
    for i in range(lib.waveInGetNumDevs()):
        d=Caps()
        if not lib.waveInGetDevCapsW(i,c.byref(d),c.sizeof(d)):
            devices[i]=d.name
            print(i,d.name)
    require(devices,'No se encontró un micrófono activo.')
    while True:
        ans=input('Número del micrófono (q para salir): ').strip()
        if ans.lower()=='q':raise KeyboardInterrupt
        if ans.isdecimal() and int(ans) in devices:return int(ans),devices[int(ans)]
def record(lib,idx):
    fmt=Format(1,1,16000,32000,2,16,0)
    buf=c.create_string_buffer(DURATION*32000)
    hdr=Header(c.addressof(buf),c.sizeof(buf))
    handle=P()
    prepared=False
    ok(lib,lib.waveInOpen(c.byref(handle),idx,c.byref(fmt),None,None,0))
    args=(handle,c.byref(hdr),c.sizeof(hdr))
    try:
        ok(lib,lib.waveInPrepareHeader(*args))
        prepared=True
        ok(lib,lib.waveInAddBuffer(*args))
        ok(lib,lib.waveInStart(handle))
        print('HABLÁ AHORA (6 segundos)',flush=True)
        end=time.monotonic()+DURATION+4
        while not hdr.flags & 1:
            require(time.monotonic()<end,'Tiempo de captura agotado')
            time.sleep(.025)
    finally:
        codes=[lib.waveInReset(handle)]
        if prepared:codes.append(lib.waveInUnprepareHeader(*args))
        codes.append(lib.waveInClose(handle))
        for code in codes:ok(lib,code)
    require(hdr.recorded==len(buf),'Captura incompleta')
    return buf.raw
def norm(text):
    return re.findall('[a-z0-9]+',''.join(x for x in unicodedata.normalize('NFD',text.casefold()) if not unicodedata.combining(x)))
def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):row.append(min(prev[j]+1,row[-1]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]
def transcribe(exe,model,pcm):
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'speech.wav'
        with wave.open(str(src),'wb') as w:
            w.setparams((1,2,16000,0,'NONE','not compressed'))
            w.writeframes(pcm)
        start=time.perf_counter()
        r=subprocess.run([str(exe),'-m',str(model),'-f',str(src),'-l','es','-t','4','-ng','-otxt','-of',str(Path(tmp)/'result')],cwd=exe.parent,capture_output=True,timeout=90)
        ms=round((time.perf_counter()-start)*1000,2)
        require(r.returncode==0,'Whisper exit '+str(r.returncode))
        require(re.search(rb'use gpu\s*=\s*0\b',r.stderr+r.stdout),'No se pudo verificar CPU')
        return (Path(tmp)/'result.txt').read_text(encoding='utf-8-sig').strip(),ms
def run(root):
    folder=root/'evidence'/'Speech'/('INTENT-E2E-007-B-'+now().strftime('%Y%m%dT%H%M%S%fZ'))
    folder.mkdir(parents=True)
    home=root/'tools'/'whisper-cpu'
    model=home/'ggml-base.bin'
    runtime=home/'b5907'
    exe=runtime/'whisper-cli.exe'
    rows=[]
    st=dict(test='INTENT-E2E-007-B',version='1.0',start=now().isoformat(),status='STOPPED',language='es',audio_in_zip=False,model_sha256=MODEL_HASH,seconds_per_clip=DURATION,criteria='All three normalized word sequences must match. Report aggregate word error rate. No command execution.')
    try:
        require(sha(model)==MODEL_HASH,'El modelo difiere de 007-A')
        require({p.name:sha(p) for p in runtime.iterdir()}==FILES,'El runtime difiere de 007-A')
        lib=winmm()
        print('Prueba de voz local. El ZIP incluye texto y métricas. No ejecuta órdenes ni incluye grabaciones.')
        idx,st['device']=choose(lib)
        for i,phrase in enumerate(PHRASES,1):
            print(f'\n[{i}/3] {phrase}')
            if input('Enter para grabar o q para salir: ').strip().lower()=='q':raise KeyboardInterrupt
            row=dict(id=i,utc=now().isoformat(),expected=phrase)
            rows.append(row)
            pcm=record(lib,idx)
            print('Captura finalizada. Transcribiendo...',flush=True)
            values=array.array('h',pcm)
            peak=max(map(abs,values))
            row.update(peak=peak,rms=round(math.sqrt(sum(x*x for x in values)/len(values)),2))
            require(peak>0,'La señal es nula. Revisá el micrófono elegido.')
            text,ms=transcribe(exe,model,pcm)
            errors=distance(norm(phrase),norm(text))
            row.update(text=text,transcription_ms=ms,word_errors=errors,exact=errors==0)
            print('Whisper >',text or '[sin texto]')
        st['matched']=sum(r['exact'] for r in rows)
        st['wer']=sum(r['word_errors'] for r in rows)/sum(len(norm(p)) for p in PHRASES)
        st['negation_no_present']='no' in norm(rows[-1]['text'])
        st['status']='PASS' if st['matched']==len(PHRASES) else 'DEVIATION'
    except (Exception,KeyboardInterrupt) as e:
        st['error']=type(e).__name__+' '+str(e)[:200]
        print(st['error'])
    finally:
        st.update(end=now().isoformat(),completed=sum('exact' in r for r in rows))
        (folder/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        (folder/'events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf8')
        (folder/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        (folder/'manifest.json').write_text(json.dumps({p.name:sha(p) for p in folder.iterdir()},indent=2),encoding='utf8')
        arc=folder.with_suffix('.zip')
        with zipfile.ZipFile(arc,'x',zipfile.ZIP_DEFLATED) as z:
            for p in folder.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(arc) as z:require(z.testzip() is None,'ZIP error')
        print(st['status'],'\nZIP:',arc)
    return st
if __name__=='__main__':run(ROOT)
