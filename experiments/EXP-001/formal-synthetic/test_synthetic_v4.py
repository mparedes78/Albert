import json
from pathlib import Path
import tempfile
import unittest
from run_synthetic_v4 import command, normalize_host, parse_rows, placement, ROUNDS, thermal_active, process_shared, shared_assessment, MIB, SHA, ENV, seal, reuse_cpu

class TestSynthetic(unittest.TestCase):
    def test_order(self):
        self.assertEqual([r[0] for r in ROUNDS.values()], ["cpu","gpu","hybrid"])
    def test_modes(self):
        for mode,ngl,dev in (("cpu","0","none"),("gpu","99","CUDA0"),("hybrid","19","CUDA0")):
            c=command(mode,2)
            self.assertEqual(c[c.index("-ngl")+1],ngl)
            self.assertEqual(c[c.index("-dev")+1],dev)
            self.assertEqual(c[c.index("-t")+1],"4")
    def test_telemetry(self):
        h=normalize_host({"gpu":"8151, 2441, 5451, 57.78, 1, 13.48, 315"})
        self.assertEqual(h["vram_free"],5451)
        self.assertEqual(h["temp_c"],57.78)
    def test_bad_telemetry(self):
        with self.assertRaises(ValueError):
            normalize_host({"gpu":"8151, 2441, N/A, 57, 1, 13, 315"})
    def test_parse(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.jsonl"
            rows=[dict(build_commit="7b923e60a",build_number=13368,n_threads=4,n_gpu_layers=19,n_prompt=a,n_gen=b,samples_ts=[10,11],backends="CUDA") for a,b in [(512,0),(0,128),(512,128)]]
            p.write_text("\n".join(map(json.dumps,rows)))
            self.assertEqual(parse_rows(p,"hybrid",2)["pp512_tg128"],[10,11])
            p.write_text(json.dumps(rows[0]))
            with self.assertRaises(ValueError): parse_rows(p,"hybrid",2)
    def test_placement(self):
        self.assertTrue(placement("offloaded 0/37 layers","cpu"))
        self.assertFalse(placement("offloaded 0/37 layers\nCUDA0 KV buffer size","cpu"))
        self.assertTrue(placement("offloading 18 repeating layers\noffloaded 19/37 layers\nCPU CUDA0","hybrid"))
        self.assertFalse(placement("offloading 17 repeating layers\noffloaded 18/37 layers\nCPU CUDA0","hybrid"))
        self.assertTrue(placement("offloaded 37/37 layers\nCUDA0","gpu"))


class TestMonitorV3(unittest.TestCase):
    def entry(self,pid,name,shared):
        return {"pid":pid,"name":name,"instance":f"pid_{pid}_adapter0","shared_bytes":shared,"dedicated_bytes":0}
    def host(self,rows,total):
        return {"gpu_processes":rows,"shared_bytes":total}
    def baseline(self):
        h=self.host([self.entry(1,"chrome",50*MIB),self.entry(2,"vmmemWSL",10*MIB)],100*MIB)
        return {"shared":h["shared_bytes"],"process_shared":process_shared(h)}
    def test_thermal_states(self):
        for value,expected in [("Not Active, Not Active",False),("Active, Not Active",True),("Not Active, Active",True),("Active, Active",True),("not active, NOT ACTIVE",False)]:
            self.assertEqual(thermal_active(value),expected)
        for value in (None,"","Unknown","N/A, N/A"):
            with self.assertRaises(ValueError): thermal_active(value)
    def test_shared_non_wsl_growth_records_review(self):
        h=self.host([self.entry(1,"chrome",70*MIB),self.entry(2,"vmmemWSL",10*MIB)],119*MIB)
        v=shared_assessment(h,self.baseline())
        self.assertTrue(v["screen_exceeded"])
        self.assertTrue(v["review_required"])
        self.assertFalse(v["stop"])
    def test_wsl_proxy_growth_stops_screened_event(self):
        h=self.host([self.entry(1,"chrome",68*MIB),self.entry(2,"vmmemWSL",11*MIB)],119*MIB)
        self.assertTrue(shared_assessment(h,self.baseline())["stop"])
    def test_wsl_proxy_threshold_independent(self):
        h=self.host([self.entry(2,"vmmemWSL",27*MIB)],101*MIB)
        self.assertTrue(shared_assessment(h,self.baseline())["stop"])
    def test_direct_process_growth_stops(self):
        h=self.host([self.entry(3,"llama-bench",1)],100*MIB)
        self.assertTrue(shared_assessment(h,self.baseline())["stop"])
    def test_missing_process_telemetry_rejected(self):
        with self.assertRaises(ValueError): process_shared({"gpu_processes":[]})
    def test_unknown_process_growth_requires_review(self):
        h=self.host([self.entry(5,"",30*MIB)],119*MIB)
        v=shared_assessment(h,self.baseline())
        self.assertTrue(v["review_required"])
        self.assertFalse(v["stop"])
    def test_no_growth(self):
        h=self.host([self.entry(1,"chrome",50*MIB),self.entry(2,"vmmemWSL",10*MIB)],100*MIB)
        self.assertFalse(shared_assessment(h,self.baseline())["review_required"])


class TestV4Policy(unittest.TestCase):
    entry=TestMonitorV3.entry
    host=TestMonitorV3.host
    baseline=TestMonitorV3.baseline
    def test_84_mib_gpu_growth_allowed_for_review(self):
        h=self.host([self.entry(2,"vmwp",84*MIB)],184*MIB)
        v=shared_assessment(h,self.baseline(),"gpu")
        self.assertFalse(v["stop"]); self.assertTrue(v["review_required"])
        self.assertEqual(v["shared_budget_mib"],256)
    def test_gpu_limit_boundary(self):
        h=self.host([self.entry(2,"vmwp",256*MIB)],356*MIB)
        self.assertFalse(shared_assessment(h,self.baseline(),"gpu")["stop"])
        h["shared_bytes"]+=1
        self.assertTrue(shared_assessment(h,self.baseline(),"gpu")["stop"])
    def test_hybrid_proxy_limit(self):
        h=self.host([self.entry(2,"vmwp",257*MIB)],100*MIB)
        self.assertTrue(shared_assessment(h,self.baseline(),"hybrid")["stop"])
    def test_direct_gpu_limit(self):
        h=self.host([self.entry(3,"llama-bench",257*MIB)],100*MIB)
        self.assertTrue(shared_assessment(h,self.baseline(),"gpu")["stop"])

class TestReuse(unittest.TestCase):
    def create_source(self,folder):
        cpu=folder/"cpu"; cpu.mkdir()
        (folder/"manifest.json").write_text(json.dumps({"artifacts":{str(p):v for p,v in SHA.items()}}))
        (cpu/"command.json").write_text(json.dumps({"args":command("cpu",2),"GOMP_SPINCOUNT":"0","LD_LIBRARY_PATH":ENV["LD_LIBRARY_PATH"]}))
        rows=[dict(build_commit="7b923e60a",build_number=13368,n_threads=4,n_gpu_layers=0,n_prompt=a,n_gen=b,samples_ts=[10,11],backends="CUDA") for a,b in [(512,0),(0,128),(512,128)]]
        (cpu/"stdout.jsonl").write_text("\n".join(map(json.dumps,rows)))
        (cpu/"stderr.log").write_text("offloaded 0/37 layers")
        (cpu/"status.json").write_text(json.dumps({"mode":"cpu","status":"COLLECTED","exit_code":0,"rates":parse_rows(cpu/"stdout.jsonl","cpu",2),"baseline":{"temp":54}}))
        seal(folder)
    def test_verified_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d); self.create_source(folder)
            self.assertEqual(reuse_cpu(folder)["rates"]["pp0_tg128"],[10,11])
            self.assertIn("source_ledger_sha256",reuse_cpu(folder)["reuse"])
    def test_tampered_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d); self.create_source(folder)
            (folder/"cpu/stderr.log").write_text("modified")
            with self.assertRaises(ValueError): reuse_cpu(folder)
    def test_wrong_profile_rejected_even_if_resealed(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d); self.create_source(folder)
            p=folder/"cpu/command.json"; c=json.loads(p.read_text()); c["GOMP_SPINCOUNT"]="300000"; p.write_text(json.dumps(c)); seal(folder)
            with self.assertRaises(ValueError): reuse_cpu(folder)

if __name__=="__main__": unittest.main()


