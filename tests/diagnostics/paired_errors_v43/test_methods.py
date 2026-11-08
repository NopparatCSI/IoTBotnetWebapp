import copy,tempfile,unittest
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from src.diagnostics.paired_errors_v43.methods import CLASSES,aligned,summarize,transitions,validate
from src.diagnostics.paired_errors_v43.audit import check
from src.diagnostics.paired_errors_v43.run import ScoreReader,sha


def frame():
    n=8
    return dict(file_id=np.zeros(n,dtype=int),row_index=np.arange(n),classes=np.array([0]*4+[5]*4),
        devices=np.zeros(n,dtype=int),group_id=np.arange(n),blocks=np.zeros(n,dtype=int),
        scores=np.array([.9,.1,.9,.1,.1,.9,.1,.9]),closed_set=np.zeros(n,dtype=int),candidate_class=np.ones(n,dtype=int))


@contextmanager
def local_temp():
    base=Path(__file__).resolve().parent
    t=tempfile.TemporaryDirectory(dir=base)
    try:yield t.name
    finally:
        assert Path(t.name).resolve().is_relative_to(base)
        t.cleanup()


class Tests(unittest.TestCase):
    def pair(self):
        a=frame();b=copy.deepcopy(a);b['scores']=np.array([.8,.8,.2,.2,.2,.2,.8,.8]);return a,b
    def test_all_eight_transitions(self):
        a,b=self.pair();self.assertEqual(list(transitions(a,b,.5,.5)),['persistent_FP','new_FP','resolved_FP','both_correct','persistent_FN','new_FN','recovered_FN','both_detected'])
    def test_equality_is_alert(self):
        a,b=self.pair();a['scores'][0]=b['scores'][0]=.5;self.assertEqual(transitions(a,b,.5,.5)[0],'persistent_FP')
    def test_own_cut_applied(self):
        a,b=self.pair();self.assertEqual(transitions(a,b,.95,.95)[0],'both_correct')
    def test_reordered_rows_refused(self):
        a,b=self.pair();b['row_index']=b['row_index'][::-1];self.assertRaises(ValueError,aligned,a,b)
    def test_group_mismatch_refused(self):
        a,b=self.pair();b['group_id'][0]=99;self.assertRaises(ValueError,aligned,a,b)
    def test_block_mismatch_refused(self):
        a,b=self.pair();b['blocks'][0]=1;self.assertRaises(ValueError,aligned,a,b)
    def test_duplicate_row_refused(self):
        a=frame();a['row_index'][0]=1;self.assertRaises(ValueError,validate,a)
    def test_nonfinite_score_refused(self):
        a=frame();a['scores'][0]=np.nan;self.assertRaises(ValueError,validate,a)
    def test_score_range_refused(self):
        a=frame();a['scores'][0]=1.1;self.assertRaises(ValueError,validate,a)
    def test_wrong_shape_refused(self):
        a=frame();a['scores']=a['scores'][:,None];self.assertRaises(ValueError,validate,a)
    def test_bad_class_refused(self):
        a=frame();a['classes'][0]=11;self.assertRaises(ValueError,validate,a)
    def test_benign_candidate_refused(self):
        a=frame();a['candidate_class'][0]=0;self.assertRaises(ValueError,validate,a)
    def test_float_metadata_refused(self):
        a=frame();a['group_id']=a['group_id'].astype(float);self.assertRaises(ValueError,validate,a)
    def test_invalid_cut_refused(self):
        a,b=self.pair();self.assertRaises(ValueError,transitions,a,b,float('nan'),.5)
    def test_scalar_reference(self):
        a,b=self.pair();ts,rows=summarize(a,b,.5,.5);self.assertTrue(check(a,b,.5,.5,ts,rows,CLASSES)['all_transitions_groups_heads_margins_verified'])
    def test_corrupted_summary_refused(self):
        a,b=self.pair();ts,rows=summarize(a,b,.5,.5);rows[0]['rows']+=1;self.assertRaises(AssertionError,check,a,b,.5,.5,ts,rows,CLASSES)
    def test_repeated_pattern_rows_not_unique_patterns(self):
        a=frame();a['group_id'][:2]=0;a['scores'][:2]=.8;b=copy.deepcopy(a)
        ts,rows=summarize(a,b,.5,.5);r=next(x for x in rows if x['transition']=='persistent_FP')
        self.assertEqual((r['rows'],r['patterns']),(3,2));check(a,b,.5,.5,ts,rows,CLASSES)
    def test_reader_denies_unbound_and_CAL(self):
        r=ScoreReader({});self.assertRaises(PermissionError,r.load,Path('raw.npy'));self.assertRaises(PermissionError,r.load,Path('scores.npz'),'CAL')
    def test_reader_checks_SHA_before_open(self):
        with local_temp() as d:
            p=Path(d)/'scores.npz';p.write_bytes(b'not numpy');r=ScoreReader({str(p):'0'*64});self.assertRaises(ValueError,r.load,p)
    def test_reader_synthetic_bundle(self):
        with local_temp() as d:
            p=Path(d)/'scores.npz';np.savez_compressed(p,**frame());r=ScoreReader({str(p):sha(p)})
            self.assertEqual(len(r.load(p)['classes']),8);self.assertEqual(len(r.events),1)


if __name__=='__main__':unittest.main()
