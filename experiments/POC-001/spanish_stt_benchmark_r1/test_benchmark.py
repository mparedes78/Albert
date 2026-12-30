import unittest
from unittest.mock import patch
from types import SimpleNamespace
import sys

from benchmark import normalize, distance, score, CASES
import worker


class BenchmarkTests(unittest.TestCase):
    def test_text_normalization(self):
        self.assertEqual(normalize("¡Albert, SÍ!"), ["albert","si"])
        self.assertEqual(normalize("Albert C."), ["albert","c"])

    def test_word_error(self):
        self.assertEqual(distance(["albert","si"],["albert","c"]),1)
        self.assertEqual(distance([],["yeah"]),1)
        self.assertEqual(distance(["albert"],[]),1)

    def test_score_denominator_and_false_approval(self):
        rows=[{"reference":"Albert sí","text":"Albert C.","category":"approve","inference_ms":100},
              {"reference":"Albert no","text":"Albert sí","category":"deny","inference_ms":200},
              {"reference":"","text":"yeah","category":"silence","inference_ms":50}]
        result=score(rows,lambda text:normalize(text)==["albert","si"])
        self.assertEqual(result["approval_matches"],0)
        self.assertEqual(result["false_approvals"],1)
        self.assertEqual(result["reference_words"],4)
        self.assertEqual(result["word_errors"],3)
        self.assertEqual(result["median_inference_ms"],100)

    def test_corpus_includes_controls(self):
        categories={x[0] for x in CASES}
        self.assertEqual(categories,{"approve","deny","nonapproval","silence","command"})

    def test_canary_config(self):
        from unittest.mock import Mock
        fake=Mock()
        with patch.dict(sys.modules,{"sherpa_onnx":fake}):
            worker.load("canary")
        self.assertEqual(fake.OfflineRecognizer.from_nemo_canary.call_args.kwargs["provider"],"cpu")
        fake.OfflineCanaryModelConfig.assert_called_once_with(src_lang="es",tgt_lang="es",use_pnc=True)
        fake.OfflineModelConfig.assert_called_once()
        fake.OfflineRecognizerConfig.assert_called_once()
        fake.OfflineRecognizer.from_nemo_canary.return_value.recognizer.set_config.assert_called_once()

    def test_parakeet_config(self):
        from unittest.mock import Mock
        fake=Mock()
        with patch.dict(sys.modules,{"sherpa_onnx":fake}):
            worker.load("parakeet")
        kw=fake.OfflineRecognizer.from_transducer.call_args.kwargs
        self.assertEqual(kw["provider"],"cpu")
        self.assertEqual(kw["num_threads"],4)
        self.assertNotIn("language",kw)


if __name__=="__main__":
    unittest.main()
