import csv,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PARENT=ROOT/'deliverables/packet_clock_policy_2026-11-03_v1'
SOFTWARE=ROOT/'deliverables/hhjit_mirai_local_pair_2026-11-03_v1'
SCHEMA=ROOT/'deliverables/packet_feature_pair_protocol_2026-11-02_v1/FEATURE_SCHEMA.json'
SHARED=['README.md','docs/status/LATEST_STATUS_TH.md','docs/history/MODEL_DEVELOPMENT_HISTORY_TH.md','results/INDEX_TH.md','docs/protocols/README.md']
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def save(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def write(name,t):
    with (HERE/name).open('x',encoding='utf-8',newline='\n') as f:f.write(t.rstrip()+'\n')
def export(name,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (HERE/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
