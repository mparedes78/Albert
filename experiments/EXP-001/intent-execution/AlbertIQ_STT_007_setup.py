"""INTENT-E2E-007-A. Local Windows x64 CPU runtime preflight, no microphone capture."""
import datetime as dt,hashlib,json,os,platform,re,shutil,subprocess,sys,tempfile,time,urllib.request,wave,zipfile
from pathlib import Path

ROOT=Path('C:/AlbertIQ')
API='https://api.github.com/repos/ggml-org/whisper.cpp/releases/tags/'
BASE='https://github.com/ggml-org/whisper.cpp/releases/download/'
MODEL='https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin'
SHA='60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe'
def check(ok,why):
    if not ok:raise ValueError(why)
def now():return dt.datetime.now(dt.timezone.utc)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def get(url):
    r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AlbertIQ-STT-preflight/1.0'}),timeout=45)
    check(r.geturl().startswith('https://'),'HTTPS required')
    return r
def fetch(url,path,sha,size):
    if path.exists():
        check(digest(path)==sha,'Existing file differs: '+path.name)
        return
    check(0<size<350000000,'Unexpected download size')
    for attempt in range(2):
        try:
            with tempfile.TemporaryDirectory(dir=path.parent) as d:
                temp=Path(d)/'download.part'
                with get(url) as r,temp.open('wb') as f:
                    while block:=r.read(1048576):
                        f.write(block)
                        check(f.tell()<=size,'Oversized file')
                check(temp.stat().st_size==size and digest(temp)==sha,'Size or SHA-256 mismatch')
                temp.rename(path)
                return
        except OSError:
            if attempt:raise
            time.sleep(1)
def unpack(archive,dest):
    with zipfile.ZipFile(archive) as z:
        selected=[i for i in z.infolist() if i.filename.lower().endswith(('.dll','/whisper-cli.exe')) or i.filename.lower()=='whisper-cli.exe']
        check(sum(i.file_size for i in selected)<700000000,'Unexpected archive size')
        seen=set()
        for item in selected:
            name=item.filename.replace(chr(92),'/').split('/')[-1]
            check(re.fullmatch(r'[A-Za-z0-9_.+-]+',name) and name.lower() not in seen,'Invalid or duplicate binary')
            seen.add(name.lower())
            with z.open(item) as src,(dest/name).open('xb') as out:shutil.copyfileobj(src,out)
        check('whisper-cli.exe' in seen,'Missing whisper-cli.exe')
def run(root):
    stamp='INTENT-E2E-007-A-'+now().strftime('%Y%m%dT%H%M%S%fZ')
    out=root/'evidence'/'Speech'/stamp
    out.mkdir(parents=True)
    st=dict(start=now().isoformat(),id=stamp,status='STOPPED',python=platform.python_version(),attempts=[],microphone_used=False)
    stage='platform'
    try:
        check(sys.platform=='win32' and platform.machine().lower() in ('amd64','x86_64'),'Expected Windows x64')
        home=root/'tools'/'whisper-cpu'
        home.mkdir(parents=True,exist_ok=True)
        check(shutil.disk_usage(home).free>2*1024**3,'Less than 2 GiB free')
        stage='release'
        print('Verificando versión CPU x64...',flush=True)
        tag='b5907'
        url=BASE+tag+'/whisper-bin-x64.zip'
        sha='ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b'
        size=9168428
        st.update(tag=tag,binary_url=url,archive_sha256=sha,model_url=MODEL,model_sha256=SHA)
        stage='runtime'
        archive=home/(tag+'-cpu.zip')
        fetch(url,archive,sha,size)
        stage='model'
        print('Verificando Whisper Base multilingüe (148 MB)...',flush=True)
        model=home/'ggml-base.bin'
        fetch(MODEL,model,SHA,147951465)
        stage='extract'
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            dest=Path(tmp)/'bin'
            dest.mkdir()
            unpack(archive,dest)
            stage='smoke'
            print('Probando CPU con audio sintético, sin micrófono...',flush=True)
            wav=Path(tmp)/'silence.wav'
            with wave.open(str(wav),'wb') as w:
                w.setparams((1,2,16000,0,'NONE','not compressed'))
                w.writeframes(bytes(64000))
            exe=dest/'whisper-cli.exe'
            cmd=[str(exe),'-m',str(model),'-f',str(wav),'-l','es','-t','4','-ng','-otxt','-of',str(Path(tmp)/'probe')]
            r=subprocess.run(cmd,cwd=dest,capture_output=True,timeout=120)
            st['exit_code']=r.returncode
            (out/'probe.log').write_bytes(r.stderr+r.stdout)
            check(r.returncode==0 and (Path(tmp)/'probe.txt').is_file(),'CLI did not produce a transcript file')
            target=home/tag
            st['files']={p.name:digest(p) for p in dest.iterdir()}
            if target.exists():
                check({p.name:digest(p) for p in target.iterdir()}==st['files'],'Existing runtime differs')
            else:dest.rename(target)
            st.update(status='CPU_SMOKE_PASS',exe=str(target/'whisper-cli.exe'),model=str(model))
    except (Exception,KeyboardInterrupt) as e:
        st.update(stage=stage,error=type(e).__name__+' '+str(e)[:300])
        print(stage,st['error'])
    finally:
        st['end']=now().isoformat()
        (out/'summary.json').write_text(json.dumps(st,indent=2),encoding='utf8')
        (out/'runner.py.txt').write_bytes(Path(__file__).read_bytes())
        (out/'manifest.json').write_text(json.dumps({p.name:digest(p) for p in out.iterdir()},indent=2))
        path=out.with_suffix('.zip')
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            for p in out.iterdir():z.write(p,p.name)
        with zipfile.ZipFile(path) as z:check(z.testzip() is None,'Invalid evidence ZIP')
        print(st['status'],'\nZIP:',path)
    return st
if __name__=='__main__':sys.exit(0 if run(ROOT)['status']=='CPU_SMOKE_PASS' else 1)
