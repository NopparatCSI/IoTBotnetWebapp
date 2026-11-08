import gc,json
import joblib,numpy as np
from src.common import CLASSES,read_json,write_json,read_csv
from src.calibrate_thresholds import threshold_json
from src.overlap import match_rows
from src.multiclass import multiclass_metrics
from multidevice_v1.data import combine,subset,blocked_split,identity_digest
from multidevice_v1.calibration import groups,exact
from multidevice_v1.pipeline import pilot_gate
from measurements_v1.run import load_frame
from measurements_v1.metrics import TailCounts,neighboring_probes,measured
from measurements_v1.hashes import HashIndex
from .common import OUT,BASE,INPUTS,JOBS,key,verify,seal,check,models_frozen
from .data import Features,evaluation_x,ROOT_MEASURED
from .train import score

VARIANTS=('baseline','weighted','validation_guard_selected')


def cut(cal,arm,policy,primary):
    g=groups(cal,policy,primary);threshold=max(exact(cal['rf_'+arm][mask],.01) for _,mask in g)
    counts=[dict(group=name,normal_rows=int(mask.sum()),FP=int(np.sum(cal['rf_'+arm][mask]>=threshold)),FP_budget=int(np.floor(.01*mask.sum()+1e-12))) for name,mask in g]
    if any(r['FP']>r['FP_budget'] for r in counts):raise AssertionError('Calibration FP budget failed')
    return threshold,counts


def rf_references(j,index,inventory):
    m=read_json(INPUTS/key(j)/'split_manifest.json');by_source={r['source_file']:r for r in inventory};parts=[]
    with np.load(BASE/'rows'/j['fold_id']/f"seed_{j['seed']}"/'row_manifest.npz',allow_pickle=False) as a:
        for e in m['entries']:
            if e['role']=='train' and e['use']=='rf_train':parts.append(index.selected(by_source[e['source_file']]['file_id'],a[e['rows_key']],'hash32'))
    return np.unique(np.concatenate(parts))


