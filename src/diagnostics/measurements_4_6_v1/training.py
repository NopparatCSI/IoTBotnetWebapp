"""Full actual-training-row inference on preselected failure cases; no fitting API."""
from pathlib import Path
from collections import defaultdict
from itertools import islice
import csv,gc,hashlib,json
import joblib,numpy as np,torch
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import sha256
from src.data_inventory import numeric_block
from src.benchmark_training import load_models
from src.train_rf import attack_score
from src.train_ae import errors
from src.multiclass import predict_class_probabilities,multiclass_metrics
from src.overlap import fingerprints
from multidevice_v1.data import identity_digest
from measurements_v1.hashes import require_role,HashIndex
from measurements_v1.metrics import measured
from .run import OUT,OLD,BASE,INPUTS,verify,seal_stage,verify_stage

USES=('rf_train','ae_fit','ae_stop')


def authorized(manifest,source,rows,use,actual_rows):
    require_role(manifest,source,'train')
    entries=[e for e in manifest['entries'] if e['source_file']==source and e['role']=='train' and e['use']==use]
    if len(entries)!=1 or not np.array_equal(np.asarray(rows),np.asarray(actual_rows)):raise PermissionError('Only complete frozen training-row selections allowed')
    if len(rows)!=entries[0]['count'] or np.any(np.diff(rows)<=0):raise ValueError('Training selection identity changed')


