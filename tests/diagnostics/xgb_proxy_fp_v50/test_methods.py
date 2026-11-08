from pathlib import Path
import json,unittest
import numpy as np
from src.diagnostics.xgb_proxy_fp_v50 import methods as m,audit as a
from src.diagnostics.xgb_proxy_fp_v50.run import Reader,sha

ROOT=Path(__file__).resolve().parents[3];SCRATCH=ROOT/'results/xgb_proxy_fp_v50/synthetic_tests'

def frame(scores=(.1,.31,.6,.2,.91,.7,.11,.4),labels=None):
    scores=np.array(scores,dtype=np.float64);n=len(scores)
    if labels is None:labels=np.zeros(n,np.uint8)
    candidate=.7*scores;closed=np.where(candidate>1-scores,1,0).astype(np.uint8)
    return dict(file_id=np.zeros(n,np.int32),row_index=np.arange(n,dtype=np.int64),classes=np.array(labels,dtype=np.uint8),
        devices=np.arange(n,dtype=np.int32)%2,group_id=np.arange(n,dtype=np.int64),blocks=np.arange(n,dtype=np.int32)%3,
        scores=scores,closed_set=closed,candidate_class=np.ones(n,np.uint8),candidate_score=candidate,class_margin=candidate/2)

class DiagnosticTests(unittest.TestCase):
    def test_normal_schema(self):m.validate(frame(),'PROXY_CAL')
    def test_denies_official_roles(self):
        for role in ('CAL','EVAL','FIT','INNER_FIT'):
            with self.assertRaises(PermissionError):m.validate(frame(),role)
    def test_CAL_attack_denied(self):
        with self.assertRaises(PermissionError):m.validate(frame(labels=[0,0,0,0,1,1,1,1]),'PROXY_CAL')
    def test_unaligned_denied(self):
        f=frame();f['blocks']=f['blocks'][:-1]
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_nan_denied(self):
        f=frame();f['scores'][0]=np.nan
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_duplicate_raw_denied(self):
        f=frame();f['row_index'][1]=0
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_float32_score_denied(self):
        f=frame();f['scores']=f['scores'].astype(np.float32)
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_head_relation_denied(self):
        f=frame();f['closed_set'][0]=1
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_mixed_attack_labels_kept(self):
        f=frame([.9,.9],[4,5]);f['group_id'][:]=7;m.validate(f,'MODEL_DEV');self.assertEqual(f['classes'].tolist(),[4,5])
    def test_binary_mixed_denied(self):
        f=frame([.9,.9],[0,5]);f['group_id'][:]=7
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_group_score_mismatch_denied(self):
        f=frame();f['group_id'][1]=f['group_id'][0]
        with self.assertRaises(ValueError):m.validate(f,'MODEL_DEV')
    def test_profile_scalar_and_duplicate_mass(self):
        f=frame([.9,.9,.2,.8]);f['group_id'][1]=0;r=m.profile(f,.5);a.equal(r,a.profile_ref(f,.5));self.assertEqual((r['FP'],r['FP_groups'],r['repeated_FP_rows']),(3,2,1))
    def test_empty_profile_is_null_rate(self):
        f=m.subset(frame(),np.zeros(8,bool));r=m.profile(f,.5);a.equal(r,a.profile_ref(f,.5));self.assertIsNone(r['FPR']);self.assertIsNone(r['pattern_FPR'])
    def test_closed_benign_can_alert(self):
        f=frame([.2]);r=m.profile(f,.1);self.assertEqual(r['FP_closed_heads'],{'benign':1})
    def test_margin_bins_scalar(self):
        f=frame([.1,.11,.2,.21,.8]);r=m.profile(f,.1);a.equal(r,a.profile_ref(f,.1));self.assertEqual(sum(r[k] for k in ('FP_margin_0_to_001','FP_margin_001_to_01','FP_margin_gt_01')),5)
    def test_quantile_linear_not_nearest(self):
        self.assertAlmostEqual(m.quantiles([0,1])['q99'],.99);a.equal(m.quantiles([0,1]),__import__('src.diagnostics.xgb_cal_transfer_v45.audit',fromlist=['qref']).qref([0,1]))
    def test_tail_strict_max_and_ties(self):
        c=frame([.1,.2,.2]);d=frame([.2,.3]);r=m.tail_support(c,d,.15);a.equal(r,a.tail_ref(c,d,.15));self.assertEqual(r['FP_above_CAL_max'],1)
    def test_no_FP_tail_null(self):
        c=frame([.1,.2]);d=frame([.01]);r=m.tail_support(c,d,.9);a.equal(r,a.tail_ref(c,d,.9));self.assertIsNone(r['CAL_at_least_FP_score_min'])
    def test_calibration_budget_ties(self):
        f=frame(np.r_[np.zeros(990),np.ones(10)]);cut=float(np.nextafter(0.,np.inf));r=m.calibrate(f,cut);a.equal(r,a.calibration_ref(f,cut));self.assertEqual(r['FP'],10)
    def test_cut_changed_denied(self):
        with self.assertRaises(ValueError):m.calibrate(frame(np.linspace(0,1,500)),.5)
    def test_nextafter_above_one(self):
        f=frame(np.ones(500));cut=float(np.nextafter(1.,np.inf));self.assertEqual(m.calibrate(f,cut)['FP'],0)
    def test_all_paired_transitions(self):
        labels=[0]*4+[4]*4;x=frame([.8,.8,.1,.1,.1,.1,.8,.8],labels);y=frame([.8,.1,.8,.1,.1,.8,.1,.8],labels)
        r=m.cases(x,y,.5,.5);a.equal(r,a.cases_ref(x,y,.5,.5));self.assertEqual(len(r),6)
    def test_metadata_pair_mismatch_denied(self):
        x=frame();y=frame();y['row_index'][0]=99
        with self.assertRaises(ValueError):m.cases(x,y,.5,.5)
    def test_closed_errors_preserve_mixed_labels(self):
        f=frame([.9,.9],[4,5]);f['group_id'][:]=7;a.equal(m.closed_pairs(f),a.closed_pairs_ref(f,m.CLASSES));self.assertEqual(sum(x['rows'] for x in m.closed_pairs(f)),2)
    def test_no_input_mutation(self):
        f=frame();copy={k:v.copy() for k,v in f.items()};m.profile(f,.1);m.tail_support(f,f,.1)
        for k in f:np.testing.assert_array_equal(f[k],copy[k])

