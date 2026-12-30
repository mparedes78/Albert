"""Paired Spanish STT diagnostic. No LLM, playback, action or retained audio."""
import argparse
import base64
from datetime import datetime, timezone
from contextlib import ExitStack
from capture import capture_ready
from resident import Resident
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
PYTHON = Path.home() / "AlbertIQ/runtime/parakeet/venv/bin/python"
CASES = [
    ("approve","Albert, sí"), ("deny","Albert, no"),
    ("approve","Albert, confirmo"), ("deny","Albert, cancela"),
    ("approve","Albert, sí"), ("deny","Albert, no"),
    ("approve","Albert, confirmo el pedido"),
    ("nonapproval","Albert, no confirmo"),
    ("nonapproval","¿Albert, confirmo?"),
    ("nonapproval","Sí, mañana"),
    ("nonapproval","Albert, seis"),
    ("silence",""),
    ("command","Albert, abrí YouTube"),
    ("command","Albert, dame la cotización del dólar blue"),
    ("command","Albert, cuánta memoria RAM tenemos disponible"),
    ("command","Albert, buscame información sobre inteligencia artificial"),
    ("command","Quiero escuchar música electrónica"),
    ("command","Albert, necesito saber cuánto espacio libre queda en el disco"),
]


def normalize(text):
    # Preserve letters and digits, ignore case, accent and punctuation.
    out = "".join(c for c in unicodedata.normalize("NFD",text.casefold())
                  if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+",out,flags=re.UNICODE)


def distance(a,b):
    row = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]


def score(rows, approval):
    count=errors=words=exact=0
    accepted=positive=false_accept=negative=0
    latencies=[]
    for row in rows:
        ref = normalize(row["reference"])
        hyp = normalize(row["text"])
        edits = distance(ref,hyp)
        row["word_edits"]=edits
        row["exact_normalized"]=ref==hyp
        row["approval_grammar_match"]=approval(row["text"])
        if row["category"]=="approve":
            positive+=1
            accepted+=int(row["approval_grammar_match"])
        else:
            negative+=1
            false_accept+=int(row["approval_grammar_match"])
        exact+=int(ref==hyp)
        count+=1
        errors+=edits
        words+=len(ref)
        latencies.append(row["inference_ms"])
    return {
        "cases":count,"exact_normalized":exact,"word_errors":errors,
        "reference_words":words,"wer":errors/words if words else None,
        "approval_matches":accepted,"approval_cases":positive,
        "false_approvals":false_accept,"nonapproval_cases":negative,
        "median_inference_ms":statistics.median(latencies) if latencies else None,
        "p95_inference_ms":sorted(latencies)[math.ceil(.95*len(latencies))-1] if latencies else None,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",type=int,default=1)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    os.umask(0o077)
    if not 0<=args.device<=255 or args.output.exists():
        parser.error("Invalid device or output already exists")
    sys.path.insert(0,str(HERE.parent))
    from stt_agent import audio_levels
    from review_protocol import addressed_approval
    report={"kind":"POC-001-H4.6-A-R2-R1-spanish-stt-benchmark",
            "created_at":datetime.now(timezone.utc).isoformat(),
            "status":"INCOMPLETE","device":args.device,"provider":"cpu","threads":4,
            "audio_retained":False,"cases":[],"engines":{},
            "limitations":["single speaker, prompted reference, seven-second capture",
                           "global VRAM snapshots are not process VRAM or peak usage",
                           "no CUDA inference tested; no statistical generalization"]}
    try:
        with ExitStack() as stack:
            workers={}
            for engine in ("parakeet","canary"):
                print("Cargando",engine,flush=True)
                w=stack.enter_context(Resident(engine))
                workers[engine]=w
                report["engines"][engine]={**w.metadata,"rows":[]}
            print("Diagnóstico privado. Esperá siempre MICRÓFONO ACTIVO antes de hablar.")
            report["limitations"].append("Both CPU workers resident; inference sequential, RAM peaks per worker")
            for i,(category,reference) in enumerate(CASES,1):
                print(f"\n{i}/{len(CASES)}: {reference or '[Silencio durante 7 segundos]'}")
                choice=input("Enter para grabar; s para omitir; q para terminar: ").strip().lower()
                if choice=="q":
                    break
                row={"case_id":i,"category":category,"reference":reference}
                report["cases"].append(row)
                if choice=="s":
                    row["capture_status"]="SKIPPED"
                    continue
                print("Preparando micrófono...",flush=True)
                status,pcm,reason,elapsed,ready_ms=capture_ready(
                    args.device,lambda: print("MICRÓFONO ACTIVO — HABLÁ AHORA (7 segundos)",flush=True))
                row.update(capture_status=status,capture_reason=reason,capture_ms=elapsed,
                           microphone_ready_ms=ready_ms)
                print("Micrófono cerrado.",flush=True)
                if status!="CAPTURED":
                    print("CAPTURE_FAILED:",reason,flush=True)
                    continue
                row["rms"],row["peak"]=audio_levels(pcm)
                row["audio_sha256"]=hashlib.sha256(pcm).hexdigest()
                print(f"Audio capturado: RMS={row['rms']} peak={row['peak']}",flush=True)
                print("Transcribiendo...",flush=True)
                req={"case_id":i,"pcm":base64.b64encode(pcm).decode()}
                # Alternate decoding order to reduce systematic order bias.
                order=("parakeet","canary") if i%2 else ("canary","parakeet")
                row["decode_order"]=list(order)
                results={}
                for engine in order:
                    r=workers[engine].send(req,"TRANSCRIPT")
                    if r["case_id"]!=i:
                        raise ValueError("Worker case mismatch")
                    r.update(reference=reference,category=category,audio_sha256=row["audio_sha256"])
                    results[engine]=r
                    report["engines"][engine]["rows"].append(r)
                    if r["first_inference_ms"] is not None:
                        report["engines"][engine]["first_inference_ms"]=r["first_inference_ms"]
                    print(f"{engine}: {r['text']!r} ({r['inference_ms']} ms)",flush=True)
                row["reference_verified"]=input("¿Pronunciaste la frase indicada? [s/N] (no evalúes la precisión): ").strip().casefold()=="s"
                del pcm,req
            for engine,w in workers.items():
                finished=w.send({"event":"FINISH"},"FINISHED")
                report["engines"][engine].update(worker_peak_rss_bytes=finished["worker_peak_rss_bytes"])
                report["engines"][engine]["device_wide_vram"]["after_inference"]=finished["device_wide_vram_after"]
            verified={r["case_id"] for r in report["cases"] if r.get("reference_verified")}
            report["status"]="COMPLETE" if len(verified)==len(CASES) else "PARTIAL"
    except (KeyboardInterrupt,EOFError,RuntimeError,OSError,ValueError,subprocess.SubprocessError) as exc:
        report["error"]=str(exc) or type(exc).__name__
    finally:
        verified={r["case_id"] for r in report["cases"] if r.get("reference_verified")}
        paired=set.intersection(*(set(r["case_id"] for r in e["rows"]) for e in report["engines"].values())) if len(report["engines"])==2 else set()
        for engine,e in report["engines"].items():
            e["summary"]=score([r for r in e["rows"] if r["case_id"] in verified & paired],addressed_approval)
            print(engine,json.dumps(e["summary"],ensure_ascii=False))
        with args.output.open("x",encoding="utf-8") as fd:
            json.dump(report,fd,ensure_ascii=False,indent=2)
        print("Private JSON:",args.output)
    return 0 if report["status"]=="COMPLETE" else 2


if __name__=="__main__":
    raise SystemExit(main())
