import unittest
import numpy as np
from src.experiments.rf_benign_diversity_v36.methods import hybrid_rows,assess,combine,META


class HybridTests(unittest.TestCase):
    def frames(self):
        a={k:np.arange(6,dtype=np.int64) for k in META};a['classes']=np.array([0,1,0,2,0,10])
        b={k:v+100 for k,v in a.items()};b['classes']=a['classes'].copy();return a,b
    def test_every_attack_metadata_slot_unchanged(self):
        a,b=self.frames();h=hybrid_rows(a,b);attack=a['classes']>0
        for k in META:np.testing.assert_array_equal(h[k][attack],a[k][attack])
    def test_every_benign_metadata_slot_from_source4(self):
        a,b=self.frames();h=hybrid_rows(a,b);normal=a['classes']==0
        for k in META:np.testing.assert_array_equal(h[k][normal],b[k][normal])
    def test_targets_and_class_counts_unchanged(self):
        a,b=self.frames();h=hybrid_rows(a,b);np.testing.assert_array_equal(h['classes'],a['classes'])
    def test_inputs_not_mutated(self):
        a,b=self.frames();aa={k:v.copy() for k,v in a.items()};bb={k:v.copy() for k,v in b.items()};hybrid_rows(a,b)
        for k in META:np.testing.assert_array_equal(a[k],aa[k]);np.testing.assert_array_equal(b[k],bb[k])
    def test_misaligned_targets_rejected(self):
        a,b=self.frames();b['classes'][0]=1
        with self.assertRaises(AssertionError):hybrid_rows(a,b)
    def test_incomplete_metadata_rejected(self):
        a,b=self.frames();del b['blocks']
        with self.assertRaises(ValueError):hybrid_rows(a,b)
    def test_context_cannot_replace_control(self):
        with self.assertRaises(ValueError):assess([dict(arm='source4_context')])
    def test_both_comparisons_required(self):
        for a,b in [(False,False),(False,True),(True,False),(True,True)]:
            self.assertEqual(combine({'passed':a},{'passed':b})['candidate_eligible_for_multiseed_validation'],a and b)


if __name__=='__main__':unittest.main()
