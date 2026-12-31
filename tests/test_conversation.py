"""CORE-005: conversation, fail-closed interpretation and mock adapter tests."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from albert.contracts import Actor, Observation, Outcome
from albert.conversation import Context, Conversation, Intent, decode_intent
from albert.llamacpp import LlamaCppInterpreter, MAX_RESPONSE_BYTES, loopback_request
from albert.memory import MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)
SCOPE = {"host": RAM_METRICS, "gpu0": VRAM_METRICS}
RAM = "memory.visible_total_bytes"
VRAM = "accelerator.dedicated_memory_free_bytes"


class ScriptedInterpreter:
    def __init__(self, *intents):
        self.intents = iter(intents)
        self.contexts = []

    def interpret(self, utterance, context):
        self.contexts.append(context)
        value = next(self.intents)
        if isinstance(value, Exception):
            raise value
        return value


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def provider(self, subject, metric):
        self.calls.append((subject, metric))
        value = 32 * 2**30 if subject == "host" else 5 * 2**29
        return Observation(subject, metric, value, "fixture", NOW,
                           NOW + timedelta(seconds=10))

    def build(self, *intents, allow=True, gpu="gpu0", provider=None):
        self.interpreter = ScriptedInterpreter(*intents)
        self.runtime = ActorRuntime([Actor("human")], [
            MemoryActor("a", SCOPE, self.provider, lambda: False),
            MemoryActor("b", SCOPE, provider or self.provider),
        ], MemoryReadPolicy(frozenset({"human"}) if allow else frozenset(), SCOPE),
           lambda: NOW)
        return Conversation(self.runtime, self.interpreter, "human", "host", gpu)

    def test_read_and_refinement_preserve_goal_task_and_revision(self):
        conversation = self.build(Intent("new", "ram", "total"),
                                  Intent("refine", "vram", "available"))
        first = conversation.submit("Computadora, ¿cuánta memoria tengo?")
        second = conversation.submit("Me refería a la disponible en la placa de video.")
        self.assertEqual(first.response, "RAM total visible: 32.00 GiB.")
        self.assertEqual(second.response, "VRAM dedicada disponible: 2.50 GiB.")
        self.assertEqual(first.goal_id, second.goal_id)
        self.assertEqual(first.task_id, second.task_id)
        self.assertEqual(first.dispatch.last_revision, 2)
        self.assertEqual(second.dispatch.request.revision, 3)
        self.assertEqual(second.dispatch.last_revision, 4)
        self.assertEqual([x.result.outcome for x in second.dispatch.attempts],
                         [Outcome.DECLINED, Outcome.SUCCESS])
        self.assertEqual(self.calls, [("host", RAM), ("gpu0", VRAM)])
        self.assertEqual(self.interpreter.contexts, [None, Context("ram", "total")])

    def test_missing_target_then_measure_same_goal(self):
        conversation = self.build(Intent("new", "unspecified", "unspecified"),
                                  Intent("refine", "ram", "unspecified"),
                                  Intent("refine", "unspecified", "available"))
        one = conversation.submit("Memoria")
        two = conversation.submit("RAM")
        self.assertEqual((one.reason, two.reason), ("missing_target", "missing_measure"))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.runtime.journal, ())
        three = conversation.submit("Disponible")
        self.assertEqual(three.response, "RAM disponible: 32.00 GiB.")
        self.assertEqual(one.goal_id, three.goal_id)
        self.assertEqual(one.task_id, three.task_id)
        self.assertEqual(three.dispatch.request.revision, 1)

    def test_new_query_does_not_inherit_previous_slots(self):
        conversation = self.build(Intent("new", "ram", "total"),
                                  Intent("new", "vram", "unspecified"))
        first = conversation.submit("RAM total")
        second = conversation.submit("Placa de video")
        self.assertNotEqual(first.goal_id, second.goal_id)
        self.assertEqual(second.reason, "missing_measure")
        self.assertEqual(len(self.calls), 1)

    def test_refinement_without_context_asks_clarification(self):
        conversation = self.build(Intent("refine", "vram", "available"))
        self.assertEqual(conversation.submit("La disponible").reason, "no_context")
        self.assertEqual(self.calls, [])

    def test_known_mutation_guard_ignores_interpreter(self):
        conversation = self.build(Intent("new", "ram", "total"))
        for utterance in ("Cerrá Google Chrome", "No cierres nada",
                          "Abrí una ventana", "Reiniciá", "No consultes RAM",
                          "RAM; otra orden"):
            self.assertEqual(conversation.submit(utterance).reason, "blocked_input")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.interpreter.contexts, [])

    def test_unsupported_clears_prior_context(self):
        conversation = self.build(Intent("new", "ram", "total"),
                                  Intent("unsupported", "unspecified", "unspecified"),
                                  Intent("refine", "vram", "available"))
        conversation.submit("RAM total")
        self.assertEqual(conversation.submit("Tiempo de mañana").status, "unsupported")
        self.assertEqual(conversation.submit("La disponible").reason, "no_context")
        self.assertEqual(len(self.calls), 1)

    def test_input_size_guard(self):
        conversation = self.build()
        for utterance in ("", " ", "x" * 351):
            self.assertEqual(conversation.submit(utterance).reason, "invalid_input")
        self.assertEqual(self.interpreter.contexts, [])

    def test_interpreter_exception_clears_context(self):
        conversation = self.build(Intent("new", "ram", "total"),
                                  TimeoutError(), Intent("refine", "ram", "available"))
        conversation.submit("RAM total")
        self.assertEqual(conversation.submit("Otra pregunta").reason, "interpretation_failed")
        self.assertEqual(conversation.submit("Disponible").reason, "no_context")
        self.assertEqual(len(self.calls), 1)

    def test_malformed_interpreter_result_not_executed(self):
        conversation = self.build({"operation": "new", "target": "ram", "measure": "total"})
        self.assertEqual(conversation.submit("RAM").status, "failed")
        self.assertEqual(self.calls, [])

    def test_denial_has_no_numeric_claim(self):
        conversation = self.build(Intent("new", "ram", "total"), allow=False)
        turn = conversation.submit("RAM")
        self.assertEqual(turn.status, "denied")
        self.assertEqual(self.calls, [])
        self.assertNotIn("GiB", turn.response)

    def test_invalid_observation_not_rendered(self):
        def wrong(subject, metric):
            return Observation(subject, VRAM, 99, "fixture", NOW,
                               NOW + timedelta(seconds=5))
        conversation = self.build(Intent("new", "ram", "total"), provider=wrong)
        turn = conversation.submit("RAM")
        self.assertEqual(turn.status, "failed")
        self.assertNotIn("GiB", turn.response)

    def test_provider_failure_not_rendered(self):
        def fail(*args):
            raise RuntimeError("fixture")
        conversation = self.build(Intent("new", "ram", "total"), provider=fail)
        turn = conversation.submit("RAM")
        self.assertEqual(turn.status, "failed")
        self.assertNotIn("GiB", turn.response)

    def test_unconfigured_gpu_no_dispatch(self):
        conversation = self.build(Intent("new", "vram", "available"), gpu=None)
        turn = conversation.submit("VRAM")
        self.assertEqual(turn.reason, "no_configured_subject")
        self.assertEqual(self.runtime.journal, ())
        self.assertEqual(self.calls, [])

    def test_journal_saves_responses_and_traces_without_utterance(self):
        conversation = self.build(Intent("new", "ram", "total"),
                                  Intent("refine", "vram", "available"))
        first = conversation.submit("private user text")
        conversation.submit("private correction")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "journal.json"
            conversation.write_journal(path)
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("private user text", raw)
            self.assertNotIn("private correction", raw)
            data = json.loads(raw)
            self.assertEqual(data["schema"], "albert.conversation-journal.v1")
            records = data["turns"]
            self.assertEqual(records[0]["response"], first.response)
            self.assertEqual(records[1]["dispatch"]["attempts"][1]["result"]
                             ["observation"]["value_bytes"], 5 * 2**29)
            self.assertEqual(records[0]["goal_id"], records[1]["goal_id"])
            with self.assertRaises(FileExistsError):
                conversation.write_journal(path)


class IntentTests(unittest.TestCase):
    def test_exact_schema(self):
        self.assertEqual(decode_intent('{"operation":"new","target":"ram","measure":"total"}'),
                         Intent("new", "ram", "total"))

    def test_invalid_schema_and_labels(self):
        cases = [
            '{}', '[]', '{"operation":"new","target":"ram"}',
            '{"operation":"new","target":"ram","target":"vram","measure":"total"}',
            '{"operation":"new","target":"ram","measure":"total","command":"run"}',
            '{"operation":"new","target":"gpu0","measure":"total"}',
            '{"operation":"new","target":"ram","measure":12}',
            '{"operation":"unsupported","target":"ram","measure":"total"}',
            '{"operation":"execute","target":"ram","measure":"total"}',
            'not JSON', 'x' * 4097
        ]
        for raw in cases:
            with self.subTest(raw=raw[:80]), self.assertRaises(ValueError):
                decode_intent(raw)


class AdapterTests(unittest.TestCase):
    def test_payload_and_strict_decoding(self):
        seen = []
        def transport(payload, port):
            seen.append((payload, port))
            return {"choices": [{"finish_reason": "stop", "message": {"content":
                    '{"operation":"refine","target":"vram","measure":"available"}'}}]}
        adapter = LlamaCppInterpreter(18081, transport)
        self.assertEqual(adapter.interpret("la de video", Context("ram", "total")),
                         Intent("refine", "vram", "available"))
        payload, port = seen[0]
        self.assertEqual(port, 18081)
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["max_tokens"], 96)
        self.assertFalse(payload["response_format"]["schema"]["additionalProperties"])
        self.assertEqual(json.loads(payload["messages"][1]["content"])["context"],
                         {"target": "ram", "measure": "total"})

    def test_adapter_rejects_truncation(self):
        adapter = LlamaCppInterpreter(transport=lambda *args: {"choices": [
            {"finish_reason": "length", "message": {"content": "{}"}}]})
        with self.assertRaises(ValueError):
            adapter.interpret("RAM", None)

    def test_adapter_rejects_multiple_choices(self):
        adapter = LlamaCppInterpreter(transport=lambda *args: {"choices": [{}, {}]})
        with self.assertRaises(ValueError):
            adapter.interpret("RAM", None)

    def test_loopback_http_path_and_bounded_read(self):
        response = Mock(status=200)
        response.read.return_value = b'{"choices":[]}'
        with patch("albert.llamacpp.http.client.HTTPConnection") as factory:
            conn = factory.return_value
            conn.getresponse.return_value = response
            self.assertEqual(loopback_request({"example": 1}, 18081), {"choices": []})
            factory.assert_called_once_with("127.0.0.1", 18081, timeout=20)
            conn.request.assert_called_once()
            self.assertEqual(conn.request.call_args.args[:2],
                             ("POST", "/v1/chat/completions"))
            response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)
            conn.close.assert_called_once()

    def test_loopback_non_success_or_oversized_response_closes(self):
        for status, raw, error in [(500, b"{}", RuntimeError),
                                   (200, b"x" * (MAX_RESPONSE_BYTES + 1), ValueError)]:
            with self.subTest(status=status), patch(
                    "albert.llamacpp.http.client.HTTPConnection") as factory:
                conn = factory.return_value
                response = Mock(status=status)
                response.read.return_value = raw
                conn.getresponse.return_value = response
                with self.assertRaises(error):
                    loopback_request({}, 18081)
                conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
