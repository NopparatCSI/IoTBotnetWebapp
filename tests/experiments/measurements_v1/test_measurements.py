from pathlib import Path
import csv,gc
import unittest
from unittest.mock import patch
import numpy as np
from src.common import CLASSES
from src.benchmark_protocol import sha256
from src.overlap import fingerprints
from tests.test_data_protocol import workspace_temp
from measurements_v1.metrics import measured,ae_attribution,neighboring_probes,TailCounts,subgroup_metrics,json_probe,subgroup_record
from measurements_v1.hashes import request_rows,create_index,HashIndex
from measurements_v1.run import main


class MeasurementTests(unittest.TestCase):
    def test_fixed_RF_AE_gain_and_threshold_shift_are_separate(self):
        rf=np.array([.2,.6,.8,.4,.7]);ae=np.array([.8,.1,.1,.9,.8]);y=np.array([0,0,1,2,3])
        r=ae_attribution(rf,ae,y,dict(rf_threshold=.5),dict(rf_threshold=.75,ae_threshold=.5))
        self.assertEqual(r['deltas']['TP'],dict(RF_cutoff_shift=-1,AE_increment_at_fixed_RF=2,net_OR_vs_E1=1))
        self.assertEqual(r['deltas']['FP'],dict(RF_cutoff_shift=-1,AE_increment_at_fixed_RF=1,net_OR_vs_E1=0))
        self.assertEqual(r['metrics']['OR_at_E3_pair']['TP'],3)

    def test_tail_counts_agree_with_direct_predictions_all_classes(self):
        rng=np.random.default_rng(31);scores=rng.choice([0.,.2,.7,1.],200);y=rng.integers(0,11,200);fixed=rng.random(200)<.3
        for flag in (None,fixed):
            curve=TailCounts(scores,y,flag)
            for cut in (-np.inf,0,.2,np.nextafter(.2,np.inf),1,np.inf):
                self.assertEqual(curve.evaluate(cut),measured(y,(scores>=cut) if flag is None else (scores>=cut)|flag))

    def test_neighbors_cross_observed_tie_groups_not_arbitrary_epsilons(self):
        scores=np.array([.1,.4,.4,.9,1.]);cut=np.nextafter(.4,np.inf);p=neighboring_probes(scores,cut)
        self.assertEqual(next(r['cutoff'] for r in p if r['probe']=='relax_1_score_groups'),.4)
        self.assertEqual(next(r['cutoff'] for r in p if r['probe']=='strict_1_score_groups'),np.nextafter(.9,np.inf))
        self.assertFalse(any(r['cutoff']==.8 for r in p))

    def test_infinite_cutoffs_and_absent_groups_report_without_nan(self):
        p=neighboring_probes(np.array([0.,1.]),np.inf)
        self.assertEqual(json_probe(next(r for r in p if r['probe']=='frozen'))['cutoff'],'inf')
        value=measured(np.array([],dtype=int),np.array([],dtype=bool));self.assertIsNone(value['fpr']);self.assertIsNone(value['macro_attack_recall']);self.assertEqual(len(value['absent_classes']),11)

    def test_overlap_groups_partition_all_rows_and_preserve_support(self):
        y=np.array([0,0,1,2]);p=np.array([0,1,1,0],dtype=bool);match=np.array([0,0,1,1],dtype=bool)
        r=subgroup_metrics(y,p,match);self.assertIsNone(r['matched']['fpr']);self.assertEqual(r['unmatched']['FP'],1)
        self.assertEqual(r['all']['FN'],1)

    def test_output_keeps_fingerprint_precision_separate_from_classifier_precision(self):
        metrics=measured(np.array([0,1]),np.array([False,True]));r=subgroup_record(dict(fold_id='synthetic'),'binary','hash64','rf_train','E1_RF','all',metrics)
        self.assertEqual(r['fingerprint_precision'],'hash64');self.assertEqual(r['precision'],1.)

    def test_dtype_aliases_and_signed_zero_have_expected_fingerprints(self):
        a=np.zeros((3,115));a[0,0]=1.;a[1,0]=1.+1e-10;a[2,0]=-0.
        self.assertNotEqual(fingerprints(a,'<f8')[0],fingerprints(a,'<f8')[1])
        self.assertEqual(fingerprints(a,'<f4')[0],fingerprints(a,'<f4')[1])
        self.assertEqual(fingerprints(a,'<f8')[2],fingerprints(np.zeros((1,115)),'<f8')[0])

    def fixture(self,t):
        root=Path(t)/'synthetic_data';p=root/'Device/benign_traffic.csv';p.parent.mkdir(parents=True)
        names=[f'f{i}' for i in range(115)];x=np.arange(4*115,dtype=float).reshape(4,115);x[1,0]=-0.
        with p.open('w',newline='') as stream:w=csv.writer(stream);w.writerow(names);w.writerows(x)
        item=dict(source_file='Device/benign_traffic.csv',file_id=0,row_count=4,sha256=sha256(p));m=dict(entries=[dict(source_file=item['source_file'],role='train')]);wanted={item['source_file']:np.zeros(4,dtype=bool)}
        return root,names,x,item,m,wanted

    def test_test_role_request_refused_before_any_file_open(self):
        m=dict(entries=[dict(source_file='Device/file.csv',role='test')]);wanted={'Device/file.csv':np.zeros(5,dtype=bool)}
        with patch('pathlib.Path.open',side_effect=AssertionError('No feature open before role validation')):
            with self.assertRaises(PermissionError):request_rows(wanted,m,'Device/file.csv','test',np.array([1]))
            with self.assertRaises(PermissionError):request_rows(wanted,m,'Device/file.csv','train',np.array([1]))
        self.assertFalse(wanted['Device/file.csv'].any())

    def test_hash_index_uses_requested_raw_rows_and_checks_unavailable_access(self):
        with workspace_temp() as t:
            root,names,x,item,m,wanted=self.fixture(t);request_rows(wanted,m,item['source_file'],'train',np.array([1,3]));dest=Path(t)/'index'
            create_index(root,[item],names,wanted,dest);index=HashIndex(dest)
            try:
                np.testing.assert_array_equal(index.selected(0,np.array([1,3]),'hash64'),fingerprints(x[[1,3]],'<f8'))
                with self.assertRaises(PermissionError):index.selected(0,np.array([0]),'hash32')
            finally:index.close()
            self.assertEqual(sha256(root/item['source_file']),item['sha256']);gc.collect()

    def test_hash_index_detects_source_change(self):
        with workspace_temp() as t:
            root,names,x,item,m,wanted=self.fixture(t);request_rows(wanted,m,item['source_file'],'train',np.array([0]))
            with (root/item['source_file']).open('ab') as stream:stream.write(b'\n')
            with self.assertRaises(ValueError):create_index(root,[item],names,wanted,Path(t)/'index')

    def test_measurement_execute_guard_precedes_any_reads(self):
        with patch('pathlib.Path.open',side_effect=AssertionError('No reads before execute')):
            with self.assertRaises(PermissionError):main(False)


if __name__=='__main__':unittest.main(verbosity=2)
