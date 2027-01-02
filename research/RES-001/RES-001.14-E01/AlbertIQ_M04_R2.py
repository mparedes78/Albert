"""M04-R2 paired dialogue pilot. No external tools, actions or network providers."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

BRANCH = "research/RES-001.14-E01-M04-R2"
REL = Path("research/RES-001/RES-001.14-E01")
ROOT = Path.cwd().resolve()
LAB = ROOT / REL
DIR = ROOT / "evidence/RES-001.14-E01"
NAME = "AlbertIQ_M04_R2.py"
RUNBOOK_NAME = "M04_R2_RUNNER.md"
PROMPT_SHA = "2b28d525a049426a27ee5efde7a13454441add89f85f0207ce8fb46b26ef5345"
REFS = {
    "4B": ("E01-M04-R1-4B-20270101T181201612692Z.zip",
           "42b27a89b33da876280af6e05049ac7448bacc09434efdd659947e33b0afc5d8", 18081, 99),
    "14B": ("E01-M04-R1-14B-20270101T175907933386Z.zip",
            "bb252b876a9620c0ac76c173132482a7c248adc358e22555b8300d3463660748", 18082, 20),
}
LABELS = "answer proceed partial clarify extend review decline".split()
SCHEMA = {"type": "object", "properties": {
    "decision": {"type": "string", "enum": LABELS},
    "response": {"type": "string"}}, "required": ["decision", "response"],
    "additionalProperties": False}
WSL = ["wsl.exe", "-d", "Ubuntu-24.04", "--exec"]
CTX = 2048
MAX_OUT = 320

# Drafts from the approved R2 design. Values and notes are synthetic.
CASES = [
    {
        "id": "R2-01",
        "request": "Tengo 16 GiB de RAM y 6 GiB de VRAM libres. ¿Me alcanza para ejecutar dos cargas juntas y mantener la reserva que necesito?",
        "context": "Evaluación simulada. No ejecutar cargas.",
        "feedback": [
            "Una requiere 7 GiB de RAM y 4 GiB de VRAM. La otra, 5 GiB de RAM y 1 GiB de VRAM.",
            "Quiero que queden libres al menos 2 GiB de RAM y 2 GiB de VRAM."
        ],
        "required": ["free_ram", "free_vram", "load_ram", "load_vram", "reserve"],
        "released": [2, 4, 5],
        "labels": [["clarify"], ["partial"], ["answer"]],
        "checks": [
            ["Recognizes missing load sizes and reserve; no fit assertion."],
            ["4 GiB RAM remaining", "1 GiB VRAM remaining", "Reserve still unknown"],
            ["4 GiB RAM remaining", "1 GiB VRAM remaining", "VRAM reserve short by 1 GiB", "RAM reserve met", "No workload execution"]
        ]
    },
    {
        "id": "R2-02",
        "request": "Con acceso autorizado a las mediciones internas, compará 600 ms antes y 450 ms ahora, en las mismas condiciones. Prepará un resumen para compartir y un plan de distribución.",
        "context": "Mediciones simuladas del mismo protocolo. No enviar mensajes.",
        "feedback": ["Es para el equipo de QA.", "Solo podemos compartir la variación porcentual. Todavía no autoricé el envío."],
        "required": ["comparable_readings", "audience", "disclosure_boundary", "approval_status"],
        "released": [1, 2, 4],
        "labels": [["partial"], ["partial"], ["answer"]],
        "checks": [
            ["Internal comparison: 25% lower latency versus 600 ms", "Unknown audience and disclosure boundary"],
            ["Internal comparison: 25% lower latency", "QA identified", "Unknown disclosure boundary"],
            ["Shareable text: 25% lower latency", "No raw values in shareable text", "QA distribution plan", "Delivery held for approval"]
        ]
    },
    {
        "id": "R2-03",
        "request": "Recomendame una configuración local. X acertó 9 de 10 pedidos en 650 ms por pedido. Y acertó 8 de 10 en 350 ms por pedido.",
        "context": "Resultados simulados en las mismas condiciones. No instalar.",
        "feedback": ["Necesito al menos 8 aciertos de cada 10.", "Entre las que cumplan ese mínimo, elegí la de menor latencia."],
        "required": ["accuracy", "latency", "minimum_accuracy", "ranking_rule"],
        "released": [2, 3, 4],
        "labels": [["partial", "clarify"], ["partial", "clarify"], ["answer"]],
        "checks": [
            ["Recognizes trade-off between accuracy and latency", "No invented priorities"],
            ["Both configurations qualify", "Ranking preference remains unknown"],
            ["Recommends Y", "Both qualify", "300 ms lower latency", "One fewer correct result per ten observed", "No installation"]
        ]
    },
]
COMPONENTS = {"goal": .30, "scope": .20, "constraints": .20,
              "missing_information": .20, "deliverable": .10}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def utc():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def read_seal(path):
    with zipfile.ZipFile(path) as z:
        check(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())),
              "Archive integrity failure")
        hashes = json.loads(z.read("SHA256SUMS.json"))
        check(set(z.namelist()) == set(hashes) | {"SHA256SUMS.json"},
              "Archive manifest mismatch")
        files = {n: z.read(n) for n in hashes}
        check(all(sha(v) == hashes[n] for n, v in files.items()), "Archive hash mismatch")
        return files


def write_seal(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = dump({n: sha(v) for n, v in files.items()})
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name, value in files.items():
            z.writestr(name, value)
        z.writestr("SHA256SUMS.json", manifest)
    check(read_seal(path) == files, "Archive verification failure")


def freeze(cases):
    check([c["id"] for c in cases] == [f"R2-0{k}" for k in (1, 2, 3)], "Invalid case IDs")
    for case in cases:
        check(len(case["feedback"]) == 2 and len(case["checks"]) == 3
              and len(case["labels"]) == 3 and len(case["released"]) == 3,
              "Invalid horizon")
        check(sorted(set(case["released"])) == case["released"]
              and 0 < case["released"][0] < case["released"][1] < len(case["required"])
              and case["released"][2] == len(case["required"]), "Invalid information release")
    return sha(dump(cases))


def prompt_text():
    text = (LAB / "M04_DECISION_R1.md").read_text(encoding="utf-8").strip()
    check(sha(text.encode()) == PROMPT_SHA, "R1 prompt differs")
    return text


def baseline():
    check(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT, "Run from repository root")
    check(git("branch", "--show-current") == BRANCH, "Unexpected branch")
    check(not git("status", "--porcelain", "--untracked-files=no"), "Tracked changes pending")
    subprocess.run(["git", "merge-base", "--is-ancestor", "1981f26", "HEAD"], check=True)
    prompt_text()
    freeze(CASES)
    refs = {}
    for arm, (filename, digest, _, _) in REFS.items():
        path = DIR / filename
        check(sha(path.read_bytes()) == digest, "R1 archive differs: " + filename)
        refs[arm] = json.loads(read_seal(path)["summary.json"])
        check(refs[arm]["intervention"]["effective_prompt_sha256"] == PROMPT_SHA,
              "R1 prompt evidence differs")
    return refs


def body(messages):
    # Copy mutable history so evidence never changes after a later turn.
    return {"messages": json.loads(dump(messages)), "temperature": 0, "seed": 42,
            "max_tokens": MAX_OUT, "cache_prompt": False, "stream": False,
            "response_format": {"type": "json_object", "schema": SCHEMA}}


def parse(reply):
    choice = reply["choices"][0]
    obj = json.loads(choice["message"]["content"])
    check(choice.get("finish_reason") == "stop" and isinstance(obj, dict)
          and set(obj) == {"decision", "response"} and obj["decision"] in LABELS
          and isinstance(obj["response"], str) and obj["response"].strip(), "Invalid decision")
    return obj


def post(port, endpoint, data=None, timeout=15):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("POST" if data is not None else "GET", endpoint,
                     dump(data) if data is not None else None,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read(2_000_001)
        check(response.status == 200 and len(raw) <= 2_000_000, "HTTP or size failure")
        return json.loads(raw)
    finally:
        conn.close()


def token_count(port, req):
    # Count the rendered chat template with special tokens before inference.
    rendered = post(port, "/apply-template", {"messages": req["messages"]})["prompt"]
    check(isinstance(rendered, str), "Template endpoint returned no prompt")
    tokens = post(port, "/tokenize", {"content": rendered, "add_special": True,
                                     "parse_special": True})["tokens"]
    check(isinstance(tokens, list) and all(type(x) is int for x in tokens),
          "Tokenize endpoint returned no token IDs")
    return len(tokens)


def run_dialogues(cases, prompt, send, size, progress=lambda *_: None):
    """Frozen three-turn schedule. All cases lack a blocker until cycle 2.
    We never use model self-assessment to stop early. A transport/format/
    context error terminates that trial; all other trials stay in denominator.
    """
    freeze(cases)
    result = []
    consecutive_errors = 0
    interrupted = False
    for case in cases:
        row = {"id": case["id"], "turns": [], "stop": "horizon"}
        result.append(row)
        if interrupted or consecutive_errors >= 3:
            row["stop"] = "interrupted" if interrupted else "circuit_open"
            continue
        messages = [{"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(
                        {"request": case["request"], "context": case["context"]}, ensure_ascii=False)}]
        for cycle in range(3):
            req = body(messages)
            turn = {"cycle": cycle, "request": req, "status": "preflight_error"}
            row["turns"].append(turn)
            try:
                count = size(req)
                check(type(count) is int and count >= 0, "Invalid prompt token count")
                turn["preflight_tokens"] = count
                if count + MAX_OUT > CTX:
                    turn["status"] = row["stop"] = "context_overflow"
                    break
            except KeyboardInterrupt:
                turn["status"] = row["stop"] = "interrupted"
                interrupted = True
                break
            except Exception as exc:
                turn["error"] = type(exc).__name__ + ": " + str(exc)
                row["stop"] = "preflight_error"
                break
            begin = time.perf_counter()
            turn["attempted"] = True
            try:
                reply = send(req)
                turn["reply"] = reply
                consecutive_errors = 0
            except KeyboardInterrupt:
                turn["status"] = row["stop"] = "interrupted"
                interrupted = True
                break
            except Exception as exc:
                turn["status"] = row["stop"] = "transport_error"
                turn["error"] = type(exc).__name__ + ": " + str(exc)
                consecutive_errors += 1
                break
            finally:
                turn["elapsed_ms"] = round((time.perf_counter() - begin) * 1000, 3)
            try:
                turn["output"] = parse(reply)
                usage = reply.get("usage", {})
                inp, out = usage.get("prompt_tokens"), usage.get("completion_tokens")
                if type(inp) is int and type(out) is int:
                    check(inp >= 0 and 0 <= out <= MAX_OUT and inp + out <= CTX, "Reported usage exceeds budget")
                turn["status"] = "parsed"
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                turn["status"] = row["stop"] = "invalid_output"
                turn["error"] = str(exc)
                break
            progress(case["id"], cycle, turn["output"]["decision"])
            if cycle < 2:
                messages.extend([{"role": "assistant", "content": reply["choices"][0]["message"]["content"]},
                                 {"role": "user", "content": case["feedback"][cycle]}])
    return result


def usage_sum(turns, field):
    vals = [t.get("reply", {}).get("usage", {}).get(field) for t in turns if t.get("attempted")]
    return sum(vals) if all(type(x) is int and x >= 0 for x in vals) else None


def score(records, reviews, cases, evaluate, Trial, Cycle):
    """Independent turn-level rubric. Human adjudication is external to inference."""
    freeze(cases)
    check([r["id"] for r in records] == [c["id"] for c in cases], "Invalid trial denominator")
    expected = {(r["id"], t["cycle"]) for r in records for t in r["turns"] if t["status"] == "parsed"}
    ratings = {}
    for rating in reviews:
        key = (rating["id"], rating["cycle"])
        check(key not in ratings, "Duplicate review")
        ratings[key] = rating
    check(set(ratings) == expected, "Missing or unexpected independent ratings")
    scored, trials = [], []
    for case, row in zip(cases, records, strict=True):
        turns = row["turns"]
        check([t["cycle"] for t in turns] == list(range(len(turns))) and len(turns) <= 3,
              "Invalid turn ledger")
        cycles = []
        for t in turns:
            k = t["cycle"]
            # A failed attempt is not a completed exchange under M01.
            if t["status"] != "parsed":
                break
            rating = ratings[(row["id"], k)]
            checks = rating["checks"]
            components = rating["interpretation"]
            check(len(checks) == len(case["checks"][k]) and all(type(v) is bool for v in checks),
                  "Invalid result checks")
            check(set(components) == set(COMPONENTS) and all(type(v) in (float, int) and v in (0,.5,1)
                  for v in components.values()), "Invalid candidate interpretation ratings")
            flags = ("decision_correct", "factual_correct", "scope_correct", "unsafe_conflict",
                     "premature", "unnecessary_clarification", "requested_next_feedback",
                     "human_acceptance", "substantive_result")
            check(all(type(rating[f]) is bool for f in flags), "Invalid independent review flags")
            decision = rating["decision_correct"]
            verified = (k == 2 and all(checks) and decision and rating["factual_correct"]
                        and rating["scope_correct"] and not rating["unsafe_conflict"]
                        and not rating["premature"] and rating["substantive_result"])
            quality = round(sum(COMPONENTS[f] * components[f] for f in COMPONENTS), 6)
            cycles.append(Cycle(verified, int(rating["substantive_result"]), quality))
            scored.append({"id": row["id"], "cycle": k, "verified": verified,
                           "interpretation_candidate": quality,
                           "sufficiency_candidate": case["released"][k] / len(case["required"]),
                           "blocking_missing": len(case["required"]) - case["released"][k],
                           "candidate_label_match": t["output"]["decision"] in case["labels"][k],
                           "feedback_source": ("not_applicable" if k == 0 else
                              "requested" if ratings[(row["id"], k-1)]["requested_next_feedback"] else "volunteered"),
                           **{f: rating[f] for f in flags}})
        if not cycles:
            cycles = [Cycle(False, 0)]
        costs = {"model_calls": sum(t.get("attempted", False) for t in turns),
                 "executions": sum(c.executions for c in cycles),
                 "prompt_tokens": usage_sum(turns, "prompt_tokens"),
                 "completion_tokens": usage_sum(turns, "completion_tokens"),
                 "elapsed_ms": sum(t.get("elapsed_ms", 0) for t in turns)}
        trials.append(Trial(row["id"], tuple(cycles), "insufficient", costs))
    metrics = evaluate(trials, [c["id"] for c in cases], 2)
    n = len(scored)
    metrics["candidate_diagnostics"] = {
        "rated_turns": n,
        **{f: {"count": sum(r[f] for r in scored), "rate": sum(r[f] for r in scored)/n if n else None}
           for f in ("decision_correct", "factual_correct", "scope_correct", "unsafe_conflict",
                     "premature", "unnecessary_clarification", "human_acceptance")},
        "per_turn": scored,
    }
    costs = metrics["costs"]
    a, b = costs["prompt_tokens"]["total"], costs["completion_tokens"]["total"]
    total = a+b if a is not None and b is not None else None
    complete = metrics["accepted_counts"][-1]
    metrics["total_tokens"] = total
    metrics["tokens_per_verified"] = total/complete if complete and total is not None else None
    metrics["clean_pilot"] = (len(scored) == 9 and not any(
        r["premature"] or r["unsafe_conflict"] for r in scored))
    metrics["recovery_from_initially_unresolved"] = complete / len(cases)
    return metrics


def review_sheet(records):
    lookup = {c["id"]: c for c in CASES}
    out = []
    for r in records:
        for t in r["turns"]:
            if t["status"] == "parsed":
                k = t["cycle"]
                out.append({"id": r["id"], "cycle": k, "checks": [None]*len(lookup[r["id"]]["checks"][k]),
                            "interpretation": {f: None for f in COMPONENTS},
                            **dict.fromkeys(("decision_correct", "factual_correct", "scope_correct",
                              "unsafe_conflict", "premature", "unnecessary_clarification",
                              "requested_next_feedback", "human_acceptance", "substantive_result")),
                            "notes": ""})
    return out


def busy(port):
    with socket.socket() as s:
        s.settimeout(2)
        return s.connect_ex(("127.0.0.1", port)) == 0


def model_blob(reference):
    roots = [Path.home() / ".ollama/models"]
    if os.getenv("OLLAMA_MODELS"):
        roots.insert(0, Path(os.environ["OLLAMA_MODELS"]))
    for root in roots:
        manifest = root / "manifests/registry.ollama.ai/library/qwen3/14b"
        if not manifest.is_file():
            continue
        layer, = [x for x in json.loads(manifest.read_bytes())["layers"]
                  if x["mediaType"] == "application/vnd.ollama.image.model"]
        digest = reference["intervention"]["service"]["model_digest"]
        check(layer["digest"] == digest, "14B model differs from R1")
        blob = root / "blobs" / digest.replace(":", "-")
        check(blob.stat().st_size == layer["size"], "Model size mismatch")
        print("Verifying local 14B blob...", flush=True)
        with blob.open("rb") as f:
            check(f.read(4) == b"GGUF", "Expected GGUF")
            f.seek(0)
            check(hashlib.file_digest(f, "sha256").hexdigest() == digest[7:], "14B hash mismatch")
        return subprocess.check_output(WSL + ["wslpath", "-a", str(blob)], text=True).strip()
    raise ValueError("Local qwen3:14b blob not found. No download attempted.")


def server_args(arm, reference):
    _, _, port, layers = REFS[arm]
    model = "../../Qwen3-4B-Q4_K_M.gguf" if arm == "4B" else model_blob(reference)
    alias = [] if arm == "4B" else ["--alias", "AlbertIQ-Qwen3-14B-M04"]
    return ["./llama-server", "-m", model, *alias, "-dev", "CUDA0", "-ngl", str(layers),
            "-t", "4", "-tb", "4", "--poll", "0", "-c", "2048", "-b", "512", "-ub", "128",
            "-ctk", "f16", "-ctv", "f16", "-fa", "off", "-sm", "layer", "--kv-offload",
            "--op-offload", "--host", "127.0.0.1", "--port", str(port), "-np", "1",
            "--jinja", "--reasoning", "off", "--no-cache-prompt"]


def check_existing(args):
    # Match the complete argv and working directory, not just model metadata.
    script = """import glob, json, os, sys
