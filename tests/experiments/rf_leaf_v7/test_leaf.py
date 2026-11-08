import unittest
import numpy as np
from src.common import CLASSES
from measurements_v1.metrics import measured
from rf_inner_device_v4.methods import evaluated
from rf_rotation_v6.methods import select as select_v6
from rf_leaf_v7.methods import FAMILIES,changed_parameters,select,validate


class LeafPilot(unittest.TestCase):
    def records(self,gain=False,bad=False,lose=False):
        y=np.r_[np.zeros(100,dtype=np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),40)];blocks=np.r_[np.repeat(range(5),20),np.zeros(400,dtype=np.uint8)];frame=dict(classes=y,blocks=blocks);records=[]
        for held in range(5):
            for cal in range(5):
                if held==cal:continue
                for family in FAMILIES:
                    scores=np.where(y==0,.1,.9)
                    if gain and family in ('baseline','weighted'):scores[y==4]=.4
                    if bad:scores[:5]=.9
                    if lose and family=='leaf5':scores[np.flatnonzero(y==5)[0]]=.4
                    m=evaluated(frame,scores,.5,np.zeros(len(y),bool));m['common_unmatched']=measured(y,scores>=.5)
                    records.append(dict(family=family,evaluation_device=f'd{held}',calibration_device=f'd{cal}',metrics=m))
        return records
    def test_original_family_guards_are_identical_to_v6(self):
        rows=self.records();old=select_v6([r for r in rows if r['family'] in ('baseline','weighted')]);new=select(rows)
        for f in ('baseline','weighted'):self.assertEqual(old['candidates'][f],new['candidates'][f])
    def test_baseline_is_eligible_reference_not_fallback(self):
        d=select(self.records());self.assertEqual(d['selected_family'],'baseline');self.assertFalse(d['unqualified_baseline_fallback'])
    def test_improving_regularization_candidate_can_be_selected(self):self.assertEqual(select(self.records(gain=True))['selected_family'],'leaf5')
    def test_bad_reference_cannot_be_fallback(self):self.assertIsNone(select(self.records(bad=True))['selected_family'])
    def test_unmatched_loss_rejected_even_with_good_FPR(self):
        d=select(self.records(lose=True));self.assertFalse(d['candidates']['leaf5']['guards']['common_unmatched_recall']);self.assertFalse(d['candidates']['leaf5']['guards']['actual_unmatched_recall'])
    def test_all_routes_needed_per_candidate(self):
        with self.assertRaises(ValueError):validate(self.records()[:-1])
        r=self.records();r[-1]=r[-5]
        with self.assertRaises(ValueError):validate(r)
    def test_parameter_change_is_auditable(self):
        reference=dict(min_samples_leaf=1,max_depth=20,n_jobs=1);actual=reference|{'min_samples_leaf':5}
        self.assertEqual(changed_parameters(reference,actual),{'min_samples_leaf':dict(before=1,after=5)})
        self.assertEqual(len(changed_parameters(reference,actual|{'max_depth':10})),2)
        with self.assertRaises(ValueError):changed_parameters(reference,{'min_samples_leaf':5})
    def test_target_coverage_counts_unique_held(self):
        rs=self.records()
        for r in rs:
            if r['evaluation_device']!='d0':
                for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):
                    r['metrics']['common_unmatched']['per_class'][c]['support']=0;r['metrics']['common_unmatched']['per_class'][c]['alerts']=0
        d=select(rs);self.assertFalse(d['candidates']['leaf5']['guards']['target_coverage']);self.assertEqual(d['candidates']['leaf5']['summary']['target_unique_held_coverage']['gafgyt_tcp'],1)


if __name__=='__main__':unittest.main()
