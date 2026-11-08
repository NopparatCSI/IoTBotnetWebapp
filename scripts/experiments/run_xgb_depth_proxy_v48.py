"""Verified, experiment-local XGBoost runtime for version48 only."""
from pathlib import Path
import hashlib,importlib.metadata,json,platform,runpy,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
folder=ROOT/'results/rf_xgb_v44/runtime_preparation';p=folder/'RUNTIME_LOCK.json';lock=json.loads(p.read_text(encoding='utf-8'))
if platform.python_version()!=lock['python']:raise ValueError('Python runtime changed')
for name,version in lock['base_versions'].items():
    if importlib.metadata.version(name)!=version:raise ValueError('Base package changed:'+name)
for rel,h in lock['files'].items():
    path=(folder/rel).resolve()
    if not path.is_relative_to(folder.resolve()):raise PermissionError('Runtime path escaped')
    with path.open('rb') as stream:actual=hashlib.file_digest(stream,'sha256').hexdigest()
    if actual!=h:raise ValueError('Pinned runtime changed:'+rel)
sys.path.insert(0,str(folder/'packages'))
if importlib.metadata.version('xgboost')!='3.0.5':raise ValueError('Pinned XGB3.0.5required')
module=sys.argv[1];sys.argv=sys.argv[1:]
if not module.startswith(('src.experiments.xgb_depth_proxy_v48','tests.experiments.xgb_depth_proxy_v48')):raise PermissionError('Only48modules')
runpy.run_module(module,run_name='__main__')
