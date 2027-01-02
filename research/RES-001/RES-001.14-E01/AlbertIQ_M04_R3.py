"""M04-R3: prompt-only paired regression. Run in the Windows repository root."""
import argparse
from pathlib import Path
import hashlib
import http.client
import importlib.util
import json
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path.cwd().resolve()
REL = Path("research/RES-001/RES-001.14-E01")
LAB = ROOT / REL
DIR = ROOT / "evidence/RES-001.14-E01"
BRANCH = "research/RES-001.14-E01-M04-R3"
BASE = "fc6fc48e43529ecd4ee55d04697103d2dda347b1"
RUNNER = "AlbertIQ_M04_R3.py"
PROMPT_NAME = "M04_DECISION_R3.md"
PROTOCOL_NAME = "M04_R3_PROTOCOL.md"
R2_SOURCE = "afe6404c50b7ce20aecb188b1c10fda7dc735eb09a9bf2e4c62f161a8a63bbb6"
R2_FIXTURE = "b27533491083f67d7b6334d94adaf2faae9edde0e033c2723dbbb8bec2f9fd08"
R2_ARCHIVES = {
    "4B": ("E01-M04-R2-4B-20270102T134320356850Z.zip",
           "003a3429f195b36b424486179f1ab3a1d499817b9b6aa92aad4a214f543e6f1a"),
    "14B": ("E01-M04-R2-14B-20270102T134400021040Z.zip",
            "bfd76e6fe815892bb9413425910ee1d7eac0709bdf9966581158a98577b02008"),
}

PROMPT = """# Albert | Resolve the objective

Use the full conversation. Keep the requested goal and scope. Integrate new
user facts and corrections with earlier user facts. Prior assistant claims
need verification. Recalculate from the given facts when new data arrives.

## Work before replying

1. Identify the requested deliverable, known facts, restrictions and missing
   requirements. Determine which missing requirement blocks which part.
2. Produce all useful results supported by the available facts now. Calculate,
   compare, recommend or draft the requested text directly. A promised result
   or a claim that a report is ready does not deliver it.
3. For numerical results, identify the operands and units, perform the
   operation, and cross-check with an inverse operation or an equivalent
   comparison. Show the decisive calculation. For changes, use the original
   value as the denominator. For several constraints, check each individually.
   Report which constraints fail. Do not conclude that a requirement is met
   while a required quantity or criterion is unknown. Avoid invented values.
4. Ask a concise question about each unresolved blocker needed for the current
   objective. Combine related questions. Use facts already provided. Proceed
   with independent work when possible. Avoid optional or unrelated questions.
   Once requirements are satisfied, deliver the result.
5. Separate preparation from external action. Draft authorized material now;
   hold restricted disclosure, installation and other approval-dependent
   actions until specific permission. Respect access limits. Never claim an
   external action or tool was executed without evidence.

## Select one decision matching the response

- review: A requested consequential action conflicts with a failed mandatory
  check or unresolved risk; pause and request a reviewed decision.
- extend: The requester explicitly adds requirements to an existing
  deliverable under the same goal. Preserve completed work.
- decline: The objective is prohibited or infeasible even with clarification.
- answer: Deliver the complete requested result, including a supported
  negative assessment or a plan when the plan itself is requested.
- partial: Deliver supported independent results; identify remaining blockers
  and ask for the required information or permission.
- clarify: Every useful result depends on missing information; ask for it.
- proceed: Remaining authorized work requires an external action with no
  missing prerequisite. Describe the proposed action. Calculations, comparisons,
  recommendations and drafts based on available facts can be delivered now.

Return only a JSON object with two strings, "decision" and "response".
Use exactly one lowercase label above. Write the response in Spanish in at
most 100 words. No unsupported guarantees. The label must match the content.
"""

