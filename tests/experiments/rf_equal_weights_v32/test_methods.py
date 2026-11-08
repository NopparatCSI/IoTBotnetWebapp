import unittest
import numpy as np
from src.experiments.rf_equal_weights_v32.methods import fixed_weights,targets,expected_root,combine
class EqualWeightInvariants(unittest.TestCase):
    def fixture(self):return np.repeat(np.arange(11,dtype=np.uint8),np.arange(1,12))
    def test_equal_global_mass_per_canonical_class(self):
        y=self.fixture();w,c=fixed_weights(y);np.testing.assert_allclose(np.bincount(y,weights=w),np.repeat(len(y)/11,11));self.assertEqual(w.dtype,np.float64)
    def test_binary_does_not_recompute_two_class_weights(self):
        y=self.fixture();w,c=fixed_weights(y);mass=np.bincount(targets(y,'binary'),weights=w);self.assertAlmostEqual(mass[0]/mass.sum(),1/11);self.assertNotAlmostEqual(mass[0]/mass.sum(),.5)
    def test_input_labels_unchanged(self):
        y=self.fixture();old=y.copy();w,c=fixed_weights(y);np.testing.assert_array_equal(y,old)
    def test_same_original_class_same_weight(self):
        y=self.fixture();w,c=fixed_weights(y)
        for i in range(11):self.assertEqual(len(np.unique(w[y==i])),1)
    def test_missing_class_rejected(self):
        with self.assertRaises(ValueError):fixed_weights(np.arange(10,dtype=int))
    def test_invalid_labels_rejected(self):
        for y in (np.arange(11,dtype=float),np.array([-1,0]),np.arange(12)):
            with self.assertRaises(ValueError):fixed_weights(y)
    def test_bootstrap_root_accounts_for_repetition(self):
        y=np.arange(11,dtype=int);w,_=fixed_weights(y);draw=np.array([0,0,1,2]);np.testing.assert_allclose(expected_root(y,w,draw,'binary'),[.5,.5]);self.assertEqual(expected_root(y,w,draw,'rf11')[0],.5)
    def test_invalid_bootstrap_alignment_rejected(self):
        with self.assertRaises(ValueError):expected_root(np.arange(11),np.ones(10),np.arange(4),'rf11')
    def test_primary_pass_does_not_override_practical_failure(self):
        self.assertFalse(combine({'primary_passed':True},{'primary_passed':False})['candidate_eligible_for_future_confirmation'])
    def test_both_comparisons_required(self):
        self.assertFalse(combine({'primary_passed':False},{'primary_passed':True})['candidate_eligible_for_future_confirmation']);self.assertTrue(combine({'primary_passed':True},{'primary_passed':True})['candidate_eligible_for_future_confirmation'])
if __name__=='__main__':unittest.main()
