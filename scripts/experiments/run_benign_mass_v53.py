"""Use the frozen44 experiment-local native runtime for53."""
from pathlib import Path
import hashlib,importlib.metadata,json,platform,runpy,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));folder=ROOT/'results/rf_xgb_v44/runtime_preparation';lock=json.loads((folder/'RUNTIME_LOCK.json').read_text(encoding='utf-8'))
assert platform.python_version()==lock['python']
for name,v in lock['base_versions'].items():assert importlib.metadata.version(name)==v
for rel,h in lock['files'].items():
    with (folder/rel).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,rel
sys.path.insert(0,str(folder/'packages'));assert importlib.metadata.version('xgboost')=='3.0.5'
module=sys.argv[1];sys.argv=sys.argv[1:]
if not module.startswith('src.experiments.xgb_benign_mass_v53'):raise PermissionError('53modulesonly')
runpy.run_module(module,run_name='__main__')
