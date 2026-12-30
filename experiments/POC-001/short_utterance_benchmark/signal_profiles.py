"""Conservative, deterministic PCM transforms. No inferred authorization."""
from array import array
import math
import sys

RATE=16000
FRAME=320
MAX_PEAK=32760
PROFILES={
    "baseline": (1.0,None,None),
    "gain_2x": (2.0,None,None),
    "gain_4x": (4.0,None,None),
    "normalize_peak": ("normalize",None,None),
    "trim_200_300": (1.0,200,300),
    "trim_400_600": (1.0,400,600),
    "trim_600_1100": (1.0,600,1100),
    "gain4_trim400_600": (4.0,400,600),
}

def samples(pcm):
    if len(pcm)!=224000:
        raise ValueError("Expected seven seconds of PCM16 mono")
    a=array("h"); a.frombytes(pcm)
    if sys.byteorder!="little":
        a.byteswap()
    return a

def levels(a):
    return (round(math.sqrt(sum(x*x for x in a)/len(a)),3),max(abs(x) for x in a))

def speech_bounds(a):
    rms=[math.sqrt(sum(x*x for x in a[i:i+FRAME])/FRAME) for i in range(0,len(a),FRAME)]
    quiet=sorted(rms)[len(rms)//5]
    threshold=max(20.0,quiet*3,max(rms)*0.06)
    active=[i for i,v in enumerate(rms) if v>=threshold]
    if not active:
        return None,round(threshold,3)
    return (active[0]*FRAME,(active[-1]+1)*FRAME),round(threshold,3)

def transform(pcm,profile):
    gain,pre,post=PROFILES[profile]
    a=samples(pcm); start,end=0,len(a)
    original_rms,original_peak=levels(a)
    bounds,threshold=speech_bounds(a)
    if pre is not None and bounds is not None:
        start=max(0,bounds[0]-pre*RATE//1000)
        end=min(len(a),bounds[1]+post*RATE//1000)
        if end-start<6400:
            start,end=0,len(a)
    a=a[start:end]
    _,peak=levels(a)
    requested=min(8.0,16384/peak) if gain=="normalize" and peak>=32 else (1.0 if gain=="normalize" else gain)
    if peak<32:
        applied=1.0  # Do not amplify digital silence.
    else:
        applied=min(requested,MAX_PEAK/peak) if requested>1 else requested
    if applied!=1:
        a=array("h",(max(-32768,min(32767,round(v*applied))) for v in a))
    rms,peak=levels(a)
    if sys.byteorder!="little":
        a.byteswap()
    return a.tobytes(),{
        "requested_gain":requested,"applied_gain":round(applied,6),
        "input_rms":original_rms,"input_peak":original_peak,
        "output_rms":rms,"output_peak":peak,"start_ms":start*1000//RATE,
        "end_ms":end*1000//RATE,"audio_ms":(end-start)*1000//RATE,
        "speech_threshold_rms":threshold,"speech_bounds_found":bounds is not None}
