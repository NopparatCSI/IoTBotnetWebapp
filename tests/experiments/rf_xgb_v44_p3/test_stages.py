import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src.experiments.rf_xgb_v44_p3 import run as w


class Tests(unittest.TestCase):
    def setUp(self):
        self.base=Path(__file__).resolve().parent;self.tmp=tempfile.TemporaryDirectory(dir=self.base)
        self.folder=Path(self.tmp.name);self.patcher=patch.object(w,'OUT',self.folder);self.patcher.start()
        self.lock=dict(sha256='lock',folds=[dict(fold_id='inner_'+str(i).zfill(2)) for i in range(3)])
    def tearDown(self):
        self.patcher.stop();assert self.folder.resolve().is_relative_to(self.base);self.tmp.cleanup()
    def proof(self,rows=None,**overrides):
        if rows is None:rows=[dict(fold_id=f['fold_id'],arm=a,threshold=.5,constraints=[{}]*20) for f in self.lock['folds'] for a in w.ARMS]
        w.put(self.folder/'cutoffs.json',rows);w.save_record(self.folder/'all_models_CAL_scores_frozen.json',dict(new_models=6,new_CAL_scores=24))
        x=dict(execution_lock_digest='lock',cuts=6,CAL_only=True,before_any_EVAL_access=True,
            cutoffs_sha256=w.sha(self.folder/'cutoffs.json'),models_CAL_freeze_sha256=w.sha(self.folder/'all_models_CAL_scores_frozen.json'));x.update(overrides)
        w.save_record(self.folder/'all_cutoffs_frozen.json',x)
    def test_no_proof_means_no_EVAL(self):self.assertFalse(w.cuts_ready(self.lock))
    def test_complete_six_cuts_accepted(self):self.proof();self.assertTrue(w.cuts_ready(self.lock))
    def test_three_cut_marker_refused(self):self.proof(cuts=3);self.assertRaises(ValueError,w.cuts_ready,self.lock)
    def test_three_cut_contents_refused(self):
        self.proof([dict(fold_id=f['fold_id'],arm='xgb',threshold=.5,constraints=[{}]*20) for f in self.lock['folds']]);self.assertRaises(ValueError,w.cuts_ready,self.lock)
    def test_wrong_lock_refused(self):self.proof(execution_lock_digest='foreign');self.assertRaises(ValueError,w.cuts_ready,self.lock)
    def test_EVAL_derived_cut_refused(self):self.proof(CAL_only=False);self.assertRaises(ValueError,w.cuts_ready,self.lock)
    def test_no_before_EVAL_declaration_refused(self):self.proof(before_any_EVAL_access=False);self.assertRaises(ValueError,w.cuts_ready,self.lock)
    def test_tampered_cut_bytes_refused(self):
        self.proof();(self.folder/'cutoffs.json').write_text('[]',encoding='utf-8');self.assertRaises(AssertionError,w.cuts_ready,self.lock)
    def test_sealed_output_byte_change_refused(self):
        (self.folder/'score.txt').write_text('original',encoding='utf-8');w.freeze(self.folder,self.lock)
        (self.folder/'score.txt').write_text('changed',encoding='utf-8');self.assertRaises(AssertionError,w.check_freeze,self.folder,self.lock)
    def test_comparisons_include_all_historical_controls(self):self.assertEqual(set(w.COMPARISONS),{'same_weights','historical36','anchor','practical'})


if __name__=='__main__':unittest.main()
