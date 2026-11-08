import unittest
import numpy as np
from src.experiments.rf_xgb_v44.feasibility import weights,split_report


class Tests(unittest.TestCase):
    def test_weight_equal_class_mass(self):
        y=np.concatenate([np.full(i+1,i,dtype=np.int64) for i in range(11)]);w=weights(y)
        self.assertEqual(w.dtype,np.float64)
        for i in range(11):self.assertAlmostEqual(float(w[y==i].sum()),len(y)/11)
    def test_missing_class_refused(self):self.assertRaises(ValueError,weights,np.arange(10))
    def test_binary_labels_refused(self):self.assertRaises(ValueError,weights,np.array([0,1]))
    def test_float_labels_refused(self):self.assertRaises(ValueError,weights,np.arange(11,dtype=float))
    def test_negative_labels_refused(self):self.assertRaises(ValueError,weights,np.arange(-1,10))
    def test_upper_labels_refused(self):self.assertRaises(ValueError,weights,np.arange(12))
    def test_missing_source_class_exposed(self):
        y=np.arange(11);f=dict(classes=y,devices=np.array([0]*6+[1]*5),group_id=y.copy())
        r=split_report(f,1,1);self.assertIn('mirai_scan',r['missing_train_classes']);self.assertFalse(r['all11_device_holdout_feasible'])
    def test_shared_input_groups_removed(self):
        y=np.tile(np.arange(11),2);f=dict(classes=y,devices=np.repeat([0,1],11),group_id=np.tile(np.arange(11),2))
        r=split_report(f,1,1);self.assertEqual(r['removed_shared_group_rows'],11);self.assertEqual(len(r['missing_train_classes']),11)
    def test_disjoint_full_support_feasible(self):
        y=np.tile(np.arange(11),2);f=dict(classes=y,devices=np.repeat([0,1],11),group_id=np.arange(22))
        self.assertTrue(split_report(f,1,1)['all11_device_holdout_feasible'])
    def test_low_dev_group_support_refused(self):
        y=np.tile(np.arange(11),2);f=dict(classes=y,devices=np.repeat([0,1],11),group_id=np.arange(22))
        self.assertFalse(split_report(f,1,20)['all11_device_holdout_feasible'])


if __name__=='__main__':unittest.main()
