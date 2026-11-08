"""Serving only. No fitting, scaling, threshold selection or label access."""
import hashlib
import importlib.metadata
import importlib.util
import json
import platform
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
ROOT = APP.parent
HANDOFF = ROOT / 'deliverables/webapp_development_blueprint_2026-10-29_v1/model_handoff/rf36_webapp_handoff_2026-10-29_v1'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def verify(registry, bundle):
    if platform.python_version() != registry['runtime']['python']:
        raise RuntimeError('RUNTIME_MISMATCH: Python version')
    for package, version in registry['runtime']['packages'].items():
        if importlib.metadata.version(package) != version:
            raise RuntimeError('RUNTIME_MISMATCH: ' + package)
    for relative, expected in registry['dependencies'].items():
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or sha(path) != expected:
            raise RuntimeError('DEPENDENCY_HASH_MISMATCH: ' + relative)
    path = (ROOT / bundle['model_path']).resolve()
    if not path.is_relative_to(ROOT) or sha(path) != bundle['model_sha256']:
        raise RuntimeError('MODEL_HASH_MISMATCH')
    if float(bundle['threshold']).hex() != bundle['threshold_hex']:
        raise RuntimeError('THRESHOLD_MISMATCH')
    return path

def loader(registry, bundle, session_path, session_id):
    path = verify(registry, bundle)
    if bundle['family'] == 'RF36':
        location = ROOT / 'deliverables/rf36_offline_adapter_2026-10-30_v1/adapter.py'
        spec = importlib.util.spec_from_file_location('sealed_rf36', location)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        client = module.RF36OfflineAdapter(session_path, handoff_root=HANDOFF, worker_python=sys.executable)
        client.create_session(session_id, bundle['id'])
        def predict(rows, offset):
            request = dict(schema_version=registry['schema']['version'], columns=registry['schema']['feature_names'], rows=[dict(row_id=str(offset+i+1), features=row) for i, row in enumerate(rows)])
            return client.predict(session_id, f'chunk-{offset}', request)['predictions']
        return predict
    sys.path.insert(0, str(ROOT / 'results/rf_xgb_v44/runtime_preparation/packages'))
    sys.path.insert(1, str(ROOT))
    import numpy as np
    from src.experiments.rf_xgb_v44_p1.contracts import Mask115, outputs, audit_outputs
    arm = 'rf_fixed' if bundle['family'] == 'RF44' else 'xgb'
    if arm == 'rf_fixed':
        import joblib
        model = joblib.load(path)  # Registry allowlist + SHA verified before trusted deserialization.
        if list(model.named_steps) != ['mask', 'learner'] or type(model.named_steps['mask']) is not Mask115:
            raise RuntimeError('PIPELINE_MISMATCH')
        classes = model.classes_
        probability = model.predict_proba
    else:
        import xgboost as xgb
        if xgb.__version__ != registry['xgboost']:
            raise RuntimeError('RUNTIME_MISMATCH: xgboost')
        model = xgb.Booster(params={'nthread': 1})
        model.load_model(path)
        cfg = json.loads(model.save_config())['learner']
        if model.num_features() != 115 or cfg['learner_model_param']['num_class'] != '11' or cfg['objective']['name'] != 'multi:softprob':
            raise RuntimeError('NATIVE_MODEL_CONTRACT_MISMATCH')
        classes = np.arange(11)
        def probability(x):
            return model.predict(xgb.DMatrix(Mask115().transform(x), nthread=1))
    def predict(rows, offset):
        matrix = np.asarray(rows, dtype=np.float32)
        if matrix.ndim != 2 or matrix.shape[1] != 115 or not np.isfinite(matrix).all():
            raise RuntimeError('INVALID_FEATURES')
        p = probability(matrix)
        out = outputs(p, classes, arm)
        audit_outputs(p, classes, out)
        result = []
        for i in range(len(matrix)):
            score = float(out['scores'][i])
            candidate = int(out['candidate_class'][i])
            closed = int(out['closed_set'][i])
            alert = score >= bundle['threshold']
            result.append(dict(row_id=str(offset+i+1), assessment_status='assessed', attack_score=score, threshold=bundle['threshold'], is_alert=alert, closed_set_class_id=closed, closed_set_label=registry['classes'][closed], attack_candidate_class_id=candidate, attack_candidate_label=registry['classes'][candidate], attack_candidate_score=float(out['candidate_score'][i]), attack_class_margin=float(out['class_margin'][i]), gated_class_id=candidate if alert else 0, gated_label=registry['classes'][candidate if alert else 0]))
        return result
    return predict
