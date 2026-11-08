"""Read-only model/source checks; run through project.py."""
from pathlib import Path
import json,hashlib

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    out=ROOT/'docs/organization/migration_v3'
    layout=json.loads((ROOT/'configs/compat/runtime_layout.json').read_text(encoding='utf-8'))
    immutable=0;maintenance_changes=[]
    for row in layout['files']:
        current=sha(ROOT/row['canonical_path'])
        assert current==sha(ROOT/row['original_path'])
        if row['strict_hash']:assert current==row['sha256_before_move'];immutable+=1
        elif current!=row['sha256_before_move']:maintenance_changes.append(row['canonical_path'])
    old=json.loads((ROOT/'docs/organization/PLAN.json').read_text(encoding='utf-8'))
    for rel,h in old['protected_file_hashes'].items():assert sha(ROOT/rel)==h,rel
    from src.common import ROOT as actual_root
    assert actual_root==ROOT
    from coverage_diagnostics_v14.main import verify
    v14=verify()
    from rf_masked_weights_v13.common import verify as verify13
    v13=verify13()
    from rf_multical_v5.common import dataset_unchanged
    dataset_unchanged()
    # Verify that old serialized pipeline names still import and load.
    import joblib
    reference=json.loads((ROOT/'CURRENT_RESEARCH_REFERENCE.json').read_text(encoding='utf-8'))
    model=joblib.load(reference['models'][0]['model_path'])
    mask=model.named_steps['mask'];rf=model.named_steps['rf']
    assert type(mask).__module__=='rf_group_mask_v10.pipeline'
    assert rf.n_estimators==300 and rf.n_features_in_==115 and len(rf.classes_)==11
    record=dict(status='passed',runtime_source_files_checked=len(layout['files']),immutable_source_metadata_files_unchanged=immutable,maintenance_test_files_updated=maintenance_changes,
        original_protected_hashes_unchanged=len(old['protected_file_hashes']),V14_bindings_verified=len(v14['bindings']),V13_and_parents_verified=True,V13_experiment_sha256=v13['sha256'],
        dataset_supplied25_extracted89_unchanged=True,legacy_src_ROOT_preserved=True,current_model_loaded_without_retraining=True,loaded_pipeline_class=type(mask).__module__+'.'+type(mask).__name__,
        legacy_module_names_preserved=True,training_or_prediction_started=False)
    (out/'LEGACY_CHECKS.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record),flush=True)


if __name__=='__main__':main()