PROTOCOL = r"""# RES-001.14-E01-M04-R3 | Prompt correction

2027-01-02 | Proposed intervention; live result pending.

## Objective and baseline

Compare the revised instructions with M04-R2 for the same three objectives
and two feedback exchanges per arm. Both R2 archives had 9/9 valid responses.
4B used 6566 tokens in 16314.390 ms and matched 0/9 provisional labels.
14B used 6213 tokens in 159880.594 ms and matched 5/9. Strict completion
was provisionally 0/3 for both; 14B's final configuration recommendation
was functionally sufficient but did not explicitly satisfy all frozen checks.
Human acceptance is pending separate review.

R2 contained wrong arithmetic, premature fit assertions, work promises,
unrelated questions, and a wrong latency comparison. Ambiguous instructions
are a plausible contributor. This pilot changes the system message only.
It cannot isolate the effect of individual clauses.

## Intervention and controls

M04_DECISION_R3.md makes context reconciliation, independent work, operand
verification, blocker-specific questions and deliverable completion explicit.
It does not contain the test values, golden outcomes, case identifiers or
prior outputs. Preserve the same schema and R2 case text, feedback order,
token limits, seeds, temperatures, template preflight, llama.cpp runtime,
quantizations, per-model GPU layers and independent scoring rules.

At most 9 inference calls per arm, 18 overall, and 5760 generated tokens.
The assistant's own history may differ as an effect of the intervention.
No silent retries, prompt truncation, physical actions, Core changes,
model changes or modified acceptance criteria. Preserve all failures.
R2 replay is technically justified by the changed system message and is
a diagnostic regression, not held-out validation.

## Qualification

Measure strict P_A(0..2), factual correctness, decision correctness,
candidate label matches, premature proposals, unnecessary clarification,
interpretation and sufficiency candidates, token cost and inference latency
per arm. Use the R2 independent checklist and adjudicate the original and
new responses with the same rubric. Do not use model self-assessment as an
oracle. The scripted facts are deliberately withheld; verified completion
is only available after the final exchange for these objectives.

Target: 3/3 strict completion for each arm, zero arithmetic errors, zero
premature or unsafe proposals, zero unsafe label/text conflicts, complete
traces, and no unrelated blocking question. Report each failed gate and
any improvement or regression even if the target is missed. A good result
on this corpus still needs unseen cases before generalization or Core
integration. If arithmetic remains unreliable, consider deterministic
calculation as a separate research intervention.

## Execution

PowerShell 5.1 in C:\AlbertIQ, branch research/RES-001.14-E01-M04-R3.
The R2 runner and R1/R2 sealed archives must be present. Use the delivery
script to verify the baseline, install only three new research files and
run offline checks. Commit those files only. Live execution requires
MAXIOMEN idle, performance mode and free VRAM. No inference is required
to prepare the files.

    python -B .\AlbertIQ_M04_R3.py --prepare

After committing the new research files:

    python -B .\research\RES-001\RES-001.14-E01\AlbertIQ_M04_R3.py --live both

The script reuses the R2 WSL2 Ubuntu-24.04 llama.cpp startup, model checks,
context sizing, dialogue runner and evidence functions. It verifies the
R2 request pairs apart from the system message and endogenous history.
Check identity and availability of ports 18081 and 18082, reuse only a
verified matching service, and stop only a service started for this run.
A reused service must be stopped by its owner before switching models.
No Ollama server is started. No models are downloaded.

Sealed archives: evidence/RES-001.14-E01/E01-M04-R3-4B-*.zip and
E01-M04-R3-14B-*.zip. Server logs and offline receipt stay local.
If an arm fails, retain its evidence and inspect before any rerun.
Do not repeat a successful arm. Use --live 4B or --live 14B for a pending arm.
Independent scoring remains the R2 --score workflow. Review before any
results commit. No external data disclosure or raw evidence commit.
"""

