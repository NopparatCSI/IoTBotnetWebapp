from pathlib import Path
import copy
import gc
import unittest
from unittest.mock import patch
import numpy as np
from src.common import read_json,write_json,digest
from src.pilot_data import PilotData
from src.benchmark_protocol import sha256,verify_completion
from tests.test_data_protocol import workspace_temp
from multidevice_v1.protocol import prepare,verify,validate_rows,make_rows
from multidevice_v1.data import MultiDeviceData,seal_models,check_models,MODEL_FILES
from multidevice_v1.pipeline import run_pilot,pilot_gate
from multidevice_v1.verification import verify_run
from .fixtures import synthetic_fixture


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=workspace_temp();cls.folder=Path(cls.temp.__enter__());cls.path,cls.cfg,cls.plan=synthetic_fixture(cls.folder)
        with patch.object(PilotData,'chunks',side_effect=AssertionError('Preparation must never read dataset features')):
            cls.prepared=prepare(cls.path)
        cls.prep=Path(cls.cfg['preparation_output']);cls.lock=read_json(cls.prep/'implementation_lock.json')

    @classmethod
    def tearDownClass(cls):
        gc.collect();cls.temp.__exit__(None,None,None)

    def data(self,name):
        folder=self.prep/'rows/fold_01/seed_42';m=read_json(folder/'split_manifest.json');output=self.folder/name;output.mkdir()
        return MultiDeviceData(self.lock['data_root'],m,folder/'row_manifest.npz',self.lock['inventory'],[f'f{i}' for i in range(115)],output,100)

    def test_prepare_generates_27_manifests_without_features(self):
        self.assertEqual(self.prepared['jobs'],27)
        self.assertEqual(verify(self.prep)['status'],'verified_preparation')
        jobs=read_json(self.prep/'jobs.json');self.assertTrue(all(not j['full_queue_execution_allowed'] for j in jobs))

    def test_sampling_deterministic_shared_and_quarantines_invalid(self):
        folder=self.prep/'rows/fold_01/seed_42';m=read_json(folder/'split_manifest.json')
        inventory=self.lock['inventory'];rows=[dict(device_id=d,role=r,threshold_slot=next((k for k,v in m['threshold_devices'].items() if v==d),'')) for d,r in m['devices'].items()]
        audit=read_json(Path(self.cfg['audit_dir'])/'audit_summary.json')
        again,arrays=make_rows(inventory,rows,self.plan,42,'fold_01',audit)
        self.assertEqual(again,m)
        with np.load(folder/'row_manifest.npz') as original:
            for key in arrays:np.testing.assert_array_equal(arrays[key],original[key])
        self.assertEqual(sum(r=='train' for r in m['devices'].values()),5)
        invalid_source='Device_04/benign_traffic.csv'
        for e in m['entries']:
            if e['source_file']==invalid_source and e['role']=='train' and e['use']!='ae_gap':self.assertNotIn(7,arrays[e['rows_key']])

    def test_tampered_manifest_rows_rejected(self):
        folder=self.prep/'rows/fold_01/seed_42';m=read_json(folder/'split_manifest.json')
        with np.load(folder/'row_manifest.npz') as f:arrays={k:f[k].copy() for k in f.files}
        key=next(e['rows_key'] for e in m['entries'] if e['role']=='train' and e['use']=='ae_fit')
        arrays[key][0]=999999
        with self.assertRaises(ValueError):validate_rows(m,arrays,self.lock['inventory'],self.plan)

    def test_run_requires_execute_before_any_file_access(self):
        with patch('pathlib.Path.open',side_effect=AssertionError('No read before explicit execute')):
            with self.assertRaises(PermissionError):run_pilot(self.prep)

    def test_test_and_unsealed_threshold_sources_blocked_before_open(self):
        data=self.data('guard_cache')
        try:
            with patch('pathlib.Path.open',side_effect=AssertionError('Guard must fail before file open')):
                with self.assertRaises(PermissionError):next(data.chunks('Device_00/benign_traffic.csv'))
                with self.assertRaises(PermissionError):data.threshold_cache('primary')
                with self.assertRaises(PermissionError):data.validation_cache('validation_threshold')
        finally:data.arrays.close()

    def test_secondary_requires_both_C1_and_model_seal_is_checked(self):
        data=self.data('seal_guards');art=self.folder/'dummy_artifacts';art.mkdir()
        for name in MODEL_FILES:(art/name).write_text('{}',encoding='utf-8')
        seal=seal_models(art,data.manifest['sha256']);data.unlock_primary(art,seal)
        try:
            with self.assertRaises(PermissionError):data.threshold_cache('secondary')
            c1={}
            for arm in ['binary','multiclass']:
                path=self.folder/f'{arm}_dummy_C1.json';write_json(path,{'C1_primary':{}});c1[arm]=path
            data.unlock_secondary(c1)
            (art/'rf_binary.joblib').write_text('changed',encoding='utf-8')
            with self.assertRaises(ValueError):data.threshold_cache('primary')
        finally:data.arrays.close()

    def test_synthetic_end_to_end_and_independent_recount(self):
        # The fixture is the only dataset opened for training in this suite.
        real_chunks=PilotData.chunks
        observed=[]
        def guarded(instance,source):
            self.assertIn('synthetic_data',instance.root.parts)
            device=source.split('/')[0];role=instance.manifest['devices'][device]
            self.assertNotEqual(role,'test')
            if role=='validation_threshold':
                self.assertTrue((instance.output/'models_frozen_before_calibration.json').is_file())
                if device==instance.manifest['threshold_devices']['secondary']:
                    self.assertTrue((instance.output/'binary_C1_frozen.json').is_file())
                    self.assertTrue((instance.output/'multiclass_C1_frozen.json').is_file())
            observed.append((source,role));yield from real_chunks(instance,source)
        with patch.object(PilotData,'chunks',guarded):summary=run_pilot(self.prep,execute=True)
        output=Path(self.cfg['pilot_output']);self.assertEqual(summary['status'],'complete_verified');self.assertFalse(summary['real_training_performed'])
        self.assertTrue(summary['shared_AE']);self.assertTrue(summary['C1_frozen_before_secondary']);self.assertFalse(summary['test_features_read'])
        self.assertEqual(summary['held_metrics_records'],1200)
        checked=verify_run(output);self.assertEqual(checked['detection_points_recounted'],1560)
        self.assertTrue(verify_completion(output,summary['implementation_lock_sha256']))
        self.assertTrue(observed);self.assertTrue(all(role!='test' for source,role in observed))
        self.assertFalse((output/'cache/test').exists())
        self.assertEqual(read_json(output/'artifacts/training_identity.json')['RF_binary'],read_json(output/'artifacts/training_identity.json')['RF_multiclass'])
        # Save a compact synthetic-only witness before the temporary fixture is removed.
        from src.common import ROOT
        target=ROOT/'results/multidevice_implementation_v1/synthetic_end_to_end_summary.json'
        write_json(target,dict(summary=summary,verification=checked,reads=len(observed),only_synthetic_paths=True))

    def test_existing_preparation_is_not_overwritten(self):
        with self.assertRaises(FileExistsError):prepare(self.path)

    def test_lock_detects_config_and_row_file_changes(self):
        path=self.path;original=path.read_bytes()
        try:
            path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):verify(self.prep)
        finally:path.write_bytes(original)
        path=self.prep/'rows/fold_01/seed_42/row_manifest.npz';original=path.read_bytes()
        try:
            path.write_bytes(original+b'changed')
            with self.assertRaises(ValueError):verify(self.prep)
        finally:path.write_bytes(original)

    def test_synthetic_profile_cannot_use_nonfixture_data_root(self):
        # This stops at metadata validation, before a cache/CSV reader can run.
        folder=self.folder/'bad_synthetic';folder.mkdir();cfg=copy.deepcopy(self.cfg)
        cfg.update(preparation_output=str(folder/'preparation'),recheck_dir=str(folder/'recheck'))
        recheck=read_json(Path(self.cfg['recheck_dir'])/'recheck_summary.json')
        recheck['extracted_inspection_root']=str(self.folder/'not_a_fixture_dataset')
        write_json(folder/'recheck/recheck_summary.json',recheck);write_json(folder/'config.json',cfg)
        with self.assertRaises(PermissionError):prepare(folder/'config.json')
        self.assertFalse((folder/'preparation').exists())


