import unittest
import numpy as np
from src.diagnostics.cal_tail_protocol_v40.methods import (
    describe,group_table,frozen_profile,duplicate_feasibility,weighted_tail,margin_summary,binding_variance)


class TailTests(unittest.TestCase):
    def test_group_counts_preserve_original_rows(self):
        g,c,s=group_table(np.array([7,7,9]),np.array([.3,.3,.8]))
        np.testing.assert_array_equal(g,[7,9]);np.testing.assert_array_equal(c,[2,1]);np.testing.assert_array_equal(s,[.3,.8])

    def test_conflicting_scores_inside_group_rejected(self):
        with self.assertRaises(ValueError):group_table(np.array([1,1]),np.array([.1,.2]))

    def test_nonfinite_scores_and_noninteger_groups_rejected(self):
        for g,s in [(np.array([1]),np.array([np.nan])),(np.array([.5]),np.array([.1])),(np.array([-1]),np.array([.1]))]:
            with self.assertRaises(ValueError):group_table(g,s)

    def test_one_extra_tail_group_breaks_tight_budget(self):
        result=duplicate_feasibility(np.arange(1000),np.ones(1000,int),np.r_[np.full(10,.9),np.full(990,.1)],.5,1000,10)
        self.assertEqual(result['fragile_groups'],10);self.assertEqual(result['top5'][0]['excess_rows'],1)
        self.assertEqual(result['top5'][0]['stressed_rows'],1001)

    def test_extra_group_respects_slack_and_updated_budget(self):
        result=duplicate_feasibility(np.arange(1000),np.ones(1000,int),np.r_[np.full(9,.9),np.full(991,.1)],.5,1000,9)
        self.assertEqual(result['fragile_groups'],0)

    def test_tail_boundary_and_alert_threshold_distinct(self):
        g=np.arange(1000);s=np.r_[np.zeros(980),np.full(10,.5),np.full(10,.9)]
        p=frozen_profile(g,s,.5,.5000000000000001,.95)
        self.assertEqual(p['tail_at_boundary']['groups'],20);self.assertEqual(p['alerts_at_block_cut']['rows'],10)
        self.assertEqual(p['boundary_ties']['rows'],10);self.assertEqual(p['alerts_at_fold_cut']['rows'],0)
        self.assertEqual(p['local_cut_duplicate_stress']['fragile_groups'],10)
        self.assertEqual(p['official_fold_cut_duplicate_stress']['fragile_groups'],0)

    def test_frozen_bad_support_or_budget_rejected(self):
        with self.assertRaises(ValueError):frozen_profile(np.arange(999),np.zeros(999),0.,.1,.1)
        with self.assertRaises(ValueError):frozen_profile(np.arange(1000),np.ones(1000),.5,.5,.5)

    def test_weighted_tail_shared_group_across_blocks(self):
        w=np.array([[0,2],[3,1]],dtype=np.uint32)
        a=weighted_tail(w,np.array([0,1]),np.array([12,3]),np.array([.9,.1]),.5)
        b=weighted_tail(w,np.array([0,1]),np.array([2,7]),np.array([.9,.1]),.5)
        np.testing.assert_array_equal(a,[0,36]);np.testing.assert_array_equal(b,[0,6])

    def test_margin_and_raise_identity_keep_invalid_rows(self):
        result=margin_summary(np.array([11,9,8]),np.array([1000,1000,999]),np.array([.8,.4,0]),np.array([1,1,0],bool),10,10,.5)
        self.assertEqual(result['cut_raised'],1);self.assertEqual(result['invalid_blocks'],1)
        self.assertEqual(result['margin_identity_checks'],3);self.assertEqual(result['cut_raise_identity_checks'],2)

    def test_wrong_stored_cut_or_support_detected(self):
        with self.assertRaises(ValueError):margin_summary([11],[1000],[.4],[True],10,10,.5)
        with self.assertRaises(ValueError):margin_summary([9],[999],[0],[True],10,10,.5)

    def test_variance_between_vs_within_exact_sets(self):
        a=[['A',0]];b=[['B',1]]
        r=binding_variance([.1,.1,.9,.9],[a,a,b,b]);self.assertAlmostEqual(r['between_fraction'],1);self.assertAlmostEqual(r['within_fraction'],0)
        r=binding_variance([.1,.9],[a,a]);self.assertAlmostEqual(r['between_fraction'],0);self.assertAlmostEqual(r['within_fraction'],1)

    def test_tie_sets_canonicalized_without_winner_selection(self):
        r=binding_variance([.1,.2],[[['B',1],['A',0]],[['A',0],['B',1]]])
        self.assertEqual(r['exact_binding_sets'],1);self.assertEqual(len(r['classes'][0]['bindings']),2)

    def test_null_distribution_and_zero_variance(self):
        self.assertIsNone(describe([])['quantiles']);self.assertIsNone(describe([1])['quantiles'])
        r=binding_variance([.4,.4],[[['A',0]],[['A',0]]]);self.assertIsNone(r['between_fraction'])
        self.assertIsNone(binding_variance([],[])['total_variance'])


if __name__=='__main__':unittest.main()