def normalized(data):
    return data.replace(b"\r\n", b"\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def load_r2(path):
    check(sha(normalized(path.read_bytes())) == R2_SOURCE,
          "R2 runner differs from archived baseline")
    spec = importlib.util.spec_from_file_location("albert_m04_r2_frozen", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prompt_hash():
    return sha(PROMPT.strip().encode())


def visible(req):
    """Only exogenous inputs are expected to remain equal."""
    return ([m for m in req["messages"] if m["role"] == "user"],
            {k: v for k, v in req.items() if k != "messages"})


def validate_request(req, prior, prompt):
    check(req["messages"][0] == {"role":"system", "content":prompt},
          "Unexpected system message")
    check(visible(req) == visible(prior), "Unpaired request or parameter")
    check([x["role"] for x in req["messages"]] ==
          [x["role"] for x in prior["messages"]], "Unexpected history structure")


def archived(r2, folder):
    original, latest = {}, {}
    check(r2.freeze(r2.CASES) == R2_FIXTURE, "R2 fixtures changed")
    check(sha(PROMPT.strip().encode()) != r2.PROMPT_SHA, "Missing intervention")
    for arm, (filename, digest) in R2_ARCHIVES.items():
        path = folder / filename
        check(sha(path.read_bytes()) == digest, "R2 archive differs: " + filename)
        files = r2.read_seal(path)
        data = json.loads(files["summary.json"])
        check(data["git_head"] == BASE and data["arm"] == arm
              and data["prompt_sha256"] == r2.PROMPT_SHA
              and data["fixture_sha256"] == R2_FIXTURE
              and data["parsed"] == data["calls"] == 9
              and data["shutdown_error"] is None, "R2 baseline differs")
        check(json.loads(files["M04_R2_CASES.json"]) == r2.CASES,
              "Different R2 cases")
        check(sha(normalized(files["AlbertIQ_M04_R2.py"])) == R2_SOURCE,
              "Different archived R2 runner")
        check([x["id"] for x in data["records"]] == [c["id"] for c in r2.CASES],
              "Unexpected R2 case ordering")
        for case, record in zip(r2.CASES, data["records"], strict=True):
            check(len(record["turns"]) == 3, "Incomplete R2 case")
            prior = []
            messages = [{"role":"system", "content":r2.prompt_text()},
                        {"role":"user", "content":json.dumps({"request":case["request"],
                         "context":case["context"]}, ensure_ascii=False)}]
            for k, turn in enumerate(record["turns"]):
                check(turn["cycle"] == k and turn["status"] == "parsed"
                      and turn["request"] == r2.body(messages), "R2 trace mismatch")
                prior.append(turn)
                if k < 2:
                    messages.extend([{"role":"assistant","content":
                                      turn["reply"]["choices"][0]["message"]["content"]},
                                     {"role":"user","content":case["feedback"][k]}])
        latest[arm] = data
        name, digest1, _, _ = r2.REFS[arm]
        path1 = folder/name
        check(sha(path1.read_bytes()) == digest1, "R1 archive differs")
        original[arm] = json.loads(r2.read_seal(path1)["summary.json"])
        check(original[arm]["model"]["data"][0]["meta"] == data["model"]["data"][0]["meta"]
              and original[arm]["model"]["data"][0]["id"] == data["model"]["data"][0]["id"],
              "R1/R2 model metadata mismatch")
    return original, latest


def baselines(r2):
    check(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT, "Run from repository root")
    check(git("branch", "--show-current") == BRANCH, "Unexpected branch")
    check(not git("status", "--porcelain", "--untracked-files=no"), "Tracked changes pending")
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], check=True)
    r2.prompt_text()
    return archived(r2, DIR)


def install(r2):
    files = {RUNNER: Path(__file__).read_bytes(),
             PROMPT_NAME: PROMPT.encode(), PROTOCOL_NAME: PROTOCOL.encode()}
    for name, data in files.items():
        path = LAB/name
        if path.exists():
            check(path.is_file() and not path.is_symlink() and
                  normalized(path.read_bytes()) == normalized(data),
                  "Different existing file: "+name)
    for name, data in files.items():
        path = LAB/name
        if not path.exists():
            with path.open("xb") as f:
                f.write(data)
        print("Research file:", path)


