from pathlib import Path
import copy,json,unittest
import numpy as np
from src.experiments.xgb_proxy_cal_v51 import methods as m
from src.experiments.xgb_proxy_cal_v51.run import authorize,ready
from src.experiments.xgb_depth_proxy_v48.common import put,record,sha
from src.experiments.xgb_depth_proxy_v48.audit import compare

ROOT=Path(__file__).resolve().parents[3];SCRATCH=ROOT/'results/xgb_proxy_cal_v51/synthetic_tests'
def frame():
    n=800;s=np.tile(np.linspace(.001,.2,200),4);s[600:]*=4
    return dict(file_id=np.arange(n,dtype=np.int32)//200,row_index=np.arange(n,dtype=np.int64),classes=np.zeros(n,np.uint8),devices=np.arange(n,dtype=np.int32)//200,
        group_id=np.arange(n,dtype=np.int64),blocks=np.full(n,255,np.uint8),scores=s,closed_set=np.where(.7*s>1-s,1,0).astype(np.uint8),
        candidate_class=np.ones(n,np.uint8),candidate_score=.7*s,class_margin=.35*s)
def records():
    n=600;f=dict(file_id=np.zeros(n,np.int32),row_index=np.arange(n,dtype=np.int64),classes=np.r_[np.zeros(400,np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),20)],
        devices=np.arange(n,dtype=np.int32)%4,group_id=np.arange(n,dtype=np.int64),blocks=np.full(n,255,np.uint8),scores=np.r_[np.full(400,.01),np.full(200,.9)],
        closed_set=np.r_[np.zeros(400,np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),20)],candidate_class=np.r_[np.ones(400,np.uint8),np.repeat(np.arange(1,11,dtype=np.uint8),20)])
    f['scores'][:4]=.2
    return [dict(fold_id=f'inner_{i}',pooled=m.metrics(f,.1,[0,1,2,3]),source_max=m.metrics(f,.3,[0,1,2,3])) for i in range(3)]
def proof_fixture(folder):
    folder.mkdir(parents=True,exist_ok=False);c=m.source_cut(frame(),[0,1,2,3]);cuts=[dict(fold_id=str(i),**c) for i in range(3)];put(folder/'proxy_cuts.json',cuts)
    record(folder/'all_cuts_frozen.json',dict(execution_lock_sha256='fake',before_MODEL_DEV=True,cuts_sha256=sha(folder/'proxy_cuts.json')))

class CalibrationTests(unittest.TestCase):
    def test_scalar_parity(self):f=frame();compare(m.source_cut(f,[0,1,2,3]),m.source_cut_ref(f,[0,1,2,3]))
    def test_monotonic_and_source_budgets(self):
        r=m.source_cut(frame(),[0,1,2,3]);self.assertGreaterEqual(r['candidate_cut'],r['baseline']['cut']);self.assertTrue(all(s['FP_at_source_max']<=s['budget'] for s in r['sources']))
    def test_tied_scores(self):
        f=frame();f['scores'][:]=.2;f['closed_set'][:]=0;f['candidate_score'][:]=.1;f['class_margin'][:]=.05
        r=m.source_cut(f,[0,1,2,3]);self.assertEqual(r['candidate_cut'],np.nextafter(.2,np.inf));self.assertEqual(sum(s['FP_at_source_max'] for s in r['sources']),0)
    def test_nextafter_one(self):self.assertEqual(m.pooled(np.ones(100))['cut'],np.nextafter(1.,np.inf))
    def test_integer_budget(self):self.assertEqual(m.pooled(np.linspace(0,1,255))['budget'],2)
    def test_missing_source(self):
        with self.assertRaises(ValueError):m.source_cut(frame(),[0,1,2,4])
    def test_duplicate_source_codes(self):
        with self.assertRaises(ValueError):m.source_cut(frame(),[0,1,2,2])
    def test_groups_support(self):
        f=frame();f['group_id'][:200]=1;f['scores'][:200]=.1;f['candidate_score'][:200]=.07;f['class_margin'][:200]=.035
        with self.assertRaises(ValueError):m.source_cut(f,[0,1,2,3])
    def test_nan(self):
        with self.assertRaises(ValueError):m.pooled([np.nan])
    def test_empty(self):
        with self.assertRaises(ValueError):m.pooled([])
    def test_CAL_attack(self):
        f=frame();f['classes'][0]=4
        with self.assertRaises(PermissionError):m.source_cut(f,[0,1,2,3])
    def test_input_preserved(self):
        f=frame();old={k:v.copy() for k,v in f.items()};m.source_cut(f,[0,1,2,3])
        for k in f:np.testing.assert_array_equal(f[k],old[k])