class GateTests(unittest.TestCase):
    def gate_fixture(self):
        from src.common import ROOT,CLASSES
        cfg=read_json(ROOT/'configs/multidevice_runner_v1.json');records=[];thresholds={}
        for arm in ['binary','multiclass']:
            thresholds[arm]={'C4_device_block_max':{'budgets':{'0.01':{'E1':{'useful':True}}}}}
            for policy in ['C1_primary','C4_device_block_max']:
                for device in [1,3]:
                    for block in range(5):
                        records.append(dict(arm=arm,policy=policy,device_id=device,held_block=block,budget=.01,method='E1',
                            FP=1,TN=99,fpr=.01,macro_attack_recall=1.,per_class={c:dict(support=10,alert_rate=1.) for c in CLASSES[1:]}))
        return records,thresholds,cfg

    def test_gate_fails_hidden_bad_block_and_never_alert(self):
        records,thresholds,cfg=self.gate_fixture();self.assertTrue(pilot_gate(records,thresholds,cfg)['passed'])
        bad=next(r for r in records if r['arm']=='multiclass' and r['policy']=='C4_device_block_max');bad.update(FP=3,TN=97,fpr=.03)
        self.assertFalse(pilot_gate(records,thresholds,cfg)['passed'])
        records,thresholds,cfg=self.gate_fixture();thresholds['binary']['C4_device_block_max']['budgets']['0.01']['E1']['useful']=False
        self.assertFalse(pilot_gate(records,thresholds,cfg)['passed'])

    def test_gate_fails_class_recall_loss(self):
        records,thresholds,cfg=self.gate_fixture()
        bad=next(r for r in records if r['arm']=='multiclass' and r['policy']=='C4_device_block_max')
        bad['per_class']['gafgyt_tcp']['alert_rate']=.8
        self.assertFalse(pilot_gate(records,thresholds,cfg)['passed'])


if __name__=='__main__':unittest.main(verbosity=2)
