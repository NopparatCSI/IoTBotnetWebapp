"""Role and pinned source bindings precede any raw container/label numeric read."""
from pathlib import Path
import json,itertools
from contracts import digest,Reject,need
def admit(manifest_path,expected_sha,*,role,expected_paths,expected_policy,expected_schema):
    need(role=='ENGINEERING_ONLY','ROLE_DENIED')
    need(isinstance(expected_sha,str) and len(expected_sha)==64 and digest(manifest_path)==expected_sha,'HASH_MISMATCH','manifest')
    m=json.loads(Path(manifest_path).read_text('utf-8'))
    need(m['role']==role and m['policy_sha']==expected_policy and m['schema_sha']==expected_schema,'BINDING_ERROR')
    need(len(m['sources'])==2 and len(expected_paths)==2,'BINDING_ERROR')
    for r,path in zip(m['sources'],expected_paths):
        need(Path(r['path']).resolve()==Path(path).resolve(),'PATH_REJECTED')
        need(digest(path)==r['sha256'] and Path(path).stat().st_size==r['bytes'],'HASH_MISMATCH','input')
    return m
def strict_labels(path):
    import csv
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.reader(f,strict=True):
            need(len(row)==1 and row[0] in ('0','1'),'LABEL_SCHEMA_ERROR')
            yield int(row[0])
def take_prefix(records,count=50000):return itertools.islice(records,count)
