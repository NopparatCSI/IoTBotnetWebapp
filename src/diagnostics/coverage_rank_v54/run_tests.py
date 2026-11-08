import io,unittest
from .run import BASE,ROOT,sources
from src.diagnostics.xgb_proxy_fp_v50.run import numeric_guard,put
BASE.mkdir(exist_ok=True)
if (BASE/'synthetic_test_record.json').exists():raise FileExistsError('Preserve54synthetictestattempt')
before=sources();opened=numeric_guard(ROOT,[]);blocked=False
try:(BASE/'__denied__.npy').open('rb')
except PermissionError:blocked=True
assert blocked
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/diagnostics/coverage_rank_v54'),pattern='test_*.py');s=io.StringIO();r=unittest.TextTestRunner(stream=s,verbosity=2).run(suite);after=sources()
put(BASE/'synthetic_test_record.json',dict(tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful() and before==after,
    source_hashes_before=before,source_hashes_after=after,real_arrays_opened=False,real_training_started=False,denial_probe_blocked=blocked,numeric_open_paths=opened,output=s.getvalue()))
print(s.getvalue());raise SystemExit(0 if r.wasSuccessful() and before==after else 1)
