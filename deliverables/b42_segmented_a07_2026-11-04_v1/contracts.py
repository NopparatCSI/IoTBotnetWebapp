"""Immutable acquisition contracts. Standard library only; no model/data imports."""
from dataclasses import dataclass, field
from pathlib import Path
import hashlib
import json
import platform
import sys

RELEASE = 'https://archive.ics.uci.edu/static/public/516/kitsune+network+attack+dataset.zip'
MEMBERS = ('mirai/Mirai_pcap.pcap.gz', 'mirai/Mirai_labels.csv.gz')

class Reject(Exception):
    def __init__(self, code, detail=''):
        self.code = code
        self.detail = detail
        super().__init__(code + (': ' + detail if detail else ''))

def need(condition, code, detail=''):
    if not condition:
        raise Reject(code, detail)

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for part in iter(lambda: stream.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()

def write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')

def code_bindings():
    here = Path(__file__).resolve().parent
    names = ('contracts.py','receiver.py','packet_reader.py','pair_check.py','independent_validator.py','cli.py',
             'extractor.py','feature_oracle.py','extract_pipeline.py',
             'reorderer.py','independent_order.py','durable_session.py','admission.py','raw_packet_reader.py','raw_reference_reader.py','replay_ordered.py')
    result = {str(here / n): digest(here / n) for n in names}
    result['runtime'] = hashlib.sha256(json.dumps({
        'python': sys.version, 'executable': str(Path(sys.executable).resolve()),
        'implementation': platform.python_implementation(),
    }, sort_keys=True).encode()).hexdigest()
    return result

@dataclass(frozen=True)
class Spec:
    expected_gzip_sizes: tuple
    schema_path: str
    schema_sha256: str
    role: str = 'ENGINEERING_ONLY'
    source_mode: str = 'SYNTHETIC'
    uri: str = RELEASE
    metadata_max: int = 2*1024*1024
    members_max: int = 12*1024*1024
    total_max: int = 14*1024*1024
    expanded_max: tuple = (512*1024*1024,32*1024*1024)
    disk_min: int = 2*1024*1024*1024
    bindings: dict = field(default_factory=code_bindings)

    def check(self, requested_role='ENGINEERING_ONLY'):
        need(self.role == requested_role == 'ENGINEERING_ONLY', 'ROLE_DENIED')
        need(self.uri == RELEASE, 'SOURCE_REJECTED')
        need(self.source_mode in ('SYNTHETIC','REAL_UCI516'), 'SOURCE_REJECTED')
        need(len(self.expected_gzip_sizes)==len(self.expanded_max)==2 and
             all(isinstance(n,int) and n>0 for n in self.expected_gzip_sizes+self.expanded_max), 'SPEC_ERROR')
        need(all(isinstance(n,int) and n>0 for n in (self.metadata_max,self.members_max,self.total_max)), 'SPEC_ERROR')
        need(self.bindings == code_bindings(), 'HASH_MISMATCH', 'code/runtime')
        need(digest(self.schema_path) == self.schema_sha256, 'HASH_MISMATCH', 'schema')

def checked_manifest(directory, expected_manifest_sha, requested_role='ENGINEERING_ONLY'):
    # Role and manifest binding precede access to compressed/expanded inputs.
    need(requested_role == 'ENGINEERING_ONLY', 'ROLE_DENIED')
    directory = Path(directory)
    path = directory / 'ACQUIRED.json'
    need(isinstance(expected_manifest_sha,str) and len(expected_manifest_sha)==64, 'MANIFEST_BINDING_REQUIRED')
    need(digest(path) == expected_manifest_sha, 'HASH_MISMATCH', 'manifest')
    manifest = json.loads(path.read_text('utf-8'))
    need(manifest['role'] == 'ENGINEERING_ONLY', 'ROLE_DENIED')
    local = manifest.get('source_mode') == 'LOCAL_USER_SUPPLIED_KITSUNE_KAGGLE'
    if local:
        need(manifest['status'] == 'LOCAL_ADMISSION_PASS', 'ACQUISITION_NOT_PASSED')
        need(manifest.get('acquisition_transport') == 'LOCAL_EXPANDED_FILES' and
             manifest.get('publisher_release_bytes_verified') is False, 'SOURCE_REJECTED')
        need(len(manifest['members']) == 2 and
             [m['expanded_file'] for m in manifest['members']] == ['capture.bin','labels.csv'], 'SPEC_ERROR')
    else:
        need(manifest['status'] == 'ACQUISITION_PASS', 'ACQUISITION_NOT_PASSED')
    need(manifest['code_bindings'] == code_bindings(), 'HASH_MISMATCH', 'code/runtime')
    need(digest(manifest['schema_path']) == manifest['schema_sha256'], 'HASH_MISMATCH', 'schema')
    for index,item in enumerate(manifest['members']):
        pairs = [('expanded_file','expanded_sha256')] if local else [('gzip_file','gzip_sha256'),('expanded_file','expanded_sha256')]
        for name,key in pairs:
            target = (directory / item[name]).resolve()
            need(target.parent == directory.resolve(), 'PATH_REJECTED')
            need(digest(target) == item[key], 'HASH_MISMATCH', name)
        if local:
            need(target.stat().st_size == item['expanded_bytes'] and
                 0 < item['expanded_bytes'] <= (512*1024*1024,32*1024*1024)[index], 'EXPANSION_LIMIT')
    return manifest
