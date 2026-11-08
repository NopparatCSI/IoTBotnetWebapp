from pathlib import Path
import copy
import gc
import os
import unittest
from unittest.mock import patch
import numpy as np
from src.common import ROOT,read_json,write_json
from src.benchmark_protocol import completion_record,verify_completion
from src.pilot_data import PilotData
from tests.test_data_protocol import workspace_temp
from tests_multidevice_v1.fixtures import synthetic_fixture
from multidevice_v1.protocol import prepare as base_prepare
from multidevice_batch_v1 import protocol,queue
from multidevice_batch_v1.storage import verify_archive,archive_json,restore_archive
from multidevice_batch_v1.job import run_job
from multidevice_batch_v1.outer import OuterData,supported_metrics,check_seal
from src.common import digest
from src.benchmark_protocol import sha256
from multidevice_batch_v1.aggregate import summarize


class BatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=workspace_temp();cls.folder=Path(cls.temp.__enter__());path,cfg,_=synthetic_fixture(cls.folder)
        cls.base=base_prepare(path);cls.base_path=Path(cfg['preparation_output'])
        # This fixture proof is synthetic metadata, not a claim about a real model gate.
        pilot=cls.folder/'synthetic_pilot_metadata'
        write_json(pilot/'run_summary.json',dict(status='complete_verified',profile='synthetic',implementation_lock_sha256=cls.base['sha256'],test_features_read=False))
        write_json(pilot/'pilot_gate.json',dict(passed=True,synthetic_fixture_only=True))
        completion_record(pilot,cls.base['sha256']);cls.pilot=pilot

    @classmethod
    def tearDownClass(cls):gc.collect();cls.temp.__exit__(None,None,None)

    def prepared(self,name):
        cfg=read_json(ROOT/'configs/multidevice_batch_v1.json')
        cfg.update(base_preparation=str(self.base_path),passed_pilot=str(self.pilot),preparation_output=str(self.folder/name/'preparation'),
            output_root=str(self.folder/name/'durable'),work_root=str(self.folder/name/'work'),storage_probe_manifest=None,
            reserve_bytes=0,archive_bytes_per_job=1024,scratch_factor=1.,archive_factor=1.)
        path=self.folder/name/'config.json';write_json(path,cfg)
        with patch.object(PilotData,'chunks',side_effect=AssertionError('No features during batch prepare')):protocol.prepare(path)
        return Path(cfg['preparation_output'])

    @staticmethod
    def fake_child(preparation,job,attempt,lock,outer,log):
        attempt.mkdir(parents=True)
        write_json(attempt/'run_summary.json',dict(status='complete_verified',profile='synthetic',fold_id=job['fold_id'],seed=job['seed'],test_features_read=outer,
            evaluation_scope='outer_test' if outer else 'development_only'))
        write_json(attempt/'overall_verification.json',dict(status='passed',test_features_read=outer))
        (attempt/'cache').mkdir();(attempt/'cache/fake.npy').write_bytes(b'synthetic cache')
        completion_record(attempt,lock['sha256'])

    def test_prepare_no_features_and_execute_guard(self):
        p=self.prepared('prepare_guard');self.assertEqual(protocol.verify(p)['jobs'],27)
        self.assertEqual(queue.status(p)['completed'],0)
        with patch('pathlib.Path.open',side_effect=AssertionError('Execute guard precedes any file read')):
            with self.assertRaises(PermissionError):queue.run(p)
        self.assertFalse(Path(read_json(p/'batch_lock.json')['config']['output_root']).exists())

    def test_resume_skips_complete_and_continues(self):
        p=self.prepared('resume');state=queue.run(p,True,limit_jobs=1,launcher=self.fake_child)
        archive=state['jobs'][0]['archive'];before=Path(archive).read_bytes()
        with patch.object(queue,'run_child',side_effect=self.fake_child) as child:
            state=queue.run(p,True,limit_jobs=1)
            self.assertEqual(child.call_count,1)
        self.assertEqual(sum(j['status']=='complete' for j in state['jobs']),2)
        self.assertEqual(Path(archive).read_bytes(),before)
        with self.assertRaises(ValueError):queue.run(p,True,with_outer_test=True,launcher=self.fake_child)

    def test_recover_completion_without_refit_after_pack_interruption(self):
        p=self.prepared('pack_crash')
        with patch.object(queue,'pack_job',side_effect=OSError('simulated interrupted packaging')):
            with self.assertRaises(OSError):queue.run(p,True,limit_jobs=1,launcher=self.fake_child)
        with patch.object(queue,'run_child',side_effect=AssertionError('Completed job must not refit')):
            state=queue.run(p,True,limit_jobs=1)
        self.assertEqual(state['jobs'][0]['status'],'complete');self.assertEqual(len(state['jobs'][0]['attempts']),1)

    def test_recover_archive_before_cleanup(self):
        p=self.prepared('cleanup_crash')
        with patch.object(queue,'checked_cleanup',side_effect=OSError('simulated cleanup interruption')):
            with self.assertRaises(OSError):queue.run(p,True,limit_jobs=1,launcher=self.fake_child)
        with patch.object(queue,'run_child',side_effect=AssertionError('Archive must recover without refit')):
            state=queue.run(p,True,limit_jobs=1)
        self.assertEqual(state['jobs'][0]['status'],'complete')

    def test_incomplete_attempt_preserved_retry_new_folder(self):
        p=self.prepared('incomplete')
        def fail(preparation,job,attempt,lock,outer,log):
            attempt.mkdir(parents=True);(attempt/'partial.txt').write_text('preserve');raise RuntimeError('simulated interruption')
        with self.assertRaises(RuntimeError):queue.run(p,True,limit_jobs=1,launcher=fail)
        state=queue.run(p,True,limit_jobs=1,launcher=self.fake_child);job=state['jobs'][0]
        self.assertEqual(len(job['attempts']),2);self.assertTrue((Path(job['attempts'][0]['output'])/'partial.txt').exists())

    def test_corruption_stops_before_any_fit(self):
        p=self.prepared('corrupt');state=queue.run(p,True,limit_jobs=1,launcher=self.fake_child)
        with Path(state['jobs'][0]['archive']).open('ab') as stream:stream.write(b'corruption')
        with patch.object(queue,'run_child',side_effect=AssertionError('No refit after corrupt completed archive')):
            with self.assertRaises(ValueError):queue.run(p,True,limit_jobs=1)

    def test_low_disk_stops_before_fit(self):
        p=self.prepared('low_disk')
        with patch('multidevice_batch_v1.protocol.free_bytes',return_value=0):
            with patch.object(queue,'run_child',side_effect=AssertionError('No fit without enough disk')):
                with self.assertRaises(OSError):queue.run(p,True,limit_jobs=1)
        self.assertFalse(queue.status(p)['real_training_started'])

    def test_live_and_stale_leases(self):
        p=self.folder/'lease_test.json';write_json(p,dict(pid=os.getpid(),token='live'))
        with self.assertRaises(RuntimeError):
            with queue.lease(p):pass
        self.assertEqual(read_json(p)['token'],'live')
        with patch.object(queue,'process_alive',return_value=False):
            with queue.lease(p):self.assertEqual(read_json(p)['pid'],os.getpid())
        self.assertFalse(p.exists());self.assertTrue(list(self.folder.glob('lease_test.json.stale.*')))

    def test_active_worker_prevents_resume(self):
        p=self.prepared('worker_live');lock,state,path=queue.load_state(p,create=True)
        write_json(path.parent/'worker.lease.json',dict(pid=os.getpid(),token='active'))
        with self.assertRaises(RuntimeError):queue.run(p,True,launcher=self.fake_child)

    def test_outer_explicit_guard_and_missing_class_na(self):
        with patch('pathlib.Path.open',side_effect=AssertionError('No access before explicit outer authorization')):
            with self.assertRaises(PermissionError):OuterData(authorized=False)
        truth=np.array([0,0,1,1],dtype=np.uint8);v=supported_metrics(truth,truth)
        self.assertEqual(v['macro_f1_supported'],1.);self.assertEqual(len(v['absent_classes']),9)

    def test_outer_reader_refuses_changed_freeze_and_non_test_sources(self):
        job=self.folder/'outer_guard';job.mkdir();write_json(job/'thresholds.json',dict(frozen=True))
        seal=dict(row_manifest_sha256='synthetic',files={'thresholds.json':sha256(job/'thresholds.json')});seal['sha256']=digest(seal)
        check_seal(job,seal)
        # Call the access guard on a minimal object, so no source can be opened first.
        reader=object.__new__(OuterData);reader.root=self.folder/'synthetic_data';reader.inventory={'Device_00/benign_traffic.csv':{}}
        reader.manifest={'devices':{'Device_00':'test','Device_01':'train'}};reader.job=job;reader.seal=seal
        with self.assertRaises(PermissionError):reader.guard('Device_01/benign_traffic.csv')
        write_json(job/'thresholds.json',dict(frozen=False))
        with self.assertRaises(ValueError):reader.guard('Device_00/benign_traffic.csv')

    def test_protocol_tampering_fails_before_launcher(self):
        p=self.prepared('tampering');cfg=self.folder/'tampering/config.json';saved=cfg.read_bytes()
        try:
            cfg.write_bytes(saved+b' ')
            with patch.object(queue,'run_child',side_effect=AssertionError('No fit after lock drift')):
                with self.assertRaises(ValueError):queue.run(p,True)
        finally:cfg.write_bytes(saved)

    def test_synthetic_other_fold_seed_development_and_outer_subprocess(self):
        p=self.prepared('integration');lock=read_json(p/'batch_lock.json');work=Path(lock['config']['work_root'])
        dev=work/'fold_02_seed_43/attempt_001';observed=[];real_chunks=PilotData.chunks
        def synthetic_only(instance,source):
            self.assertIn('synthetic_data',instance.root.parts)
            role=instance.manifest['devices'][source.split('/')[0]];observed.append(role)
            self.assertNotEqual(role,'test');yield from real_chunks(instance,source)
        with patch.object(PilotData,'chunks',synthetic_only):
            summary=run_job(self.base_path,'fold_02',43,dev,lock['sha256'],execute=True)
        self.assertEqual(summary['fold_id'],'fold_02');self.assertEqual(summary['seed'],43)
        self.assertFalse(summary['test_features_read']);self.assertFalse(summary['real_training_performed'])
        self.assertTrue(verify_completion(dev,lock['sha256']));self.assertNotIn('test',observed)
        # Use a separate preparation/output root for the explicit outer-test queue scope.
        p2=self.prepared('outer_integration');state=queue.run(p2,True,with_outer_test=True,limit_jobs=1)
        self.assertEqual(state['jobs'][0]['status'],'complete');archive=state['jobs'][0]['archive'];manifest=verify_archive(archive)
        summary=archive_json(archive,'run_summary.json',manifest);self.assertTrue(summary['test_features_read']);self.assertFalse(summary['real_training_performed'])
        result=archive_json(archive,'outer_test/verification.json',manifest);self.assertEqual(result['detection_points_recounted'],120)
        self.assertTrue(result['models_and_thresholds_unchanged']);self.assertFalse(result['refit_performed'])
        report=summarize(p2);self.assertEqual(report['status'],'partial');self.assertEqual(report['completed_jobs'],1)
        self.assertEqual(report['scope'],'outer_test')
        self.assertTrue(restore_archive(archive,self.folder/'restored_outer'))
        # Keep a compact witness outside the disposable synthetic fixture, never real model outputs.
        write_json(ROOT/'results/multidevice_batch_checks_v1/synthetic_integration.json',dict(development=dict(fold_id='fold_02',seed=43,test_features_read=False),
            outer_summary=summary,outer_verification=result,aggregate=report,synthetic_paths_only=True,archive_roundtrip=True))


if __name__=='__main__':unittest.main(verbosity=2)
