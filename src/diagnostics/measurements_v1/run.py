"""Execute the three authorized development-only measurements without fitting."""
from pathlib import Path
from collections import defaultdict
import argparse,csv,gc,json,shutil
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,read_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.overlap import match_rows
from multidevice_batch_v1.protocol import verify as verify_batch
from multidevice_batch_v1.queue import status
from multidevice_v1.data import blocked_split,subset,combine,identity_digest
from multidevice_v1.calibration import groups
from .metrics import measured,ae_attribution,neighboring_probes,TailCounts,json_probe,subgroup_record
from .hashes import request_rows,require_role,create_index,HashIndex

OUT=ROOT/'results/multidevice_measurements_v1'
PRIOR=ROOT/'results/multidevice_development_analysis_v1'
PREP=ROOT/'results/multidevice_batch_preparation_v1'
BASE=ROOT/'results/multidevice_preparation_v1'
INPUTS=PRIOR/'diagnostics/inputs'
BUDGETS=('0.001','0.005','0.01')
ROLES=('validation_model','threshold_primary','threshold_secondary')


def preparation():
    if OUT.exists():raise FileExistsError('Use a new measurement version; preserve earlier files')
    checked=verify_batch(PREP);state=status(PREP)
    if state['completed']!=27 or state['status']!='complete' or state['with_outer_test'] or state['test_features_read']:raise PermissionError('27 completed development-only jobs required')
    prior=verify_record(read_json(PRIOR/'REPORT_MANIFEST.json'))
    for name,expected in prior['files'].items():
        if sha256(ROOT/name)!=expected:raise ValueError('Prior diagnostic artifact changed: '+name)
    OUT.mkdir();sources=[*sorted((ROOT/'measurements_v1').glob('*.py')),*sorted((ROOT/'tests_measurements_v1').glob('*.py')),ROOT/'MEASUREMENTS_1_3_PROTOCOL_TH.md',PREP/'batch_lock.json',PRIOR/'REPORT_MANIFEST.json']
    for p in sources:
        target=OUT/'source_snapshot'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    record=dict(version='multidevice-measurements-1-3-v1',batch_sha256=checked['sha256'],prior_manifest_sha256=prior['sha256'],runtime=runtime_versions(),
        bindings={str(p):sha256(p) for p in sources},scope='development_only',jobs=27,policies=['C4_device_block_max'],budgets=list(BUDGETS),overlap_primary_budget=.01,
        test_inference=False,fit_allowed=False,replace_frozen_cutoffs=False,stage='prepared_not_executed')
    record['sha256']=digest(record);write_json(OUT/'measurement_lock.json',record)
    return record


def verify_preparation():
    record=verify_record(read_json(OUT/'measurement_lock.json'))
    if record['runtime']!=runtime_versions():raise ValueError('Measurement runtime changed')
    for name,expected in record['bindings'].items():
        if sha256(name)!=expected:raise ValueError('Measurement binding changed: '+name)
    verify_batch(PREP)
    return record


def load_frame(folder,role,manifest,inventory,keys=None):
    keys=keys or ('ae','classes','devices','blocks','file_id','row_index','rank','rf_binary','rf_multiclass')
    with np.load(folder/'scores'/role/'scores.npz',allow_pickle=False) as f:frame={k:f[k] for k in keys}
    by_id={r['file_id']:r for r in inventory};devices=sorted(manifest['devices'])
    expected_role='validation_model' if role=='validation_model' else 'validation_threshold'
    expected_device=next(d for d,r in manifest['devices'].items() if r=='validation_model') if role=='validation_model' else manifest['threshold_devices']['primary' if role=='threshold_primary' else 'secondary']
    for file_id in np.unique(frame['file_id']):
        item=by_id[int(file_id)];require_role(manifest,item['source_file'],expected_role)
        if item['device_id']!=expected_device:raise PermissionError('Score source is not in this frozen validation slot')
        mask=frame['file_id']==file_id
        if np.any(frame['classes'][mask]!=CLASSES.index(item['class_id'])) or np.any(frame['devices'][mask]!=devices.index(expected_device)):raise ValueError('Score labels/device IDs differ from inventory')
        rows=frame['row_index'][mask]
        if len(rows)!=item['valid_rows'] or np.any(np.diff(rows)<=0) or rows[0]<0 or rows[-1]>=item['row_count']:raise ValueError('Full valid-row score identities changed')
    return frame


