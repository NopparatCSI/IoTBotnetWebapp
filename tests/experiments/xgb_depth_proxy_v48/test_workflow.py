from pathlib import Path
import json,unittest
import numpy as np
from fixture import create
from src.experiments.xgb_depth_proxy_v48.common import put,record,read,digest,sha,seal,check_seal,load
from src.experiments.xgb_depth_proxy_v48.reader import calibrate
from src.experiments.xgb_depth_proxy_v48.workflow import cuts_ready,execute
from src.experiments.xgb_depth_proxy_v48.metrics import assess
from src.experiments.xgb_depth_proxy_v48.audit import compare,decision_ref

ROOT=Path(__file__).resolve().parents[3];SCRATCH=ROOT/'results/xgb_depth_proxy_v48/synthetic_tests/current'


def proof_fixture(out):
    out.mkdir(parents=True,exist_ok=False);cuts=[];units=[]
    for i in range(3):
        for depth in (3,6):
            fold='inner_'+str(i).zfill(2);model=out/'models'/fold/str(depth);cal=out/'scores'/fold/str(depth)/'PROXY_CAL';model.mkdir(parents=True);cal.mkdir(parents=True)
            (model/'model.ubj').write_bytes(b'SYNTHETIC_SEAL_FIXTURE_NOT_A_MODEL')
            put(model/'FIT_reference.json',dict(fold_id=fold,depth=depth,local_role='INNER_FIT',fresh_inner_model=True));seal(model)
            f=dict(classes=np.zeros(500,np.uint8),scores=np.full(500,.25));np.savez_compressed(cal/'scores.npz',**f)
            put(cal/'identity.json',dict(fold_id=fold,depth=depth,local_role='PROXY_CAL',model_sha256=sha(model/'model.ubj')));seal(cal)
            cut,r=calibrate(f,f['scores'],'PROXY_CAL');cuts.append(dict(fold_id=fold,depth=depth,local_role='PROXY_CAL',threshold=cut,threshold_hex=cut.hex(),calibration=r))
            units.append(dict(fold_id=fold,depth=depth,model_dir=model.relative_to(out).as_posix(),CAL_dir=cal.relative_to(out).as_posix()))
    record(out/'models_CAL_frozen.json',dict(contract_digest='testdigest',units=units,new_inner_models=6))
    put(out/'proxy_cutoffs.json',cuts);record(out/'all_proxy_cuts_frozen.json',dict(contract_digest='testdigest',source_FIT_proxy_only=True,before_MODEL_DEV_features=True,
        cutoffs_sha256=sha(out/'proxy_cutoffs.json'),models_CAL_sha256=sha(out/'models_CAL_frozen.json')))


def rewrite_proof(out,**updates):
    p=out/'all_proxy_cuts_frozen.json';r=read(p);r.pop('sha256');r.update(updates);r['sha256']=digest(r);p.write_text(json.dumps(r),encoding='utf-8')