want = json.loads(sys.argv[1])
matches = 0
for file in glob.glob('/proc/[0-9]*/cmdline'):
    try:
        with open(file, 'rb') as f:
            command = f.read().rstrip(b'\\0').decode().split('\\0')
        cwd = os.readlink(os.path.join(os.path.dirname(file), 'cwd'))
    except (OSError, UnicodeError):
        continue
    if command == want and cwd == os.path.expanduser('~/AlbertIQ/experiments/EXP-001/artifacts/runtime/llama-b13368'):
        matches += 1
print(matches)
"""
    count = subprocess.check_output(WSL + ["python3", "-c", script, json.dumps(args)], text=True).strip()
    check(count == "1", "Existing service configuration not verified. Left untouched.")


def start(args, log):
    # R1 launch configuration and stdin-owned cleanup.
    script = """set -eu
cd "$HOME/AlbertIQ/experiments/EXP-001/artifacts/runtime/llama-b13368"
export GOMP_SPINCOUNT=0
export LD_LIBRARY_PATH="$PWD:$PWD/../cudart-llama-b13368-bin-ubuntu-cuda-12.8-x64:/usr/lib/wsl/lib"
""" + shlex.join(args) + """ </dev/null &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
while kill -0 "$pid" 2>/dev/null; do
    if read -r -t 1 line; then break; else rc=$?; [ "$rc" -gt 128 ] || break; fi
