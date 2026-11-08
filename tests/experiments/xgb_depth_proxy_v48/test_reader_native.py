import copy,unittest
from pathlib import Path
import numpy as np
from fixture import create
from src.experiments.xgb_depth_proxy_v48.common import read,put,sha,load,arrsha
from src.experiments.xgb_depth_proxy_v48.reader import PilotReader,calibrate
from src.experiments.xgb_depth_proxy_v48.learner import fit_model,predict,save_roundtrip,parameters
from src.experiments.xgb_depth_proxy_v48.audit import calibration_ref

ROOT=Path(__file__).resolve().parents[3];SCRATCH=ROOT/'results/xgb_depth_proxy_v48/synthetic_tests/current'


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.root=SCRATCH/'reader_fixture';cls.contract=create(cls.root)
    def setUp(self):self.c=copy.deepcopy(self.contract)
    def reader(self,ready=False):return PilotReader(self.root,self.c,lambda:ready)
    def modified_parts(self,mutator):
        data=load(self.root/'partitions.npz');mutator(data);p=self.root/(self._testMethodName+'.npz');np.savez_compressed(p,**data)
        for s in self.c['samples']:s['partition_path']=p.name;s['partition_sha256']=sha(p)
    def altered_manifest(self,change):
        m=read(self.root/'manifest.json');change(m);p=self.root/(self._testMethodName+'.json');put(p,m);self.c['dataset_manifest_path']=p.name;self.c['dataset_manifest_sha256']=sha(p)
    def test_INNER_FIT_reads_validated_rows_and_exact_fullweight_subset(self):
        r=self.reader();f,x,w=r.get('inner_00','INNER_FIT');parts=load(self.root/'partitions.npz');full=np.load(self.root/'full_weights.npy',allow_pickle=False)
        np.testing.assert_array_equal(w,full[parts['INNER_FIT_indices']]);self.assertEqual(len(x),2200);self.assertTrue(all(e['global_roles_verified']==[0] for e in r._backend.events if e['action']=='FIT_feature_rows_read'))
        recalculated=(len(w)/(11*np.bincount(f['classes'],minlength=11)))[f['classes']].astype(np.float32).astype(float);self.assertFalse(np.array_equal(w,recalculated))
    def test_PROXY_CAL_normal_only(self):
        f,x,w=self.reader().get('inner_00','PROXY_CAL');self.assertTrue(np.all(f['classes']==0));self.assertEqual(len(x),500)
    def test_MODEL_DEV_denied_before_any_metadata_or_feature_read(self):
        r=self.reader();self.assertRaises(PermissionError,r.get,'inner_00','MODEL_DEV');self.assertEqual(r.events,[]);self.assertEqual(r._backend.events,[])
    def test_MODEL_DEV_allowed_after_proof(self):
        f,x,w=self.reader(True).get('inner_00','MODEL_DEV');self.assertEqual(set(f['classes']),set(range(11)))
    def test_official_CAL_denied(self):self.assertRaises(PermissionError,self.reader(True).get,'inner_00','CAL')
    def test_official_EVAL_denied(self):self.assertRaises(PermissionError,self.reader(True).get,'inner_00','EVAL')
    def test_unknown_fold_denied(self):self.assertRaises(PermissionError,self.reader().get,'held','INNER_FIT')
    def test_input_and_weights_read_only(self):
        f,x,w=self.reader().get('inner_00','INNER_FIT');self.assertFalse(x.flags.writeable);self.assertFalse(w.flags.writeable);self.assertFalse(f['classes'].flags.writeable)
    def test_metadata_SHA_changed_refused(self):
        self.c['samples'][0]['rows_sha256']='0'*64;self.assertRaises(ValueError,self.reader().get,'inner_00','INNER_FIT')
    def test_partition_SHA_changed_refused(self):
        self.c['samples'][0]['partition_sha256']='0'*64;self.assertRaises(ValueError,self.reader().get,'inner_00','INNER_FIT')
    def test_indices_permuted_refused(self):
        self.modified_parts(lambda d:d.update(INNER_FIT_indices=d['INNER_FIT_indices'][::-1]));self.assertRaises(ValueError,self.reader().get,'inner_00','INNER_FIT')
    def test_weight_recompute_or_tamper_refused(self):
        self.modified_parts(lambda d:d['INNER_FIT_weights'].__setitem__(0,d['INNER_FIT_weights'][0]*2));self.assertRaises(ValueError,self.reader().get,'inner_00','INNER_FIT')
    def test_wrong_source_refused_before_features(self):
        self.c['folds'][0]['fit_devices']=['S0','S1','S2'];r=self.reader();self.assertRaises(PermissionError,r.get,'inner_00','INNER_FIT');self.assertFalse(any(e['action']=='FIT_feature_rows_read' for e in r._backend.events))
    def test_global_nonFIT_refused_before_feature_mapping(self):
        g=load(self.root/'groups/groups.npz');g['role'][0]=1;p=self.root/'not_FIT_groups.npz';np.savez_compressed(p,**g)
        def change(m):m['groups_path']=p.name;m['entries'][p.name]=dict(sha256=sha(p),kind='metadata_npz',allowed_keys=['role','hashes'])
        self.altered_manifest(change);r=self.reader();self.assertRaises(PermissionError,r.get,'inner_00','INNER_FIT');self.assertFalse(any(e['action']=='FIT_feature_rows_read' for e in r._backend.events))
    def test_feature_fingerprint_mismatch_refused(self):
        manifest=read(self.root/'manifest.json');r0=manifest['inventory'][0];values=np.load(self.root/r0['feature_path'],allow_pickle=False).copy();values[:,31]=999;p=self.root/'bad_values.npy';np.save(p,values)
        def change(m):m['inventory'][0]['feature_path']=p.name;m['entries'][p.name]=dict(sha256=sha(p),kind='FIT_row_scoped_feature_cache',allowed_keys=[])
        self.altered_manifest(change);self.assertRaises(ValueError,self.reader().get,'inner_00','INNER_FIT')
    def test_proxy_calibration_ties_and_scalar_reference(self):
        f=dict(classes=np.zeros(500,np.uint8));s=np.full(500,.8);s[:4]=.9;cut,r=calibrate(f,s,'PROXY_CAL');self.assertEqual(cut,np.nextafter(.8,np.inf));self.assertEqual(r['FP'],4);calibration_ref(s,cut,r)
    def test_cut_may_be_nextafter_one(self):
        f=dict(classes=np.zeros(500,np.uint8));cut,r=calibrate(f,np.ones(500),'PROXY_CAL');self.assertEqual(cut,np.nextafter(1.,np.inf));self.assertEqual(r['FP'],0)
    def test_small_proxyCAL_refused(self):self.assertRaises(ValueError,calibrate,dict(classes=np.zeros(499,np.uint8)),np.zeros(499),'PROXY_CAL')
    def test_attack_in_proxyCAL_refused(self):self.assertRaises(PermissionError,calibrate,dict(classes=np.ones(500,np.uint8)),np.zeros(500),'PROXY_CAL')
    def test_MODEL_DEV_may_not_calibrate(self):self.assertRaises(PermissionError,calibrate,dict(classes=np.zeros(500,np.uint8)),np.zeros(500),'MODEL_DEV')


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng=np.random.default_rng(44);cls.x=rng.normal(size=(220,115)).astype(np.float32);cls.y=np.tile(np.arange(11,dtype=np.uint8),20);cls.x[:,30]=cls.y
        cls.w=((cls.y.astype(float)+1)/32).astype(np.float32).astype(float);cls.folder=SCRATCH/'native300';cls.folder.mkdir(parents=True,exist_ok=False)
    def test_native_both_depths_full300_rounds_weight_and_roundtrip(self):
        for depth in (3,6):
            model,e=fit_model(self.x,self.y,self.w,parameters(depth),300,arrsha(self.w));self.assertEqual(e['rounds'],300);self.assertEqual(e['trees'],3300);self.assertTrue(e['DMatrix_weight_parity'])
            self.assertEqual(e['native_config']['learner']['gradient_booster']['tree_train_param']['max_depth'],str(depth))
            save_roundtrip(model,self.folder/('depth'+str(depth)+'.ubj'),self.x[:30]);self.assertEqual(predict(model,self.x[:30])['scores'].dtype,np.float64)
    def test_only_depth3or6(self):self.assertRaises(ValueError,parameters,4)
    def test_recipe_other_parameter_change_refused(self):self.assertRaises(ValueError,fit_model,self.x,self.y,self.w,dict(parameters(3),learning_rate=.1),300,arrsha(self.w))
    def test_real_short_rounds_refused(self):self.assertRaises(PermissionError,fit_model,self.x,self.y,self.w,parameters(3),3,arrsha(self.w))
    def test_missing_class_refused(self):self.assertRaises(ValueError,fit_model,self.x[:10],self.y[:10],self.w[:10],parameters(3),300,arrsha(self.w[:10]))
    def test_float32_weights_not_accepted_as_frozen64(self):self.assertRaises(ValueError,fit_model,self.x,self.y,self.w.astype(np.float32),parameters(3),300,arrsha(self.w.astype(np.float32)))
    def test_changed_weight_SHA_refused(self):self.assertRaises(ValueError,fit_model,self.x,self.y,self.w,parameters(3),300,'0'*64)
    def test_noncanonical_weight_precision_refused(self):
        w=self.w.copy();w[0]=.1;self.assertRaises(ValueError,fit_model,self.x,self.y,w,parameters(3),300,arrsha(w))


if __name__=='__main__':unittest.main()
