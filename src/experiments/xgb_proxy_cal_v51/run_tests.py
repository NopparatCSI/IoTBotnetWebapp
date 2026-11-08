import io,unittest
from .run import BASE,ROOT,sources
from src.diagnostics.xgb_proxy_fp_v50.run import numeric_guard,put

BASE.mkdir(exist_ok=True)
if (BASE/'synthetic_test_record.json').exists():raise FileExistsError('Preserve51tests')
before=sources();numeric_guard(ROOT,[]);blocked=False
try:(BASE/'__denied__.npz').open('rb')
except PermissionError:blocked=True
assert blocked
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/experiments/xgb_proxy_cal_v51'),pattern='test_*.py');stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);after=sources()
put(BASE/'synthetic_test_record.json',dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
    successful=result.wasSuccessful() and before==after,source_hashes_before=before,source_hashes_after=after,real_arrays_opened=False,
    denial_probe_blocked=blocked,output=stream.getvalue()))
print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() and before==after else 1)
