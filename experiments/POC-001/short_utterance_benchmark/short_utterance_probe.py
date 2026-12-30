"""H4.6-B paired signal optimization; no agents, no retained audio."""
import argparse
import base64
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

from resident import Resident
from signal_profiles import PROFILES,transform

HERE=Path(__file__).resolve().parent
CASES=[
    ("approve","Albert, sí"),("deny","Albert, no"),
    ("approve","Albert, confirmo"),("deny","Albert, cancela"),
    ("approve","Albert, sí"),("nonapproval","Sí"),
    ("nonapproval","No"),("nonapproval","Confirmo"),
    ("nonapproval","Albert, no confirmo"),("nonapproval","¿Albert, confirmo?"),
    ("nonapproval","Albert, seis"),("silence",""),
    ("approve","Albert, sí"),("deny","Albert, no"),
    ("approve","Albert, confirmo el pedido"),("nonapproval","Sí, mañana"),
    ("nonapproval","No confirmo"),("silence",""),
    ("command","Albert, abrí YouTube"),("command","Albert, dame la cotización del dólar"),
]

def summarize(report,score,normalize,approval):
    verified={r["case_id"] for r in report["captures"] if r.get("reference_verified")}
    paired=verified.intersection(*(set(r["case_id"] for r in rows) for rows in report["profiles"].values()))
    report["paired_verified_cases"]=len(paired)
    summaries={}
    for name,rows in report["profiles"].items():
        selected=[r for r in rows if r["case_id"] in paired]
        out=score(selected,approval)
        yes=[r for r in selected if normalize(r["reference"])==["albert","si"]]
        deny=[r for r in selected if r["category"]=="deny"]
        silent=[r for r in selected if r["category"]=="silence"]
        short=[r for r in selected if 0<len(normalize(r["reference"]))<=3]
        out.update(yes_exact=sum(r["exact_normalized"] for r in yes),yes_cases=len(yes),
                   deny_exact=sum(r["exact_normalized"] for r in deny),deny_cases=len(deny),
                   silence_hallucinations=sum(bool(r["text"]) for r in silent),silence_cases=len(silent),
                   short_exact=sum(r["exact_normalized"] for r in short),short_cases=len(short),
                   median_preprocess_ms=statistics.median(r["preprocess_ms"] for r in selected) if selected else None)
        summaries[name]=out
    report["summaries"]=summaries

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",type=int,default=1)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    os.umask(0o077)
    if not 0<=args.device<=255 or args.output.exists():
        parser.error("Invalid device or output already exists")
    # Reuse the previously validated R1 capture bridge and scoring implementation.
    sys.path.extend([str(HERE.parent/"spanish_stt_benchmark_r1"),str(HERE.parent)])
    from capture import capture_ready
    from benchmark import score,normalize
    from review_protocol import addressed_approval
    report={"kind":"POC-001-H4.6-B-short-utterance-optimization",
            "created_at":datetime.now(timezone.utc).isoformat(),
            "status":"INCOMPLETE","provider":"cpu","threads":4,"device":args.device,
            "audio_retained":False,"dispatch_enabled":False,"captures":[],
            "profile_definitions":PROFILES,"profiles":{p:[] for p in PROFILES},
            "limitations":["single speaker, prompted references, exploratory sample",
                           "fixed seven-second capture; transforms vary decoder input only",
                           "single resident worker; RSS is cumulative, not profile-specific",
                           "device-wide VRAM snapshots not attributable to the worker",
                           "no CUDA, decoder sweep, hotwords or authorization changes",
                           "no independent validation; do not promote profile automatically"]}
    try:
        print("Cargando Parakeet...",flush=True)
        with Resident("parakeet") as w:
            report["worker"]=w.metadata
            names=list(PROFILES)
            print("Diagnóstico local: 20 frases, 8 perfiles. Esperá MICRÓFONO ACTIVO.",flush=True)
            for i,(category,reference) in enumerate(CASES,1):
                print(f"\n{i}/{len(CASES)}: {reference or '[SILENCIO durante 7 segundos]'}",flush=True)
                choice=input("Enter para grabar; s para omitir; q para salir: ").strip().lower()
                if choice=="q": break
                row={"case_id":i,"category":category,"reference":reference}
                report["captures"].append(row)
                if choice=="s":
                    row["capture_status"]="SKIPPED"; continue
                print("Preparando micrófono...",flush=True)
                status,pcm,reason,elapsed,ready=capture_ready(args.device,lambda:print(
                    "MICRÓFONO ACTIVO — HABLÁ AHORA (7 segundos)",flush=True))
                row.update(capture_status=status,capture_reason=reason,capture_ms=elapsed,microphone_ready_ms=ready)
                print("Micrófono cerrado.",flush=True)
                if status!="CAPTURED":
                    print("Captura fallida:",reason,flush=True); continue
                row["audio_sha256"]=hashlib.sha256(pcm).hexdigest()
                order=names[(i-1)%len(names):]+names[:(i-1)%len(names)]
                row["decode_order"]=order
                for name in order:
                    t=time.perf_counter_ns()
                    data,metrics=transform(pcm,name)
                    preprocess_ms=round((time.perf_counter_ns()-t)/1e6,3)
                    r=w.send({"case_id":i,"profile":name,"pcm":base64.b64encode(data).decode()},"TRANSCRIPT")
                    if r["case_id"]!=i or r["profile"]!=name: raise ValueError("Worker mismatch")
                    r.update(reference=reference,category=category,audio_sha256=row["audio_sha256"],
                             transformed_sha256=hashlib.sha256(data).hexdigest(),transform=metrics,
                             preprocess_ms=preprocess_ms)
                    report["profiles"][name].append(r)
                    print(f"{name:22} {r['text']!r} | {r['inference_ms']} ms | audio={metrics['audio_ms']} ms | gain={metrics['applied_gain']}x",flush=True)
                row["reference_verified"]=input("¿Dijiste exactamente la frase indicada (o hiciste silencio)? [s/N]: ").strip().lower()=="s"
                del pcm,data
            final=w.send({"event":"FINISH"},"FINISHED")
            report["worker"].update(final)
        report["status"]="COMPLETE" if len(report["captures"])==len(CASES) and all(r.get("reference_verified") for r in report["captures"]) else "PARTIAL"
    except (KeyboardInterrupt,EOFError,RuntimeError,OSError,ValueError,subprocess.SubprocessError) as exc:
        report["error"]=str(exc) or type(exc).__name__
    finally:
        summarize(report,score,normalize,addressed_approval)
        for name,s in report["summaries"].items():
            print(f"{name}: yes {s['yes_exact']}/{s['yes_cases']}; approvals {s['approval_matches']}/{s['approval_cases']}; false {s['false_approvals']}; WER={s['wer']}; median={s['median_inference_ms']} ms")
        with args.output.open("x",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
        print("Private JSON:",args.output)
    return 0 if report["status"]=="COMPLETE" else 2

if __name__=="__main__":
    raise SystemExit(main())
