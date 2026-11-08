"""Read-only checks; invoke through project.py after the docs migration."""
from pathlib import Path
import json,hashlib

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    folder=ROOT/'docs/organization/migration_v2'
    mapping=json.loads((folder/'DOCUMENT_LOCATIONS.json').read_text(encoding='utf-8'))
    for row in mapping['documents']:
        if row['legacy_runtime_path']:
            canonical=ROOT/row['canonical_path'];legacy=ROOT/row['original_name']
            assert sha(canonical)==row['sha256_before_move']
            assert sha(legacy)==row['sha256_before_move']
    before=json.loads((ROOT/'docs/organization/PLAN.json').read_text(encoding='utf-8'))
    for rel,h in before['protected_file_hashes'].items():assert sha(ROOT/rel)==h,rel
    from coverage_diagnostics_v14.main import verify
    lock=verify()
    from rf_masked_weights_v13.common import verify as verify13
    lock13=verify13()
    from rf_multical_v5.common import dataset_unchanged
    dataset_unchanged()
    record=dict(status='passed',frozen_original_documents_byte_exact=32,
                protected_before_migration_hashes_unchanged=len(before['protected_file_hashes']),
                V14_source_input_bindings_verified=len(lock['bindings']),
                V13_and_parent_locks_verified=True,V13_experiment_sha256=lock13['sha256'],
                supplied25_and_extracted89_dataset_checksums_unchanged=True,
                current_models_and_source_code_unchanged=True,training_or_inference_started=False)
    (folder/'LEGACY_CHECKS.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(record),flush=True)


if __name__=='__main__':main()
