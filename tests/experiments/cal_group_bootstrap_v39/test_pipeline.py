"""End-to-end tests use seven synthetic groups and temporary outputs only."""
from contextlib import ExitStack, redirect_stdout
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from src.diagnostics.cal_group_bootstrap_v39 import pipeline, run
from src.diagnostics.cal_group_bootstrap_v39.inputs import FoldData
from src.diagnostics.cal_group_bootstrap_v39.methods import draw_multiplicities
from src.diagnostics.cal_group_bootstrap_v39.storage import read_record, sha256, write_json
from .test_methods import grid, workspace_temp


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = workspace_temp(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run_path = self.root/'results/cal_group_bootstrap_v39/run_001'
        self.run_path.parent.mkdir(parents=True)
        ready_file = self.root/pipeline.CHECK/'IMPLEMENTATION_MANIFEST.json'
        ready_file.parent.mkdir(); ready_file.write_text('{}', encoding='utf-8')
        self.ready = dict(sha256='synthetic-implementation', protocol_plan_sha256='synthetic-protocol')
        self.folds = [FoldData(f'inner_{i:02d}',i,'held',np.arange(7,dtype=np.int64),
                              {'V36':grid(),'V37':grid()},
                              {'V36':{'threshold':.2},'V37':{'threshold':.2}}) for i in range(3)]
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(pipeline,'context',return_value=(self.ready,{}, {},self.folds,self.run_path)))
        self.stack.enter_context(patch.object(pipeline,'verify_readiness',return_value=(self.ready,{})))
        self.stack.enter_context(patch.object(pipeline,'verify_preserved',return_value=0))
        self.stack.enter_context(patch.object(pipeline,'ATTEMPTS',6))
        self.stack.enter_context(patch.object(pipeline,'CHUNK',2))
        self.stack.enter_context(redirect_stdout(io.StringIO()))

    def test_synthetic_end_to_end_draw_seal_analyze_audit(self):
        manifest = pipeline.generate_draws(self.root)
        self.assertEqual(manifest['status'],'all_draws_sealed_before_derived_cuts')
        analysis = pipeline.analyze(self.root)
        self.assertEqual(analysis['status'],'computed_awaiting_independent_audit')
        result = pipeline.audit_run(self.root)
        self.assertEqual(result['status'],'completed_and_audited')
        self.assertEqual(result['paired_attempts_audited'],18)
        self.assertEqual(result['block_records_audited'],720)
        self.assertFalse(result['EVAL_used'])
        self.assertTrue((self.run_path/'analysis/inner_00/support_blocks.csv').exists())
        with self.assertRaises(FileExistsError):pipeline.audit_run(self.root)

    def test_analyze_before_draw_seal_cannot_compute_cut(self):
        with patch.object(pipeline,'paired_result',side_effect=AssertionError('No cuts allowed before all draws sealed')):
            with self.assertRaises(FileNotFoundError):pipeline.analyze(self.root)
        self.assertFalse((self.run_path/'analysis').exists())

    def test_incomplete_manifest_cannot_compute_cut(self):
        manifest = pipeline.generate_draws(self.root)
        manifest['folds'].pop('inner_02')
        with self.assertRaises(ValueError):pipeline.validate_manifest(manifest,self.folds)

    def test_interrupted_draws_resume_without_rewriting_existing_chunks(self):
        def interrupted(groups,fold,rid):
            if rid == 2:raise OSError('simulated interruption')
            return draw_multiplicities(groups,fold,rid)
        with patch.object(pipeline,'draw_multiplicities',side_effect=interrupted):
            with self.assertRaises(OSError):pipeline.generate_draws(self.root)
        path=self.run_path/'draws/inner_00/part_0000.npz';before=sha256(path)
        self.assertFalse((self.run_path/'draw_manifest.json').exists())
        pipeline.generate_draws(self.root,resume=True)
        self.assertEqual(sha256(path),before)

    def test_existing_run_and_sealed_draws_are_preserved(self):
        pipeline.generate_draws(self.root);path=self.run_path/'draw_manifest.json';before=sha256(path)
        for resume in (False,True):
            with self.assertRaises(FileExistsError):pipeline.generate_draws(self.root,resume=resume)
        self.assertEqual(sha256(path),before)

    def test_tampered_draw_file_blocks_all_analysis(self):
        pipeline.generate_draws(self.root)
        path=self.run_path/'draws/inner_02/part_0002.npz';path.write_bytes(path.read_bytes()+b'changed')
        with patch.object(pipeline,'paired_result',side_effect=AssertionError('Must check all folds before cuts')):
            with self.assertRaises(ValueError):pipeline.analyze(self.root)
        self.assertFalse((self.run_path/'analysis').exists())

    def test_changed_attempt_file_blocks_audit(self):
        pipeline.generate_draws(self.root);pipeline.analyze(self.root)
        path=self.run_path/'analysis/inner_00/part_0000.jsonl';path.write_text('{}\n',encoding='utf-8')
        with self.assertRaises(ValueError):pipeline.audit_run(self.root)
        self.assertFalse((self.run_path/'completion.json').exists())

    def test_analysis_outputs_cannot_be_overwritten(self):
        pipeline.generate_draws(self.root);pipeline.analyze(self.root)
        before=sha256(self.run_path/'analysis_manifest.json')
        with self.assertRaises(FileExistsError):pipeline.analyze(self.root)
        self.assertEqual(sha256(self.run_path/'analysis_manifest.json'),before)

    def test_multiplicity_sum_dtype_seed_and_ids_checked(self):
        good=np.stack([draw_multiplicities(7,0,i) for i in range(2)])
        pipeline.validate_chunk(np.arange(2,dtype=np.int64),good,7,0,2,0)
        cases=[(np.array([1,0],dtype=np.int64),good),
               (np.arange(2,dtype=np.int64),good.astype(np.int64)),
               (np.arange(2,dtype=np.int64),np.zeros_like(good)),
               (np.arange(2,dtype=np.int64),np.roll(good,1,axis=1))]
        for ids,weights in cases:
            with self.assertRaises(ValueError):pipeline.validate_chunk(ids,weights,7,0,2,0)


class CommandTests(unittest.TestCase):
    def test_changed_accepted_file_rejected_by_readiness_verification(self):
        from src.diagnostics.cal_group_bootstrap_v39 import preflight
        with workspace_temp() as d:
            root=Path(d);folder=root/preflight.CHECK;folder.mkdir(parents=True)
            locked=root/'locked.py';locked.write_text('a=1',encoding='utf-8')
            write_json(folder/'IMPLEMENTATION_MANIFEST.json',dict(files={'locked.py':sha256(locked)}),sealed=True)
            locked.write_text('a=2',encoding='utf-8')
            with self.assertRaises(ValueError):preflight.verify_readiness(root)

    def test_check_command_does_not_dispatch_actual_draws(self):
        from src.diagnostics.cal_group_bootstrap_v39 import preflight
        with patch.object(preflight,'check',return_value={'status':'synthetic_check'}), \
             patch.object(pipeline,'generate_draws',side_effect=AssertionError('No real draws')), redirect_stdout(io.StringIO()):
            run.main(['check'])

    def test_resume_only_allowed_for_draw_stage(self):
        with redirect_stdout(io.StringIO()), patch('sys.stderr',new_callable=io.StringIO):
            with self.assertRaises(SystemExit):run.main(['analyze','--resume'])


if __name__ == '__main__':
    unittest.main()
