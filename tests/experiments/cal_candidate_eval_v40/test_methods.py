import copy
import unittest
import numpy as np
from src.diagnostics.cal_candidate_eval_v40.methods import metrics,validate_pair,decisions,within_model_changes
from src.diagnostics.cal_candidate_eval_v40.audit import audit_metrics,audit_assessment
from src.diagnostics.cal_candidate_eval_v40.schema import CLASSES,COMPARISONS
from src.diagnostics.cal_candidate_eval_v40.inputs import EVALAccess

def frame(false_positives=0,attack_support=20):
    y=np.r_[np.zeros(1000,int),np.repeat(np.arange(1,11),attack_support)].astype(np.uint8);n=len(y)
    score=np.where(y==0,.05,.9).astype(np.float64)
    normal=[b*200+j for j in range(200) for b in range(5)]
    score[np.array(normal[:false_positives],int)]=.7
    return dict(classes=y,devices=np.zeros(n,np.int64),file_id=np.zeros(n,np.int64),row_index=np.arange(n),
        group_id=np.arange(n),blocks=np.r_[np.repeat(np.arange(5),200),np.full(n-1000,-1)],
        scores=score,closed_set=y.copy(),candidate_class=np.where(y==0,1,y).astype(np.uint8))

def records(candidate=None,control=None):
    candidate=frame(3) if candidate is None else candidate;control=frame(9) if control is None else control
    out=[]
    for i,device in enumerate(('A','B','C')):
        for method in ('candidate40','coverage_CAL4','hybrid_CAL4','source2_CAL4','source2_V30_CAL2'):
            f=candidate if method=='candidate40' else control
            out.append(dict(fold_id=f'inner_{i:02d}',evaluation_device=device,method=method,threshold=.5,metrics=metrics(f,.5)))
    return out

class EvaluationTests(unittest.TestCase):
    def test_canonical_class_order_matches_legacy(self):
        from src.common import CLASSES as legacy
        self.assertEqual(tuple(legacy),CLASSES)

    def test_independent_counts_confusions_and_block_rates(self):
        f=frame(12);m=metrics(f,.5);audit_metrics(f,.5,m)
        self.assertEqual(m['row_weighted']['detection']['FP'],12);self.assertEqual(m['row_weighted']['detection']['FN'],0)
        self.assertEqual(m['row_weighted']['closed_types']['present_class_macro_f1'],1.)

    def test_exact_boundary_scores_use_greater_equal(self):
        f=frame();f['scores'][0]=.5
        self.assertEqual(metrics(f,.5)['row_weighted']['detection']['FP'],1)

    def test_closed_head_invariant_but_gated_head_can_change(self):
        f=frame(9);low=metrics(f,.5);high=metrics(f,.8)
        self.assertEqual(low['row_weighted']['closed_types'],high['row_weighted']['closed_types'])
        self.assertNotEqual(low['row_weighted']['gated_types'],high['row_weighted']['gated_types'])

    def test_row_pattern_weighting_preserves_duplicate_identity(self):
        f=frame();f['group_id'][1]=f['group_id'][0];m=metrics(f,.5);audit_metrics(f,.5,m)
        self.assertEqual(m['row_weighted']['detection']['rows']-m['pattern_weighted']['detection']['rows'],1)
        f['scores'][1]=.8
        with self.assertRaises(AssertionError):metrics(f,.5)

    def test_pair_metadata_mismatch_detected(self):
        a=frame();b=frame();b['row_index'][1]=20
        with self.assertRaises(ValueError):validate_pair(a,b)

    def test_nonfinite_score_and_missing_normal_block_rejected(self):
        f=frame();f['scores'][0]=np.nan
        with self.assertRaises(ValueError):metrics(f,.5)
        f=frame();f['blocks'][f['blocks']==4]=3
        with self.assertRaises(ValueError):metrics(f,.5)

    def test_three_comparisons_pass_only_with_all_guards_and_reduction(self):
        paired,a,d=decisions(records())
        for name in COMPARISONS:audit_assessment(paired[name],a[name]);self.assertTrue(a[name]['passed'])
        self.assertTrue(d['candidate_eligible_for_multiseed_validation']);self.assertFalse(d['new_method_promoted']);self.assertFalse(d['production_ready'])

    def test_equal_mean_FPR_fails_qualification(self):
        paired,a,d=decisions(records(frame(3),frame(3)))
        self.assertFalse(d['candidate_eligible_for_multiseed_validation'])
        for name in a:self.assertFalse(a[name]['mean_FPR_reduced']);audit_assessment(paired[name],a[name])

    def test_device_FPR_exact_limit_passes_but_above_fails(self):
        _,a,_=decisions(records(frame(12),frame(15)));self.assertTrue(a['primary']['guards']['absolute_device_FPR'])
        _,a,_=decisions(records(frame(13),frame(15)));self.assertFalse(a['primary']['guards']['absolute_device_FPR'])

    def test_normal_block_limit_independent_of_device_limit(self):
        f=frame();f['scores'][:5]=.7
        _,a,_=decisions(records(f,frame(9)));self.assertTrue(a['primary']['guards']['absolute_device_FPR']);self.assertFalse(a['primary']['guards']['absolute_block_FPR'])

    def test_one_recall_loss_with_support_20_fails_integer_guard(self):
        f=frame(3);f['scores'][np.flatnonzero(f['classes']==4)[0]]=.1
        paired,a,_=decisions(records(f,frame(9)))
        self.assertFalse(a['primary']['guards']['per_class_attack_recall']);audit_assessment(paired['primary'],a['primary'])

    def test_present_F1_guard_cannot_be_hidden_by_detection_success(self):
        f=frame(3);f['closed_set'][f['classes']==4]=5
        _,a,_=decisions(records(f,frame(9)));self.assertFalse(a['primary']['guards']['present_type_macro_F1'])

    def test_target_support_requires_two_devices_per_four_targets(self):
        f=frame(3,19);_,a,_=decisions(records(f,frame(9,19)))
        self.assertFalse(a['primary']['minimum_two_devices_per_target_passed'])

    def test_monotonicity_transition_counts(self):
        f=frame(9);f['scores'][1000]=.6
        changed=within_model_changes(f,.5,.8,'fold','held')
        self.assertEqual(sum(r['event']=='FP_removed' for r in changed),9);self.assertEqual(sum(r['event']=='TP_lost' for r in changed),1)
        with self.assertRaises(ValueError):within_model_changes(f,.8,.5,'fold','held')

    def test_duplicate_route_or_missing_comparison_route_rejected(self):
        r=records()
        with self.assertRaises(ValueError):decisions(r[:-1])
        with self.assertRaises(ValueError):decisions(r+[r[0]])

    def test_independent_audit_detects_corrupted_metrics_and_guard(self):
        f=frame(3);m=metrics(f,.5);m['row_weighted']['detection']['FP']=1
        with self.assertRaises(ArithmeticError):audit_metrics(f,.5,m)
        paired,a,_=decisions(records());bad=copy.deepcopy(a['primary']);bad['guards']['absolute_block_FPR']=False
        with self.assertRaises(ArithmeticError):audit_assessment(paired['primary'],bad)

    def test_eval_reader_denies_non_allowlisted_outer_or_CAL_path(self):
        access=EVALAccess('.',{'EVAL/scores.npz':'sha'})
        for name in ('CAL/scores.npz','outer_test/scores.npz','../outside'):
            with self.assertRaises(ValueError):access.npz(name,['scores'])
        self.assertEqual(access.loaded,[])

if __name__=='__main__':unittest.main()
