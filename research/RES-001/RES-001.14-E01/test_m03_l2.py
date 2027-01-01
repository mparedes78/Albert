"""Only the new prompt intervention is tested; no existing test reruns."""
import copy
import unittest

from run_m03_l2 import PromptTransport, comparable_model, comparison, PROMPT_FILE
from run_p1 import Recorder
from albert.llamacpp import LlamaCppInterpreter


class L2Tests(unittest.TestCase):
    def test_prompt_is_only_payload_change_and_logged_exactly(self):
        original, revised = [], []
        def response(payload, port):
            return {"choices":[{"finish_reason":"stop","message":{"content":
                '{"operation":"new","target":"ram","measure":"unspecified"}'}}]}
        def capture(store):
            def transport(payload,port):
                store.append(copy.deepcopy(payload))
                return response(payload,port)
            return transport
        LlamaCppInterpreter(18081,capture(original)).interpret("RAM",None)
        prompt = PROMPT_FILE.read_text(encoding="utf-8").strip()
        recorder = Recorder(PromptTransport(prompt,capture(revised)))
        LlamaCppInterpreter(18081,recorder).interpret("RAM",None)
        expected=copy.deepcopy(original[0])
        expected["messages"][0]["content"]=prompt
        self.assertEqual(revised[0],expected)
        self.assertEqual(recorder.calls[0]["request"],expected)

    def test_model_metadata_change_blocks_comparison(self):
        m = {"data":[{"id":"qwen","meta":{"n_ctx":2048}}]}
        b = {"metadata":{"model_list":copy.deepcopy(m)}}
        comparable_model(m,b)
        m["data"][0]["meta"]["n_ctx"]=4096
        with self.assertRaises(ValueError):
            comparable_model(m,b)

    def test_comparison_fixed_denominator(self):
        def s(count):
            return {"measurement_valid":True,"metrics":{
                "accepted_counts":count,"p_a":[x/20 for x in count],"step_metrics":[{
                    "operation":{"correct":10,"total":20},
                    "unresolved_slots":{"correct":2,"total":20},
                    "premature_executions":9}]}}
        c=comparison(s([1,1,2]),s([4,12,16]))
        self.assertEqual(c["delta_p_a"],[.15,.55,.7])
        self.assertEqual(c["L1"],[1,1,2])


if __name__ == "__main__":
    unittest.main()