class CutProofTests(unittest.TestCase):
    def setUp(self):self.out=SCRATCH/'proofs'/self._testMethodName;self.ids=['inner_00','inner_01','inner_02']
    def test_missing_proof_false(self):self.assertFalse(cuts_ready(self.out,'testdigest',self.ids))
    def test_six_distinct_cuts_model_CAL_seals_verified(self):proof_fixture(self.out);self.assertTrue(cuts_ready(self.out,'testdigest',self.ids))
    def test_wrong_contract_refused(self):proof_fixture(self.out);self.assertRaises(ValueError,cuts_ready,self.out,'foreign',self.ids)
    def test_non_source_CAL_refused(self):proof_fixture(self.out);rewrite_proof(self.out,source_FIT_proxy_only=False);self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_no_before_DEV_declaration_refused(self):proof_fixture(self.out);rewrite_proof(self.out,before_MODEL_DEV_features=False);self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_five_cuts_refused_even_with_resigned_metadata(self):
        proof_fixture(self.out);p=self.out/'proxy_cutoffs.json';cuts=read(p);cuts.pop();p.write_text(json.dumps(cuts),encoding='utf-8');rewrite_proof(self.out,cutoffs_sha256=sha(p));self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_duplicate_fold_depth_refused(self):
        proof_fixture(self.out);p=self.out/'proxy_cutoffs.json';cuts=read(p);cuts[-1]=cuts[0];p.write_text(json.dumps(cuts),encoding='utf-8');rewrite_proof(self.out,cutoffs_sha256=sha(p));self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_tampered_scores_refused(self):proof_fixture(self.out);(self.out/'scores/inner_00/3/PROXY_CAL/scores.npz').write_bytes(b'tampered');self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_cut_not_equal_CAL_boundary_refused(self):
        proof_fixture(self.out);p=self.out/'proxy_cutoffs.json';cuts=read(p);cuts[0]['threshold']=.5;cuts[0]['threshold_hex']=float(.5).hex();p.write_text(json.dumps(cuts),encoding='utf-8');rewrite_proof(self.out,cutoffs_sha256=sha(p));self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_borrowed_fullFIT_model_refused(self):
        proof_fixture(self.out);folder=self.out/'models/inner_00/3';p=folder/'FIT_reference.json';r=read(p);r['fresh_inner_model']=False;p.write_text(json.dumps(r),encoding='utf-8')
        sealpath=folder/'completion.json';sealpath.rename(folder/'old_completion.json');seal(folder);self.assertRaises(ValueError,cuts_ready,self.out,'testdigest',self.ids)
    def test_output_path_escape_refused(self):
        proof_fixture(self.out);p=self.out/'models_CAL_frozen.json';r=read(p);r.pop('sha256');r['units'][0]['model_dir']='../elsewhere';r['sha256']=digest(r);p.write_text(json.dumps(r),encoding='utf-8');rewrite_proof(self.out,models_CAL_sha256=sha(p));self.assertRaises(PermissionError,cuts_ready,self.out,'testdigest',self.ids)
    def test_real_mode_not_authorized_in_tests(self):self.assertRaises(PermissionError,execute,SCRATCH,dict(mode='real',real_training_allowed=False),self.out)


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=SCRATCH/'end_to_end_fixture';cls.contract=create(cls.root);cls.out=SCRATCH/'end_to_end_result';cls.decision=execute(cls.root,cls.contract,cls.out)
    def test_common_pipeline_has_six_fresh_native_models(self):
        self.assertEqual(len(list((self.out/'models').glob('*/*/model.ubj'))),6);check_seal(self.out)
        for p in (self.out/'models').glob('*/*/FIT_reference.json'):
            r=read(p);self.assertTrue(r['fresh_inner_model']);self.assertEqual(r['rounds'],3);self.assertEqual(r['mode'],'synthetic')
    def test_six_proxy_cuts_before_any_DEV_features(self):
        self.assertTrue(cuts_ready(self.out,read(self.out/'run_contract.json')['sha256'],[r['fold_id'] for r in self.contract['folds']]))
        log=read(self.out/'input_access.json');dev=[r for r in log['local_events'] if r['local_role']=='MODEL_DEV'];self.assertEqual(len(dev),3);self.assertTrue(all(r['MODEL_DEV_cutproof'] for r in dev));self.assertFalse(log['official_CAL_EVAL_opened'])
    def test_mixedmetrics_preserve_row_truth(self):
        for r in read(self.out/'proxy_metrics.json'):
            m=r['metrics'];self.assertEqual(m['mixed_input_groups'],2);self.assertEqual(m['type_error_rows_lower_bound'],2);self.assertEqual(m['row_detection']['per_class']['gafgyt_udp']['support'],20)
    def test_decision_scalar_matches_and_never_promotes(self):
        rr=read(self.out/'proxy_metrics.json');compare(self.decision,decision_ref(rr));self.assertFalse(self.decision['new_method_promoted']);self.assertFalse(self.decision['actual_full_refit_started'])
    def test_reexecution_preserves_existing_output(self):self.assertRaises(FileExistsError,execute,self.root,self.contract,self.out)


if __name__=='__main__':unittest.main()
