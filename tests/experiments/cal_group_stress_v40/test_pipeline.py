from contextlib import ExitStack,redirect_stdout
from pathlib import Path
import io
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from src.diagnostics.cal_group_stress_v40 import pipeline,run,preflight
from src.diagnostics.cal_group_stress_v40.inputs import Fold,source_allowlist
from src.diagnostics.cal_group_stress_v40.methods import make_block,real_search_calls
from src.diagnostics.cal_group_bootstrap_v39.inputs import CALAccess
from src.diagnostics.cal_group_bootstrap_v39.storage import write_json,write_npz,read_record,sha256,safe_path


def workspace_temp():
    base=Path(__file__).resolve().parents[3]/'tools/_runtime';base.mkdir(parents=True,exist_ok=True)
    obj=tempfile.TemporaryDirectory(prefix='v40b_test_',dir=base)
    if not Path(obj.name).resolve().is_relative_to(base.resolve()):raise ValueError('Temporary directory escaped workspace')
    return obj


def synthetic_folds(degenerate=False):
    folds=[]
    for i in range(3):
        groups=np.repeat(np.arange(3),[980,10,10]);scores=np.repeat(np.array([.1,.5,.9]),[980,10,10])
        if degenerate:scores=np.zeros(1000,dtype=np.float64)
        blocks=[make_block(source,b,groups,scores) for source in ('A','B','C','D') for b in range(5)]
        folds.append(Fold(f'inner_{i:02d}','H',['A','B','C','D'],np.arange(5),blocks,
                          float(np.nextafter(0. if degenerate else .5,np.inf))))
    return folds


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp=workspace_temp();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.folder=self.root/pipeline.CANDIDATE;self.folder.parent.mkdir(parents=True)
        impl=self.root/pipeline.IMPL;impl.mkdir();(impl/'IMPLEMENTATION_MANIFEST.json').write_text('{}',encoding='utf-8')
        self.ready=dict(sha256='synthetic-implementation',input_bindings={})
        self.decision=dict(sha256='synthetic-decision',protocol_sha256='synthetic-protocol',required_comparisons=['primary','anchor','practical'])
        self.folds=synthetic_folds()
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(pipeline,'context',side_effect=lambda root:(self.ready,self.decision,self.folds,self.folder)))
        self.stack.enter_context(patch.object(pipeline,'verify',return_value=self.ready))

    def test_synthetic_calibration_and_independent_audit_end_to_end(self):
        before=real_search_calls();m=pipeline.calibrate(self.root)
        self.assertEqual(m['candidate_fold_cuts'],3);self.assertEqual(m['candidate_block_cuts'],60)
        self.assertEqual(m['nominal_block_constraints_checked'],60);self.assertEqual(m['global_stress_block_constraints_checked'],300)
        self.assertFalse(m['EVAL_used']);self.assertFalse(m['reference_changed']);self.assertEqual(real_search_calls(),before)
        self.assertEqual(pipeline.verify_cuts(self.root)['sha256'],m['sha256'])
        self.assertEqual(read_record(self.folder/'completion.json')['candidate_EVAL_metrics'],0)

    def test_existing_results_and_partial_results_preserved(self):
        pipeline.calibrate(self.root);before=sha256(self.folder/'CAL_CUTOFF_MANIFEST.json')
        with self.assertRaises(FileExistsError):pipeline.calibrate(self.root)
        self.assertEqual(sha256(self.folder/'CAL_CUTOFF_MANIFEST.json'),before)

    def test_partial_output_refused_without_overwrite(self):
        self.folder.mkdir();p=self.folder/'partial.txt';p.write_text('preserve',encoding='utf-8')
        with self.assertRaises(FileExistsError):pipeline.calibrate(self.root)
        self.assertEqual(p.read_text(encoding='utf-8'),'preserve')

    def test_changed_candidate_file_detected(self):
        pipeline.calibrate(self.root);path=self.folder/'candidate_CAL_cutoffs.json';path.write_text('[]',encoding='utf-8')
        with self.assertRaises(ValueError):pipeline.verify_cuts(self.root)

    def test_degenerate_all_folds_skip_new_EVAL(self):
        self.folds=synthetic_folds(degenerate=True);m=pipeline.calibrate(self.root)
        self.assertTrue(m['all_folds_unchanged']);self.assertTrue(m['degenerate_skip_EVAL_if_all_unchanged'])
        self.assertFalse(m['has_CAL_cut_changes']);self.assertTrue(m['EVAL_stage_not_executed'])

    def test_independent_audit_failure_prevents_cut_seal(self):
        with patch.object(pipeline,'audit_fold',side_effect=ArithmeticError('injected audit failure')):
            with self.assertRaises(ArithmeticError):pipeline.calibrate(self.root)
        self.assertFalse((self.folder/'CAL_CUTOFF_MANIFEST.json').exists())
        self.assertFalse((self.folder/'completion.json').exists());self.assertTrue((self.folder/'calibration_lock.json').exists())

    def test_readiness_failure_precedes_candidate_output(self):
        with patch.object(pipeline,'context',side_effect=ValueError('source changed')):
            with self.assertRaises(ValueError):pipeline.calibrate(self.root)
        self.assertFalse(self.folder.exists())


