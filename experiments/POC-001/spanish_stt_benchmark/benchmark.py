"""Paired Spanish STT diagnostic. No LLM, playback, action or retained audio."""
import argparse
import base64
from datetime import datetime, timezone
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


def run_worker(engine, batch=None):
    cmd=[str(PYTHON),"-B",str(HERE/"worker.py"),engine]
    if batch is None:
        cmd.append("--check")
    p=subprocess.run(cmd,input=json.dumps(batch).encode() if batch is not None else b"",
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180,
                     env={**os.environ,"OMP_NUM_THREADS":"4","OPENBLAS_NUM_THREADS":"4"})
    if p.returncode:
        raise RuntimeError(f"{engine}: {p.stderr.decode(errors='replace')[-1200:]}")
    return json.loads(p.stdout)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",type=int,default=1)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    os.umask(0o077)
    if not 0<=args.device<=255 or args.output.exists():
        parser.error("Invalid device or output already exists")
    sys.path.insert(0,str(HERE.parent))
    from stt_agent import capture_input, audio_levels
    from review_protocol import addressed_approval
    for engine in ("parakeet","canary"):
        run_worker(engine)
    report={"kind":"POC-001-H4.6-A-R2-spanish-stt-benchmark",
            "created_at":datetime.now(timezone.utc).isoformat(),
            "status":"INCOMPLETE","device":args.device,"provider":"cpu","threads":4,
            "audio_retained":False,"cases":[],"engines":{},
            "limitations":["single speaker, prompted reference, seven-second capture",
                           "global VRAM snapshots are not process VRAM or peak usage",
                           "no CUDA inference tested; no statistical generalization"]}
    batch=[]
    try:
        print("Diagnóstico privado sin acciones. Leé exactamente cada frase. Esperá un segundo después de Enter.")
        for i,(category,reference) in enumerate(CASES,1):
            print(f"\n{i}/{len(CASES)}: {reference or '[Silencio durante 7 segundos]'}")
            choice = input("Enter para grabar; s para omitir; q para terminar: ").strip().lower()
            if choice == "q":
                break
            if choice == "s":
                report["cases"].append({"case_id":i,"category":category,"reference":reference,"capture_status":"SKIPPED"})
                continue
            # Explicitly check that the speaker used the provided reference.
            print("Grabando... (esperá un segundo)",flush=True)
            status,pcm,reason,elapsed=capture_input("vad-fixed","windows",args.device)
            row={"case_id":i,"category":category,"reference":reference,
                 "capture_status":status,"capture_reason":reason,"capture_ms":elapsed}
            if status=="CAPTURED":
                row["rms"],row["peak"]=audio_levels(pcm)
                row["audio_sha256"]=hashlib.sha256(pcm).hexdigest()
                print(f"RMS={row['rms']} peak={row['peak']}")
                row["reference_verified"]=input("¿Dijiste exactamente la frase (o hiciste silencio)? [s/N]: ").strip().casefold()=="s"
                if row["reference_verified"]:
                    batch.append({"case_id":i,"pcm":base64.b64encode(pcm).decode()})
            report["cases"].append(row)
        if not batch:
            raise RuntimeError("No valid recordings")
        index={r["case_id"]:r for r in report["cases"]}
        for engine in ("parakeet","canary"):
            print("Evaluando:",engine,flush=True)
            result=run_worker(engine,batch)
            for row in result["rows"]:
                recorded=index[row["case_id"]]
                row.update(reference=recorded["reference"],category=recorded["category"],
                           audio_sha256=recorded["audio_sha256"])
            result["summary"]=score(result["rows"],addressed_approval)
            report["engines"][engine]=result
            print(json.dumps(result["summary"],indent=2))
            for row in result["rows"]:
                print(f"  {row['case_id']}: {row['text']!r}")
        report["status"]="COMPLETE" if len(batch)==len(CASES) else "PARTIAL"
    except (KeyboardInterrupt,EOFError,RuntimeError,subprocess.SubprocessError) as exc:
        report["error"]=str(exc) or type(exc).__name__
    finally:
        with args.output.open("x",encoding="utf-8") as fd:
            json.dump(report,fd,ensure_ascii=False,indent=2)
        print("Private JSON:",args.output)
    return 0 if report["status"]=="COMPLETE" else 2


if __name__=="__main__":
    raise SystemExit(main())
