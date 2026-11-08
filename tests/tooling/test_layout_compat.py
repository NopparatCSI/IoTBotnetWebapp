import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from tools.layout_compat import legacy_layout,load_layout,sha256,translate_arguments


class LayoutCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.base=Path(__file__).resolve().parents[2]/'tools/_runtime/layout_test_work'
        self.base.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=self.base);self.root=Path(self.temp.name)
        canonical=self.root/'src/experiments/example';canonical.mkdir(parents=True)
        (canonical/'__init__.py').write_text('',encoding='utf-8')
        (canonical/'run.py').write_text('from pathlib import Path\nROOT=Path(__file__).resolve().parents[1]\n',encoding='utf-8')
        self.data=dict(directories=[dict(original_path='example',canonical_path='src/experiments/example')],files=[])
        for name in ['__init__.py','run.py']:
            p=canonical/name
            self.data['files'].append(dict(original_path='example/'+name,canonical_path=p.relative_to(self.root).as_posix(),strict_hash=True,sha256_before_move=sha256(p)))
    def tearDown(self):
        assert self.root.resolve().is_relative_to(self.base.resolve());self.temp.cleanup()
    def test_legacy_import_retains_original_module_name_and_root(self):
        with legacy_layout(self.root,self.data):
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
            code="from example.run import ROOT; from pathlib import Path; assert ROOT==Path.cwd()"
            r=subprocess.run([sys.executable,'-c',code],cwd=self.root,env=env,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
        self.assertFalse((self.root/'example').exists())
        self.assertTrue((self.root/'src/experiments/example/run.py').exists())
    def test_foreign_file_is_not_overwritten(self):
        old=self.root/'example/run.py';old.parent.mkdir();old.write_text('user file',encoding='utf-8')
        with self.assertRaises(FileExistsError):
            with legacy_layout(self.root,self.data):pass
        self.assertEqual(old.read_text(encoding='utf-8'),'user file')
        self.assertFalse((old.parent/'__init__.py').exists())
    def test_exception_cleans_only_owned_files(self):
        with self.assertRaises(RuntimeError):
            with legacy_layout(self.root,self.data):raise RuntimeError('child failed')
        self.assertFalse((self.root/'example').exists())
    def test_new_output_is_preserved_without_recursive_deletion(self):
        with legacy_layout(self.root,self.data):
            (self.root/'example/user_output.txt').write_text('keep',encoding='utf-8')
        self.assertEqual((self.root/'example/user_output.txt').read_text(encoding='utf-8'),'keep')
        self.assertFalse((self.root/'example/run.py').exists())
    def test_shared_src_directory_is_preserved(self):
        p=self.root/'src/core/common.py';p.parent.mkdir();p.write_text('value=1',encoding='utf-8')
        data=dict(directories=[],files=[dict(original_path='src/common.py',canonical_path='src/core/common.py',strict_hash=True,sha256_before_move=sha256(p))])
        with legacy_layout(self.root,data):self.assertTrue((self.root/'src/common.py').is_file())
        self.assertTrue(p.exists());self.assertTrue((self.root/'src').is_dir())
        self.assertFalse((self.root/'src/common.py').exists())
    def test_changed_frozen_source_is_rejected(self):
        (self.root/'src/experiments/example/run.py').write_text('edited',encoding='utf-8')
        with self.assertRaises(ValueError):load_layout(self.root,self.data)
    def test_outside_target_is_rejected(self):
        self.data['files'][0]['canonical_path']='../../outside.py'
        with self.assertRaises(ValueError):load_layout(self.root,self.data)
    def test_concurrent_project_command_is_rejected(self):
        with legacy_layout(self.root,self.data):
            with self.assertRaises(RuntimeError):
                with legacy_layout(self.root,self.data):pass
    def test_canonical_module_name_maps_to_original_pickle_namespace(self):
        args=translate_arguments(self.root,['-m','src.experiments.example.run','--help'],self.data)
        self.assertEqual(args,['-m','example.run','--help'])
    def test_canonical_script_maps_to_original_path(self):
        args=translate_arguments(self.root,['src/experiments/example/run.py'],self.data)
        self.assertEqual(args,['example/run.py'])
    def test_canonical_unittest_directory_maps_to_original(self):
        args=translate_arguments(self.root,['-m','unittest','discover','-s','src/experiments/example','-p','run.py'],self.data)
        self.assertEqual(args,['-m','unittest','example.run'])
    def test_canonical_unittest_module_maps_to_legacy_namespace(self):
        args=translate_arguments(self.root,['-m','unittest','src.experiments.example.run','-v'],self.data)
        self.assertEqual(args,['-m','unittest','example.run','-v'])


if __name__=='__main__':unittest.main()