def training_features(lock):
    base=read_json(BASE/'implementation_lock.json');inv={r['source_file']:r for r in base['inventory']};wanted=defaultdict(list)
    # Validate every requested role/row identity before opening any feature file.
    for case in lock['training_diagnostic_cases']:
        m=read_json(INPUTS/case['job']/'split_manifest.json')
        with np.load(BASE/'rows'/m['fold_id']/f"seed_{m['seed']}"/'row_manifest.npz',allow_pickle=False) as rows:
            for e in m['entries']:
                if e['role']=='train' and e['use'] in USES:
                    r=rows[e['rows_key']];authorized(m,e['source_file'],r,e['use'],rows[e['rows_key']]);wanted[e['source_file']].append(r.copy())
    dst=OUT/'training_feature_index';dst.mkdir(exist_ok=True)
    if (dst/'completion.json').exists():verify_stage(dst,lock);return read_json(dst/'index.json')
    root=Path(base['data_root']).resolve();features=read_json(BASE/'feature_schema.json')['feature_names'];records=[]
    oldindex=HashIndex(OLD/'fingerprint_index')
    try:
        for source in sorted(wanted):
            r=inv[source];target=np.unique(np.concatenate(wanted[source]));p=(root/source).resolve()
            if not p.is_relative_to(root) or target[0]<0 or target[-1]>=r['row_count']:raise PermissionError('Feature source escaped audited bounds')
            path=dst/f"file_{r['file_id']:03d}.npz"
            if path.exists():
                with np.load(path,allow_pickle=False) as a:
                    if not np.array_equal(a['row_index'],target) or not np.array_equal(fingerprints(a['x'],'<f4'),oldindex.selected(r['file_id'],target,'hash32')):raise ValueError('Resumed feature index changed')
                records.append(dict(source_file=source,file_id=r['file_id'],path=str(path),rows=len(target),source_sha256=r['sha256']));continue
            x=np.empty((len(target),115),dtype=np.float32);offset=found=0;h=hashlib.sha256();before=p.stat()
            with p.open('rb') as stream:
                head=stream.readline();h.update(head)
                if next(csv.reader([head.decode('utf-8-sig').strip()]))!=features:raise ValueError('Feature schema changed')
                while lines:=list(islice(stream,5000)):
                    h.update(b''.join(lines));lo,hi=np.searchsorted(target,[offset,offset+len(lines)])
                    if hi>lo:
                        selected=[lines[int(i-offset)] for i in target[lo:hi]];local,v,invalid=numeric_block(selected,115)
                        if invalid or len(local)!=hi-lo:raise ValueError('Selected training rows became invalid')
                        x[lo:hi]=v.astype(np.float32);found+=hi-lo
                    offset+=len(lines)
            after=p.stat()
            if h.hexdigest()!=r['sha256'] or offset!=r['row_count'] or found!=len(target) or (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise ValueError('Source identity changed')
            if not np.array_equal(fingerprints(x,'<f4'),oldindex.selected(r['file_id'],target,'hash32')):raise ValueError('Training features differ from previously verified float32 inputs')
            np.savez_compressed(path,row_index=target,x=x)
            records.append(dict(source_file=source,file_id=r['file_id'],path=str(path),rows=len(target),source_sha256=r['sha256']))
            print(json.dumps(dict(status='training_source_verified',source_file=source,selected_rows=len(target))),flush=True)
    finally:oldindex.close()
    write_json(dst/'index.json',records);seal_stage(dst,lock,dict(feature_rows=sum(r['rows'] for r in records),source_files=len(records),read_scope='selected actual training rows only'))
    return records


def assemble(manifest,use,index):
    base=read_json(BASE/'implementation_lock.json');inv={r['source_file']:r for r in base['inventory']};by_source={r['source_file']:r for r in index}
    arrays={k:[] for k in ('x','classes','devices','file_id','row_index')};devices=sorted(manifest['devices'])
    with np.load(BASE/'rows'/manifest['fold_id']/f"seed_{manifest['seed']}"/'row_manifest.npz',allow_pickle=False) as rows:
        entries=sorted((e for e in manifest['entries'] if e['role']=='train' and e['use']==use),key=lambda e:e['source_file'])
        for e in entries:
            selected=rows[e['rows_key']];authorized(manifest,e['source_file'],selected,use,rows[e['rows_key']])
            with np.load(by_source[e['source_file']]['path'],allow_pickle=False) as a:
                at=np.searchsorted(a['row_index'],selected)
                if np.any(at>=len(a['row_index'])) or not np.array_equal(a['row_index'][at],selected):raise ValueError('Missing selected training rows')
                arrays['x'].append(a['x'][at])
            n=len(selected);arrays['row_index'].append(selected.copy());arrays['classes'].append(np.full(n,CLASSES.index(e['class_id']),dtype=np.uint8));arrays['devices'].append(np.full(n,devices.index(e['device_id']),dtype=np.uint8));arrays['file_id'].append(np.full(n,inv[e['source_file']]['file_id'],dtype=np.uint16))
    return {k:np.concatenate(v) for k,v in arrays.items()}


def eval_points(frame,thresholds,context):
    records=[];y=frame['classes']
    for arm in ('binary','multiclass'):
        p=thresholds[arm]['budgets']['0.01'];rf=frame['rf_'+arm];ae=frame['ae']
        preds={'E1_RF':rf>=float(p['E1']['rf_threshold']),'E2_AE':ae>=float(p['E2']['ae_threshold']),
            'E3_OR':(rf>=float(p['E3']['rf_threshold']))|(ae>=float(p['E3']['ae_threshold']))}
        for method,pred in preds.items():
            for device in [None,*map(int,np.unique(frame['devices']))]:
                mask=None if device is None else frame['devices']==device
                records.append(dict(context,arm=arm,method=method,device_id=device,**measured(y,pred,mask)))
    return records


def main():
    lock=verify();torch.set_num_threads(2);index=training_features(lock);allmetrics=[];allcompare=[]
    for case in lock['training_diagnostic_cases']:
        key=case['job'];dst=OUT/'training'/key;folder=INPUTS/key;m=read_json(folder/'split_manifest.json')
        if (dst/'completion.json').exists():verify_stage(dst,lock);allmetrics.extend(read_json(dst/'metrics.json'));allcompare.extend(read_json(dst/'train_validation_comparison.json'));continue
        if dst.exists():raise FileExistsError('Incomplete training inference retained: '+str(dst))
        dst.mkdir(parents=True);rf,ae,prep=load_models(folder/'artifacts');rf11=joblib.load(folder/'artifacts/rf_multiclass.joblib');rf.n_jobs=1;rf11.n_jobs=1
        identity=read_json(folder/'artifacts/training_identity.json');thresholds=read_json(folder/'thresholds.json');records=[];normal=[];type_metrics=[];training_identity_checks=[];compare=[]
        for use in USES:
            f=assemble(m,use,index);h=identity_digest(f);expected=identity['RF_binary' if use=='rf_train' else 'AE_fit' if use=='ae_fit' else 'AE_stop']
            if h!=expected or (use=='rf_train' and h!=identity['RF_multiclass']):raise ValueError('Full train identity differs from fitted artifact')
            training_identity_checks.append(dict(use=use,rows=len(f['x']),identity_sha256=h))
            # Only the actual RF train requires RF inference; AE is measured on all three uses.
            if use=='rf_train':
                f['rf_binary']=np.concatenate([attack_score(rf,f['x'][at:at+5000]) for at in range(0,len(f['x']),5000)])
                p,output=predict_class_probabilities(rf11,f['x'],5000);f['rf_multiclass']=output['attack_score'];f['candidate_class']=output['candidate_class'];f['closed_set']=output['closed_set'];del p
            f['ae']=np.concatenate([errors(ae,prep.transform(f['x'][at:at+5000]),5000) for at in range(0,len(f['x']),5000)])
            del f['x'];np.savez_compressed(dst/(use+'_scores.npz'),**f)
            context=dict(job=key,fold_id=m['fold_id'],seed=m['seed'],use=use,scope='actual_training_in_sample')
            if use=='rf_train':
                mainpoints={a:thresholds[a]['C4_device_block_max'] for a in ('binary','multiclass')}
                values=eval_points(f,mainpoints,dict(context,threshold_context='full_calibration',held_block=None));records.extend(values)
                # Compare each frozen held threshold with the same threshold on the full training set.
                for held in range(5):
                    points={a:read_json(folder/'blocked'/f'held_{held}'/f'{a}_thresholds.json')['C4_device_block_max'] for a in ('binary','multiclass')}
                    records.extend(eval_points(f,points,dict(context,threshold_context='held_specific',held_block=held)))
                type_metrics.append(dict(method='argmax_closed_set',**multiclass_metrics(f['classes'],f['closed_set'])))
                cutoff=float(mainpoints['multiclass']['budgets']['0.01']['E1']['rf_threshold']);pred=np.where(f['rf_multiclass']>=cutoff,f['candidate_class'],0).astype(np.uint8)
                type_metrics.append(dict(method='E1_gated_RF11',**multiclass_metrics(f['classes'],pred)))
                expected_vm=read_json(folder/'validation_model_metrics.json');expected_held=read_json(folder/'held_block_metrics.json')
                for r in records:
                    if r['device_id'] is not None:continue
                    source=expected_vm if r['held_block'] is None else expected_held;method={'E1_RF':'E1','E2_AE':'E2','E3_OR':'E3'}[r['method']]
                    for v in source:
                        if v['arm']==r['arm'] and v['policy']=='C4_device_block_max' and v['budget']==.01 and v['method']==method and v['held_block']==r['held_block']:
                            compare.append(dict(job=key,arm=r['arm'],method=r['method'],held_block=r['held_block'],validation_device=sorted(m['devices'])[v['device_id']],
                                validation_scope='model_validation_selection_reuse' if r['held_block'] is None else 'conditional_held_block',train_rows=r['rows'],validation_rows=v['rows'],train_FPR=r['fpr'],validation_FPR=v['fpr'],
                                train_macro_recall=r['macro_attack_recall'],validation_macro_recall=v['macro_attack_recall'],train_udpplain_recall=r['per_class']['mirai_udpplain']['alert_rate'],validation_udpplain_recall=v['per_class']['mirai_udpplain']['alert_rate'],
                                train_TCP_recall=r['per_class']['gafgyt_tcp']['alert_rate'],validation_TCP_recall=v['per_class']['gafgyt_tcp']['alert_rate'],train_UDP_recall=r['per_class']['gafgyt_udp']['alert_rate'],validation_UDP_recall=v['per_class']['gafgyt_udp']['alert_rate']))
            if use in ('ae_fit','ae_stop'):
                cut=float(thresholds['multiclass']['C4_device_block_max']['budgets']['0.01']['E2']['ae_threshold'])
                for device in map(int,np.unique(f['devices'])):
                    z=f['ae'][f['devices']==device];normal.append(dict(context,device=sorted(m['devices'])[device],rows=len(z),mean_error=float(z.mean()),median_error=float(np.median(z)),q99=float(np.quantile(z,.99)),AE_FPR=float(np.mean(z>=cut)),AE_cutoff=cut))
            print(json.dumps(dict(status='full_training_scored',job=key,use=use,rows=len(f['classes']))),flush=True);del f;gc.collect()
        for name,data in [('metrics.json',records),('AE_normal_scores.json',normal),('RF11_type_metrics.json',type_metrics),('training_identity_checks.json',training_identity_checks),('train_validation_comparison.json',compare)]:write_json(dst/name,data)
        seal_stage(dst,lock);allmetrics.extend(records);allcompare.extend(compare);del rf,rf11,ae,prep;gc.collect()
    write_json(OUT/'full_train_metrics.json',allmetrics);write_json(OUT/'train_validation_comparison.json',allcompare);write_csv(OUT/'train_validation_comparison.csv',allcompare)
    print(json.dumps(dict(status='full_training_inference_complete',cases=len(lock['training_diagnostic_cases']),models_fit=False)),flush=True)


if __name__=='__main__':main()
