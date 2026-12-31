"""CORE-003: synthetic actor interaction and negative contract tests."""
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from albert.contracts import (
    Actor, AuthorizationDecision, CapabilityRef, Disposition, Goal,
    Observation, Outcome, Reply, Result, Task,
)
from albert.interaction import Interaction
from albert.memory import MEMORY, MemoryActor, MemoryReadPolicy

NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)
RAM = "memory.visible_total_bytes"
VRAM = "accelerator.dedicated_memory_free_bytes"
SCOPE = {"host": frozenset({RAM}), "gpu0": frozenset({VRAM})}


class ActorInteractionTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.requester = Actor("requester")
        self.goal = Goal("goal-1", "requester", "Observe memory")
        self.task = Task("task-1", self.goal.id, 1, "requester", "observer",
                         MEMORY.ref, (("subject", "host"), ("metric", RAM)))
        self.actor = MemoryActor("observer", SCOPE, self.provider)
        self.policy = MemoryReadPolicy(frozenset({"requester"}), SCOPE)
        self.runtime = self.interaction()

    def provider(self, subject, metric):
        self.calls.append((subject, metric))
        return Observation(subject, metric, 2**30, "fixture", NOW,
                           NOW + timedelta(seconds=5))

    def interaction(self, actor=None, policy=None):
        return Interaction([self.requester], [actor or self.actor],
                           policy or self.policy, lambda: NOW)

    def submit(self, task=None, requester="requester", runtime=None):
        return (runtime or self.runtime).submit(requester, self.goal, task or self.task)

    def assert_stopped(self, reply, outcome):
        self.assertEqual(reply.result.outcome, outcome)
        self.assertIsNone(reply.result.observation)
        self.assertNotIn("execution", [event.stage for event in reply.trace])
        self.assertEqual(self.calls, [])

    def test_distinct_actors_and_ordered_trace(self):
        self.assertNotEqual(self.requester.id, self.actor.actor.id)
        reply = self.submit()
        self.assertEqual(reply.result.outcome, Outcome.SUCCESS)
        self.assertEqual(reply.result.task, self.task)
        self.assertEqual([x.stage for x in reply.trace],
                         ["proposal", "disposition", "authorization", "execution", "result"])
        self.assertEqual([x.outcome for x in reply.trace],
                         ["received", "accepted", "allowed", "running", "success"])
        self.assertTrue(all(x.task == self.task and x.at == NOW for x in reply.trace))
        obs = reply.result.observation
        self.assertEqual((obs.subject_id, obs.metric, obs.value_bytes, obs.unit, obs.source),
                         ("host", RAM, 2**30, "bytes", "fixture"))
        self.assertEqual(self.calls, [("host", RAM)])

    def test_clarification_preserves_goal_on_revision(self):
        incomplete = replace(self.task, parameters=(("subject", "host"),))
        self.assert_stopped(self.submit(incomplete), Outcome.NEEDS_CLARIFICATION)
        refined = replace(self.task, revision=2,
                          parameters=(("subject", "gpu0"), ("metric", VRAM)))
        reply = self.submit(refined)
        self.assertEqual(reply.result.outcome, Outcome.SUCCESS)
        self.assertEqual(reply.result.task.goal_id, incomplete.goal_id)
        self.assertEqual(reply.result.task.id, incomplete.id)
        self.assertEqual(reply.result.observation.metric, VRAM)
        self.assertEqual(self.calls, [("gpu0", VRAM)])

    def test_actor_independently_declines_when_unavailable(self):
        actor = MemoryActor("observer", SCOPE, self.provider, lambda: False)
        self.assert_stopped(self.submit(runtime=self.interaction(actor)), Outcome.DECLINED)

    def test_policy_can_deny_actor_accepted_task(self):
        policy = MemoryReadPolicy(frozenset(), SCOPE)
        reply = self.submit(runtime=self.interaction(policy=policy))
        self.assert_stopped(reply, Outcome.DENIED)
        self.assertEqual(reply.trace[1].outcome, "accepted")
        self.assertEqual(reply.trace[2].outcome, "denied")

    def test_wrong_session_requester_denied(self):
        self.assert_stopped(self.submit(requester="stranger"), Outcome.DENIED)

    def test_wrong_goal_denied(self):
        self.assert_stopped(self.submit(replace(self.task, goal_id="other")), Outcome.DENIED)

    def test_wrong_executor_denied(self):
        self.assert_stopped(self.submit(replace(self.task, executor_id="other")), Outcome.DENIED)

    def test_replay_denied_without_second_execution(self):
        self.assertEqual(self.submit().result.outcome, Outcome.SUCCESS)
        self.calls.clear()
        self.assert_stopped(self.submit(), Outcome.DENIED)

    def test_older_revision_denied(self):
        self.assertEqual(self.submit(replace(self.task, revision=2)).result.outcome,
                         Outcome.SUCCESS)
        self.calls.clear()
        self.assert_stopped(self.submit(), Outcome.DENIED)

    def test_unsupported_capability_version_declined(self):
        self.assert_stopped(self.submit(replace(self.task, capability=CapabilityRef(
            MEMORY.ref.id, 2))), Outcome.DECLINED)

    def test_unknown_effect_declined(self):
        self.assert_stopped(self.submit(replace(self.task, capability=CapabilityRef(
            "system.window.close", 1))), Outcome.DECLINED)

    def test_mismatched_ram_vram_scope_declined(self):
        self.assert_stopped(self.submit(replace(self.task, parameters=(
            ("subject", "host"), ("metric", VRAM)))), Outcome.DECLINED)

    def test_unknown_subject_declined(self):
        self.assert_stopped(self.submit(replace(self.task, parameters=(
            ("subject", "other"), ("metric", RAM)))), Outcome.DECLINED)

    def test_extra_parameter_declined(self):
        self.assert_stopped(self.submit(replace(self.task, parameters=
            self.task.parameters + (("command", "invalid"),))), Outcome.DECLINED)

    def test_scope_is_independently_checked_even_if_actor_accepts(self):
        self.actor.consider = lambda task: Reply(task, Disposition.ACCEPTED, "fixture")
        self.assert_stopped(self.submit(replace(self.task, capability=CapabilityRef(
            "unsupported", 1))), Outcome.DENIED)

    def test_mismatched_actor_reply_denied(self):
        self.actor.consider = lambda task: Reply(replace(task, revision=2),
                                                Disposition.ACCEPTED, "fixture")
        self.assert_stopped(self.submit(), Outcome.DENIED)

    def test_stale_authorization_denied(self):
        self.policy.decide = lambda *args: AuthorizationDecision(self.task, True, "old")
        self.assert_stopped(self.submit(replace(self.task, revision=2)), Outcome.DENIED)

    def test_policy_exception_no_execution(self):
        def fail(*args):
            raise RuntimeError("fixture")
        self.policy.decide = fail
        self.assert_stopped(self.submit(), Outcome.FAILED)

    def test_availability_changes_after_acceptance(self):
        states = iter([True, False])
        actor = MemoryActor("observer", SCOPE, self.provider, lambda: next(states))
        reply = self.submit(runtime=self.interaction(actor))
        self.assertEqual(reply.result.outcome, Outcome.UNAVAILABLE)
        self.assertEqual(self.calls, [])

    def test_stale_or_future_observation_unavailable(self):
        for start in (NOW - timedelta(seconds=10), NOW + timedelta(seconds=1)):
            with self.subTest(start=start):
                actor = MemoryActor("observer", SCOPE, lambda subject, metric:
                    Observation(subject, metric, 1, "fixture", start,
                                start + timedelta(seconds=5)))
                reply = self.submit(runtime=self.interaction(actor))
                self.assertEqual(reply.result.outcome, Outcome.UNAVAILABLE)
                self.assertIsNone(reply.result.observation)

    def test_wrong_observation_metric_failed(self):
        actor = MemoryActor("observer", SCOPE, lambda subject, metric:
                            self.provider(subject, VRAM))
        reply = self.submit(runtime=self.interaction(actor))
        self.assertEqual(reply.result.outcome, Outcome.FAILED)
        self.assertIsNone(reply.result.observation)

    def test_result_wrong_task_failed(self):
        self.actor.execute = lambda task: Result(replace(task, revision=2),
                                                Outcome.FAILED, "fixture")
        self.assertEqual(self.submit().result.outcome, Outcome.FAILED)

    def test_provider_exception_failed(self):
        def fail(*args):
            raise RuntimeError("fixture")
        actor = MemoryActor("observer", SCOPE, fail)
        reply = self.submit(runtime=self.interaction(actor))
        self.assertEqual(reply.result.outcome, Outcome.FAILED)
        self.assertIsNone(reply.result.observation)

    def test_invalid_observation_values(self):
        for value in (-1, True, 1.5, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Observation("host", RAM, value, "fixture", NOW,
                            NOW + timedelta(seconds=5))

    def test_invalid_task_parameters(self):
        with self.assertRaises(ValueError):
            replace(self.task, parameters=(("subject", "host"), ("subject", "gpu0")))

    def test_conflicting_actor_identity_rejected(self):
        with self.assertRaises(ValueError):
            Interaction([Actor("observer")], [self.actor], self.policy)

    def test_duplicate_actor_identity_rejected(self):
        with self.assertRaises(ValueError):
            Interaction([self.requester, self.requester], [self.actor], self.policy)


if __name__ == "__main__":
    unittest.main(verbosity=2)