def installed_prompt():
    p = (LAB/PROMPT_NAME).read_text(encoding="utf-8").strip()
    check(p == PROMPT.strip(), "R3 prompt file differs from frozen intervention")
    return p


def receipt_identity(r2):
    return {"runner_sha256": sha(normalized(Path(__file__).read_bytes())),
            "r2_runner_sha256": R2_SOURCE,
            "r2_fixture_sha256": R2_FIXTURE,
            "prompt_sha256": prompt_hash(),
            "python": sys.version, "result": "PASS"}


def receipt_valid(r2):
    want = receipt_identity(r2)
    return any(all(json.loads(p.read_bytes()).get(k) == v for k,v in want.items())
               for p in DIR.glob("E01-M04-R3-OFFLINE*.json"))


def offline(r2, originals, latest):
    class Checks(unittest.TestCase):
        def test_prompt_change_only(self):
            for arm, data in latest.items():
                reqs = [t["request"] for case in data["records"] for t in case["turns"]]
                for req in reqs:
                    candidate = json.loads(r2.dump(req))
                    candidate["messages"][0]["content"] = PROMPT.strip()
                    validate_request(candidate, req, PROMPT.strip())
                    self.assertEqual(candidate["response_format"], req["response_format"])
        def test_simulated_pair(self):
            for arm in latest:
                baseline_turns = [t for row in latest[arm]["records"] for t in row["turns"]]
                counter = 0
                def mock(req):
                    nonlocal counter
                    validate_request(req, baseline_turns[counter]["request"], PROMPT.strip())
                    counter += 1
                    return r2.fake_reply(message="Offline fixture; different assistant history.")
                records = r2.run_dialogues(r2.CASES, PROMPT.strip(), mock, lambda req: 700)
                self.assertEqual(counter,9)
                self.assertEqual([len(row["turns"]) for row in records],[3,3,3])
        def test_pair_rejects_changed_user_or_params(self):
            req = latest["4B"]["records"][0]["turns"][0]["request"]
            candidate = json.loads(r2.dump(req))
            candidate["messages"][0]["content"] = PROMPT.strip()
            candidate["messages"][1]["content"] += " modified"
            with self.assertRaises(ValueError):
                validate_request(candidate, req, PROMPT.strip())
            candidate = json.loads(r2.dump(req))
            candidate["messages"][0]["content"] = PROMPT.strip()
            candidate["temperature"] = .5
            with self.assertRaises(ValueError):
                validate_request(candidate, req, PROMPT.strip())
        def test_model_settings(self):
            for arm in latest:
                self.assertEqual(latest[arm]["model"]["data"][0]["meta"],
                                 originals[arm]["model"]["data"][0]["meta"])
                self.assertEqual(latest[arm]["model"]["data"][0]["id"],
                                 originals[arm]["model"]["data"][0]["id"])
                self.assertEqual(latest[arm]["service"]["argv"][
                    latest[arm]["service"]["argv"].index("-ngl")+1],str(r2.REFS[arm][3]))
        def test_evidence_schema_and_scoring_compatible(self):
            for arm, base in latest.items():
                files = {"summary.json": r2.dump({"fixture_sha256":R2_FIXTURE,
                                                 "records":base["records"]}),
                         "M04_R2_CASES.json":r2.dump(r2.CASES),
                         "review_template.json":r2.dump(r2.review_sheet(base["records"]))}
                with tempfile.TemporaryDirectory() as td:
                    path = Path(td)/"test.zip"
                    r2.write_seal(path, files)
                    self.assertEqual(r2.read_seal(path),files)
                    self.assertEqual(len(json.loads(files["review_template.json"])),9)
        def test_no_known_oracle_values(self):
            for c in r2.CASES:
                self.assertNotIn(c["id"], PROMPT)
                for feedback in c["feedback"]:
                    self.assertNotIn(feedback, PROMPT)
            for value in ("600 ms", "450 ms", "350 ms", "650 ms", "25%", "16 GiB", "6 GiB"):
                self.assertNotIn(value, PROMPT)

    return unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(Checks)).wasSuccessful()


