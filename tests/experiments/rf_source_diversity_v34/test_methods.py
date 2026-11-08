import unittest
import numpy as np
from src.experiments.rf_source_diversity_v34.methods import assess, combine, validate_pair
from src.experiments.rf_group_holdout_v24.metrics import summarize
from src.experiments.rf_multisource_cal_v25.calibration import select


class SourceDiversityTests(unittest.TestCase):
    def frame(self):
        y=np.r_[np.zeros(500,int),np.repeat(np.arange(1,11),100)]
        return dict(classes=y,devices=np.zeros(len(y),int),file_id=np.zeros(len(y),int),row_index=np.arange(len(y)),
                    group_id=np.arange(len(y)),blocks=np.r_[np.repeat(np.arange(5),100),np.zeros(1000,int)])
    def records(self,fp_before=5,fp_after=0,lose_tcp=False,wrong_types=False):
        rr=[]
        for d in ('A','B'):
            f=self.frame();base=(f['classes']>0).astype(float);candidate=base.copy();base[:fp_before]=1;candidate[:fp_after]=1
            if lose_tcp:candidate[np.flatnonzero(f['classes']==4)[:2]]=0
            for arm,s in [('source2',base),('source4',candidate)]:
                closed=f['classes'].copy()
                if wrong_types and arm=='source4':closed[f['classes']>0]=1
                rr.append(dict(arm=arm,evaluation_device=d,metrics=summarize(f,s,closed,closed,.5)))
        return rr
    def test_both_comparisons_required(self):
        for a,b in [(True,False),(False,True),(False,False)]:
            self.assertFalse(combine({'passed':a},{'passed':b})['candidate_eligible_for_multiseed_validation'])
        self.assertTrue(combine({'passed':True},{'passed':True})['candidate_eligible_for_multiseed_validation'])
    def test_fpr_improvement_with_preserved_recall_passes(self):self.assertTrue(assess(self.records())['passed'])
    def test_same_fpr_not_sufficient(self):self.assertFalse(assess(self.records(0,0))['mean_FPR_reduced'])
    def test_absolute_fpr_still_required(self):self.assertFalse(assess(self.records(20,10))['guards']['absolute_device_FPR'])
    def test_block_fpr_still_required(self):self.assertFalse(assess(self.records(5,3))['guards']['absolute_block_FPR'])
    def test_class_recall_not_traded_for_fp(self):self.assertFalse(assess(self.records(lose_tcp=True))['guards']['per_class_attack_recall'])
    def test_own_class_head_must_preserve_type_f1(self):self.assertFalse(assess(self.records(wrong_types=True))['guards']['present_type_macro_F1'])
    def test_pair_row_order_mismatch_rejected(self):
        a=self.frame();b=dict(a);b['row_index']=a['row_index'][::-1]
        with self.assertRaises(AssertionError):validate_pair(a,b)
    def test_cal_rejects_held_device(self):
        with self.assertRaises(ValueError):select({},'held',['held'])
    def test_shared_cal_requires_all_sources(self):
        with self.assertRaises(ValueError):select({},'held',['A','B','C','D'])


if __name__=='__main__':unittest.main()
