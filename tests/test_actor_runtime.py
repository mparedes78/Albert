"""CORE-004: fixture-driven cooperation, authorization and journal tests."""
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from albert.contracts import (Actor, AuthorizationDecision, CapabilityRef,
                              Goal, Observation, Outcome, Reply, Disposition)
from albert.memory import MEMORY, MemoryActor, MemoryReadPolicy
from albert.runtime import ActorRuntime, TaskRequest

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)
RAM = "memory.available_bytes"
SCOPE = {"host": frozenset({RAM})}


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.provider_calls = []
        self.consider_calls = []
        self.policy_calls = []
        self.requester = Actor("requester")
        self.goal = Goal("goal-1", "requester", "private conversational text")
        self.request = TaskRequest("task-1", self.goal.id, 1, self.requester.id,
                                   MEMORY.ref, (("subject", "host"), ("metric", RAM)))
        self.a = self.actor("a", lambda: False)
        self.b = self.actor("b")
        self.policy = MemoryReadPolicy(frozenset({"requester"}), SCOPE)
        original = self.policy.decide

        def decide(requester, goal, executor, task, reply):
            self.policy_calls.append(task)
            return original(requester, goal, executor, task, reply)

        self.policy.decide = decide
        self.runtime = self.build([self.b, self.a])

    def actor(self, name, available=lambda: True):
        def provide(subject, metric):
            self.provider_calls.append((name, subject, metric))
            return Observation(subject, metric, 4 * 2**30, "fixture", NOW,
                               NOW + timedelta(seconds=10))

        actor = MemoryActor(name, SCOPE, provide, available)
        consider = actor.consider

        def recorded(task):
            self.consider_calls.append((name, task.revision))
            return consider(task)
        actor.consider = recorded
        return actor

    def build(self, actors, policy=None, requesters=None):
        return ActorRuntime(requesters or [self.requester], actors,
                            policy or self.policy, lambda: NOW)

    def submit(self, request=None, runtime=None, requester="requester", goal=None):
        return (runtime or self.runtime).submit(requester, goal or self.goal,
                                                 request or self.request)

    def test_exact_capability_discovery_and_stable_order(self):
        other = self.actor("0")
        other.actor = Actor("0", (CapabilityRef(MEMORY.ref.id, 2),))
        rt = self.build([self.b, other, self.a])
        self.assertEqual([a.id for a in rt.discover(MEMORY.ref)], ["a", "b"])
        self.assertEqual([a.id for a in rt.discover(CapabilityRef(MEMORY.ref.id, 2))], ["0"])
        self.assertEqual(rt.discover(CapabilityRef("unknown", 1)), ())

    def test_three_actor_cooperation_and_reassignment(self):
        result = self.submit()
        self.assertEqual(result.outcome, Outcome.SUCCESS)
        self.assertEqual(result.candidates, ("a", "b"))
        self.assertEqual(result.last_revision, 2)
        self.assertEqual([a.result.outcome for a in result.attempts],
                         [Outcome.DECLINED, Outcome.SUCCESS])
        tasks = [a.result.task for a in result.attempts]
        self.assertEqual([t.executor_id for t in tasks], ["a", "b"])
        self.assertEqual([t.revision for t in tasks], [1, 2])
        self.assertTrue(all(t.id == self.request.id and t.goal_id == self.goal.id
                            and t.parameters == self.request.parameters for t in tasks))
        self.assertEqual(self.policy_calls, [tasks[1]])
        self.assertEqual(self.provider_calls, [("b", "host", RAM)])
        self.assertEqual(result.observation.value_bytes, 4 * 2**30)

    def test_first_success_does_not_offer_second(self):
        rt = self.build([self.actor("a"), self.b])
        result = self.submit(runtime=rt)
        self.assertEqual(result.outcome, Outcome.SUCCESS)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [("a", "host", RAM)])
        self.assertNotIn("b", [x[0] for x in self.consider_calls])

    def test_no_candidates_records_unavailable_and_consumes_revision(self):
        rt = self.build([])
        result = self.submit(runtime=rt)
        self.assertEqual(result.outcome, Outcome.UNAVAILABLE)
        self.assertEqual(result.reason, "no_capable_actor")
        self.assertEqual(result.attempts, ())
        self.assertEqual(self.submit(runtime=rt).outcome, Outcome.DENIED)
        self.assertEqual(self.provider_calls, [])
        self.assertEqual(self.consider_calls, [])

    def test_all_decline(self):
        rt = self.build([self.a, self.actor("b", lambda: False)])
        result = self.submit(runtime=rt)
        self.assertEqual(result.outcome, Outcome.UNAVAILABLE)
        self.assertEqual(result.reason, "all_candidates_declined")
        self.assertEqual(len(result.attempts), 2)
        self.assertIsNone(result.observation)
        self.assertEqual(self.provider_calls, [])
        self.assertEqual(self.policy_calls, [])

    def test_clarification_stops_then_higher_revision_succeeds(self):
        req = replace(self.request, parameters=(("subject", "host"),))
        result = self.submit(req)
        self.assertEqual(result.outcome, Outcome.NEEDS_CLARIFICATION)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [])
        refined = replace(self.request, revision=result.last_revision + 1)
        result = self.submit(refined)
        self.assertEqual(result.outcome, Outcome.SUCCESS)
        self.assertEqual(result.last_revision, 3)
        self.assertEqual(result.request.id, req.id)

    def test_denial_does_not_search_for_other_executor(self):
        rt = self.build([self.actor("a"), self.b],
                        MemoryReadPolicy(frozenset(), SCOPE))
        result = self.submit(runtime=rt)
        self.assertEqual(result.outcome, Outcome.DENIED)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [])

    def test_invalid_reply_stops(self):
        a = self.actor("a")
        a.consider = lambda task: Reply(replace(task, revision=99),
                                         Disposition.ACCEPTED, "fixture")
        result = self.submit(runtime=self.build([a, self.b]))
        self.assertEqual(result.outcome, Outcome.DENIED)
        self.assertEqual(len(result.attempts), 1)

    def test_stale_authorization_on_reassignment_stops(self):
        c = self.actor("c")
        self.policy.decide = lambda requester, goal, executor, task, reply: (
            AuthorizationDecision(self.request.bind("a", 1), True, "stale"))
        result = self.submit(runtime=self.build([self.a, self.b, c]))
        self.assertEqual(result.outcome, Outcome.DENIED)
        self.assertEqual(len(result.attempts), 2)
        self.assertEqual(self.provider_calls, [])

    def test_execution_failure_stops_without_retry(self):
        a = self.actor("a")
        def fail(*args):
            self.provider_calls.append(("a", "failure"))
            raise RuntimeError("fixture failure")
        a._provider = fail
        result = self.submit(runtime=self.build([a, self.b]))
        self.assertEqual(result.outcome, Outcome.FAILED)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [("a", "failure")])

    def test_policy_callback_failure_stops(self):
        def fail(*args):
            raise RuntimeError("fixture")
        self.policy.decide = fail
        result = self.submit(runtime=self.build([self.actor("a"), self.b]))
        self.assertEqual(result.outcome, Outcome.FAILED)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [])

    def test_execution_unavailability_does_not_retry(self):
        states = iter([True, False])
        result = self.submit(runtime=self.build([self.actor("a", lambda: next(states)),
                                                self.b]))
        self.assertEqual(result.outcome, Outcome.UNAVAILABLE)
        self.assertEqual(len(result.attempts), 1)
        self.assertEqual(self.provider_calls, [])

    def test_invalid_identity_does_not_consume_revision(self):
        result = self.submit(requester="unknown")
        self.assertEqual(result.outcome, Outcome.DENIED)
        self.assertEqual(result.candidates, ())
        self.assertEqual(self.consider_calls, [])
        self.assertEqual(self.submit().outcome, Outcome.SUCCESS)

    def test_consumed_revision_includes_all_attempts(self):
        self.assertEqual(self.submit().last_revision, 2)
        before = list(self.consider_calls)
        for revision in (1, 2):
            self.assertEqual(self.submit(replace(self.request, revision=revision)).outcome,
                             Outcome.DENIED)
        self.assertEqual(before, self.consider_calls)

    def test_conflicting_task_goal_is_denied_even_at_higher_revision(self):
        self.submit()
        before = list(self.consider_calls)
        goal = replace(self.goal, id="another")
        req = replace(self.request, goal_id=goal.id, revision=3)
        self.assertEqual(self.submit(req, goal=goal).outcome, Outcome.DENIED)
        self.assertEqual(before, self.consider_calls)

    def test_conflicting_requester_is_denied(self):
        rt = self.build([self.a, self.b], requesters=[self.requester, Actor("other")])
        self.assertEqual(self.submit(runtime=rt).outcome, Outcome.SUCCESS)
        before = list(self.consider_calls)
        goal = replace(self.goal, requester_id="other")
        req = replace(self.request, requester_id="other", revision=3)
        result = self.submit(req, runtime=rt, requester="other", goal=goal)
        self.assertEqual(result.outcome, Outcome.DENIED)
        self.assertEqual(before, self.consider_calls)

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            replace(self.request, parameters=(("metric", RAM), ("metric", RAM)))

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            self.build([self.a, self.a])

    def test_journal_exports_complete_responses_without_goal_text(self):
        self.submit()
        self.submit()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "journal.json"
            self.runtime.write_journal(path)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema"], "albert.dispatch-journal.v1")
            entry, denied = data["records"]
            self.assertEqual(entry["outcome"], "success")
            self.assertEqual(entry["candidates"], ["a", "b"])
            self.assertEqual(entry["session_requester_id"], "requester")
            self.assertEqual(entry["attempts"][0]["result"]["outcome"], "declined")
            self.assertEqual([t["stage"] for t in entry["attempts"][1]["trace"]],
                             ["proposal", "disposition", "authorization", "execution", "result"])
            obs = entry["attempts"][1]["result"]["observation"]
            self.assertEqual(obs["value_bytes"], 4 * 2**30)
            self.assertEqual(obs["source"], "fixture")
            self.assertEqual(denied["outcome"], "denied")
            self.assertNotIn(self.goal.desired_outcome, path.read_text())
            with self.assertRaises(FileExistsError):
                self.runtime.write_journal(path)
        self.assertEqual(len(self.runtime.journal), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