class GateTests(unittest.TestCase):
    def test_passed_scalar(self):r=records();compare(m.assess(r),m.assess_ref(r));self.assertTrue(m.assess(r)['proxy_policy_passed'])
    def test_rare_class_loss_fails(self):
        r=records();r[0]['source_max']['row_detection']['per_class']['gafgyt_tcp']['alerts']-=1;r[0]['source_max']['row_detection']['FN']+=1
        d=m.assess(r);compare(d,m.assess_ref(r));self.assertFalse(d['guards']['per_class_recall']);self.assertEqual(d['class_failures'][0]['allowed'],0)
    def test_source_fpr_failure(self):
        r=records();r[0]['source_max']['sources'][0]['FPR']=.02;self.assertFalse(m.assess(r)['proxy_policy_passed'])
    def test_closed_invariance_failure(self):
        r=records();r[0]['source_max']['row_closed']['present_macro_F1']-=.00001;self.assertFalse(m.assess(r)['guards']['closed_F1_invariant'])
    def test_mean_tie_no_pass(self):
        r=records()
        for v in r:v['source_max']=copy.deepcopy(v['pooled'])
        self.assertFalse(m.assess(r)['proxy_policy_passed'])
    def test_missing_class_group_fails(self):
        r=records();r[0]['source_max']['row_class_groups']['gafgyt_tcp']=19
        with self.assertRaises(ValueError):m.assess(r)
    def test_missing_fold(self):
        with self.assertRaises(ValueError):m.assess(records()[:2])
    def test_nonmonotonic_FP_fails(self):
        r=records();r[0]['source_max']['row_detection']['FP']=99
        with self.assertRaises(ValueError):m.assess(r)
    def test_nonmonotonic_FN_fails(self):
        r=records();r[0]['pooled']['row_detection']['FN']=1
        with self.assertRaises(ValueError):m.assess(r)

class ProofTests(unittest.TestCase):
    def test_depth3_denied(self):
        with self.assertRaises(PermissionError):authorize(dict(depth=3,role='PROXY_CAL'),lambda:True)
    def test_official_denied(self):
        with self.assertRaises(PermissionError):authorize(dict(depth=6,role='CAL'),lambda:True)
    def test_DEV_before_proof_denied(self):
        with self.assertRaises(PermissionError):authorize(dict(depth=6,role='MODEL_DEV'),lambda:False)
    def test_DEV_after_proof(self):authorize(dict(depth=6,role='MODEL_DEV'),lambda:True)
    def test_CAL_without_proof(self):authorize(dict(depth=6,role='PROXY_CAL'),lambda:False)
    def test_missing_proof(self):self.assertFalse(ready(SCRATCH/'absent','fake',['0','1','2']))
    def test_three_distinct_proof(self):
        p=SCRATCH/'valid';proof_fixture(p);self.assertTrue(ready(p,'fake',['0','1','2']))
    def test_foreign_contract(self):
        p=SCRATCH/'foreign';proof_fixture(p)
        with self.assertRaises(ValueError):ready(p,'other',['0','1','2'])
    def test_cut_bytes_tamper(self):
        p=SCRATCH/'tamper';proof_fixture(p);(p/'proxy_cuts.json').write_text('[]',encoding='utf-8')
        with self.assertRaises(ValueError):ready(p,'fake',['0','1','2'])

if __name__=='__main__':unittest.main()