def make_requests(jobs,inventory):
    by_id={r['file_id']:r for r in inventory};wanted={r['source_file']:np.zeros(r['row_count'],dtype=bool) for r in inventory};exposures=[]
    for job in jobs:
        folder=INPUTS/f"{job['fold_id']}_seed_{job['seed']}";m=read_json(folder/'split_manifest.json')
        with np.load(BASE/'rows'/job['fold_id']/f"seed_{job['seed']}"/'row_manifest.npz',allow_pickle=False) as rows:
            for e in m['entries']:
                if e['role']=='train' and e['use'] in ('rf_train','ae_fit','ae_stop'):
                    selected=rows[e['rows_key']];request_rows(wanted,m,e['source_file'],'train',selected)
                    exposures.append(dict(fold_id=job['fold_id'],seed=job['seed'],source_file=e['source_file'],role='train',use=e['use'],rows=len(selected)))
        for role in ROLES:
            f=load_frame(folder,role,m,inventory,('classes','devices','file_id','row_index'))
            for file_id in np.unique(f['file_id']):
                source=by_id[int(file_id)]['source_file'];rows=f['row_index'][f['file_id']==file_id];kind='validation_model' if role=='validation_model' else 'validation_threshold'
                request_rows(wanted,m,source,kind,rows);exposures.append(dict(fold_id=job['fold_id'],seed=job['seed'],source_file=source,role=kind,use=role,rows=len(rows)))
    write_json(OUT/'authorized_source_exposures.json',exposures)
    return wanted


def references(index,manifest,rowpath,inventory,precision):
    by_source={r['source_file']:r for r in inventory};result={u:[] for u in ('rf_train','ae_fit','ae_stop')}
    with np.load(rowpath,allow_pickle=False) as rows:
        for e in manifest['entries']:
            if e['role']=='train' and e['use'] in result:
                require_role(manifest,e['source_file'],'train');result[e['use']].append(index.selected(by_source[e['source_file']]['file_id'],rows[e['rows_key']],precision))
    return {u:np.unique(np.concatenate(v)) for u,v in result.items()}


def verify_counts(value,expected):
    if any(value[k]!=expected[k] for k in ('TP','FP','TN','FN')):raise ValueError('Persisted original point recount differs')


def sensitivity(evalframe,calframe,arm,points,budget,primary,context,cal_axes=None):
    rf,ae,y=evalframe['rf_'+arm],evalframe['ae'],evalframe['classes'];crf,cae,cy=calframe['rf_'+arm],calframe['ae'],calframe['classes']
    constraints=groups(calframe,'C4_device_block_max',primary);records=[]
    modes=[('E1_RF','rf',float(points['E1']['rf_threshold']),None),('E2_AE','ae',float(points['E2']['ae_threshold']),None),
        ('E3_OR_vary_RF','rf',float(points['E3']['rf_threshold']),ae>=float(points['E3']['ae_threshold'])),('E3_OR_vary_AE','ae',float(points['E3']['ae_threshold']),rf>=float(points['E3']['rf_threshold']))]
    for mode,field,cut,fixed in modes:
        score=rf if field=='rf' else ae;cal_score=crf if field=='rf' else cae
        cal_fixed=None if fixed is None else (cae>=float(points['E3']['ae_threshold']) if field=='rf' else crf>=float(points['E3']['rf_threshold']))
        curve=TailCounts(score,y,fixed);baseline=curve.evaluate(cut)
        constraints_curves=[(name,int(mask.sum()),TailCounts(cal_score[mask],cy[mask],cal_fixed[mask] if cal_fixed is not None else None)) for name,mask in constraints]
        for probe in neighboring_probes(cal_axes[field] if cal_axes is not None else cal_score,cut,sorted_unique=cal_axes is not None):
            value=curve.evaluate(probe['cutoff']);cg=[dict(group=name,normal_rows=n,FP=c.evaluate(probe['cutoff'])['FP'],FP_budget=int(np.floor(float(budget)*n+1e-12))) for name,n,c in constraints_curves]
            record=dict(context,arm=arm,budget=float(budget),mode=mode,**json_probe(probe),**value,
                delta_TP=value['TP']-baseline['TP'],delta_FP=value['FP']-baseline['FP'],delta_FN=value['FN']-baseline['FN'],
                calibration_groups_exceeded=sum(r['FP']>r['FP_budget'] for r in cg),maximum_calibration_group_FPR=max(r['FP']/r['normal_rows'] for r in cg),calibration_group_counts=cg,
                points_chosen_from='calibration_scores_only',actual_cutoff_changed=False)
            if probe['probe']=='frozen' and record['calibration_groups_exceeded']:raise AssertionError('Original frozen point violates calibration budget')
            records.append(record)
    return records


