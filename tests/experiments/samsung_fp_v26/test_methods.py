import unittest
import numpy as np
from src.diagnostics.samsung_fp_v26.methods import masks,matched_tn,rank_biserial,unique_positions,quantiles,row_runs
from src.diagnostics.feature_coverage_v20.methods import percentile_basis,percentile_transform,nearest,envelope,outside

class DiagnosticTests(unittest.TestCase):
    def test_cutoff_equality_alerts_and_resolved_partition(self):
        g=masks(np.array([.4,.5,.6,.7]),np.zeros(4,int),np.array([0,0,0,4]),.6,.5)
        np.testing.assert_array_equal(g['FP'],[False,False,True,True]);np.testing.assert_array_equal(g['resolved_FP'],[False,True,False,False])
        self.assertEqual(g['FP_closed_benign'].sum(),1);self.assertEqual(g['FP_closed_attack'].sum(),1)

    def test_attack_rows_never_in_benign_cohorts(self):
        g=masks(np.array([.9]),np.array([4]),np.array([4]),.6,.5)
        self.assertFalse(any(v.any() for v in g.values()))

    def test_lower_new_cut_rejected(self):
        with self.assertRaises(ValueError):masks(np.zeros(1),np.zeros(1),np.zeros(1),.4,.5)

    def test_block_matched_control_exact_and_deterministic(self):
        blocks=np.repeat(np.arange(5),10);fp=np.zeros(50,bool);fp[[0,1,10,20,21,22,30,40]]=True;tn=~fp
        a=matched_tn(fp,tn,blocks);b=matched_tn(fp,tn,blocks)
        np.testing.assert_array_equal(a,b);self.assertFalse((a&fp).any())
        for k in range(5):self.assertEqual(np.sum(a&(blocks==k)),np.sum(fp&(blocks==k)))

    def test_too_few_controls_rejected(self):
        with self.assertRaises(ValueError):matched_tn(np.ones(5,bool),np.zeros(5,bool),np.arange(5))

    def test_rank_direction_and_ties(self):
        self.assertEqual(rank_biserial([2,2],[1,1]),1)
        self.assertEqual(rank_biserial([1],[2]),-1)
        self.assertEqual(rank_biserial([1,1],[1,1]),0)
        self.assertAlmostEqual(rank_biserial([1,2],[1,2]),0)

    def test_pattern_weighting_collapses_duplicate_groups(self):
        at=unique_positions(np.array([5,5,8]));self.assertEqual(len(at),2)
        np.testing.assert_array_equal(np.array([5,5,8])[at],[5,8])

    def test_empty_quantiles(self):self.assertIsNone(quantiles([])['median'])

    def test_raw_row_runs_are_exact_consecutive(self):
        r=row_runs([10,11,15,20,21,22]);self.assertEqual([x['rows'] for x in r],[2,1,3])

    def test_percentile_saturation_is_not_exact_input_equality(self):
        ref=np.array([[0.,0.],[1.,1.]],np.float32);basis=percentile_basis(ref,[0,1]);q=percentile_transform(np.array([[2.,2.],[3.,3.]]),[0,1],basis)
        np.testing.assert_array_equal(q[0],q[1]);self.assertTrue((q==1).all())

    def test_nearest_uses_normalized_euclidean(self):
        q=np.array([[0.,0.]],np.float32);r=np.array([[1.,1.],[.5,0.]],np.float32)
        i,d=nearest(q,r);self.assertEqual(i[0],1);self.assertAlmostEqual(d[0],.5/np.sqrt(2),places=6)

    def test_envelope_counts_active_features_only(self):
        x=np.array([[0.,99.,0.],[1.,100.,1.]],np.float32);e=envelope(x,[0,2]);o=outside(np.array([[2.,999.,.5]]),[0,2],e)
        self.assertEqual(o['minmax'][0],1)

if __name__=='__main__':unittest.main()
