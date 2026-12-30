"""Synthetic self-tests only: no model, hardware, runtime or downloads."""
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import run_ab_v2 as run_ab
from collections import Counter
from run_ab_v2 import matrix, parse_result, aggregate

def fixture(case, rate=8.53):
    return json.dumps({"build_number":13368,"build_commit":"7b923e60a",
      "n_threads":case["threads"],"poll":0,"n_prompt":0,"n_gen":8,
      "n_gpu_layers":0,"backend":"CPU","no_kv_offload":True,
      "no_op_offload":True,"avg_ts":rate})

def omp(case):
    return f"[host] GOMP_SPINCOUNT = '{case['spin']}'"

class RunnerTests(unittest.TestCase):
    def test_matrix(self):
        m=matrix()
        self.assertEqual(len(m),18)
        self.assertEqual(len({x["case"] for x in m}),18)
        self.assertEqual(set(Counter((x["threads"],x["spin"]) for x in m).values()),{3})
        for i in range(0,18,2):
            self.assertEqual(m[i]["threads"],m[i+1]["threads"])
            self.assertNotEqual(m[i]["spin"],m[i+1]["spin"])
        for t in (4,8,16):
            first_spins=[next(c["spin"] for c in m if c["threads"]==t and c["round"]==r) for r in (1,2,3)]
            self.assertNotEqual(first_spins[0],first_spins[1])
            self.assertEqual(first_spins[0],first_spins[2])
    def test_parse(self):
        c=matrix()[0]
        self.assertEqual(parse_result(fixture(c),omp(c),c),8.53)
    def test_actual_b13368_plural_backends(self):
        case=matrix()[0]
        # Relevant fields from operator-supplied real b13368 JSONL row.
        row={"build_commit":"7b923e60a","build_number":13368,
             "backends":"CPU","n_threads":4,"poll":0,"n_gpu_layers":0,
             "no_kv_offload":True,"no_op_offload":1,"devices":"none",
             "n_prompt":0,"n_gen":8,"avg_ts":7.804768}
        self.assertEqual(parse_result(json.dumps(row),omp(case),case),7.804768)
        row["backends"]="CUDA"
        with self.assertRaises(ValueError):
            parse_result(json.dumps(row),omp(case),case)
    def test_invalid_spin(self):
        c=matrix()[0]
        with self.assertRaises(ValueError):
            parse_result(fixture(c),"GOMP_SPINCOUNT = '123'",c)
    def test_invalid_backend(self):
        c=matrix()[0];d=json.loads(fixture(c));d["backend"]="CUDA"
        with self.assertRaises(ValueError):
            parse_result(json.dumps(d),omp(c),c)
    def test_invalid_rate_and_record_count(self):
        c=matrix()[0]
        for rate in (0,-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                parse_result(fixture(c,rate),omp(c),c)
        with self.assertRaises(ValueError):
            parse_result(fixture(c)+"\n"+fixture(c),omp(c),c)
    def test_timeout_not_zero(self):
        rows=[]
        for c in matrix():
            timeout=c["threads"]==16 and c["spin"]==300000
            rows.append(dict(c,status="TIMEOUT" if timeout else "VALID",rate=None if timeout else 8.0))
        a,passing=aggregate(rows)
        self.assertIsNone(a[16,300000]["median"])
        self.assertEqual(a[16,300000]["timeouts"],3)
        self.assertIn(16,passing)
        rows[0]["status"]="INVALID"
        self.assertEqual(aggregate(rows)[1],[])

    def mock_trial(self, slow):
        case=matrix()[0]
        with TemporaryDirectory() as tmp:
            root=Path(tmp);rt=root/"runtime";rt.mkdir();out=root/"out";out.mkdir()
            bench=rt/"llama-bench";model=root/"model.gguf";model.touch()
            source="#!/usr/bin/env python3\nimport os,time,sys\n"
            if slow:
                source += "time.sleep(10)\n"
            else:
                source += "print(" + repr(fixture(case)) + ")\n"
                source += "print('GOMP_SPINCOUNT = ' + os.environ['GOMP_SPINCOUNT'], file=sys.stderr)\n"
            bench.write_text(source);bench.chmod(0o700)
            with patch.object(run_ab,"mem_state",return_value={"available_bytes":3*run_ab.GIB,"swap_used_bytes":0}), \
                 patch.object(run_ab,"cgroup_state",return_value={}), \
                 patch.object(run_ab.shutil,"disk_usage",return_value=SimpleNamespace(free=20*run_ab.GIB)), \
                 patch.object(run_ab,"TIMEOUT",0.25 if slow else 3):
                return run_ab.trial(root,rt,model,case,out)
    def test_stub_process_success(self):
        self.assertEqual(self.mock_trial(False)["status"],"VALID")
    def test_stub_process_timeout(self):
        r=self.mock_trial(True)
        self.assertEqual(r["status"],"TIMEOUT")
        self.assertEqual(r["exit_code"],124)
        self.assertIsNone(r["rate"])

if __name__=="__main__":
    unittest.main()
