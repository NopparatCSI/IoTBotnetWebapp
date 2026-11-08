"""Load only the pinned experiment-local XGBoost; preserve the base environment."""
from pathlib import Path
import hashlib,json,runpy,sys
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root))
runtime=root/'results/rf_xgb_v44/runtime_preparation'
lock=json.loads((runtime/'RUNTIME_LOCK.json').read_text(encoding='utf-8'))
for rel,h in lock['files'].items():
    with (runtime/rel).open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=h:raise ValueError('Experiment-local runtime changed: '+rel)
sys.path.insert(0,str(runtime/'packages'))
module=sys.argv[1];sys.argv=sys.argv[1:]
if not module.startswith(('src.experiments.rf_xgb_v44','tests.experiments.rf_xgb_v44')):raise PermissionError('Only v44 modules allowed')
runpy.run_module(module,run_name='__main__')
