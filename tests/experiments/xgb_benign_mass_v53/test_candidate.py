from pathlib import Path
import importlib.util,unittest
import numpy as np
from src.experiments.xgb_benign_mass_v53 import methods as m
from src.experiments.xgb_benign_mass_v53.workflow import execute,ready
from src.experiments.xgb_depth_proxy_v48.common import load,put,sha,arrsha,check_seal
ROOT=Path(__file__).resolve().parents[3];SCRATCH=ROOT/'results/xgb_benign_mass_v53/synthetic_tests'
class WeightTests(unittest.TestCase):
    def test_only_benign_changes(self):
        y=np.array([0,1,4,5,10],np.uint8);w=np.array([1.,2.,3.,4.,5.]);r=m.weights(y,w);np.testing.assert_array_equal(r,[10,2,3,4,5])
    def test_canonical_roundtrip(self):
        y=np.array([0,1]);w=np.array([.3,.4],np.float32).astype(np.float64);r=m.weights(y,w);np.testing.assert_array_equal(r,r.astype(np.float32).astype(np.float64));self.assertEqual(r[1],w[1])
    def test_input_not_mutated(self):
        w=np.ones(3);m.weights(np.array([0,1,2]),w);np.testing.assert_array_equal(w,np.ones(3))
    def test_not_recompute_class_weights(self):
        y=np.array([0,0,0,1]);w=np.array([2.,2.,2.,3.]);np.testing.assert_array_equal(m.weights(y,w),[20,20,20,3])
    def test_negative_invalid(self):
        with self.assertRaises(ValueError):m.weights(np.array([0,1]),np.array([1.,-1.]))
    def test_nan_invalid(self):
        with self.assertRaises(ValueError):m.weights(np.array([0,1]),np.array([1.,np.nan]))
    def test_float32base_invalid(self):
        with self.assertRaises(ValueError):m.weights(np.array([0,1]),np.ones(2,np.float32))
    def test_noncanonical_invalid(self):
        with self.assertRaises(ValueError):m.weights(np.array([0,1]),np.array([.1,.2]))
    def test_missing_proof(self):self.assertFalse(ready(SCRATCH/'absent','fake',['0','1','2']))
    def test_real_without_permission_denied(self):
        with self.assertRaises(PermissionError):execute(SCRATCH,dict(mode='real',rounds=300,real_training_allowed=False),{},SCRATCH/'denied')

class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=ROOT/'tests/experiments/xgb_depth_proxy_v48/fixture.py';spec=importlib.util.spec_from_file_location('fake48fixture',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        cls.root=SCRATCH/'fixture';cls.contract=module.create(cls.root);parts=load(cls.root/'partitions.npz');f=load(cls.root/'rows.npz');at=parts['MODEL_DEV_indices'];frame={k:v[at] for k,v in f.items()};n=len(at)
        np.savez_compressed(cls.root/'baseline_scores.npz',**frame,scores=np.full(n,.9),closed_set=np.zeros(n,np.uint8),candidate_class=np.ones(n,np.uint8))
        baseline={fold['fold_id']:dict(path='baseline_scores.npz',cut=.95) for fold in cls.contract['folds']};cls.out=SCRATCH/'end_to_end';cls.decision=execute(cls.root,cls.contract,baseline,cls.out)
    def test_three_models_depth6(self):
        self.assertEqual(len(list((self.out/'models').glob('*/model.ubj'))),3)
        for p in (self.out/'models').glob('*/FIT_reference.json'):
            import json
            r=json.loads(p.read_text(encoding='utf-8'));self.assertEqual(r['depth'],6);self.assertEqual(r['rounds'],3);self.assertEqual(r['benign_multiplier'],10)
    def test_all_cuts_before_DEV(self):
        import json
        r=json.loads((self.out/'input_access.json').read_text(encoding='utf-8'));self.assertTrue(r['all_three_cuts_before_MODEL_DEV']);self.assertTrue(all(e['MODEL_DEV_cutproof'] for e in r['local_events'] if e['local_role']=='MODEL_DEV'))
    def test_weights_exact_from_original_subset(self):
        parts=load(self.root/'partitions.npz');f=load(self.root/'rows.npz');at=parts['INNER_FIT_indices'];base=np.load(self.root/'full_weights.npy',allow_pickle=False);expected=m.weights(f['classes'][at],base[at])
        for p in (self.out/'models').glob('*/candidate_weights.npy'):np.testing.assert_array_equal(np.load(p,allow_pickle=False),expected)
    def test_scores_frozen_and_metrics_saved(self):check_seal(self.out);self.assertTrue((self.out/'MODEL_DEV_scores_frozen.json').exists());self.assertEqual(len(list((self.out/'scores').glob('*/*/scores.npz'))),6)
    def test_no_promotion(self):self.assertFalse(self.decision['production_ready']);self.assertFalse(self.decision['official_cut_changed']);self.assertEqual(self.decision['both_arms_model_depth'],6)
    def test_tamper_proof_rejected(self):
        import shutil
        dst=SCRATCH/'tampered';shutil.copytree(self.out,dst);(dst/'candidate_cuts.json').write_text('[]',encoding='utf-8')
        with self.assertRaises(ValueError):ready(dst,load_contract_digest(dst),[f['fold_id'] for f in self.contract['folds']])
def load_contract_digest(p):
    import json
    return json.loads((p/'run_contract.json').read_text(encoding='utf-8'))['sha256']
if __name__=='__main__':unittest.main()
