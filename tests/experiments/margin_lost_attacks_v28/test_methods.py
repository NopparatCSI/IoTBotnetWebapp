import unittest
import numpy as np
from src.diagnostics.margin_lost_attacks_v28.methods import lost_mask, control_position, probability_facts


class DiagnosticInvariants(unittest.TestCase):
    def test_attack_mass_may_alert_when_benign_wins_class(self):
        p=np.array([.3]+[.07]*10);r=probability_facts(p,4)
        self.assertGreater(r['attack_sum'],.65);self.assertEqual(r['closed_set'],0);self.assertLess(r['signed_margin'],0)

    def test_lost_excludes_normal_and_existing_false_negative(self):
        f=dict(classes=np.array([0,1,2,3]),attack_sum=np.array([.8,.8,.2,.8]),benign_margin=np.array([0.,0.,0.,.1]))
        np.testing.assert_array_equal(lost_mask(f,.6,np.nextafter(0.,1.)),[False,True,False,False])

    def test_control_prefers_same_block_over_closer_other_block(self):
        f=dict(classes=np.array([1,1,1,2]),attack_sum=np.array([.7,.701,.9,.7]),benign_margin=np.array([0.,.1,.1,.2]),blocks=np.array([0,1,0,0]),file_id=np.array([1,1,1,2]),row_index=np.arange(4))
        self.assertEqual(control_position(f,0,.6,.01,set()),(2,True))

    def test_control_fallback_and_used_exclusion(self):
        f=dict(classes=np.array([1,1,1]),attack_sum=np.array([.7,.701,.9]),benign_margin=np.array([0.,.1,.1]),blocks=np.array([0,1,0]),file_id=np.ones(3,int),row_index=np.arange(3))
        self.assertEqual(control_position(f,0,.6,.01,{2}),(1,False))
        with self.assertRaises(ValueError):control_position(f,0,.6,.01,{1,2})

    def test_invalid_probabilities_rejected(self):
        for p in (np.ones(11),np.full(11,np.nan),np.array([1.1,-.1]+[0.]*9)):
            with self.assertRaises(ValueError):probability_facts(p,1)

    def test_probability_tie_rank_is_competition_rank(self):
        p=np.array([.4,.3,.3]+[0.]*8);r=probability_facts(p,2)
        self.assertEqual(r['true_class_competition_rank'],2);self.assertEqual(r['top_attack_class'],1)


if __name__=='__main__':unittest.main()
