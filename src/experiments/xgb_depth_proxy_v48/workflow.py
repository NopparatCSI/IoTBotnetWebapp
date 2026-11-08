from pathlib import Path
import gc,time
import numpy as np
from xgboost import Booster
from .common import read,put,record,checked_record,sha,arrsha,load,seal,check_seal,paired
from .reader import PilotReader,calibrate
from .learner import fit_model,predict,save_roundtrip,parameters
from .metrics import summarize,assess
from .audit import compare,metrics_ref,calibration_ref,decision_ref


def safe_unit(root,rel):
    p=(Path(root)/rel).resolve()
    if not p.is_relative_to(Path(root).resolve()):raise PermissionError('Unit escaped output')
    return p


def cuts_ready(out,contract_digest,fold_ids):
    out=Path(out);path=out/'all_proxy_cuts_frozen.json'
    if not path.exists():return False
    proof=checked_record(path);expected={(f,d) for f in fold_ids for d in (3,6)}
    if len(expected)!=6 or proof['contract_digest']!=contract_digest or not proof['source_FIT_proxy_only'] or not proof['before_MODEL_DEV_features']:raise ValueError('Foreign/non-source cutproof')
    if proof['cutoffs_sha256']!=sha(out/'proxy_cutoffs.json') or proof['models_CAL_sha256']!=sha(out/'models_CAL_frozen.json'):raise ValueError('Cutfreeze bytes changed')
    cuts=read(out/'proxy_cutoffs.json');frozen=checked_record(out/'models_CAL_frozen.json')
    if len(cuts)!=6 or {(r['fold_id'],r['depth']) for r in cuts}!=expected:raise ValueError('Six distinct cuts required')
    if frozen['contract_digest']!=contract_digest or len(frozen['units'])!=6 or {(r['fold_id'],r['depth']) for r in frozen['units']}!=expected:raise ValueError('Six new inner-model/CAL units required')
    for unit in frozen['units']:
        model_dir=safe_unit(out,unit['model_dir']);cal_dir=safe_unit(out,unit['CAL_dir']);check_seal(model_dir);check_seal(cal_dir)
        ref=read(model_dir/'FIT_reference.json');info=read(cal_dir/'identity.json')
        if (ref['fold_id'],ref['depth'],ref['local_role'])!=(unit['fold_id'],unit['depth'],'INNER_FIT') or not ref['fresh_inner_model']:raise ValueError('Freshinner-model provenance required')
        if (info['fold_id'],info['depth'],info['local_role'])!=(unit['fold_id'],unit['depth'],'PROXY_CAL') or info['model_sha256']!=sha(model_dir/'model.ubj'):raise ValueError('CAL/model provenance changed')
        data=load(cal_dir/'scores.npz');cut=next(r for r in cuts if (r['fold_id'],r['depth'])==(unit['fold_id'],unit['depth']))
        if cut['local_role']!='PROXY_CAL' or not np.isfinite(cut['threshold']) or cut['threshold_hex']!=float(cut['threshold']).hex():raise ValueError('Proxycut invalid')
        threshold,report=calibrate(data,data['scores'],'PROXY_CAL');calibration_ref(data['scores'],threshold,report)
        if threshold!=cut['threshold'] or report!=cut['calibration']:raise ValueError('Cut not reproduced from frozenPROXY_CAL')
    return True


def score(reader,fold,depth,role,model,out):
    f,x,w=reader.get(fold['fold_id'],role);before=arrsha(x);parts={}
    for i in range(0,len(x),5000):
        for key,v in predict(model,x[i:i+5000]).items():parts.setdefault(key,[]).append(v)
    if arrsha(x)!=before:raise ValueError('Score mutatedinput')
    dst=Path(out)/'scores'/fold['fold_id']/str(depth)/role;dst.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(dst/'scores.npz',**f,**{k:np.concatenate(v) for k,v in parts.items()})
    put(dst/'identity.json',dict(fold_id=fold['fold_id'],depth=depth,local_role=role,rows=len(x),raw_feature_sha256=before,
        model_sha256=sha(Path(out)/'models'/fold['fold_id']/str(depth)/'model.ubj'),scores_float64=True,full_batch_reprediction_and_scalar_heads=True))
    seal(dst);return dst


