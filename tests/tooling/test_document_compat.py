import json
import os
from pathlib import Path
import tempfile
import unittest
from tools.document_compat import legacy_documents,resolve_entries,sha256


class DocumentCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.safe_base=Path(__file__).resolve().parents[2]/'tools/_runtime/test_work'
        self.safe_base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=self.safe_base);self.root=Path(self.temp.name)
        self.target=self.root/'docs/protocols/EXAMPLE.md';self.target.parent.mkdir(parents=True)
        self.target.write_text('frozen example\n',encoding='utf-8')
        self.mapping=dict(documents=[dict(original_name='EXAMPLE.md',canonical_path='docs/protocols/EXAMPLE.md',legacy_runtime_path=True,strict_hash=True,sha256_before_move=sha256(self.target))])
    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.safe_base.resolve())
        self.temp.cleanup()
    def test_exact_copy_exists_only_during_command(self):
        before=sha256(self.target)
        with legacy_documents(self.root,self.mapping) as n:
            self.assertEqual(n,1);self.assertFalse(os.path.samefile(self.target,self.root/'EXAMPLE.md'))
            self.assertEqual((self.root/'EXAMPLE.md').read_bytes(),self.target.read_bytes())
        self.assertFalse((self.root/'EXAMPLE.md').exists());self.assertEqual(sha256(self.target),before)
    def test_foreign_root_document_is_never_overwritten(self):
        alias=self.root/'EXAMPLE.md';alias.write_text('user file',encoding='utf-8')
        with self.assertRaises(FileExistsError):
            with legacy_documents(self.root,self.mapping):pass
        self.assertEqual(alias.read_text(encoding='utf-8'),'user file')
    def test_changed_frozen_document_is_rejected(self):
        self.target.write_text('edited',encoding='utf-8')
        with self.assertRaises(ValueError):resolve_entries(self.root,self.mapping)
        self.assertFalse((self.root/'EXAMPLE.md').exists())
    def test_cleanup_after_child_error(self):
        with self.assertRaises(RuntimeError):
            with legacy_documents(self.root,self.mapping):raise RuntimeError('child failed')
        self.assertFalse((self.root/'EXAMPLE.md').exists());self.assertTrue(self.target.exists())
    def test_stale_recorded_link_is_recovered(self):
        runtime=self.root/'tools/_runtime/document_compat';runtime.mkdir(parents=True)
        alias=self.root/'EXAMPLE.md';alias.write_bytes(self.target.read_bytes());stat=alias.stat()
        (runtime/'links.json').write_text(json.dumps(dict(entries=[dict(name='EXAMPLE.md',canonical_path='docs/protocols/EXAMPLE.md',file_identity=[stat.st_dev,stat.st_ino],copy_sha256=sha256(alias))])),encoding='utf-8')
        with legacy_documents(self.root,self.mapping):self.assertTrue((self.root/'EXAMPLE.md').exists())
        self.assertFalse((self.root/'EXAMPLE.md').exists())
    def test_foreign_replacement_in_journal_is_preserved(self):
        runtime=self.root/'tools/_runtime/document_compat';runtime.mkdir(parents=True)
        (self.root/'EXAMPLE.md').write_text('foreign replacement',encoding='utf-8')
        (runtime/'links.json').write_text(json.dumps(dict(entries=[dict(name='EXAMPLE.md',canonical_path='docs/protocols/EXAMPLE.md')])),encoding='utf-8')
        with self.assertRaises(RuntimeError):
            with legacy_documents(self.root,self.mapping):pass
        self.assertEqual((self.root/'EXAMPLE.md').read_text(encoding='utf-8'),'foreign replacement')
    def test_outside_workspace_target_is_rejected(self):
        self.mapping['documents'][0]['canonical_path']='../../outside.md'
        with self.assertRaises(ValueError):resolve_entries(self.root,self.mapping)
    def test_concurrent_lease_is_rejected(self):
        with legacy_documents(self.root,self.mapping):
            with self.assertRaises(RuntimeError):
                with legacy_documents(self.root,self.mapping):pass


if __name__=='__main__':unittest.main()
