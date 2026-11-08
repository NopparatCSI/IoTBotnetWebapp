import unittest
import numpy as np
from src.common import CLASSES
from src.overlap import match_rows
from measurements_v1.metrics import measured
from rf_inner_device_v4.methods import evaluated,calibration_cutoff
from rf_rotation_v6.methods import design,select,validate_routes,metrics_summary


class Rotations(unittest.TestCase):
    def inventory(self):return [dict(device_id=f'd{i}',class_id=c) for i in range(5) for c in CLASSES if i not in (0,1) or not c.startswith('mirai_')]
    def test_complete_disjoint_plan_and_model_deduplication(self):
        m=dict(devices={**{f'd{i}':'train' for i in range(5)},'vm':'validation_model','test':'test','threshold':'validation_threshold'})
        fits,routes=design(m,self.inventory());self.assertEqual(len(fits),10);self.assertEqual(len(routes),20)
        for r in routes:
            self.assertEqual(len(set(r['fit_devices']+[r['calibration_device'],r['evaluation_device']])),5)
            self.assertTrue(all(m['devices'][d]=='train' for d in r['fit_devices']+[r['calibration_device'],r['evaluation_device']]))
        for h in [f'd{i}' for i in range(5)]:self.assertEqual(len({r['calibration_device'] for r in routes if r['evaluation_device']==h}),4)
        for f in fits:self.assertEqual(sum(r['fit_id']==f['fit_id'] for r in routes),2)
    def test_incomplete_class_coverage_rejected(self):
        inv=[r for r in self.inventory() if r['class_id']!='mirai_ack']
        with self.assertRaises(ValueError):design(dict(devices={f'd{i}':'train' for i in range(5)}),inv)
    def test_common_reference_equals_intersection_across_rotations(self):
        h=lambda x:np.array([bytes([v])*16 for v in x],dtype='V16')
        devices=[h([i,i+1]) for i in range(4)];query=h([0,1,4,9]);unmatched=[]
        for cal in range(4):unmatched.append(~match_rows(query,np.unique(np.concatenate([v for i,v in enumerate(devices) if i!=cal]))))
        common=~match_rows(query,np.unique(np.concatenate(devices)));np.testing.assert_array_equal(common,np.logical_and.reduce(unmatched))
    def test_calibration_accepts_benign_only_missing_attack_classes(self):
        scores=np.full(5000,.2);blocks=np.repeat(range(5),1000);cut,groups=calibration_cutoff(scores,blocks)
        self.assertGreater(cut,.2);self.assertTrue(all(r['FP']==0 for r in groups))
    def records(self,gain=False,bad_FPR=False):
        result=[];y=np.r_[np.zeros(100,dtype=np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),40)];blocks=np.r_[np.repeat(range(5),20),np.zeros(400,dtype=np.uint8)];frame=dict(classes=y,blocks=blocks)
        for held in range(5):
            for cal in range(5):
                if held==cal:continue
                for family in ('baseline','weighted'):
                    s=np.where(y==0,.1,.9)
                    if gain and family=='baseline':s[y==4]=.4
                    if bad_FPR:s[:5]=.9
                    m=evaluated(frame,s,.5,np.zeros(len(y),bool));m['common_unmatched']=measured(y,s>=.5)
                    result.append(dict(family=family,evaluation_device=f'd{held}',calibration_device=f'd{cal}',metrics=m))
        return result
    def test_eligible_baseline_is_explicit_reference(self):
        d=select(self.records());self.assertEqual(d['selected_family'],'baseline');self.assertTrue(d['candidates']['baseline']['eligible']);self.assertFalse(d['unqualified_baseline_fallback'])
    def test_eligible_improving_weighted_can_be_selected(self):self.assertEqual(select(self.records(gain=True))['selected_family'],'weighted')
    def test_bad_baseline_is_not_fallback(self):
        d=select(self.records(bad_FPR=True));self.assertIsNone(d['selected_family']);self.assertEqual(d['status'],'no_eligible_candidate')
    def test_missing_or_duplicate_rotation_rejected(self):
        with self.assertRaises(ValueError):validate_routes(self.records()[:-1])
        rs=self.records();rs[-1]=rs[-3]
        with self.assertRaises(ValueError):validate_routes(rs)
    def test_target_coverage_counts_devices_not_rotations(self):
        rs=self.records()
        for r in rs:
            if r['evaluation_device']!='d0':
                for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):
                    p=r['metrics']['common_unmatched']['per_class'][c];p['support']=p['alerts']=0
        d=select(rs);self.assertEqual(d['candidates']['baseline']['summary']['target_unique_held_coverage']['gafgyt_tcp'],1);self.assertFalse(d['candidates']['baseline']['guards']['target_coverage']);self.assertIsNone(d['selected_family'])


if __name__=='__main__':unittest.main()
