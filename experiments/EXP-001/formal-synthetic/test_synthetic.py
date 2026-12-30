import json
from pathlib import Path
import tempfile
import unittest
from run_synthetic import command, normalize_host, parse_rows, placement, ROUNDS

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

if __name__=="__main__": unittest.main()
