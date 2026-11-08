from pathlib import Path
import csv
import importlib.util
import unittest
from unittest.mock import patch
import numpy as np
from src.common import ROOT,write_json
from src.benchmark_protocol import sha256
from tests.test_data_protocol import workspace_temp

spec=importlib.util.spec_from_file_location('development_analysis',ROOT/'results/multidevice_development_analysis_v1/analyze.py')
diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)


class DiagnosticsTests(unittest.TestCase):
    def test_sample_deterministic_bounded_and_eligible(self):
        mask=np.arange(100)%3==0;a=diag.sample_positions(mask,7,'job','arm');b=diag.sample_positions(mask,7,'job','arm')
        np.testing.assert_array_equal(a,b);self.assertEqual(len(a),7);self.assertTrue(np.all(mask[a]));self.assertEqual(len(diag.sample_positions(mask,1000,'job')),mask.sum())

    def test_error_counts_and_quantiles(self):
        self.assertEqual(diag.counts(np.array([0,0,1,2]),np.array([False,True,False,True])),dict(TP=1,FP=1,TN=1,FN=1))
        self.assertEqual(diag.quantiles(np.array([3.]))['q99'],3.);self.assertIsNone(diag.quantiles(np.array([])))

    def fixture(self,folder,role='train'):
        root=Path(folder)/'synthetic_data';source='Device/benign_traffic.csv';path=root/source;path.parent.mkdir(parents=True)
        features=[f'f{i}' for i in range(115)];values=np.arange(5*115,dtype=float).reshape(5,115)
        with path.open('w',newline='') as stream:
            w=csv.writer(stream);w.writerow(features);w.writerows(values)
        inventory=[dict(source_file=source,row_count=5,sha256=sha256(path))]
        manifests={('fold_01',42):dict(entries=[dict(source_file=source,role=role)])}
        requests=[dict(fold_id='fold_01',seed=42,source_file=source,row_index=i,role='rf_train') for i in (1,4)]
        return root,features,values,inventory,manifests,requests

    def test_sampled_features_preserve_row_identity_and_hash(self):
        with workspace_temp() as t:
            root,features,x,inventory,manifests,requests=self.fixture(t)
            values,logs=diag.read_feature_samples(root,inventory,features,requests,manifests)
            np.testing.assert_array_equal(values[('Device/benign_traffic.csv',4)],x[4]);self.assertEqual(logs[0]['selected_rows'],2)
            self.assertEqual(sha256(root/'Device/benign_traffic.csv'),inventory[0]['sha256'])

    def test_test_role_denied_before_any_open(self):
        with workspace_temp() as t:
            root,features,x,inventory,manifests,requests=self.fixture(t,'test')
            with patch('pathlib.Path.open',side_effect=AssertionError('Guard before source open')):
                with self.assertRaises(PermissionError):diag.read_feature_samples(root,inventory,features,requests,manifests)

    def test_role_mismatch_and_negative_row_denied(self):
        with workspace_temp() as t:
            root,features,x,inventory,manifests,requests=self.fixture(t,'validation_model')
            with self.assertRaises(PermissionError):diag.allowed_requests(requests,manifests)
            manifests[('fold_01',42)]['entries'][0]['role']='train';requests[0]['row_index']=-1
            with self.assertRaises(ValueError):diag.allowed_requests(requests,manifests)

    def test_modified_source_checksum_denied(self):
        with workspace_temp() as t:
            root,features,x,inventory,manifests,requests=self.fixture(t)
            with (root/'Device/benign_traffic.csv').open('ab') as stream:stream.write(b'\n')
            with self.assertRaises(ValueError):diag.read_feature_samples(root,inventory,features,requests,manifests)

    def test_training_samples_use_only_actual_fit_rows(self):
        with workspace_temp() as t:
            p=Path(t)/'rows.npz';np.savez(p,chosen=np.arange(0,1000,2))
            m=dict(entries=[dict(role='train',use='rf_train',rows_key='chosen',source_file='Device/benign_traffic.csv',class_id='benign',device_id='Device')])
            a=diag.training_requests(dict(fold_id='fold_01',seed=42),m,p);b=diag.training_requests(dict(fold_id='fold_01',seed=42),m,p)
            self.assertEqual(a,b);self.assertEqual(len(a),100);self.assertTrue(all(r['row_index']%2==0 for r in a))

    def test_full_score_recount_uses_held_specific_cutoffs_and_row_ids(self):
        with workspace_temp() as t:
            folder=Path(t);job=dict(fold_id='fold_01',seed=42);devices=['A','B','C'];inventory=[];expected_vm=[];expected_held=[]
            manifest=dict(devices={'A':'validation_model','B':'validation_threshold','C':'validation_threshold'})
            write_json(folder/'split_manifest.json',manifest);write_json(folder/'run_config.json',{})
            labels=np.tile(np.arange(11,dtype=np.uint8),5);blocks=np.repeat(np.arange(5,dtype=np.uint8),11)
            rf=np.linspace(0,1,len(labels));ae=rf[::-1].copy()
            def points(cut):return {'E1':dict(method='RF',rf_threshold=cut,ae_threshold=None),'E2':dict(method='AE',rf_threshold=None,ae_threshold=.5),'E3':dict(method='OR',rf_threshold=.7,ae_threshold=.7)}
            selected={arm:{'C4_device_block_max':{'budgets':{'0.01':points(.5)}}} for arm in ['binary','multiclass']}
            write_json(folder/'thresholds.json',selected)
            for held in range(5):
                for arm in ['binary','multiclass']:
                    write_json(folder/'blocked'/f'held_{held}'/f'{arm}_thresholds.json',{'C4_device_block_max':{'budgets':{'0.01':points(.2+held*.1)}}})
            for d,role in enumerate(['validation_model','threshold_primary','threshold_secondary']):
                path=folder/'scores'/role/'scores.npz';path.parent.mkdir(parents=True)
                np.savez(path,ae=ae,classes=labels,devices=np.full(len(labels),d,dtype=np.uint8),blocks=blocks,file_id=d*11+labels.astype(np.uint16),row_index=blocks.astype(np.int64),rank=blocks.astype(np.int64),rf_binary=rf,rf_multiclass=rf)
                inventory.extend(dict(file_id=d*11+c,source_file=f'{devices[d]}/class_{c}.csv') for c in range(11))
                for arm in ['binary','multiclass']:
                    common=dict(arm=arm,policy='C4_device_block_max',budget=.01,method='E1',device_id=d)
                    if d==0:expected_vm.append(dict(common,**diag.counts(labels,rf>=.5)))
                    else:
                        for held in range(5):
                            mask=blocks==held;expected_held.append(dict(common,held_block=held,**diag.counts(labels[mask],rf[mask]>=.2+held*.1)))
            write_json(folder/'validation_model_metrics.json',expected_vm);write_json(folder/'held_block_metrics.json',expected_held)
            requests,stats,hist,comparisons,recounts=diag.score_diagnostics(folder,job,inventory)
            self.assertEqual(len(recounts),6);self.assertEqual(len(stats),66)
            self.assertTrue(all(r['csv_line']==r['row_index']+2 for r in requests))
            for r in requests:
                if r['category']=='FP':self.assertGreaterEqual(r['rf_score'],r['rf_threshold'])
                if r['category']=='FN':self.assertLess(r['rf_score'],r['rf_threshold'])
            for r in comparisons:
                self.assertEqual(r['OR_TP']-r['RF_TP'],r['OR_rescued_attacks']-r['OR_lost_attacks'])
                self.assertEqual(r['OR_FP']-r['RF_FP'],r['OR_added_benign_FP']-r['OR_removed_benign_FP'])


if __name__=='__main__':unittest.main(verbosity=2)
