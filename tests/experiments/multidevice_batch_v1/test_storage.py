from pathlib import Path
import unittest
import gzip
import sys
from unittest.mock import patch
from src.common import write_json,read_json
from src.benchmark_protocol import completion_record,verify_completion
from tests.test_data_protocol import workspace_temp
from multidevice_batch_v1.storage import pack_job,verify_archive,restore_archive,checked_cleanup,reclaim_old_numeric_caches,safe_member


class StorageTests(unittest.TestCase):
    def job(self,root):
        job=Path(root)/'work/fold_01_seed_42/attempt_001';job.mkdir(parents=True)
        write_json(job/'run_summary.json',dict(status='complete_verified',profile='synthetic'))
        (job/'model.bin').write_bytes(b'fake synthetic model'*100)
        (job/'cache').mkdir();(job/'cache/temporary.npy').write_bytes(b'cache only'*100)
        completion_record(job,'protocol');return job

    def test_archive_roundtrip_restore_and_verified_cleanup(self):
        with workspace_temp() as t:
            root=Path(t);job=self.job(root);archive=root/'durable/job.tar.gz'
            pack_job(job,archive,'protocol');self.assertTrue(verify_archive(archive)['files'])
            self.assertTrue(restore_archive(archive,root/'restored'))
            self.assertFalse((root/'restored/cache').exists())
            receipt=checked_cleanup(job,root/'work',archive,'protocol');self.assertFalse(job.exists());self.assertEqual(receipt['status'],'cleaned_after_archive_verification')

    def test_corrupt_archive_cannot_trigger_cleanup(self):
        with workspace_temp() as t:
            root=Path(t);job=self.job(root);archive=root/'job.tar.gz';pack_job(job,archive,'protocol')
            with archive.open('ab') as f:f.write(b'corruption')
            with self.assertRaises(ValueError):checked_cleanup(job,root/'work',archive,'protocol')
            self.assertTrue((job/'model.bin').exists())

    def test_changed_output_or_wrong_root_cannot_be_removed(self):
        with workspace_temp() as t:
            root=Path(t);job=self.job(root);archive=root/'job.tar.gz';pack_job(job,archive,'protocol')
            with self.assertRaises(PermissionError):checked_cleanup(root,root/'work',archive,'protocol')
            (job/'model.bin').write_bytes(b'changed')
            with self.assertRaises(ValueError):checked_cleanup(job,root/'work',archive,'protocol')
            self.assertTrue(job.exists())

    def test_cleanup_refuses_attempt_root_link_before_resolving(self):
        with workspace_temp() as t:
            root=Path(t);job=self.job(root);original=Path.is_symlink
            def linked(path):return True if path==job else original(path)
            with patch.object(Path,'is_symlink',linked):
                with self.assertRaises(PermissionError):checked_cleanup(job,root/'work',root/'absent.tar.gz','protocol')
            self.assertTrue(job.exists())

    def test_existing_archive_is_idempotent_and_missing_sidecar_recovers(self):
        with workspace_temp() as t:
            root=Path(t);job=self.job(root);archive=root/'job.tar.gz';a=pack_job(job,archive,'protocol')
            self.assertEqual(a,pack_job(job,archive,'protocol'))
            Path(str(archive)+'.json').unlink();b=pack_job(job,archive,'protocol')
            self.assertEqual(a['files'],b['files']);verify_archive(archive)

    def test_archive_path_rejects_traversal(self):
        for name in ['../secret','/root','C:/data','a\\b']:
            with self.assertRaises(ValueError):safe_member(name)

    def test_only_excluded_old_non_test_x_caches_are_archived(self):
        with workspace_temp() as t:
            root=Path(t)
            for seed in [42,43]:
                job=root/f'results/benchmark_binary_v1/fold_01/seed_{seed}/attempt_001';job.mkdir(parents=True)
                (job/'model.bin').write_bytes(b'preserved')
                for role in ['validation_model','test']:
                    (job/'cache'/role).mkdir(parents=True);(job/'cache'/role/'x.npy').write_bytes(b'identical fixture cache'*1000)
                completion_record(job,'old')
            result=reclaim_old_numeric_caches(root,root/'results/archive',sys.maxsize,execute=True)
            self.assertEqual(result['files_archived_this_run'],2)
            self.assertEqual(len(list((root/'results/archive/objects').glob('*.gz'))),1)
            for r in read_json(root/'results/archive/registry.json')['files']:
                self.assertFalse(Path(r['original_path']).exists())
                with gzip.open(r['archive_path'],'rb') as f:self.assertEqual(f.read(),b'identical fixture cache'*1000)
            for seed in [42,43]:
                job=root/f'results/benchmark_binary_v1/fold_01/seed_{seed}/attempt_001'
                self.assertTrue((job/'cache/test/x.npy').exists());self.assertTrue(verify_completion(job,'old'))


if __name__=='__main__':unittest.main(verbosity=2)
