import copy,json,math,tempfile,unittest
from pathlib import Path
from contextlib import contextmanager
import numpy as np
from src.diagnostics.xgb_cal_transfer_v45 import methods as m,audit
from src.diagnostics.xgb_cal_transfer_v45.run import ScoreReader,sha,ROOT


def frame(n=10):
    s=np.linspace(0,.9,n,dtype=np.float64)
    return dict(file_id=np.zeros(n,np.int64),row_index=np.arange(n),classes=np.zeros(n,np.int64),devices=np.zeros(n,np.int64),
        group_id=np.arange(n),blocks=np.arange(n)%5,scores=s,closed_set=np.where(s>.5,1,0).astype(np.int64),
        candidate_class=np.ones(n,np.int64),candidate_score=s.copy(),class_margin=s.copy())


@contextmanager
def local_temp():
    base=Path(__file__).resolve().parent;t=tempfile.TemporaryDirectory(dir=base)
    try:yield Path(t.name)
    finally:assert Path(t.name).resolve().is_relative_to(base);t.cleanup()


class Tests(unittest.TestCase):
    def test_valid_score_schema(self):m.validate(frame(),'CAL')
    def test_unknown_role_denied(self):self.assertRaises(PermissionError,m.validate,frame(),'FIT')
    def test_attack_in_CAL_denied(self):
        f=frame();f['classes'][0]=1;self.assertRaises(PermissionError,m.validate,f,'CAL')
    def test_missing_block_denied(self):
        f=frame();f['blocks'][:]=0;self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_nonfinite_score_denied(self):
        f=frame();f['scores'][0]=np.nan;self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_score_range_denied(self):
        f=frame();f['scores'][0]=1.1;self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_float32_stored_score_denied(self):
        f=frame();f['scores']=f['scores'].astype(np.float32);self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_closed_head_relation_denied(self):
        f=frame();f['closed_set'][-1]=0;self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_float64_subtraction_tie_tolerated(self):
        f=frame();f['scores'][0]=1.-1/3;f['candidate_score'][0]=1/3;f['class_margin'][0]=0;f['closed_set'][0]=0;m.validate(f,'CAL')
    def test_duplicate_raw_row_denied(self):
        f=frame();f['row_index'][0]=1;self.assertRaises(ValueError,m.validate,f,'CAL')
    def test_misaligned_pair_denied(self):
        a=frame();b=frame();b['row_index']=b['row_index'][::-1];self.assertRaises(ValueError,m.paired,a,b)
    def test_linear_quantiles_independent(self):audit.equal(m.quantiles([0.,.1,.8,1.]),audit.qref([0.,.1,.8,1.]))
    def test_empty_quantiles_are_null(self):self.assertTrue(all(v is None for v in m.quantiles([]).values()))
    def test_alert_equality(self):
        f=frame();cut=float(f['scores'][4]);self.assertEqual(m.describe(f,cut)['FP'],6)
    def test_empty_FP_profile(self):
        f=frame();r=m.describe(f,1.);self.assertEqual(r['FP'],0);self.assertIsNone(r['FP_margin_quantiles']['q50']);audit.equal(r,audit.describe_ref(f,1.))
    def test_CDF_ties_include_all_equals(self):
        cal=frame(5);cal['scores']=np.array([.1,.2,.2,.2,.3]);held=frame(5);held['scores']=np.array([.2,.2,.4,.4,.4])
        r=m.tail_support(cal,held,.2);self.assertEqual(r['FP_above_CAL_max'],3);self.assertEqual(r['CAL_at_least_FP_score_max'],4);audit.equal(r,audit.tail_ref(cal,held,.2))
    def test_pattern_weighting_and_cross_source_dedup(self):
        a=frame();b=copy.deepcopy(a);b['file_id'][:]=1;b['devices'][:]=1
        pool=m.concatenate([a,b]);self.assertEqual(len(pool['scores']),20);self.assertEqual(len(m.collapse(pool)['scores']),10)
    def test_same_group_different_scores_denied(self):
        f=frame();f['group_id'][0]=f['group_id'][1];self.assertRaises(ValueError,m.collapse,f)
    def test_all_transitions_scalar_audit(self):
        a=frame(10);b=frame(10);a['classes'][4:8]=1;b['classes'][4:8]=1
        a['scores'][:8]=[.9,.1,.9,.1,.1,.9,.1,.9];b['scores'][:8]=[.8,.8,.2,.2,.2,.2,.8,.8]
        r=m.transitions(a,b,.5,.5);self.assertEqual(len(set(r[:8])),8)
        self.assertEqual(list(r),[audit.state_ref(y,s,t,.5,.5) for y,s,t in zip(a['classes'],a['scores'],b['scores'])])
    def cal(self,n=5000):
        fs={d:frame(n) for d in ['a','b','c','d']}
        for i,f in enumerate(fs.values()):f['file_id'][:]=i
        return fs
    def test_CAL_order_statistic_nextafter_and_tied_drivers(self):
        fs=self.cal();sample=fs['a'];bounds=[]
        for b in range(5):
            s=sample['scores'][sample['blocks']==b];bounds.append(math.nextafter(sorted(s,reverse=True)[len(s)//100],math.inf))
        cut=max(bounds);rows,drivers=m.calibration(fs,cut);self.assertEqual(len(drivers),4);audit.calibration_ref(fs,cut,rows)
    def test_CAL_support_cannot_be_relaxed(self):self.assertRaises(ValueError,m.calibration,self.cal(4995),.5)
    def test_local_and_official_FP_counts_are_distinct(self):
        fs=self.cal();bounds=[]
        for key in ('scores','candidate_score','class_margin'):fs['a'][key]*=.1
        fs['a']['closed_set'][:]=0
        for f in fs.values():
            for block in range(5):
                s=f['scores'][f['blocks']==block];bounds.append(math.nextafter(sorted(s,reverse=True)[len(s)//100],math.inf))
        rows,_=m.calibration(fs,max(bounds));self.assertTrue(any(r['FP_at_block_cut']!=r['FP_at_official_cut'] for r in rows));audit.calibration_ref(fs,max(bounds),rows)
    def test_wrong_official_CAL_cut_denied(self):self.assertRaises(ValueError,m.calibration,self.cal(),.5)
    def test_scalar_audit_detects_changed_profile(self):
        f=frame();r=m.describe(f,.5);r['FP']+=1;self.assertRaises(ValueError,audit.equal,r,audit.describe_ref(f,.5))
    def test_reader_role_and_SHA_before_array(self):
        with local_temp() as d:
            p=d/'scores.npz';np.savez_compressed(p,**frame());entry=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),fold_id='synthetic',arm='xgb',role='CAL',device='synthetic')
            info={k:entry[k] for k in ('fold_id','arm','role','device')};info['rows']=10;(d/'identity.json').write_text(json.dumps(info),encoding='utf-8')
            reader=ScoreReader([entry]);self.assertEqual(len(reader.load(entry)['scores']),10)
            foreign=dict(entry,role='FIT');self.assertRaises(PermissionError,reader.load,foreign)
            p.write_bytes(b'tampered');self.assertRaises(ValueError,reader.load,entry)
    def test_reader_wrong_identity_role_refused(self):
        with local_temp() as d:
            p=d/'scores.npz';np.savez_compressed(p,**frame());entry=dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),fold_id='synthetic',arm='xgb',role='CAL',device='synthetic')
            info=dict(entry,role='EVAL',rows=10);(d/'identity.json').write_text(json.dumps(info),encoding='utf-8');self.assertRaises(PermissionError,ScoreReader([entry]).load,entry)


if __name__=='__main__':unittest.main()