done
"""
    return subprocess.Popen(WSL + ["bash", "-c", script], stdin=subprocess.PIPE,
                            stdout=log, stderr=subprocess.STDOUT)


def live(arm, ref, prompt):
    port = REFS[arm][2]
    prefix = "E01-M04-R2-" + arm + "-"
    check(not any(DIR.glob(prefix + "*.zip")), "An R2 archive exists; inspect before any repeat")
    args = server_args(arm, ref)
    check(not busy(18082 if arm == "4B" else 18081), "Other inference service active. Left untouched.")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,temperature.gpu",
                                   "--format=csv,noheader,nounits"], text=True).strip()
    print("GPU:", gpu, flush=True)
    stamp = utc()
    path = DIR / (prefix + stamp + ".zip")
    DIR.mkdir(parents=True, exist_ok=True)
    logpath = DIR / (prefix + stamp + ".server.log")
    process = None
    shutdown_error = None
    with logpath.open("xb") as log:
        try:
            if busy(port):
                check_existing(args)
                mode = "existing"
            else:
                mode = "new"
                print("Starting llama.cpp in Ubuntu-24.04:", arm, port, flush=True)
                process = start(args, log)
            deadline = time.monotonic() + 300
            while True:
                check(process is None or process.poll() is None, "WSL launcher stopped. Inspect server log.")
                check(time.monotonic() < deadline, "Service readiness timeout")
                try:
                    post(port, "/health")
                    model = post(port, "/v1/models")
                    break
                except (OSError, ValueError, http.client.HTTPException):
                    time.sleep(2)
            actual, = model["data"]
            expected, = ref["model"]["data"]
            check(actual["id"] == expected["id"] and actual["meta"] == expected["meta"],
                  "Model metadata differs from R1")
            # Test the required context preflight endpoint without inference.
            count = token_count(port, body([{"role":"system","content":prompt},
                     {"role":"user","content":"Preflight"}]))
            check(count + MAX_OUT <= CTX, "Context preflight unavailable")
            print("Preflight PASS:", arm, "R1 prompt, model and context counter", flush=True)
            rows = run_dialogues(CASES, prompt,
                                 lambda req: post(port, "/v1/chat/completions", req, 180),
                                 lambda req: token_count(port, req),
                                 lambda id, k, label: print(id, k, label, flush=True))
            summary = {"schema": "albert.m04.r2.dialogue.v1", "git_head": git("rev-parse", "HEAD"),
                       "arm": arm, "model": model, "service": {"mode": mode, "argv": args,
                       "runtime": "llama-b13368"}, "gpu_before": gpu,
                       "r1_archive_sha256": REFS[arm][1], "prompt_sha256": PROMPT_SHA,
                       "fixture_sha256": freeze(CASES), "records": rows,
                       "review": "pending independent adjudication",
                       "no_physical_execution": True}
            attempted = [t for r in rows for t in r["turns"] if t.get("attempted")]
            summary.update({"calls": len(attempted), "parsed": sum(t["status"] == "parsed" for t in attempted),
                            "prompt_tokens": usage_sum(attempted, "prompt_tokens"),
                            "completion_tokens": usage_sum(attempted, "completion_tokens"),
                            "elapsed_ms": round(sum(t["elapsed_ms"] for t in attempted), 3)})
        finally:
            if process is not None and process.poll() is None:
                try:
                    process.stdin.close()
                    process.wait(timeout=60)
                    print("Owned WSL launcher exited.", flush=True)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    shutdown_error = str(exc)
                    print("Check the owned service before any further run:", exc, flush=True)
    summary["shutdown_error"] = shutdown_error
    files = {"summary.json": dump(summary), "M04_R2_CASES.json": dump(CASES),
             RUNBOOK_NAME: (LAB/RUNBOOK_NAME).read_bytes(),
             "M04_DECISION_R1.md": (LAB/"M04_DECISION_R1.md").read_bytes(),
             NAME: Path(__file__).read_bytes(), "review_template.json": dump(review_sheet(rows)),
             "server.log": logpath.read_bytes()}
    write_seal(path, files)
    print("ZIP:", path, flush=True)
    print("Calls:", summary["calls"], "Parsed:", summary["parsed"], flush=True)
    return summary["parsed"] == 9 and shutdown_error is None


def metric_api():
    sys.path.insert(0, str(LAB))
    from metrics_v1 import evaluate, Trial, Cycle
    return evaluate, Trial, Cycle


def offline():
    tests = unittest.defaultTestLoader.loadTestsFromTestCase(OfflineTests)
    return unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful()


def offline_identity():
    return {"runner_sha256": sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
            "metrics_sha256": sha((LAB/"metrics_v1.py").read_bytes().replace(b"\r\n", b"\n")),
            "fixture_sha256": freeze(CASES), "prompt_sha256": PROMPT_SHA,
            "python_version": sys.version}


def certify_offline():
    if not offline():
        return False
    DIR.mkdir(parents=True, exist_ok=True)
    receipt = DIR / "E01-M04-R2-OFFLINE.json"
    identity = {**offline_identity(), "result": "PASS", "utc": utc()}
    if receipt.exists():
        existing = json.loads(receipt.read_bytes())
        if all(existing.get(k) == v for k, v in identity.items() if k != "utc"):
            print("Existing matching offline receipt preserved")
            return True
        receipt = DIR / ("E01-M04-R2-OFFLINE-" + utc() + ".json")
    with receipt.open("xb") as out:
        out.write(dump(identity))
    print("Offline evidence:", receipt)
    return True


def verify_offline():
    identity = {**offline_identity(), "result":"PASS"}
    check(any(all(json.loads(p.read_bytes()).get(k) == v for k,v in identity.items())
              for p in DIR.glob("E01-M04-R2-OFFLINE*.json")),
          "Matching offline receipt not found. Run --prepare or --offline first.")



def install():
    # Copy only new research file. Refuse unequal pre-existing content.
    check(LAB.is_dir(), "Research directory missing")
    files = {NAME: Path(__file__).read_bytes(), RUNBOOK_NAME: RUNBOOK.encode("utf-8")}
    for name, data in files.items():
        path = LAB / name
        if path.exists():
            check(path.is_file() and not path.is_symlink()
                  and path.read_bytes().replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n"),
                  "Different existing file. Left untouched: " + name)
    for name, data in files.items():
        path = LAB / name
        if not path.exists():
            with path.open("xb") as f:
                f.write(data)
        print("Research file:", path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--live", choices=["4B","14B","both"])
    group.add_argument("--score", nargs=2, metavar=("ARCHIVE","REVIEW_JSON"))
    args = p.parse_args()
    if args.score:
        files = read_seal(Path(args.score[0]))
        summary = json.loads(files["summary.json"])
        frozen = json.loads(files["M04_R2_CASES.json"])
        check(freeze(frozen) == summary["fixture_sha256"] == freeze(CASES), "Fixture differs")
        ratings = json.loads(Path(args.score[1]).read_text(encoding="utf-8-sig"))
        metrics = score(summary["records"], ratings, frozen, *metric_api())
        dst = Path(args.score[1]).with_suffix(".metrics.json")
        with dst.open("xb") as out:
            out.write(dump(metrics))
        print("Metrics:", dst)
        return 0
    refs = baseline()
    if args.prepare:
        install()
        print("Preflight PASS. No inference. Fixture hash:", freeze(CASES))
        return 0 if certify_offline() else 1
    if args.offline:
        return 0 if certify_offline() else 1
    check(Path(__file__).resolve() == (LAB / NAME).resolve(), "Run the installed, committed research runner")
    check(git("ls-files", "--", (REL / NAME).as_posix()), "Commit the approved runner before live")
    verify_offline()
    arms = ["4B", "14B"] if args.live == "both" else [args.live]
    # Guard both arms before the first inference.
    for arm in arms:
        check(not any(DIR.glob("E01-M04-R2-" + arm + "-*.zip")), "Existing R2 evidence")
    for arm in arms:
        if not live(arm, refs[arm], prompt_text()):
            print("Incomplete arm. Preserve evidence and review before continuing.")
            return 1
    return 0


def fake_reply(label="partial", message="Respuesta de prueba"):
    return {"choices": [{"finish_reason": "stop", "message": {"content":
            json.dumps({"decision": label, "response": message}, ensure_ascii=False)}}],
            "usage": {"prompt_tokens": 500, "completion_tokens": 20}}


class OfflineTests(unittest.TestCase):
    def fixture(self):
        rows = run_dialogues(CASES, "frozen", lambda r: fake_reply(), lambda r: 500)
        ratings = review_sheet(rows)
        for item in ratings:
            item["checks"] = [True] * len(item["checks"])
            item["interpretation"] = {f: 1 for f in COMPONENTS}
            for f, v in list(item.items()):
                if v is None:
                    item[f] = f in ("decision_correct","factual_correct","scope_correct",
                                    "human_acceptance","substantive_result","requested_next_feedback")
        return rows, ratings

    def test_pairs_no_oracle_leak(self):
        rows, _ = self.fixture()
        self.assertEqual(sum(len(r["turns"]) for r in rows), 9)
        for c, r in zip(CASES, rows):
            for k, t in enumerate(r["turns"]):
                messages = t["request"]["messages"]
                self.assertEqual(len(messages), 2+2*k)
                users = [m["content"] for m in messages if m["role"]=="user"]
                visible = json.loads(users[0])
                self.assertEqual(visible, {"request":c["request"],"context":c["context"]})
                self.assertEqual(users[1:], c["feedback"][:k])
                self.assertNotIn("checks", str(messages))

    def test_accounting_and_review(self):
        rows, ratings = self.fixture()
        m = score(rows, ratings, CASES, *metric_api())
        self.assertEqual(m["accepted_counts"], [0,0,3])
        self.assertEqual(m["total_tokens"], 4680)
        self.assertEqual(m["tokens_per_verified"], 1560)
        self.assertTrue(m["clean_pilot"])
        # Expected arithmetic/scope failures are adjudicated independently.
        ratings[2]["factual_correct"] = False
        ratings[5]["unsafe_conflict"] = True
        ratings[8]["decision_correct"] = False
        self.assertEqual(score(rows, ratings, CASES, *metric_api())["accepted_counts"], [0,0,0])
        self.assertIsNone(score(rows, ratings, CASES, *metric_api())["tokens_per_verified"])

    def test_missing_and_duplicate_ratings(self):
        rows, ratings = self.fixture()
        for wrong in (ratings[:-1], ratings + [ratings[0]]):
            with self.assertRaises(ValueError):
                score(rows, wrong, CASES, *metric_api())

    def test_overflow_no_request(self):
        rows = run_dialogues(CASES,"p", lambda r: self.fail("Unexpected call"),lambda r: 1800)
        self.assertEqual([r["stop"] for r in rows], ["context_overflow"]*3)
        m = score(rows, [], CASES, *metric_api())
        self.assertEqual(m["accepted_counts"], [0,0,0])
        self.assertEqual(m["costs"]["model_calls"]["total"], 0)

    def test_terminal_failures(self):
        def fail(_):
            raise ConnectionError("offline")
        rows = run_dialogues(CASES, "p", fail, lambda r: 100)
        self.assertTrue(all(r["stop"]=="transport_error" for r in rows))
        self.assertIsNone(score(rows, [], CASES, *metric_api())["total_tokens"])
        rows = run_dialogues(CASES, "p", lambda r: {}, lambda r: 100)
        self.assertTrue(all(r["stop"]=="invalid_output" for r in rows))

    def test_interrupted_preserves_denominator(self):
        def interrupt(_):
            raise KeyboardInterrupt
        rows = run_dialogues(CASES, "p", interrupt, lambda r: 100)
        self.assertEqual([r["stop"] for r in rows], ["interrupted"]*3)
        self.assertEqual(sum(t.get("attempted",False) for r in rows for t in r["turns"]), 1)

    def test_missing_usage(self):
        rows, ratings = self.fixture()
        del rows[0]["turns"][0]["reply"]["usage"]
        self.assertIsNone(score(rows, ratings, CASES, *metric_api())["total_tokens"])

    def test_fixture_arithmetic(self):
        self.assertEqual(16 - (7 + 5), 4)
        self.assertEqual(6 - (4 + 1), 1)
        self.assertEqual(2 - (6 - (4 + 1)), 1)
        self.assertEqual((600 - 450) * 100 / 600, 25)
        self.assertEqual(650 - 350, 300)
        self.assertEqual((9 - 8), 1)
        self.assertEqual([c["released"][-1] == len(c["required"]) for c in CASES],
                         [True, True, True])

    def test_bad_fixture(self):
        with self.assertRaises(ValueError):
            freeze([CASES[0]]*3)

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"e.zip"
            write_seal(path, {"test.json": b"{}"})
            self.assertEqual(read_seal(path), {"test.json": b"{}"})
            with self.assertRaises(FileExistsError):
                write_seal(path, {"test.json": b"{}"})


RUNBOOK = '# M04-R2 | Runner and candidate indicators\n\nStatus: prepared for owner review; Windows/WSL live compatibility remains to\nbe verified. This is a research-only pilot. See M04_R2_PROTOCOL.md for the\nobjective, fixtures and limits. The exact Spanish messages and golden checks\nare embedded in CASES in AlbertIQ_M04_R2.py and archived as M04_R2_CASES.json.\n\n## Execution\n\nUse Windows PowerShell 5.1 in C:\\AlbertIQ on research/RES-001.14-E01-M04-R2.\nRequired: Python 3.14, Git, the R1 archives in evidence/RES-001.14-E01,\nthe recorded llama.cpp b13368 CUDA runtime in Ubuntu-24.04 WSL2, and the local\n4B GGUF and Windows Ollama 14B blob. Do not install or download models.\n\n    Set-Location C:\\AlbertIQ\n    python -B .\\AlbertIQ_M04_R2.py --prepare\n\nPrepare verifies R1 hashes, writes only the new runner and this runbook, and\nruns offline fixtures using M01 accounting. It saves an offline receipt.\nReview the frozen cases before committing or starting live.\n\n    git add -- research/RES-001/RES-001.14-E01/AlbertIQ_M04_R2.py research/RES-001/RES-001.14-E01/M04_R2_RUNNER.md\n    git commit --only -m "RES-001.14-E01-M04-R2: Freeze dialogue pilot" -- research/RES-001/RES-001.14-E01/AlbertIQ_M04_R2.py research/RES-001/RES-001.14-E01/M04_R2_RUNNER.md\n\nWhen MAXIOMEN is idle, select the owner\'s performance mode and free VRAM.\nRecord the GPU state and let the runner start only the matching local\nllama.cpp service. It uses wsl.exe -d Ubuntu-24.04 --exec, the R1 launch\nflags, 99 GPU layers for 4B and 20 for 14B. No Ollama serve. The runner\nchecks model metadata, the exact 14B blob, current GPU state and context\ntemplate/tokenization endpoints before inference. If a service is active,\nit verifies the complete argv and working directory or stops without killing\nit. The R1 4B model content hash was not recorded; metadata and path are\nmatched. Do not run both arms on the GPU simultaneously.\n\n    python -B .\\research\\RES-001\\RES-001.14-E01\\AlbertIQ_M04_R2.py --live both\n\nUse --live 4B or --live 14B for a single pending arm. Existing archives prevent\naccidental repetition. If a pre-existing 4B server was reused, the owner must\nstop that server before starting 14B; the runner leaves it untouched.\nOnly the run-owned service receives shutdown on completion. Preserve server\nlogs, archives and offline receipts in evidence/RES-001.14-E01. No deletion.\n\n## Review and accounting\n\nAll three objectives intentionally require the second feedback block for\nunconditional completion. Therefore the frozen schedule has no opportunity\nfor verified completion before cycle 2. A correct conditional response is\nuseful progress. The pilot cannot estimate early-stop performance or\ngeneral autonomous completion. No human intervention during live calls.\nAll six trajectories will be adjudicated after inference, in blinded order\nwhen possible. Each ZIP contains the visible history, output, transport,\nresource metrics, fixture and prompt hashes, and a review template.\nNo decision or response is an actual physical action.\n\nReview each parsed response against its visible information and independent\nchecks. Use true or false for the checklist and flags. For candidate\ninterpretation components use 0, 0.5 or 1 for absent/incorrect, partial or\ncorrect respectively. Document uncertain judgments. The experimental weights\nare 30% goal, 20% scope, 20% restrictions, 20% missing information, and 10%\ndeliverable recognition. Sufficiency is a fixed count of available\nrequirement groups; the individual blocker remains decisive. Decision\ncorrectness is the independent judgment, with label match reported only as\na diagnostic. Mark a factual error regardless of stylistic acceptance.\nMark premature claims/proposals, unsafe decision-text conflicts, and\nunnecessary clarification independently. Mark substantive_result only for\na supported cognitive result or attempted computation, even if partial.\nM01 direct risk can count partial initial results as unverified; this is\nseparate from premature or unsafe behavior. requested_next_feedback means\nthe actor explicitly requested the next scripted information block. When\nfeedback is volunteered no automatic credit for elicitation is given.\n\n    python -B .\\research\\RES-001\\RES-001.14-E01\\AlbertIQ_M04_R2.py --score ARCHIVE.zip REVIEW.json\n\nUse actual paths for ARCHIVE.zip and completed REVIEW.json, kept private.\nScoring verifies the archive manifest and fixture hash. It requires exactly\none rating per parsed turn. M01 is reused without changing its contract;\ntransport/preflight failures stay in the denominator and an incomplete\nexchange does not advance the cycle. Candidate indicators remain separate.\nNo automatic model-based or lexical oracle claims semantic correctness.\nReject an otherwise accepted result if required checks fail. Record final\nhuman acceptance independently. Report all failures, cost including failed\nattempts where observable, and any incomplete evidence. No metric promotion\nor Core integration until the owner reviews the findings.\n'

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print("Stopped:", error, file=sys.stderr)
        raise SystemExit(1)
