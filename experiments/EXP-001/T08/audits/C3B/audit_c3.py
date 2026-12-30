"""Run with Python 3.10+ and the evidence ZIP as the first argument. No archive code is executed."""
import sys, csv, json, hashlib, zipfile, statistics as s, datetime as dt
from pathlib import Path
if not __debug__: raise RuntimeError("Run without -O")
path=Path(sys.argv[1])
sha=lambda data:hashlib.sha256(data).hexdigest()
z=zipfile.ZipFile(path)
assert z.testzip() is None
f={i.replace(chr(92),'/').split('/')[-1]:z.read(i) for i in z.namelist()}
assert len(f)==len(z.namelist())==28
j=lambda name:json.loads(f[name+'.json'])
st=j('status')
p=j('profile')
summary=j('summary')
print('ZIP SHA256',sha(path.read_bytes()))
print('Runner',sha(f['runner.py.txt']))
print('Profile',sha(json.dumps(p,sort_keys=True).encode()))
data={}
prev=0
for i,row in enumerate(csv.DictReader(f['measurements.csv'].decode().splitlines())):
 b=i//4+1
 m='ABCD'[(b-1+i%4)%4]
 r=j(f'{b}-{m}')
 assert {k:v for k,v in row.items() if v!=''}=={k:str(v) for k,v in r.items()}
 assert r['block']==b and r['mode']==m
 keys={'A':'q','B':'e','C':'qe','D':'qe'}[m]
 starts=[]; ends=[]
 for k in keys:
  a=r[k+'_start_ns']; e=r[k+'_end_ns']
  assert r[k+'_http']==200 and a<e and (e-a)/1e6==r[k+'_ms']
  starts.append(a);ends.append(e)
 assert min(starts)>prev and (max(ends)-min(starts))/1e6==r['wall_ms']
 prev=max(ends)
 if 'e' in keys: assert r['vectors']==16 and r['dimensions']==768
 if len(keys)==2:
  assert max(0,min(ends)-max(starts))/1e6==r['http_overlap_ms']
  assert (ends[0]<=starts[1]) if m=='C' else (r['http_overlap_ms']>0)
 data[b,m]=r
assert len(data)==st['count']==20 and st['status']=='COLLECTED'
assert j('0-A')['block']==0
for m in 'ABCD':
 rr=[data[b,m] for b in range(1,6)]
 assert summary[m]['n']==len(rr)
 for k,v in summary[m].items():
  if k!='n':assert round(s.median(r[k[7:]] for r in rr),3)==v
 x=[r['wall_ms'] for r in rr]
 print(m, 'median, mean, SD, CV%, min, max:',*[round(v,4) for v in (s.median(x),s.mean(x),s.stdev(x),100*s.stdev(x)/s.mean(x),min(x),max(x))])
q=[r for r in data.values() if 'q_http' in r]
print('Qwen tokens, distinct digests',set(r['q_tokens'] for r in q),len(set(r['answer_sha256'] for r in q)))
print('Overlap fractions',[r['http_overlap_ms']/r['e_ms'] for r in data.values() if r['mode']=='D'])
g=[data[b,'C']['wall_ms']-data[b,'D']['wall_ms'] for b in range(1,6)]
print('Paired savings ms',g,s.median(g))
print('Paired relative median',s.median(100*g[b-1]/data[b,'C']['wall_ms'] for b in range(1,6)))
T=[json.loads(v) for v in f['telemetry.jsonl'].splitlines()]
assert len(T)==st['samples']>0 and not st['monitor_errors']
times=[dt.datetime.fromisoformat(t['utc']) for t in T]
assert dt.datetime.fromisoformat(st['start'])<=times[0]<times[-1]<=dt.datetime.fromisoformat(st['end'])
gaps=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
assert min(gaps)>0
print('Sample gaps median/max',s.median(gaps),max(gaps))
for k in T[0]:
 if k!='utc': print(k,min(t[k] for t in T),max(t[k] for t in T))
for k,l in zip(['host_mib','guest_mib','vram_mib'],['host_free_min_MiB','guest_available_min_MiB','vram_free_min_MiB']):
 assert min(t[k] for t in T)==st['minima'][k]>=p['limits'][l]
assert max(t['gpu_c'] for t in T)==st['peak_gpu_c']
print('Internal consistency checks passed')
