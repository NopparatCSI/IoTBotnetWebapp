"""Synthetic serving parity only. Does not re-run research evaluation or train models."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

APP=Path(__file__).resolve().parents[1]
ROOT=APP.parent
sys.path.insert(0,str(APP))
MANIFEST=APP/'releases/it-console-v1/serving-registry.json'
registry=json.loads(MANIFEST.read_text('utf-8'))

def one(identifier):
    import numpy as np
    from backend.console.inference import loader, HANDOFF
    b=next(b for b in registry['bundles'] if b['id']==identifier)
    rows=np.vstack([np.zeros(115),np.ones(115),np.arange(115),np.linspace(-3,3,115),np.full(115,1000)]).astype(np.float32)
    folder=APP/'.localdata/qa-parity'
    folder.mkdir(parents=True,exist_ok=True)
    predict=loader(registry,b,folder/(identifier+'.sqlite'),'synthetic-parity-v1')
    result=predict(rows.tolist(),0)
    altered=rows.copy();altered[:,:30]=123456
    # A distinct request/session is required by the immutable RF36 input ledger.
    if b['family']=='RF36':
        predict2=loader(registry,b,folder/(identifier+'-mask.sqlite'),'synthetic-mask-v1')
        again=predict2(altered.tolist(),0)
        sys.path.insert(0,str(HANDOFF))
        from rf36_runtime import RF36Bundle
        model=RF36Bundle(identifier).pipeline
    else:
        again=predict(altered.tolist(),0)
        import joblib
        reference=(ROOT/b['model_path']).with_name('model.joblib')
        assert hashlib.sha256(reference.read_bytes()).hexdigest()==b['reference_joblib_sha256']
        model=joblib.load(reference)
    native=model.predict_proba(rows)
    classes=list(map(int,model.classes_))
    assert set(classes)==set(range(11))
    for i,(p,a) in enumerate(zip(result,again)):
        q=[float(native[i,classes.index(j)]) for j in range(11)]
        assert abs(sum(q)-1)<(2e-6 if b['family']=='XGBoost44' else 1e-10)
        assert p['attack_score']==1-q[0]
        assert p['attack_score']==a['attack_score']
        assert p['attack_candidate_class_id']==max(range(1,11),key=lambda j:q[j])
        assert p['closed_set_class_id']==max(range(11),key=lambda j:q[j])
        assert p['threshold'].hex()==b['threshold_hex']
        assert p['is_alert']==(p['attack_score']>=b['threshold'])
        assert p['gated_class_id']==(p['attack_candidate_class_id'] if p['is_alert'] else 0)
    cut=b['threshold']
    assert not(math.nextafter(cut,-math.inf)>=cut) and cut>=cut and math.nextafter(cut,math.inf)>=cut
    return dict(bundle_id=identifier,passed=True,rows=len(rows),exact_probability_parity=True,mask_invariance=True,scalar_policy=True,threshold_hex=b['threshold_hex'],model_sha256=b['model_sha256'])

if __name__=='__main__':
    if len(sys.argv)>1:
        print(json.dumps(one(sys.argv[1])));sys.exit(0)
    results=[]
    for b in registry['bundles']:
        done=subprocess.run([sys.executable,'-B',str(Path(__file__)),b['id']],cwd=APP,capture_output=True,text=True,encoding='utf-8',timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        if done.returncode:
            print(done.stderr);raise SystemExit('Parity failed: '+b['id'])
        item=json.loads(done.stdout.strip().splitlines()[-1]);results.append(item)
        print(item['bundle_id']+': passed',flush=True)
    report=dict(passed=len(results)==9,registry_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),inference_sha256=hashlib.sha256((APP/'backend/console/inference.py').read_bytes()).hexdigest(),scope='synthetic serving parity; not model qualification',bundles=results)
    (APP/'releases/it-console-v1/parity-report.json').write_text(json.dumps(report,indent=2),'utf-8')
