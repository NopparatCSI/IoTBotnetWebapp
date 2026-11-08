from pathlib import Path
import io,sys,unittest
from .run import ROOT,BASE,sources
from src.experiments.xgb_depth_proxy_v48.common import put
BASE.mkdir(exist_ok=True);scratch=(BASE/'synthetic_tests').resolve()
if (BASE/'synthetic_test_record.json').exists():raise FileExistsError('Preserve53testattempt')
def guard(event,args):
    if event!='open' or not isinstance(args[0],(str,bytes,Path)):return
    p=Path(args[0]).resolve()
    if p.is_relative_to(ROOT) and p.suffix.lower() in {'.npy','.npz','.ubj','.joblib','.pkl','.csv'} and not p.is_relative_to(scratch):raise PermissionError('53syntheticonly')
sys.addaudithook(guard);before=sources();blocked=False
try:(BASE/'__denied__.npy').open('rb')
except PermissionError:blocked=True
assert blocked
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/experiments/xgb_benign_mass_v53'),pattern='test_*.py');s=io.StringIO();r=unittest.TextTestRunner(stream=s,verbosity=2).run(suite);after=sources()
put(BASE/'synthetic_test_record.json',dict(tests_run=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful() and before==after,
    source_hashes_before=before,source_hashes_after=after,real_training_started=False,real_arrays_opened=False,denial_probe_blocked=blocked,output=s.getvalue()))
print(s.getvalue());raise SystemExit(0 if r.wasSuccessful() and before==after else 1)
