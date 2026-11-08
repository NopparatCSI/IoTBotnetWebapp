from pathlib import Path
import gc,time
import numpy as np
from xgboost import Booster
from . import methods as m
from src.experiments.xgb_depth_proxy_v48.common import read,put,sha,arrsha,record,checked_record,load,seal,check_seal,paired,META
from src.experiments.xgb_depth_proxy_v48.reader import PilotReader,calibrate
from src.experiments.xgb_depth_proxy_v48.learner import fit_model,predict,save_roundtrip,parameters
from src.experiments.xgb_depth_proxy_v48.metrics import summarize
from src.experiments.xgb_depth_proxy_v48.audit import compare,metrics_ref,calibration_ref

def ready(out,digest,ids):
    out=Path(out);p=out/'all_candidate_cuts_frozen.json'
    if not p.exists():return False
    proof=checked_record(p)
    if proof['contract_digest']!=digest or not proof['before_MODEL_DEV'] or proof['cuts_sha256']!=sha(out/'candidate_cuts.json'):raise ValueError('Foreigncutproof')
    cuts=read(out/'candidate_cuts.json')
    if len(cuts)!=3 or {c['fold_id'] for c in cuts}!=set(ids):raise ValueError('Three distinctcuts')
    for c in cuts:
        folder=out/'models'/c['fold_id'];check_seal(folder);check_seal(out/'scores'/c['fold_id']/'PROXY_CAL')
        ref=read(folder/'FIT_reference.json')
        if ref['local_role']!='INNER_FIT' or ref['depth']!=6 or ref['benign_multiplier']!=10 or ref['weight_file_sha256']!=sha(folder/'candidate_weights.npy'):raise ValueError('Candidateprovenance')
        cal=load(out/'scores'/c['fold_id']/'PROXY_CAL/scores.npz');threshold,report=calibrate(cal,cal['scores'],'PROXY_CAL');calibration_ref(cal['scores'],threshold,report)
        if c['threshold']!=threshold or c['calibration']!=report:raise ValueError('Candidatecutnotreproduced')
    return True

def score(reader,fold,role,model,out):
    f,x,w=reader.get(fold['fold_id'],role);parts={};before=arrsha(x)
    for i in range(0,len(x),5000):
        for k,v in predict(model,x[i:i+5000]).items():parts.setdefault(k,[]).append(v)
    assert before==arrsha(x);folder=out/'scores'/fold['fold_id']/role;folder.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(folder/'scores.npz',**f,**{k:np.concatenate(v) for k,v in parts.items()});seal(folder);return folder

def execute(root,contract,baseline,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    if contract['mode'] not in ('synthetic','real') or (contract['mode']=='real' and (contract['rounds']!=300 or not contract.get('real_training_allowed'))):raise PermissionError('Authorizedreal300rounds')
    if contract['parameters']['6']!=parameters(6) or len(contract['folds'])!=3:raise ValueError('Frozen3folddepth6')
    run=record(out/'run_contract.json',contract);proof=lambda:ready(out,run['sha256'],[f['fold_id'] for f in contract['folds']]);reader=PilotReader(root,contract,proof);cuts=[]
    try:
        for fold in contract['folds']:
            fid=fold['fold_id'];f,x,base=reader.get(fid,'INNER_FIT');w=m.weights(f['classes'],base);folder=out/'models'/fid;folder.mkdir(parents=True,exist_ok=False);np.save(folder/'candidate_weights.npy',w);start=time.perf_counter()
            model,evidence=fit_model(x,f['classes'],w,parameters(6),contract['rounds'],arrsha(w),synthetic=contract['mode']=='synthetic')
            model=save_roundtrip(model,folder/'model.ubj',x[np.linspace(0,len(x)-1,min(300,len(x)),dtype=int)])
            normal=f['classes']==0;put(folder/'FIT_reference.json',dict(fold_id=fid,depth=6,benign_multiplier=10,local_role='INNER_FIT',rows=len(x),fit_seconds=time.perf_counter()-start,
                base_weights_sha256=arrsha(base),weight_file_sha256=sha(folder/'candidate_weights.npy'),candidate_attack_mass=float(w[~normal].sum()),candidate_normal_mass=float(w[normal].sum()),
                fresh_inner_model=True,mode=contract['mode'],**evidence));seal(folder)
            calfolder=score(reader,fold,'PROXY_CAL',model,out);cal=load(calfolder/'scores.npz');cut,report=calibrate(cal,cal['scores'],'PROXY_CAL');calibration_ref(cal['scores'],cut,report)
            cuts.append(dict(fold_id=fid,threshold=cut,calibration=report));del model;gc.collect()
        put(out/'candidate_cuts.json',cuts);record(out/'all_candidate_cuts_frozen.json',dict(contract_digest=run['sha256'],before_MODEL_DEV=True,cuts_sha256=sha(out/'candidate_cuts.json')));assert proof()
        for fold in contract['folds']:
            model=Booster();model.load_model(out/'models'/fold['fold_id']/'model.ubj');model.set_param({'nthread':1,'device':'cpu'});score(reader,fold,'MODEL_DEV',model,out);del model
        record(out/'MODEL_DEV_scores_frozen.json',dict(before_metrics=True,files={p.relative_to(out).as_posix():sha(p) for p in sorted((out/'scores').glob('*/MODEL_DEV/scores.npz'))}))
        rows=[]
        for fold in contract['folds']:
            fid=fold['fold_id'];new=load(out/'scores'/fid/'MODEL_DEV/scores.npz');old=load(root/baseline[fid]['path']);paired(new,old)
            codes=[reader.manifest['device_codes'].index(d) for d in fold['fit_devices']];metrics={}
            for policy,f,cut in [('baseline',old,baseline[fid]['cut']),('benign10',new,next(c['threshold'] for c in cuts if c['fold_id']==fid))]:
                r=summarize({k:f[k] for k in META},f['scores'],f['closed_set'],f['candidate_class'],cut,codes);compare(r,metrics_ref(f,f['scores'],f['closed_set'],f['candidate_class'],cut,codes));metrics[policy]=r
            rows.append(dict(fold_id=fid,**metrics))
        decision=m.assess(rows);put(out/'metrics.json',rows);put(out/'decision.json',decision);put(out/'input_access.json',dict(local_events=reader.events,global_FIT_events=reader._backend.events,
            official_CAL_EVAL_opened=False,models_trained=3,all_three_cuts_before_MODEL_DEV=True));reader._backend.finish();seal(out);return decision
    except BaseException as exc:
        put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_preserved=True));raise