def execute(root,contract,out):
    root=Path(root).resolve();out=Path(out).resolve()
    if contract['mode'] not in ('synthetic','real'):raise PermissionError('Explicit runmode required')
    if contract['mode']=='real' and not contract.get('real_training_allowed',False):raise PermissionError('Realtraining not part of implementation tests')
    if len(contract['folds'])!=3 or len({f['fold_id'] for f in contract['folds']})!=3:raise ValueError('Exactly3folds')
    if contract['mode']=='real' and contract['rounds']!=300:raise ValueError('Real300rounds')
    for d in (3,6):
        if contract['parameters'][str(d)]!=parameters(d):raise ValueError('Recipe differedfrom47')
    out.mkdir(parents=True,exist_ok=False);run=record(out/'run_contract.json',contract);fold_ids=[f['fold_id'] for f in contract['folds']]
    proof=lambda:cuts_ready(out,run['sha256'],fold_ids);reader=PilotReader(root,contract,proof);units=[]
    try:
        for fold in contract['folds']:
            frame,x,w=reader.get(fold['fold_id'],'INNER_FIT')
            for depth in (3,6):
                dst=out/'models'/fold['fold_id']/str(depth);dst.mkdir(parents=True,exist_ok=False);start=time.perf_counter()
                model,evidence=fit_model(x,frame['classes'],w,contract['parameters'][str(depth)],contract['rounds'],arrsha(w),synthetic=contract['mode']=='synthetic')
                model=save_roundtrip(model,dst/'model.ubj',x[np.linspace(0,len(x)-1,min(300,len(x)),dtype=int)])
                put(dst/'FIT_reference.json',dict(fold_id=fold['fold_id'],depth=depth,local_role='INNER_FIT',rows=len(x),fit_seconds=time.perf_counter()-start,
                    mode=contract['mode'],fresh_inner_model=True,**evidence));seal(dst)
                cal_dir=score(reader,fold,depth,'PROXY_CAL',model,out)
                units.append(dict(fold_id=fold['fold_id'],depth=depth,model_dir=dst.relative_to(out).as_posix(),CAL_dir=cal_dir.relative_to(out).as_posix()));del model;gc.collect()
        record(out/'models_CAL_frozen.json',dict(contract_digest=run['sha256'],units=units,before_any_proxycuts=True,new_inner_models=6))
        cuts=[]
        for unit in units:
            f=load(out/unit['CAL_dir']/'scores.npz');cut,report=calibrate(f,f['scores'],'PROXY_CAL');calibration_ref(f['scores'],cut,report)
            cuts.append(dict(fold_id=unit['fold_id'],depth=unit['depth'],local_role='PROXY_CAL',threshold=cut,threshold_hex=float(cut).hex(),calibration=report))
        put(out/'proxy_cutoffs.json',cuts);record(out/'all_proxy_cuts_frozen.json',dict(contract_digest=run['sha256'],source_FIT_proxy_only=True,before_MODEL_DEV_features=True,
            cutoffs_sha256=sha(out/'proxy_cutoffs.json'),models_CAL_sha256=sha(out/'models_CAL_frozen.json')))
        if not proof():raise ValueError('Allsixcutproofmissing')
        for fold in contract['folds']:
            for depth in (3,6):
                model=Booster();model.load_model(out/'models'/fold['fold_id']/str(depth)/'model.ubj');model.set_param({'nthread':1,'device':'cpu'})
                score(reader,fold,depth,'MODEL_DEV',model,out);del model
        record(out/'MODEL_DEV_scores_frozen.json',dict(before_any_proxy_metrics=True,all_proxycut_freeze_sha256=sha(out/'all_proxy_cuts_frozen.json'),
            files={p.relative_to(out).as_posix():sha(p) for p in sorted((out/'scores').glob('*/*/MODEL_DEV/scores.npz'))}))
        rows=[];audits=[]
        for fold in contract['folds']:
            frames={}
            for depth in (3,6):
                f=load(out/'scores'/fold['fold_id']/str(depth)/'MODEL_DEV'/'scores.npz');frames[depth]=f
                cut=next(r['threshold'] for r in cuts if r['fold_id']==fold['fold_id'] and r['depth']==depth)
                codes=[reader.manifest['device_codes'].index(d) for d in fold['fit_devices']]
                metrics=summarize({k:f[k] for k in ('file_id','row_index','classes','devices','group_id','blocks')},f['scores'],f['closed_set'],f['candidate_class'],cut,codes)
                compare(metrics,metrics_ref(f,f['scores'],f['closed_set'],f['candidate_class'],cut,codes))
                rows.append(dict(fold_id=fold['fold_id'],depth=depth,threshold=cut,metrics=metrics));audits.append(dict(fold_id=fold['fold_id'],depth=depth,all_metrics_scalar_verified=True))
            paired(frames[3],frames[6])
        decision=assess(rows);compare(decision,decision_ref(rows));put(out/'proxy_metrics.json',rows);put(out/'independent_metric_audit.json',audits)
        put(out/'decision.json',dict(mode=contract['mode'],**decision));put(out/'input_access.json',dict(local_events=reader.events,global_FIT_events=reader._backend.events,
            official_CAL_EVAL_opened=False,all_MODEL_DEV_after_six_proxycuts=True,synthetic_only=contract['mode']=='synthetic'))
        seal(out);return decision
    except BaseException as exc:
        if not (out/'input_access.json').exists():put(out/'input_access.json',dict(local_events=reader.events,global_FIT_events=reader._backend.events,stopped=True))
        put(out/'ERROR.json',dict(type=type(exc).__name__,message=str(exc),partial_output_preserved=True));raise
