import unittest
import numpy as np
from src.experiments.rf_coverage10k_v22.sampling import choose_rows,readiness

class PreparationTests(unittest.TestCase):
    def test_fixed_budget_minimal_replacements_and_pattern_retention(self):
        h=np.array([0]*10+[1]*5+[2,3,4]);old=np.arange(10);new,r=choose_rows(h,old,15,cap=10)
        self.assertEqual(len(new),10);self.assertEqual(len(np.unique(new)),10);self.assertEqual(r['missing_patterns'],4);self.assertEqual(np.sum(~np.isin(old,new)),4);np.testing.assert_array_equal(np.unique(h[new]),np.unique(h))
    def test_rare_original_rows_are_preserved(self):
        h=np.array([0]*10+[1,2,3]);old=np.r_[np.arange(8),10];new,r=choose_rows(h,old,2,cap=9);self.assertIn(10,new);self.assertEqual(r['missing_patterns'],2)
    def test_same_seed_and_inputs_give_same_rows(self):
        h=np.repeat(np.arange(5),10);old=np.arange(10);a,ra=choose_rows(h,old,7,cap=10);b,rb=choose_rows(h,old,7,cap=10);np.testing.assert_array_equal(a,b);self.assertEqual(ra,rb)
    def test_retained_rows_keep_original_slots(self):
        h=np.repeat(np.arange(5),10);old=np.array([9,8,7,6,5,4,3,2,1,0]);new,r=choose_rows(h,old,7,cap=10);removed=set(r['removed_positions']);keep=np.array([int(p) not in removed for p in old]);np.testing.assert_array_equal(new[keep],old[keep]);self.assertEqual(np.sum(new!=old),r['missing_patterns'])
    def test_no_mutation_and_no_missing_pattern_no_changes(self):
        h=np.repeat(np.arange(3),5);old=np.array([0,1,5,6,10]);before=h.copy();o=old.copy();new,r=choose_rows(h,old,1,cap=5);np.testing.assert_array_equal(h,before);np.testing.assert_array_equal(old,o);np.testing.assert_array_equal(new,old);self.assertEqual(r['missing_patterns'],0)
    def test_pool_smaller_than_cap_is_kept(self):
        h=np.arange(8);new,r=choose_rows(h,np.arange(8),1,cap=10000);np.testing.assert_array_equal(new,np.arange(8));self.assertEqual(r['budget'],8)
    def test_too_many_patterns_is_not_silently_truncated(self):
        with self.assertRaises(ValueError):choose_rows(np.arange(12),np.arange(5),1,cap=5)
    def test_no_held_inputs_can_be_passed(self):
        with self.assertRaises(TypeError):choose_rows(np.arange(3),np.arange(3),1,held_scores=np.array([.9]))
    def test_true_production_size_budget(self):
        h=np.r_[np.zeros(11000,int),np.arange(1,101)];new,r=choose_rows(h,np.arange(10000),18);self.assertEqual(len(new),10000);self.assertEqual(r['missing_patterns'],100);self.assertEqual(len(np.unique(h[new])),101)
    def test_readiness_requires_support_in_both_spaces(self):
        rows=[dict(space=s,class_id=c,device=d,rows=20) for s in ('raw','effective') for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain') for d in ('a','b')];self.assertTrue(readiness(rows)['ready_for_novelty_validation']);rows[-1]['rows']=19;r=readiness(rows);self.assertFalse(r['ready_for_novelty_validation']);self.assertFalse(r['fit_authorized'])
    def test_duplicate_device_counts_cannot_inflate_support(self):
        with self.assertRaises(ValueError):readiness([dict(space='raw',class_id='gafgyt_tcp',device='a',rows=20)]*2)

if __name__=='__main__':unittest.main()