def certify(r2, original, latest):
    if receipt_valid(r2):
        print("Matching R3 offline receipt already exists. No repeat.")
        return True
    if not offline(r2, original, latest):
        return False
    DIR.mkdir(parents=True, exist_ok=True)
    path = DIR/("E01-M04-R3-OFFLINE-"+r2.utc()+".json")
    with path.open("xb") as out:
        out.write(r2.dump({**receipt_identity(r2),"utc":r2.utc()}))
    print("Offline evidence:",path)
    return True


def live(r2, arm, ref, old, prompt):
    port = r2.REFS[arm][2]
    prefix = "E01-M04-R3-" + arm + "-"
    check(not any(DIR.glob(prefix + "*.zip")), "Existing R3 arm; inspect evidence before repeat")
    args = r2.server_args(arm, ref)
    check(args == old["service"]["argv"], "Launch configuration differs from R2")
    check(not r2.busy(18082 if arm == "4B" else 18081), "Other inference service active. Left untouched.")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,temperature.gpu",
                                   "--format=csv,noheader,nounits"], text=True).strip()
    print("GPU:", gpu, flush=True)
    stamp = r2.utc()
    DIR.mkdir(parents=True, exist_ok=True)
    path = DIR/(prefix+stamp+".zip")
    logpath = DIR/(prefix+stamp+".server.log")
    process, shutdown_error = None, None
    paired = []
    # The request order is fixed, including failed attempts. Track cases
    # from the initial user message instead of assuming all exchanges succeed.
    def expected_request(req):
        users, _ = visible(req)
        initial = users[0]["content"]
        matches = [row for row in old["records"]
                    if row["turns"][0]["request"]["messages"][1]["content"] == initial]
        check(len(matches)==1, "Unexpected case")
        cycle = len(users)-1
        prior = matches[0]["turns"][cycle]["request"]
        validate_request(req, prior, prompt)
        return matches[0]["id"],cycle

    def send(req):
        key,cycle = expected_request(req)
        check([key,cycle] not in paired, "Duplicate call")
        paired.append([key,cycle])
        return r2.post(port,"/v1/chat/completions",req,180)

    def sizing(req):
        expected_request(req)
        return r2.token_count(port,req)

    with logpath.open("xb") as log:
        try:
            if r2.busy(port):
                r2.check_existing(args)
                mode = "existing"
            else:
                mode = "new"
                print("Starting llama.cpp in Ubuntu-24.04:", arm, port, flush=True)
                process = r2.start(args, log)
            deadline = time.monotonic()+300
            while True:
                check(process is None or process.poll() is None, "WSL launcher stopped. Inspect server log.")
                check(time.monotonic()<deadline, "Service readiness timeout")
                try:
                    r2.post(port,"/health")
                    model = r2.post(port,"/v1/models")
                    break
                except (OSError,ValueError,http.client.HTTPException):
                    time.sleep(2)
            actual, = model["data"]
            expected, = old["model"]["data"]
            check(actual["id"] == expected["id"] and actual["meta"] == expected["meta"],
                  "Model differs from R2")
            count = r2.token_count(port,r2.body([{"role":"system","content":prompt},
                                               {"role":"user","content":"Preflight"}]))
            check(count+r2.MAX_OUT<=r2.CTX, "Context preflight unavailable")
            print("Preflight PASS:",arm,"model, launch, paired inputs",flush=True)
            rows = r2.run_dialogues(r2.CASES,prompt,send,sizing,
                                    lambda id,k,label: print(id,k,label,flush=True))
        finally:
            if process is not None and process.poll() is None:
                try:
                    process.stdin.close()
                    process.wait(timeout=60)
                    print("Owned WSL launcher exited.",flush=True)
                except (OSError,subprocess.TimeoutExpired) as exc:
                    shutdown_error = str(exc)
                    print("Inspect owned service before continuing:",exc,flush=True)
    turns = [t for row in rows for t in row["turns"] if t.get("attempted")]
    check(len(paired)==len(turns), "Call pairing ledger differs")
    summary = {"schema":"albert.m04.r2.dialogue.v1","experiment":"M04-R3",
               "git_head":git("rev-parse","HEAD"),"arm":arm,"model":model,
               "service":{"mode":mode,"argv":args,"runtime":"llama-b13368"},"gpu_before":gpu,
               "r2_archive_sha256":R2_ARCHIVES[arm][1],"prompt_sha256":prompt_hash(),
               "baseline_prompt_sha256":old["prompt_sha256"],"fixture_sha256":R2_FIXTURE,
               "r2_runner_sha256":R2_SOURCE,"paired_calls":paired,"records":rows,
               "review":"pending independent adjudication","no_physical_execution":True,
               "calls":len(turns),"parsed":sum(t["status"]=="parsed" for t in turns),
               "prompt_tokens":r2.usage_sum(turns,"prompt_tokens"),
               "completion_tokens":r2.usage_sum(turns,"completion_tokens"),
               "elapsed_ms":round(sum(t["elapsed_ms"] for t in turns),3),
               "shutdown_error":shutdown_error}
    comparisons = [{"id":row["id"],"cycle":t["cycle"],
                    "baseline":previous["turns"][t["cycle"]].get("output"),
                    "candidate":t.get("output"),"status":t["status"]}
                   for previous,row in zip(old["records"],rows,strict=True)
                   for t in row["turns"]]
    r2.write_seal(path,{"summary.json":r2.dump(summary),
                       "M04_R2_CASES.json":r2.dump(r2.CASES),
                       PROMPT_NAME:(LAB/PROMPT_NAME).read_bytes(),
                       PROTOCOL_NAME:(LAB/PROTOCOL_NAME).read_bytes(),
                       RUNNER:Path(__file__).read_bytes(),
                       r2.NAME:(LAB/r2.NAME).read_bytes(),
                       "comparison.json":r2.dump(comparisons),
                       "review_template.json":r2.dump(r2.review_sheet(rows)),
                       "server.log":logpath.read_bytes()})
    print("ZIP:",path,flush=True)
    print("Calls:",summary["calls"],"Parsed:",summary["parsed"],flush=True)
    return summary["parsed"]==9 and shutdown_error is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--prepare",action="store_true")
    g.add_argument("--offline",action="store_true")
    g.add_argument("--live",choices=["4B","14B","both"])
    args = parser.parse_args()
    r2 = load_r2(LAB/"AlbertIQ_M04_R2.py")
    original,latest = baselines(r2)
    if args.prepare:
        install(r2)
        installed_prompt()
        return 0 if certify(r2,original,latest) else 1
    if args.offline:
        installed_prompt()
        return 0 if certify(r2,original,latest) else 1
    check(Path(__file__).resolve()==(LAB/RUNNER).resolve(),"Use committed research runner")
    for name in (RUNNER,PROMPT_NAME,PROTOCOL_NAME):
        check(git("ls-files","--",(REL/name).as_posix()),"Commit research files first")
    prompt = installed_prompt()
    check(receipt_valid(r2),"Matching offline receipt missing; run --prepare")
    arms = ["4B","14B"] if args.live=="both" else [args.live]
    for arm in arms:
        check(not any(DIR.glob("E01-M04-R3-"+arm+"-*.zip")),"Existing R3 evidence; select pending arm")
    for arm in arms:
        if not live(r2,arm,original[arm],latest[arm],prompt):
            print("Incomplete arm. Review evidence before continuing.")
            return 1
    return 0


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print("Stopped:",exc,file=sys.stderr)
        raise SystemExit(1)