def repair_lock():
    old=read_json(OUT/'measurement_lock.json');verify_record(old)
    backup=OUT/'measurement_lock_initial.json'
    if backup.exists():raise FileExistsError('Repair already recorded')
    shutil.copyfile(OUT/'measurement_lock.json',backup)
    sources=[*sorted((ROOT/'measurements_v1').glob('*.py')),*sorted((ROOT/'tests_measurements_v1').glob('*.py')),ROOT/'MEASUREMENTS_1_3_PROTOCOL_TH.md',PREP/'batch_lock.json',PRIOR/'REPORT_MANIFEST.json']
    for p in sources:
        target=OUT/'source_snapshot_repair_001'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    new={k:v for k,v in old.items() if k!='sha256'};new.update(bindings={str(p):sha256(p) for p in sources},supersedes_sha256=old['sha256'],
        reused_fingerprint_index_manifest_sha256=sha256(OUT/'fingerprint_index/index_manifest.json'),
        repair_reason='Separate fingerprint_precision from classification precision to avoid duplicate output keyword; add verified fingerprint-index/job resume; no model, source-data or cutoff changes')
    new['sha256']=digest(new);write_json(OUT/'measurement_lock.json',new)
    return new


def main(execute=False,resume=False):
    if not execute:raise PermissionError('Measurements require explicit --execute')
    lock=verify_preparation()
    if (OUT/'completion.json').exists():raise FileExistsError('Completed measurements preserved')
    base=read_json(BASE/'implementation_lock.json');inventory=base['inventory'];jobs=read_json(PREP/'jobs.json');schema=read_json(BASE/'feature_schema.json')
    wanted=make_requests(jobs,inventory)
    if not resume:create_index(base['data_root'],inventory,schema['feature_names'],wanted,OUT/'fingerprint_index')
    index=HashIndex(OUT/'fingerprint_index')
    for item in inventory:
        requested=wanted[item['source_file']]
        if requested.any():
            if index.by_file[item['file_id']]['source_sha256']!=item['sha256'] or not np.array_equal(index.arrays[item['file_id']]['available'],requested):raise ValueError('Reused fingerprint index differs from authorized source/row requests')
    del wanted
    attribution=[];sensitive=[];overlap=[];overlap_recounts=0;point_recounts=0
    try:
        for job in jobs:
            key=f"{job['fold_id']}_seed_{job['seed']}";folder=INPUTS/key;m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');primary=sorted(m['devices']).index(m['threshold_devices']['primary'])
            jobout=OUT/'jobs'/key
            if (jobout/'completion.json').exists():
                saved=verify_record(read_json(jobout/'completion.json'))
                if saved['measurement_lock_sha256']!=lock['sha256']:raise ValueError('Job belongs to another measurement version')
                for name,h in saved['files'].items():
                    if sha256(jobout/name)!=h:raise ValueError('Completed measurement job changed')
                overlap_recounts+=saved['overlap_recounts'];point_recounts+=saved['point_recounts'];continue
            if jobout.exists():raise FileExistsError('Incomplete measurement output preserved; use a new job output version')
            before_overlap,before_points=overlap_recounts,point_recounts
            frames={role:load_frame(folder,role,m,inventory) for role in ROLES};both=combine([frames['threshold_primary'],frames['threshold_secondary']]);thresholds=read_json(folder/'thresholds.json')
            expected_full=read_json(folder/'validation_model_metrics.json');expected_held=read_json(folder/'held_block_metrics.json');original_overlap=read_csv(folder/'overlap.csv')
            matches={role:{} for role in ROLES};rowpath=BASE/'rows'/job['fold_id']/f"seed_{job['seed']}"/'row_manifest.npz'
            for precision in ('hash64','hash32'):
                refs=references(index,m,rowpath,inventory,precision)
                for role,f in frames.items():
                    query=index.query(f,precision);member={u:match_rows(query,v) for u,v in refs.items()}
                    for reference,mask in member.items():
                        for cls in range(11):
                            expected=next(r for r in original_overlap if r['role']==role and r['precision']==precision and r['reference']==reference and r['class_id']==CLASSES[cls])
                            n=int(np.sum(f['classes']==cls));matched=int(np.sum(mask&(f['classes']==cls)))
                            if n!=int(expected['rows']) or matched!=int(expected['matching_rows']):raise ValueError('Recreated fingerprints do not reproduce original overlap counts')
                            overlap_recounts+=1
                    member['fit_union']=member['rf_train']|member['ae_fit'];member['exposure_union_including_stop']=member['fit_union']|member['ae_stop'];matches[role][precision]=member
            # Contexts: one model-validation and five held blocks for each threshold device.
            contexts=[]
            for held in range(cfg['blocks']):
                cal,ev,record=blocked_split(both,held,cfg['calibration_gap'],cfg['minimum_calibration_benign_rows']);calframe=subset(both,cal)
                selected={arm:read_json(folder/'blocked'/f'held_{held}'/f'{arm}_thresholds.json')['C4_device_block_max'] for arm in ('binary','multiclass')}
                for arm in selected:
                    if selected[arm]['source_identity_sha256']!=identity_digest(calframe):raise ValueError('Sensitivity calibration identities differ from frozen selections')
                for role in ('threshold_primary','threshold_secondary'):
                    f=frames[role];mask=f['blocks']==held
                    contexts.append((role,held,subset(f,mask),calframe,selected,mask))
            contexts.append(('validation_model',None,frames['validation_model'],both,{a:thresholds[a]['C4_device_block_max'] for a in ('binary','multiclass')},None))
            unique_cal={}
            for role,held,ev,cal,selected,evmask in contexts:
                if id(cal) not in unique_cal:unique_cal[id(cal)]={k:np.unique(cal[k]) for k in ('rf_binary','rf_multiclass','ae')}
            for role,held,ev,cal,selected,evmask in contexts:
                device=sorted(m['devices'])[int(ev['devices'][0])];context=dict(fold_id=job['fold_id'],seed=job['seed'],role=role,held_block=held,device=device,
                    scope='model_validation_selection_reuse' if held is None else 'conditional_held_block')
                for arm in ('binary','multiclass'):
                    rf,ae,y=ev['rf_'+arm],ev['ae'],ev['classes']
                    for budget in BUDGETS:
                        points=selected[arm]['budgets'][budget];value=ae_attribution(rf,ae,y,points['E1'],points['E3'])
                        for method,name in [('E1','E1_RF'),('E3','OR_at_E3_pair')]:
                            table=expected_full if held is None else expected_held
                            expected=next(r for r in table if r['arm']==arm and r['policy']=='C4_device_block_max' and r['budget']==float(budget) and r['method']==method and (held is None or (r['held_block']==held and r['device_id']==int(ev['devices'][0]))))
                            verify_counts(value['metrics'][name],expected);point_recounts+=1
                        attribution.append(dict(context,arm=arm,budget=float(budget),**value))
                        axes={'rf':unique_cal[id(cal)]['rf_'+arm],'ae':unique_cal[id(cal)]['ae']}
                        sensitive.extend(sensitivity(ev,cal,arm,points,budget,primary,context,axes))
                    points=selected[arm]['budgets']['0.01'];preds={'E1_RF':rf>=float(points['E1']['rf_threshold']),'E2_AE':ae>=float(points['E2']['ae_threshold']),
                        'E3_OR':(rf>=float(points['E3']['rf_threshold']))|(ae>=float(points['E3']['ae_threshold']))}
                    from .metrics import subgroup_metrics
                    for precision,members in matches[role].items():
                        for reference,mask in members.items():
                            mask=mask if evmask is None else mask[evmask]
                            for method,pred in preds.items():
                                for subgroup,metrics in subgroup_metrics(y,pred,mask).items():overlap.append(subgroup_record(context,arm,precision,reference,method,subgroup,metrics))
            jobout.mkdir(parents=True)
            # Persist each completed job before moving on; a failure never touches original outputs.
            for name,rows in [('ae_attribution.json',attribution),('sensitivity.json',sensitive),('overlap_metrics.json',overlap)]:write_json(jobout/name,rows)
            done=dict(measurement_lock_sha256=lock['sha256'],overlap_recounts=overlap_recounts-before_overlap,point_recounts=point_recounts-before_points,
                files={p.name:sha256(p) for p in jobout.glob('*.json')});done['sha256']=digest(done);write_json(jobout/'completion.json',done)
            print(json.dumps(dict(status='measured_job',fold_id=job['fold_id'],seed=job['seed'],attribution_points=len(attribution),sensitivity_points=len(sensitive),overlap_groups=len(overlap))),flush=True)
            attribution=[];sensitive=[];overlap=[];del contexts,frames,both,matches,unique_cal;gc.collect()
    finally:index.close()
    write_json(OUT/'completion.json',dict(status='complete_verified_measurements',jobs=27,original_overlap_class_counts_reproduced=overlap_recounts,original_detection_points_recounted=point_recounts,
        measurement_lock_sha256=lock['sha256'],test_inference=False,models_fit=False,dataset_modified=False,frozen_cutoffs_replaced=False,primary_policy='C4_device_block_max',primary_budget=.01))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','run','verify','repair']);p.add_argument('--execute',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
    print(preparation() if a.command=='prepare' else verify_preparation() if a.command=='verify' else repair_lock() if a.command=='repair' else main(a.execute,a.resume))