class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SCRATCH.mkdir(parents=True,exist_ok=True);cls.p=SCRATCH/'scores.npz';np.savez_compressed(cls.p,**frame())
        (SCRATCH/'identity.json').write_text(json.dumps(dict(fold_id='fake',depth=3,local_role='PROXY_CAL',rows=8)),encoding='utf-8')
        cls.e=dict(path=cls.p.relative_to(ROOT).as_posix(),sha256=sha(cls.p),fold_id='fake',depth=3,role='PROXY_CAL')
    def test_reader_allowed_readonly(self):
        r=Reader(ROOT,[self.e]);f=r.load(self.e);self.assertEqual(len(r.events),1);self.assertFalse(f['scores'].flags.writeable)
    def test_reader_SHA_mismatch_denied(self):
        e=dict(self.e,sha256='0'*64)
        with self.assertRaises(ValueError):Reader(ROOT,[e]).load(e)
    def test_reader_role_denied_before_open(self):
        e=dict(self.e,role='EVAL')
        with self.assertRaises(PermissionError):Reader(ROOT,[e]).load(e)
    def test_reader_undeclared_path_denied(self):
        with self.assertRaises(PermissionError):Reader(ROOT,[self.e]).load(dict(self.e,path='other.npz'))
    def test_reader_identity_mismatch(self):
        e=dict(self.e,depth=6)
        with self.assertRaises(PermissionError):Reader(ROOT,[e]).load(e)

if __name__=='__main__':unittest.main()
