import json
from pathlib import Path
import tempfile
import unittest
from run_synthetic_v3 import command, normalize_host, parse_rows, placement, ROUNDS, thermal_active, process_shared, shared_assessment, MIB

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

if __name__=="__main__": unittest.main()

