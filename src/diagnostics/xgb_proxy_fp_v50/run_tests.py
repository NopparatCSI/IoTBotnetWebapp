from pathlib import Path
import io,sys,unittest
from .run import ROOT,BASE,sources,numeric_guard,put

BASE.mkdir(exist_ok=True)
if (BASE/'synthetic_test_record.json').exists():raise FileExistsError('Preserveprior50testattempt; newrevisionrequired')
before=sources();scratch=BASE/'synthetic_tests';allowed=scratch/'scores.npz';opened=numeric_guard(ROOT,[allowed])
probe=BASE/'__denied_probe__.npy';denied=False
try:probe.open('rb')
except PermissionError:denied=True
assert denied
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/diagnostics/xgb_proxy_fp_v50'),pattern='test_*.py');stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
after=sources();record=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful() and before==after,
    source_hashes_before=before,source_hashes_after=after,real_score_arrays_opened=False,real_training_started=False,denial_probe_blocked=denied,
    synthetic_numeric_paths=sorted(set(opened)),output=stream.getvalue())
put(BASE/'synthetic_test_record.json',record);print(stream.getvalue());raise SystemExit(0 if record['successful'] else 1)
