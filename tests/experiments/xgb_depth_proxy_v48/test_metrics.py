import copy,unittest
import numpy as np
from src.experiments.xgb_depth_proxy_v48.common import CLASSES
from src.experiments.xgb_depth_proxy_v48.metrics import summarize,assess
from src.experiments.xgb_depth_proxy_v48.audit import compare,metrics_ref,decision_ref


def mixed():
    y=np.array([0,0,4,5,4,5],np.uint8);g=np.array([0,1,2,2,3,3]);n=len(y)
    f=dict(classes=y,group_id=g,devices=np.zeros(n,np.uint8),blocks=np.zeros(n,np.uint8),file_id=np.arange(n),row_index=np.arange(n))
    s=np.array([.1,.8,.9,.9,.8,.8]);closed=np.array([0,4,4,4,5,5],np.uint8);candidate=np.full(n,4,np.uint8);candidate[4:]=5
    return f,s,closed,candidate


def gate_records():
    records=[]
    for i in range(3):
        for depth in (3,6):
            m=dict(sources=[dict(device_code=d,normal_rows=1000,normal_groups=1000,FPR=.009 if depth==3 else .01) for d in range(4)],
                row_detection=dict(per_class={c:dict(support=1000 if c!='benign' else 4000,alerts=900 if c!='benign' else 36 if depth==3 else 40) for c in CLASSES}),
                row_class_groups={c:100 for c in CLASSES},row_closed=dict(present_macro_F1=.95))
            records.append(dict(fold_id='inner_'+str(i).zfill(2),depth=depth,metrics=m))
    return records


class MetricsTests(unittest.TestCase):
    def test_mixed_rows_retained_and_patterns_separated(self):
        f,s,c,a=mixed();r=summarize(f,s,c,a,.5,[0]);self.assertEqual(r['rows'],6);self.assertEqual(r['unique_input_groups'],4);self.assertEqual(r['group_class_pairs'],6)
        self.assertEqual(r['row_detection']['TP'],4);self.assertEqual(r['pattern_binary']['TP'],2);self.assertEqual(r['row_closed']['actual_type_errors'],3);self.assertEqual(r['type_error_rows_lower_bound'],2)
        compare(r,metrics_ref(f,s,c,a,.5,[0]))
    def test_no_majority_relabel_or_error_subtraction(self):
        f,s,c,a=mixed();r=summarize(f,s,c,a,.5,[0]);self.assertEqual(r['row_detection']['per_class']['gafgyt_tcp']['support'],2);self.assertEqual(r['row_detection']['per_class']['gafgyt_udp']['support'],2)
        self.assertEqual(r['row_closed']['confusion_matrix'][5][4],1)
    def test_score_equals_cut_alerts(self):
        f,s,c,a=mixed();s[0]=.5;self.assertEqual(summarize(f,s,c,a,.5,[0])['row_detection']['FP'],2)
    def test_group_normal_attack_mixed_refused(self):
        f,s,c,a=mixed();f['classes'][2]=0;self.assertRaises(ValueError,summarize,f,s,c,a,.5,[0])
    def test_group_prediction_inconsistency_refused(self):
        f,s,c,a=mixed();s[2]=.7;self.assertRaises(ValueError,summarize,f,s,c,a,.5,[0])
    def test_missing_source_refused(self):
        f,s,c,a=mixed();self.assertRaises(ValueError,summarize,f,s,c,a,.5,[0,1])
    def test_nonfinite_scores_refused(self):
        f,s,c,a=mixed();s[0]=np.nan;self.assertRaises(ValueError,summarize,f,s,c,a,.5,[0])
    def test_scalar_detects_corrupted_confusion(self):
        f,s,c,a=mixed();r=summarize(f,s,c,a,.5,[0]);r['row_closed']['confusion_matrix'][0][0]+=1;self.assertRaises(ValueError,compare,r,metrics_ref(f,s,c,a,.5,[0]))
    def test_global_depth3_pass_and_independent_decision(self):
        rr=gate_records();r=assess(rr);self.assertEqual(r['selected_global_depth'],3);compare(r,decision_ref(rr))
    def test_tie_keeps6_without_refit(self):
        rr=gate_records()
        for r in rr:
            for s in r['metrics']['sources']:s['FPR']=.01
        r=assess(rr);self.assertEqual(r['selected_global_depth'],6);self.assertFalse(r['actual_full_refit_started']);compare(r,decision_ref(rr))
    def test_one_fold_cell_FPR_fails_global(self):
        rr=gate_records();rr[0]['metrics']['sources'][0]['FPR']=.013;self.assertFalse(assess(rr)['guards']['source_FPR'])
    def test_exact_FPR_limit_allowed(self):
        rr=gate_records();rr[0]['metrics']['sources'][0]['FPR']=.012;self.assertTrue(assess(rr)['guards']['source_FPR'])
    def test_integer_floor_loss_allowed_boundary(self):
        rr=gate_records();rr[0]['metrics']['row_detection']['per_class']['gafgyt_tcp']['alerts']=890
        self.assertTrue(assess(rr)['guards']['per_class_recall'])
    def test_integer_floor_loss_exceeded(self):
        rr=gate_records();rr[0]['metrics']['row_detection']['per_class']['gafgyt_tcp']['alerts']=889
        self.assertFalse(assess(rr)['guards']['per_class_recall']);compare(assess(rr),decision_ref(rr))
    def test_macro_recall_guard(self):
        rr=gate_records()
        for r in rr:
            if r['depth']==3:
                for c in CLASSES[1:]:r['metrics']['row_detection']['per_class'][c]['alerts']=898
        self.assertFalse(assess(rr)['guards']['macro_attack_recall'])
    def test_F1_boundary_allowed(self):
        rr=gate_records();rr[0]['metrics']['row_closed']['present_macro_F1']=.94;self.assertTrue(assess(rr)['guards']['present_type_F1'])
    def test_F1_excessive_drop_refused(self):
        rr=gate_records();rr[0]['metrics']['row_closed']['present_macro_F1']=.939;self.assertFalse(assess(rr)['guards']['present_type_F1'])
    def test_missing_class_support_fails_closed(self):
        rr=gate_records();rr[0]['metrics']['row_detection']['per_class']['mirai_scan']['support']=0;self.assertRaises(ValueError,assess,rr)
    def test_missing_group_support_fails_closed(self):
        rr=gate_records();rr[0]['metrics']['row_class_groups']['gafgyt_tcp']=19;self.assertRaises(ValueError,assess,rr)
    def test_NaN_FPR_fails_closed(self):
        rr=gate_records();rr[0]['metrics']['sources'][0]['FPR']=float('nan');self.assertRaises(ValueError,assess,rr)
    def test_NaN_F1_fails_closed(self):
        rr=gate_records();rr[0]['metrics']['row_closed']['present_macro_F1']=float('nan');self.assertRaises(ValueError,assess,rr)
    def test_duplicate_or_missing_fold_arm_fails(self):
        rr=gate_records();rr[-1]['depth']=3;self.assertRaises(ValueError,assess,rr)
    def test_source_support_mismatch_fails(self):
        rr=gate_records();rr[0]['metrics']['sources'][0]['normal_rows']=999;self.assertRaises(ValueError,assess,rr)


if __name__=='__main__':unittest.main()
