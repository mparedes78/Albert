"""Offline tests for the accounting contract; no model or Core dependency."""
import unittest
from metrics_v1 import Cycle, Trial, evaluate


def trial(ident, verified, executions, sufficiency="unknown", tokens=None, quality=None):
    quality = quality if quality is not None else [None]*len(verified)
    return Trial(ident,tuple(Cycle(v,e,q) for v,e,q in zip(verified,executions,quality)),
                 sufficiency,{"executions":sum(executions),"prompt_tokens":tokens})


class MetricsTests(unittest.TestCase):
    def test_cumulative_and_conditional_yield(self):
        m=evaluate([trial("A",[True],[1]),trial("B",[False,True],[1,1]),
                    trial("C",[False,False,False],[0,0,0])],("A","B","C"),2)
        self.assertEqual(m["accepted_counts"],[1,2,2])
        self.assertEqual(m["p_a"],[1/3,2/3,2/3])
        self.assertEqual(m["direct_coverage"],2/3)
        self.assertEqual(m["direct_risk"],1/2)
        self.assertEqual(m["recovery_rate"],1)
        self.assertEqual(m["cycles"][0]["conditional_yield"],1/2)
        self.assertEqual(m["cycles"][1]["conditional_yield"],0)
        self.assertIsNone(m["cycles"][1]["quality_stagnation_rate"])

    def test_no_direct_execution(self):
        m=evaluate([trial("A",[False,True],[0,1])],("A",),1)
        self.assertIsNone(m["direct_risk"])
        self.assertIsNone(m["recovery_rate"])
        self.assertEqual(m["autonomous_zero_exchange"],0)

    def test_early_stop_retained(self):
        m=evaluate([trial("A",[False],[0]),trial("B",[False,True],[0,1])],("A","B"),2)
        self.assertEqual(m["accepted_counts"],[0,1,1])
        self.assertIsNone(m["cycles"][1]["conditional_yield"])

    def test_invalidation(self):
        m=evaluate([trial("A",[True,False,True],[1,1,1]),
                    trial("B",[True,False],[1,1])],("A","B"),2)
        self.assertEqual(m["accepted_counts"],[0,0,1])
        self.assertEqual(m["invalidated_trials"],2)
        self.assertEqual(m["direct_risk"],1)

    def test_denominator_and_budget(self):
        t=trial("A",[False,True],[0,1])
        for ts,ids,horizon in [([t],("A","B"),1),([t,t],("A",),1),
                                 ([t],("A","A"),1),([t],("A",),0)]:
            with self.assertRaises(ValueError):
                evaluate(ts,ids,horizon)

    def test_unknown_costs(self):
        m=evaluate([trial("A",[True],[1],tokens=20),trial("B",[False],[1])],("A","B"),0)
        self.assertIsNone(m["costs"]["prompt_tokens"]["total"])
        self.assertEqual(m["costs"]["prompt_tokens"]["known_trials"],1)
        self.assertEqual(m["costs"]["executions"]["per_verified_objective"],2)

    def test_zero_success_cost(self):
        m=evaluate([trial("A",[False],[1],tokens=20)],("A",),0)
        self.assertEqual(m["costs"]["prompt_tokens"]["total"],20)
        self.assertIsNone(m["costs"]["prompt_tokens"]["per_verified_objective"])

    def test_sufficiency_strata(self):
        m=evaluate([trial("A",[True],[1],"sufficient"),
                    trial("B",[False],[1],"insufficient"),
                    trial("C",[False],[0])],("A","B","C"),0)
        self.assertEqual(m["sufficiency_coverage"],2/3)
        self.assertEqual(m["sufficiency_strata"]["sufficient"]["p_a"],[1])

    def test_quality_nonimprovement_unknown(self):
        m=evaluate([trial("A",[False,False],[1,1],quality=[.4,.4]),
                    trial("B",[False,False],[1,1],quality=[.3,.6]),
                    trial("C",[False,False],[1,1])],("A","B","C"),1)
        self.assertEqual(m["cycles"][0]["quality_scored_exchanges"],2)
        self.assertEqual(m["cycles"][0]["quality_stagnation_rate"],.5)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError): Cycle(False,-1)
        with self.assertRaises(ValueError): Cycle(False,1,float("nan"))
        with self.assertRaises(ValueError): Trial("A",(Cycle(False,1),),"unknown",{"executions":0})
        with self.assertRaises(ValueError): Trial("A",(Cycle(False,1),),"unknown",{"prompt_tokens":1.3})
        with self.assertRaises(ValueError): evaluate([trial("A",[True],[0])],("A",),0)


if __name__=="__main__":
    unittest.main()
