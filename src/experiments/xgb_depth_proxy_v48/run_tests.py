from pathlib import Path
import io,json,os,sys,unittest
from .common import put,sha
from .control import source_hashes,assert_test_workspace_unsealed

ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'results/xgb_depth_proxy_v48';BASE.mkdir(exist_ok=True)
assert_test_workspace_unsealed(BASE)
attempt=1
while (BASE/f'synthetic_test_output_{attempt:03d}.txt').exists():attempt+=1
if (BASE/'synthetic_test_record.json').exists():(BASE/'synthetic_test_record.json').rename(BASE/f'synthetic_test_record_{attempt-1:03d}.json')
scratch=BASE/'synthetic_tests/current'
if scratch.exists():
    destination=BASE/f'synthetic_tests/attempt_{attempt-1:03d}'
    assert scratch.resolve().is_relative_to(BASE.resolve()) and destination.resolve().is_relative_to(BASE.resolve())
    scratch.rename(destination)
scratch.mkdir(parents=True,exist_ok=False)
before=source_hashes()
opened=[];denied=[];numeric={'.npy','.npz','.csv','.joblib','.ubj','.pkl','.pickle'}
def audit_hook(event,args):
    if event!='open' or not args or not isinstance(args[0],(str,bytes,os.PathLike)):return
    p=Path(os.fsdecode(args[0])).resolve()
    if p.suffix.lower() not in numeric:return
    if p.is_relative_to(ROOT) and not p.is_relative_to(scratch):
        denied.append(str(p));raise PermissionError('Synthetic tests may not open project numerical data:'+str(p))
    if p.is_relative_to(scratch):opened.append(p.relative_to(scratch).as_posix())
sys.addaudithook(audit_hook)
buf=io.StringIO();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/experiments/xgb_depth_proxy_v48'));r=unittest.TextTestRunner(stream=buf,verbosity=2).run(suite)
(BASE/f'synthetic_test_output_{attempt:03d}.txt').write_text(buf.getvalue(),encoding='utf-8')
put(BASE/'synthetic_test_record.json',dict(tests_run=r.testsRun,successful=r.wasSuccessful(),failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),attempt=attempt,
    data_scope='synthetic_testroot_only',project_numerical_reads_outside_testroot=denied,synthetic_numerical_file_events=len(opened),
    native300round_depths_tested=[3,6],end_to_end_synthetic_rounds=3,real_training_started=False,real_arrays_opened=False,
    source_test_hashes_before=before,source_test_hashes_after=source_hashes()))
put(BASE/f'synthetic_access_receipt_{attempt:03d}.json',dict(synthetic_open_events=opened,denied_project_numerical_paths=denied,real_model_imports_or_loads=False))
print(buf.getvalue());raise SystemExit(not r.wasSuccessful())
