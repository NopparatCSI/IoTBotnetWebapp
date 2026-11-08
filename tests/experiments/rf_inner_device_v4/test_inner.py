import unittest
import numpy as np
from src.common import CLASSES
from src.overlap import match_rows
from rf_inner_device_v4.common import split_devices
from rf_inner_device_v4.data import guard
from rf_inner_device_v4.methods import calibration_cutoff,present_f1,integer_loss_guard,evaluated,choose


class InnerSelection(unittest.TestCase):
    def test_device_isolation_and_class_coverage(self):
        m={'devices':{**{f'd{i}':'train' for i in range(5)},'vm':'validation_model','cal':'validation_threshold','test':'test'}}
        inv=[dict(device_id=f'd{i}',class_id=c) for i in range(5) for c in CLASSES if i not in (0,1) or not c.startswith('mirai_')]
        for i in range(5):
            r=split_devices(m,inv,f'd{i}');self.assertEqual(len(r['fit_devices']),3);self.assertNotIn(r['calibration_device'],r['fit_devices']);self.assertNotIn(r['evaluation_device'],r['fit_devices']);self.assertNotEqual(r['calibration_device'],r['evaluation_device'])
        with self.assertRaises(PermissionError):split_devices(m,inv,'vm')
    def test_original_outer_role_guard(self):
        for role in ['test','validation_model','validation_threshold']:
            with self.assertRaises(PermissionError):guard({'entries':[dict(source_file='a/x.csv',role=role)]},'a/x.csv')
        guard({'entries':[dict(source_file='a/x.csv',role='train')]},'a/x.csv')
    def test_inner_hash_reference_excludes_eval(self):
        fit=np.array([b'a'*16,b'b'*16],dtype='V16');held=np.array([b'b'*16,b'c'*16],dtype='V16');np.testing.assert_array_equal(match_rows(held,np.unique(fit)),[True,False])
        self.assertTrue(match_rows(held,np.unique(np.r_[fit,held])).all())
    def test_calibration_ties_and_budgets(self):
        scores=np.tile(np.r_[np.zeros(98),1.,1.],5);blocks=np.repeat(range(5),100);cut,g=calibration_cutoff(scores,blocks,1);self.assertGreater(cut,1);self.assertTrue(all(r['FP']<=r['FP_budget'] for r in g))
        with self.assertRaises(ValueError):calibration_cutoff(scores,blocks,101)
    def test_integer_one_percentage_point(self):
        self.assertTrue(integer_loss_guard(73,72,100));self.assertFalse(integer_loss_guard(73,71,100));self.assertFalse(integer_loss_guard(79,78,79));self.assertIsNone(integer_loss_guard(0,0,0))
    def test_missing_classes_are_not_zero_primary_F1(self):
        r=present_f1(np.array([0,0,1,1]),np.array([0,0,1,1]));self.assertEqual(r['present_class_macro_f1'],1.);self.assertEqual(len(r['absent_classes']),9);self.assertLess(r['canonical']['macro_f1'],1.)
    def records(self,improve=False):
        rows=[]
        y=np.r_[np.zeros(100,dtype=np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),40)];blocks=np.r_[np.repeat(range(5),20),np.zeros(400,dtype=np.uint8)];frame=dict(classes=y,blocks=blocks);base=np.where(y==0,.1,.9);base[y==4]=.4 if improve else .9
        for d in range(5):
            for family in ['baseline','weighted']:
                s=base.copy()
                if family=='weighted' and improve:s[y==4]=.9
                rows.append(dict(family=family,evaluation_device=f'd{d}',metrics=evaluated(frame,s,.5,np.zeros(len(y),dtype=bool))))
        return rows
    def test_no_gain_fallback(self):self.assertEqual(choose(self.records())['selected_family'],'baseline')
    def test_positive_transfer_can_choose_weighted(self):
        r=choose(self.records(True));self.assertEqual(r['selected_family'],'weighted');self.assertTrue(all(r['guards'].values()));self.assertFalse(r['VM_or_outer_metrics_used_for_family_choice'])
    def test_sparse_target_coverage_fallback(self):
        records=self.records(True)
        for r in records:
            if r['evaluation_device']!='d0':
                for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):r['metrics']['unmatched']['per_class'][c]['support']=0
        r=choose(records);self.assertFalse(r['guards']['target_coverage']);self.assertEqual(r['selected_family'],'baseline')
    def test_reject_unpaired_devices(self):
        with self.assertRaises(ValueError):choose(self.records()[:-1])


if __name__=='__main__':unittest.main()
