"""Focused offline regression: private input retained with deterministic decision."""
import unittest
from unittest.mock import patch

import AlbertIQ_Intent_007J as runner


class NoEffectFixture:
    """Expose stable observation only; no application execution methods."""
    def state(self):
        return 4321


class AuthorizationLogTests(unittest.TestCase):
    def test_exact_authorization_response_and_decision(self):
        cases = (
            ("si", "YES"),
            ("no", "REJECTED"),
            ("", "DENIED"),
            ("cancelar", "CANCELLED"),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                event = {}
                with patch("builtins.input", return_value=text):
                    result = runner.ask(NoEffectFixture(), event, "AUTH", "Confirm")
                self.assertEqual(result, expected)
                self.assertEqual(event["AUTH"]["text"], text)
                self.assertEqual(event["AUTH"]["result"], expected)
                self.assertEqual(event["AUTH"]["pid"], 4321)

    def test_target_response_preserved(self):
        event = {}
        text = "la ventana de prueba"
        with patch("builtins.input", return_value=text):
            result = runner.ask(NoEffectFixture(), event, "TARGET", "Which target?")
        self.assertEqual(result, "RESOLVED")
        self.assertEqual(event["TARGET"]["text"], text)
        self.assertEqual(event["TARGET"]["result"], "RESOLVED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
