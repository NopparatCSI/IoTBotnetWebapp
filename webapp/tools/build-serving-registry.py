"""Freeze trusted local artifacts; reads metadata only, never FIT/CAL/EVAL arrays."""
import hashlib
import json
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
HANDOFF = ROOT / 'deliverables/webapp_development_blueprint_2026-10-29_v1/model_handoff/rf36_webapp_handoff_2026-10-29_v1'
def read(p): return json.loads(p.read_text('utf-8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
audit = read(Path('D:/ProjectFinal4Y/docs/WEBAPP_IT_MULTIMODEL_SOURCE_AUDIT_2026-11-03.json'))
expected = {(r['model'], r['fold']): r['expected_sha256'] for r in audit['model_joblib_hash_checks']}
base = read(HANDOFF / 'bundle_registry.json')
cutoffs = read(ROOT / 'results/rf_xgb_v44/P3_P5_001/cutoffs.json')
bundles = []
for b in base['bundles']:
    path = HANDOFF / b['model_path']
    assert sha(path) == expected['RF36', b['fold_id']]
    bundles.append(dict(id=b['bundle_id'], family='RF36', fold=b['fold_id'], model_path=str(path.relative_to(ROOT)), model_sha256=sha(path), threshold=b['threshold'], threshold_hex=b['threshold_hex'], adapter='sealed-rf36-offline-v1'))
for family, arm in [('RF44', 'rf_fixed'), ('XGBoost44', 'xgb')]:
    for fold in ['inner_00', 'inner_01', 'inner_02']:
        folder = ROOT / f'results/rf_xgb_v44/P3_P5_001/models/{fold}/{arm}'
        assert sha(folder / 'model.joblib') == expected[family, fold]
        c = next(c for c in cutoffs if c['fold_id'] == fold and c['arm'] == arm)
        path = folder / ('model.ubj' if arm == 'xgb' else 'model.joblib')
        bundles.append(dict(id=f'{family.lower()}-{fold}-cal4-v1', family=family, fold=fold, model_path=str(path.relative_to(ROOT)), model_sha256=sha(path), reference_joblib_sha256=expected[family, fold], threshold=c['threshold'], threshold_hex=c['threshold_hex'], adapter='native-ubj-mask115-v1' if arm == 'xgb' else 'saved-rf44-pipeline-v1'))
dependencies = [HANDOFF / 'feature_schema.json', HANDOFF / 'class_schema.json', ROOT / 'src/experiments/rf_xgb_v44_p1/contracts.py', ROOT / 'src/experiments/rf_xgb_v44_p1/native.py', ROOT / 'src/experiments/rf_xgb_v44/feasibility.py', ROOT / 'results/rf_xgb_v44/P3_P5_001/cutoffs.json']
adapter = ROOT / 'deliverables/rf36_offline_adapter_2026-10-30_v1'
dependencies += [adapter / f for f in ['adapter.py', 'worker.py', 'package_verifier.py', 'TRUST.json', 'RELEASE_CODE.json']]
lock_path = ROOT / 'results/rf_xgb_v44/runtime_preparation/RUNTIME_LOCK.json'
lock = read(lock_path)
dependencies.append(lock_path)
for relative, digest in lock['files'].items():
    if relative.startswith('packages/xgboost/'):
        path = lock_path.parent / relative
        assert sha(path) == digest, relative
        dependencies.append(path)
result = dict(version='it-console-offline-v1', bundles=bundles, runtime=base['tested_runtime'], xgboost='3.0.5', schema=read(HANDOFF / 'feature_schema.json'), classes=read(HANDOFF / 'class_schema.json')['class_names'], dependencies={str(p.relative_to(ROOT)): sha(p) for p in dependencies}, active_bundle_id=None, production_ready=False, ae_enabled=False)
out = APP / 'releases/it-console-v1/serving-registry.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
print(json.dumps(dict(bundles=len(bundles), dependencies=len(dependencies), registry_sha256=sha(out))))
