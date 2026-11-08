import unittest
import numpy as np
from src.common import CLASSES
from rf_inner_device_v4.methods import evaluated
from rf_multical_v5.methods import split,cuts,decide,expansion


class MultiCalibration(unittest.TestCase):
    def test_disjoint_metadata_split_and_fit_coverage(self):
        m={'devices':{**{f'd{i}':'train' for i in range(5)},'vm':'validation_model','cal':'validation_threshold','test':'test'}}
        inventory=[dict(device_id=f'd{i}',class_id=c) for i in range(5) for c in CLASSES if i not in (0,1) or not c.startswith('mirai_')]
        for i in range(5):
            s=split(m,inventory,f'd{i}');self.assertEqual(len(s['fit_devices']),2);self.assertEqual(len(s['calibration_devices']),2)
            self.assertEqual(len(set(s['fit_devices']+s['calibration_devices']+[s['evaluation_device']])),5)
            self.assertEqual({r['class_id'] for r in inventory if r['device_id'] in s['fit_devices']},set(CLASSES))
        with self.assertRaises(PermissionError):split(m,inventory,'vm')

    def test_composite_cutoff_maximum_and_ties(self):
        blocks=np.repeat(range(5),100)
        a=dict(device='a',scores=np.full(500,.2),blocks=blocks);b=dict(device='b',scores=np.full(500,.8),blocks=blocks)
        values,groups=cuts([a,b],minimum=100)
        self.assertGreater(values['one'],.2);self.assertGreater(values['two'],.8);self.assertEqual(len(groups),10)
        for g in groups:self.assertLessEqual(g['FP'],g['FP_budget'])
        with self.assertRaises(ValueError):cuts([a,a],minimum=100)
        with self.assertRaises(ValueError):cuts([a,b],minimum=101)

    def records(self,lose=False,normal_high=False,no_gain=False):
        y=np.r_[np.zeros(100,dtype=np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),40)]
        blocks=np.r_[np.repeat(range(5),20),np.zeros(400,dtype=np.uint8)];frame=dict(classes=y,blocks=blocks)
        scores=np.where(y==0,.1,.9);scores[:20]=.4 if not no_gain else .1
        if normal_high:scores[:5]=.9
        if lose:scores[y==4]=.4
        result=[]
        for d in range(5):
            for f in ('baseline','weighted'):
                result.append(dict(family=f,evaluation_device=f'd{d}',policies={p:evaluated(frame,scores,c,np.zeros(len(y),dtype=bool)) for p,c in [('one',.3),('two',.5)]}))
        return result

    def test_benign_reduction_with_recall_preserved(self):
        d=decide(self.records());self.assertEqual(d['selected_family'],'baseline');self.assertEqual(d['selected_policy'],'two');self.assertTrue(d['candidates']['baseline']['eligible'])

    def test_no_unqualified_baseline_fallback(self):
        d=decide(self.records(normal_high=True));self.assertIsNone(d['selected_family']);self.assertFalse(d['unqualified_baseline_fallback']);self.assertEqual(d['status'],'no_eligible_improving_candidate')

    def test_reject_novel_attack_loss_despite_zero_FPR(self):
        d=decide(self.records(lose=True));self.assertIsNone(d['selected_family'])
        self.assertFalse(d['candidates']['baseline']['guards']['unmatched_class_recall'])
        self.assertFalse(d['candidates']['baseline']['guards']['own_one_device_recall'])

    def test_no_gain_not_called_improvement(self):
        d=decide(self.records(no_gain=True));self.assertIsNone(d['selected_family']);self.assertTrue(d['candidates']['baseline']['eligible']);self.assertFalse(d['candidates']['baseline']['improved'])

    def test_insufficient_target_coverage(self):
        rs=self.records()
        for r in rs:
            if r['evaluation_device']!='d0':
                for p in r['policies'].values():
                    for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):p['unmatched']['per_class'][c]['support']=0;p['unmatched']['per_class'][c]['alerts']=0
        d=decide(rs);self.assertIsNone(d['selected_family']);self.assertFalse(d['candidates']['baseline']['guards']['target_coverage'])

    def test_unpaired_evaluations_rejected(self):
        with self.assertRaises(ValueError):decide(self.records()[:-1])

    def test_expansion_requires_all_three_pilot_folds(self):
        ok=dict(status='candidate_selected');no=dict(status='no_eligible_improving_candidate')
        ds=[dict(decisions=dict(binary=ok,multiclass=ok)) for _ in range(3)]
        self.assertEqual(expansion(ds),dict(binary=True,multiclass=True));ds[1]['decisions']['multiclass']=no
        self.assertEqual(expansion(ds),dict(binary=True,multiclass=False));self.assertFalse(expansion(ds[:2])['binary'])


if __name__=='__main__':unittest.main()
