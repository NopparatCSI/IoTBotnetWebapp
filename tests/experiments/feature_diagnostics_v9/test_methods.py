import unittest
import numpy as np
from feature_diagnostics_v9.methods import auc_greater,ks_sorted,cohort,masks,prefix,envelope

class Methods(unittest.TestCase):
    def test_signed_ties(self):
        self.assertEqual(auc_greater(np.array([-1.,0.]),np.array([-1.,0.])),.5)
        self.assertEqual(auc_greater(np.array([0.]),np.array([-1.,0.])),.75)
        self.assertIsNone(auc_greater(np.array([]),np.array([0.])))
    def test_ks(self):
        self.assertEqual(ks_sorted(np.array([0.,0.]),np.array([1.,1.])),1)
        self.assertEqual(ks_sorted(np.array([0.,1.]),np.array([0.,1.])),0)
    def test_unique_uses_entire_pattern(self):
        x=np.zeros((3,115),np.float32);x[2,1]=1
        a=cohort(x,np.array([b'a',b'a',b'b'],dtype='V1'))
        self.assertEqual(a['unique_patterns'],2)
        self.assertEqual(a['unique_x'].shape,(2,115))
    def test_masks_boundaries(self):
        e={'classes':np.array([0,0,4,5]),'scores':np.array([.5,.4,.5,.4]),'common_unmatched':np.ones(4,bool)}
        m=masks(e,.5,np.array([.4,.5,.5,.4]),.5)
        self.assertEqual(int(m['FP'].sum()),1);self.assertEqual(int(m['TN'].sum()),1)
        self.assertEqual(int(m['TCP_FN'].sum()),0);self.assertEqual(int(m['UDP_FN'].sum()),1)
        self.assertEqual(int(m['new_FP'].sum()),1);self.assertEqual(int(m['rescued_FP'].sum()),1)
    def test_prefix_and_equal_device_envelope(self):
        self.assertEqual(prefix('HH_jit_L5_weight'),'HH_jit')
        gs=[cohort(np.full((n,115),v,np.float32),np.arange(n).astype('V8')) for n,v in [(10,-1),(100,2),(10,7)]]
        e=envelope(gs);self.assertEqual(e['low'][0],-1);self.assertEqual(e['high'][0],7)

if __name__=='__main__':unittest.main()
