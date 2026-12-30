"""Reuse the accepted-with-limitations EXP-002 read-only diagnostic collector."""
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import sys

from albert import Result

MIB=2**20
GIB=2**30
INTEGRATION=Path(__file__).resolve().parent.parent/"EXP-002"/"integration"


def fresh_value(observations,subject,metric,at):
    matches=[o for o in observations if o["subject_id"]==subject and o["metric"]==metric]
    if len(matches)!=1:
        return None
    ob=matches[0]
    if ob["status"]!="known":
        return None
    value=ob["value"]
    if type(value) is not int or value<0:
        return None
    try:
        observed=datetime.fromisoformat(ob["observed_at"].replace("Z","+00:00"))
        expires=datetime.fromisoformat(ob["valid_until"].replace("Z","+00:00"))
    except (KeyError,ValueError,TypeError):
        return None
    if observed.tzinfo is None or expires.tzinfo is None or not observed<=at<expires:
        return None
    return value


def summarize(snapshot,at):
    if at.utcoffset() is None:
        raise ValueError("UTC-aware evaluation required")
    entities=snapshot["entities"];observations=snapshot["observations"]
    hosts=[e["id"] for e in entities if e["kind"]=="physical_host"]
    guests=[e for e in entities if e["id"]==snapshot["execution_context_id"] and e["kind"]=="execution_context"]
    if len(hosts)!=1 or len(guests)!=1 or guests[0].get("backing_host_id")!=hosts[0] or guests[0].get("backing_status")!="resolved":
        return Result("FAILED","No pude reconciliar el contexto físico y virtual.")
    guest=guests[0]["id"]
    hv=fresh_value(observations,hosts[0],"memory.available_bytes",at)
    gv=fresh_value(observations,guest,"memory.available_bytes",at)
    devices=[e for e in entities if e["kind"]=="device" and e.get("parent_id")==guest]
    vram=[]
    backed=set()
    host_devices={e["id"] for e in entities if e["kind"]=="device" and e.get("parent_id")==hosts[0]}
    for dev in devices:
        backing=dev.get("backing_device_id")
        if dev.get("backing_status")!="resolved" or backing not in host_devices or backing in backed:
            return Result("FAILED","La identidad de la GPU no está suficientemente resuelta.")
        backed.add(backing)
        vram.append(fresh_value(observations,dev["id"],"accelerator.dedicated_memory_free_bytes",at))
    if hv is None or gv is None or not vram or any(v is None for v in vram):
        return Result("UNAVAILABLE","La información disponible es desconocida, ambigua o caducó. No informaré valores como actuales.")
    gpu="; ".join(f"GPU {i}: {v/GIB:.2f} GiB de VRAM libre" for i,v in enumerate(vram,1))
    return Result("SUCCESS",f"RAM disponible en Windows: {hv/GIB:.2f} GiB. "
                  f"RAM disponible en WSL: {gv/GIB:.2f} GiB. {gpu}. "
                  "Son mediciones del momento, no reservas garantizadas. No sumé las dos vistas de RAM.")


def query_hardware():
    # Fixed already-validated collector, loaded in the same process so its
    # WSL RSS guard covers the assistant as well.
    sys.path.insert(0,str(INTEGRATION))
    import run_capture_c22b as collector
    import run_exp002 as c1
    from public_projection import private_dir
    if collector.platform.system()!="Linux" or "microsoft" not in collector.platform.release().lower():
        return Result("FAILED","Esta consulta experimental requiere MAXIOMEN con WSL2.")
    if shutil.disk_usage(Path.home()).free<c1.MIN_DISK:
        return Result("FAILED","La reserva de disco no permite la consulta.")
    old=os.umask(0o077)
    try:
        base=Path.home()/"AlbertIQ"/"evidence"/"POC-001"
        base.mkdir(mode=0o700,parents=True,exist_ok=True)
        private_dir(base)
        root=base/("poc-hardware-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        root.mkdir(mode=0o700)
        report,snapshot=collector.capture(root,"C:",False,False)
        if snapshot is not None:
            c1.safe_write(root,"snapshot.private.json",snapshot)
        c1.safe_write(root,"report.json",report)
        c1.safe_write(root,"manifest.json",{"kind":"poc-001-diagnostic-not-formal",
                      "collector":"EXP-002-C2.3-R1","source_sha256":c1.digest(INTEGRATION/"run_capture_c22b.py")})
        c1.seal(root);c1.verify(root)
        if report.get("status")!="INTEGRATED-CAPTURE-PROBE-PASS" or snapshot is None or c1.validate(snapshot):
            return Result("FAILED","El diagnóstico se detuvo o no fue válido. No hay mediciones actuales verificadas.")
        # Evaluate after evidence verification; never substitute a historic snapshot.
        return summarize(snapshot,datetime.now(timezone.utc))
    finally:
        os.umask(old)
