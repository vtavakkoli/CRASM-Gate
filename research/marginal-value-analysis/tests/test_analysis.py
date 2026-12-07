import unittest
from decimal import Decimal as D
from analysis import analyze, transitions, benefit_bounds

class TestAnalysis(unittest.TestCase):
    def test_counts(self):
        r=analyze()
        self.assertEqual(r['n'],1440)
        self.assertEqual(list(r['correct'].values()),[1430,1431,770])
        self.assertEqual(r['model_only_tiers'],{'easy':480,'medium':91,'hard':199})
    def test_transition_bounds(self):
        p=transitions(80,70,71)
        self.assertEqual(set(p),{(j+1,j) for j in range(10)})
        self.assertEqual(transitions(5,0,5),[(5,0)])
    def test_time_and_routing(self):
        r=analyze()
        self.assertEqual(round(D(r['added_case_minutes']),2),D('376.75'))
        self.assertEqual(round(D(r['restricted_added_case_minutes']),2),D('123.78'))
        self.assertAlmostEqual(r['restricted_time_reduction_percent'],67.15,places=2)
        self.assertEqual(r['restricted_correct'],1431)
        self.assertEqual(r['retrospective_tier_ceiling'],1440)
    def test_retrieval(self):
        self.assertEqual(analyze()['retrieval'],{'rank_one':377,'rank_five':950,'outside':490,'deterministic_outside_bounds':[480,490],'assisted_outside_bounds':[481,490]})
    def test_benefit(self):
        p=transitions(80,70,71)
        self.assertEqual(benefit_bounds(p,D(1),D(2),D(0),D(0)),[D(-8),D(1)])
        self.assertEqual(benefit_bounds(p,D(2),D(1),D(0),D(0)),[D(2),D(11)])
    def test_tokens(self):
        r=analyze()
        self.assertEqual(r['prompt_tokens'],416800)
        self.assertEqual(r['completion_tokens'],86878)