def score_thresholds():
    lock=verify();models_frozen(lock);check(OUT/'features/threshold',lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features('threshold')
    try:
        for j in JOBS:
            k=key(j);dst=OUT/'scores'/k
            if (dst/'completion.json').exists():check(dst,lock);continue
            if dst.exists():raise FileExistsError('Incomplete threshold scores retained')
            dst.mkdir(parents=True);folder=INPUTS/k;m=read_json(folder/'split_manifest.json');models={a:joblib.load(OUT/'models'/k/f'rf_{a}_weighted.joblib') for a in ('binary','multiclass')}
            for role in ('threshold_primary','threshold_secondary'):
                f=load_frame(folder,role,m,inventory);x=evaluation_x(j,f,features,inventory,'validation_threshold',True);values={}
                for arm in ('binary','multiclass'):
                    values['rf_'+arm],types=score(models[arm],x,arm)
                    if types is not None:np.savez_compressed(dst/(role+'_multiclass_types.npz'),**types)
                common={n:f[n] for n in ('classes','devices','file_id','row_index','rank','blocks')};np.savez_compressed(dst/(role+'_weighted_scores.npz'),**common,**values);del x;gc.collect()
                print(json.dumps(dict(status='calibration_scores_complete',job=k,role=role,rows=len(f['classes']))),flush=True)
            seal(dst,lock);del models;gc.collect()
    finally:features.close()


def load_new(j,role,old):
    path=OUT/'models'/key(j)/'VM_weighted_scores.npz' if role=='validation_model' else OUT/'scores'/key(j)/(role+'_weighted_scores.npz')
    with np.load(path,allow_pickle=False) as f:new={k:f[k] for k in f.files}
    for k in ('classes','devices','file_id','row_index','rank','blocks'):
        if not np.array_equal(new[k],old[k]):raise ValueError('New scores differ in evaluation identities')
    return new


def load_types(j,role,variant):
    p=INPUTS/key(j)/'scores'/role/'type_outputs.npz' if variant=='baseline' else OUT/'models'/key(j)/'VM_multiclass_types.npz' if role=='validation_model' else OUT/'scores'/key(j)/(role+'_multiclass_types.npz')
    with np.load(p,allow_pickle=False) as f:return {k:f[k] for k in ('closed_set','candidate_class')}


def main():
    lock=verify();freeze=models_frozen(lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];index=HashIndex(ROOT_MEASURED/'fingerprint_index')
    try:
        for j in JOBS:
            k=key(j);dst=OUT/'evaluation'/k
            if (dst/'completion.json').exists():check(dst,lock);continue
            if dst.exists():raise FileExistsError('Incomplete evaluation retained')
            check(OUT/'scores'/k,lock);folder=INPUTS/k;m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');primary=sorted(m['devices']).index(m['threshold_devices']['primary']);selection=read_json(OUT/'models'/k/'model_selection.json');selected={a:selection[a]['decision']['selected_variant'] for a in ('binary','multiclass')}
            roles=('validation_model','threshold_primary','threshold_secondary');old={r:load_frame(folder,r,m,inventory) for r in roles};new={r:load_new(j,r,old[r]) for r in roles};both={v:combine([frames['threshold_primary'],frames['threshold_secondary']]) for v,frames in [('baseline',old),('weighted',new)]}
            refs=rf_references(j,index,inventory);match={r:match_rows(index.query(old[r],'hash32'),refs) for r in roles};original_overlap=read_csv(folder/'overlap.csv')
            for r in roles:
                for i,c in enumerate(CLASSES):
                    expected=next(q for q in original_overlap if q['role']==r and q['reference']=='rf_train' and q['precision']=='hash32' and q['class_id']==c)
                    if int(np.sum(match[r]&(old[r]['classes']==i)))!=int(expected['matching_rows']):raise ValueError('Train overlap mask differs from baseline')
            types={v:{r:load_types(j,r,v) for r in roles} for v in ('baseline','weighted')};records=[];sensitivity=[];thresholds=[];type_records=[];full_useful={};recounts=0
            expected_vm=read_json(folder/'validation_model_metrics.json');expected_held=read_json(folder/'held_block_metrics.json')
            for held in [None,*range(5)]:
                cal={};oldpoints=read_json(folder/'thresholds.json') if held is None else {a:read_json(folder/'blocked'/f'held_{held}'/f'{a}_thresholds.json') for a in ('binary','multiclass')}
                for v in ('baseline','weighted'):
                    if held is None:cal[v]=both[v]
                    else:
                        fitmask,evmask,_=blocked_split(both[v],held,cfg['calibration_gap'],cfg['minimum_calibration_benign_rows']);cal[v]=subset(both[v],fitmask)
                if identity_digest(cal['baseline'])!=identity_digest(cal['weighted']):raise ValueError('Calibration rows differ between models')
                points={};probes={}
                for arm in ('binary','multiclass'):
                    if identity_digest(cal['baseline'])!=oldpoints[arm]['C4_device_block_max']['source_identity_sha256']:raise ValueError('Calibration identity differs from baseline')
                    for v in ('baseline','weighted'):
                        for policy in ('C1_primary','C4_device_block_max'):
                            cutoff,counts=cut(cal[v],arm,policy,primary);points[(v,arm,policy)]=cutoff
                            thresholds.append(dict(j,held_block=held,arm=arm,variant=v,policy=policy,rf_threshold=threshold_json(cutoff),calibration_identity_sha256=identity_digest(cal[v]),group_counts=counts))
                            if v=='baseline' and cutoff!=float(oldpoints[arm][policy]['budgets']['0.01']['E1']['rf_threshold']):raise ValueError('Baseline threshold changed')
                            if held is None:full_useful[(v,arm,policy)]=bool(np.any((cal[v]['rf_'+arm]>=cutoff)&(cal[v]['classes']!=0)))
                        cutoff=points[(v,arm,'C4_device_block_max')];probes[(v,arm)]=[p for p in neighboring_probes(cal[v]['rf_'+arm],cutoff) if p['probe'] in ('relax_1_score_groups','strict_1_score_groups')]
                for role in (['validation_model'] if held is None else ['threshold_primary','threshold_secondary']):
                    mask=np.ones(len(old[role]['classes']),dtype=bool) if held is None else old[role]['blocks']==held;f={v:subset(frames[role],mask) for v,frames in [('baseline',old),('weighted',new)]};matches=match[role][mask];dev=int(f['baseline']['devices'][0]);ctx=dict(j,role=role,held_block=held,scope='model_validation_selection_reuse' if held is None else 'conditional_held_block',device_id=dev,device=sorted(m['devices'])[dev])
                    for arm in ('binary','multiclass'):
                        curves={v:TailCounts(f[v]['rf_'+arm],f[v]['classes']) for v in ('baseline','weighted')};subcurves={v:{g:TailCounts(f[v]['rf_'+arm][mm],f[v]['classes'][mm]) for g,mm in [('matched',matches),('unmatched',~matches)]} for v in ('baseline','weighted')}
                        for variant in VARIANTS:
                            v=selected[arm] if variant=='validation_guard_selected' else variant
                            for policy in ('C1_primary','C4_device_block_max'):
                                cutoff=points[(v,arm,policy)];metric=curves[v].evaluate(cutoff);record=dict(ctx,arm=arm,variant=variant,source_variant=v,policy=policy,method='E1',budget=.01,rf_threshold=threshold_json(cutoff),**metric)
                                if policy=='C4_device_block_max':record['subgroups']={g:c.evaluate(cutoff) for g,c in subcurves[v].items()}
                                records.append(record)
                                if variant=='baseline':
                                    table=expected_vm if held is None else expected_held;e=next(r for r in table if r['arm']==arm and r['policy']==policy and r['budget']==.01 and r['method']=='E1' and (held is None or (r['held_block']==held and r['device_id']==dev)))
                                    if any(e[k]!=metric[k] for k in ('TP','FP','TN','FN')):raise ValueError('Baseline metrics recount changed')
                                    recounts+=1
                                if policy=='C4_device_block_max':
                                    for p in probes[(v,arm)]:
                                        q=curves[v].evaluate(p['cutoff']);sensitivity.append(dict(ctx,arm=arm,variant=variant,probe=p['probe'],rf_threshold=threshold_json(p['cutoff']),FPR_change=q['fpr']-metric['fpr'],macro_recall_change=q['macro_attack_recall']-metric['macro_attack_recall'],maximum_class_change=max(abs(q['per_class'][c]['alert_rate']-metric['per_class'][c]['alert_rate']) for c in CLASSES[1:] if metric['per_class'][c]['support'])))
                                    if arm=='multiclass':
                                        t=types[v][role];closed=t['closed_set'][mask];candidate=t['candidate_class'][mask];pred=np.where(f[v]['rf_multiclass']>=cutoff,candidate,0).astype(np.uint8)
                                        type_records.append(dict(ctx,variant=variant,source_variant=v,argmax=multiclass_metrics(f[v]['classes'],closed),gated=multiclass_metrics(f[v]['classes'],pred)))
            gates={}
            for variant in VARIANTS:
                values=[r for r in records if r['variant']==variant and r['held_block'] is not None];gatepoints={}
                for arm in ('binary','multiclass'):
                    v=selected[arm] if variant=='validation_guard_selected' else variant;gatepoints[arm]={'C4_device_block_max':{'budgets':{'0.01':{'E1':{'useful':full_useful[(v,arm,'C4_device_block_max')]}}}}}
                gates[variant]=pilot_gate(values,gatepoints,cfg)
            if gates['baseline']!=read_json(folder/'pilot_gate.json'):raise ValueError('Original baseline gate differs')
            dst.mkdir(parents=True)
            for name,content in [('metrics.json',records),('thresholds.json',thresholds),('gates.json',gates),('type_metrics.json',type_records),('sensitivity.json',sensitivity)]:write_json(dst/name,content)
            write_json(dst/'verification.json',dict(original_detection_points_recounted=recounts,original_RF_train_overlap_class_counts_reproduced=33,models_frozen_before_calibration=freeze['sha256'],test_inference=False));seal(dst,lock)
            print(json.dumps(dict(status='RF_experiment_job_evaluated',job=k,baseline_gate=gates['baseline']['passed'],selected_gate=gates['validation_guard_selected']['passed'],selected=selected)),flush=True);del old,new,both,types,match;gc.collect()
    finally:index.close()
    write_json(OUT/'numeric_completion.json',dict(status='complete',jobs=9,new_RF_models_trained=18,models_frozen_before_calibration=freeze['sha256'],experiment_sha256=lock['sha256'],test_inference=False,original_models_replaced=False,dataset_modified=False))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['score','evaluate']);a=p.parse_args();score_thresholds() if a.command=='score' else main()
