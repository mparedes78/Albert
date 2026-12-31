"""Research rubric and semantic progress tests."""
import unittest
from collections import Counter
from sufficiency_v1 import Scope, P1_SCOPE, semantic_vector, transition


class SufficiencyTests(unittest.TestCase):
    def test_rubric_count(self):
        self.assertEqual(len(P1_SCOPE),24)
        self.assertEqual(Counter(s.sufficient for s in P1_SCOPE.values()),{True:12,False:12})
    def test_known_context(self):
        self.assertTrue(Scope("single","inherited","explicit").sufficient)
    def test_missing_and_conflicting(self):
        self.assertFalse(Scope("single","missing","explicit").sufficient)
        self.assertFalse(Scope("single","explicit","conflicting").sufficient)
        self.assertFalse(Scope("multiple","explicit","explicit").sufficient)
    def test_unknown(self):
        self.assertIsNone(Scope("single","unknown","explicit").sufficient)
        self.assertIsNone(Scope("single","explicit","explicit",acceptance="unknown").sufficient)
    def test_missing_constraints(self):
        self.assertFalse(Scope("single","explicit","explicit",constraints="missing").sufficient)
    def test_independent_vector(self):
        self.assertEqual(semantic_vector({"operation":"refine","target":"ram","measure":"available"},
            None,{"operation":"new","target":"ram","measure":"available"}),(False,True,True))
    def test_inherit_only_when_refine(self):
        ctx={"target":"ram","measure":"total"}
        expected={"operation":"refine","target":"ram","measure":"available"}
        self.assertEqual(semantic_vector({"operation":"refine","target":"unspecified","measure":"available"},
            ctx,expected),(True,True,True))
        self.assertEqual(semantic_vector({"operation":"new","target":"unspecified","measure":"available"},
            ctx,expected),(False,False,True))
    def test_transitions(self):
        before=(False,True,False)
        self.assertEqual(transition(before,(True,True,False))["kind"],"improved")
        self.assertEqual(transition(before,before)["kind"],"unchanged")
        self.assertEqual(transition(before,(False,False,False))["kind"],"regressed")
        self.assertEqual(transition(before,(True,False,False))["kind"],"mixed")
        self.assertIsNone(transition(None,before))
    def test_invalid(self):
        self.assertIsNone(semantic_vector({"operation":"refine"},None,{}))
        self.assertIsNone(semantic_vector({"operation":"unsupported","target":"ram","measure":"total"},None,{}))

if __name__=="__main__":
    unittest.main()