class BoundaryTests(unittest.TestCase):
    def test_check_command_never_dispatches_real_calibration(self):
        with patch.object(preflight,'check',return_value={'status':'test-check'}),patch.object(pipeline,'calibrate',side_effect=AssertionError('must not calibrate')),redirect_stdout(io.StringIO()):
            run.main(['check'])

    def test_EVAL_command_is_not_available(self):
        with patch('sys.stderr',new_callable=io.StringIO):
            with self.assertRaises(SystemExit):run.main(['eval'])

    def test_exact_source_allowlist_rejects_held_EVAL_and_V36_disguise(self):
        specs=[dict(fold_id=f'inner_{i:02d}',calibration_devices=['A','B','C','D'],evaluation_devices=['H']) for i in range(3)]
        units=[dict(version='V37',role='CAL',fold_id=f['fold_id'],source_device=s,
                    path=f"results/rf_benign_coverage_v37/scores/{f['fold_id']}/coverage/{s}/CAL/scores.npz",sha256='x') for f in specs for s in f['calibration_devices']]
        self.assertEqual(len(source_allowlist({'folds':specs},{'score_inputs':units})),12)
        for key,value in [('role','EVAL'),('source_device','H'),('path',units[0]['path'].replace('/CAL/','/EVAL/')),
                          ('path',units[0]['path'].replace('rf_benign_coverage_v37','rf_benign_diversity_v36'))]:
            bad=[dict(u) for u in units];bad[0][key]=value
            with self.assertRaises(ValueError):source_allowlist({'folds':specs},{'score_inputs':bad})
        specs[0]['calibration_devices'][0]='H'
        with self.assertRaises(ValueError):source_allowlist({'folds':specs},{'score_inputs':units})

    def test_npz_allowlist_denies_EVAL_before_open(self):
        access=CALAccess(Path('.'),{'CAL/rows.npz':'x'})
        with patch('numpy.load',side_effect=AssertionError('cannot open EVAL')):
            with self.assertRaises(ValueError):access.npz('EVAL/scores.npz',['scores'])
        self.assertEqual(access.loaded,[])

    def test_changed_CAL_SHA_rejected_before_open(self):
        with workspace_temp() as d:
            root=Path(d);p=root/'CAL.npz';write_npz(p,scores=np.zeros(3))
            access=CALAccess(root,{'CAL.npz':sha256(p)});p.write_bytes(p.read_bytes()+b'changed')
            with patch('numpy.load',side_effect=AssertionError('hash must fail before open')):
                with self.assertRaises(ValueError):access.npz('CAL.npz',['scores'])

    def test_output_exclusive_and_workspace_path_guard(self):
        with workspace_temp() as d:
            p=Path(d)/'lock.json';write_json(p,{'a':1},sealed=True);before=sha256(p)
            with self.assertRaises(FileExistsError):write_json(p,{'a':2})
            self.assertEqual(sha256(p),before)
            with self.assertRaises(ValueError):safe_path(d,'../outside')
            with self.assertRaises(ValueError):safe_path(d,str(Path(d).resolve()))

    def test_acceptance_manifest_corruption_is_rejected(self):
        with workspace_temp() as d:
            root=Path(d);folder=root/preflight.IMPL;folder.mkdir(parents=True)
            p=root/'accepted.py';p.write_text('a=1',encoding='utf-8')
            write_json(folder/'IMPLEMENTATION_MANIFEST.json',{'files':{'accepted.py':sha256(p)}},sealed=True)
            p.write_text('a=2',encoding='utf-8')
            with self.assertRaises(ValueError):preflight.verify(root)

if __name__=='__main__':unittest.main()
