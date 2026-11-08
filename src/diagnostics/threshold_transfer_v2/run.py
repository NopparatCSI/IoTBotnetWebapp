"""Select on calibration only, seal all 27 jobs, then evaluate separately."""
from pathlib import Path
import argparse,gc,json,shutil
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.calibrate_thresholds import threshold_json
from multidevice_v1.data import combine,subset,blocked_split,identity_digest
from multidevice_v1.pipeline import pilot_gate
from measurements_v1.run import BASE,PREP,INPUTS,load_frame
from measurements_v1.metrics import TailCounts,measured
from measurements_v1.hashes import HashIndex
from measurements_v1.run import references
from src.overlap import match_rows
from measurements_4_6_v1.run import verify_manifest
from multidevice_batch_v1.protocol import verify as verify_batch
from .selection import select,FAMILIES

OUT=ROOT/'results/threshold_transfer_v2'
PRIOR=ROOT/'results/multidevice_measurements_4_6_v1'
MEASURED=ROOT/'results/multidevice_measurements_v1'
METHODS=(*FAMILIES,'nested_selected')


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing version')
    verify_batch(PREP);prior=verify_manifest(PRIOR/'REPORT_MANIFEST.json');verify_manifest(MEASURED/'REPORT_MANIFEST.json')
    verify_manifest(ROOT/'results/multidevice_development_analysis_v1/REPORT_MANIFEST.json')
    OUT.mkdir();sources=[*sorted((ROOT/'threshold_transfer_v2').glob('*.py')),*sorted((ROOT/'tests_threshold_transfer_v2').glob('*.py')),ROOT/'THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md',PRIOR/'REPORT_MANIFEST.json',MEASURED/'REPORT_MANIFEST.json',PREP/'batch_lock.json']
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    base=read_json(BASE/'implementation_lock.json');supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:assert sha256(r['path'])==r['sha256']
    for r in base['inventory']:assert sha256(Path(base['data_root'])/r['source_file'])==r['sha256']
    lock=dict(version='threshold-transfer-v2',bindings={str(p):sha256(p) for p in sources},runtime=runtime_versions(),families=list(FAMILIES),main_method='nested_selected',
        jobs=27,models_fit=False,test_inference=False,original_artifacts_replaced=False,primary_budget=.01,inner_gap=1000,inner_minimum_benign=1000,
        selection_role='outer_calibration_only',family_selection_supervised=True,prior_manifest_sha256=prior['sha256'],supplied_files=25,extracted_csv_files=89)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock);print(json.dumps(dict(status='prepared',lock=lock['sha256'])),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'experiment_lock.json'))
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime changed')
    for p,h in lock['bindings'].items():
        if sha256(p)!=h:raise ValueError('Experiment source changed: '+p)
    verify_batch(PREP);return lock


def frozen_job(folder,lock):
    r=verify_record(read_json(folder/'completion.json'))
    if r['experiment_sha256']!=lock['sha256']:raise ValueError('Wrong experiment lock')
    for p,h in r['files'].items():
        if sha256(folder/p)!=h:raise ValueError('Completed job changed')
    return r


def seal(folder,lock):
    record=dict(experiment_sha256=lock['sha256'],files={p.name:sha256(p) for p in folder.iterdir() if p.is_file() and p.name!='completion.json'})
    record['sha256']=digest(record);write_json(folder/'completion.json',record)


def canonical(frame,arm):
    return {k:frame['rf_'+arm] if k=='rf' else np.full(len(frame['classes']),'validation_threshold',dtype='<U20') if k=='roles' else frame[k] for k in ('rf','classes','devices','blocks','roles','file_id','row_index','rank')}


def frames_for(folder,m,inventory):
    return {r:load_frame(folder,r,m,inventory) for r in ('threshold_primary','threshold_secondary')}


def context_data(both,held,config,folder):
    if held is None:return both,None,read_json(folder/'thresholds.json')
    fitmask,evmask,_=blocked_split(both,held,config['calibration_gap'],config['minimum_calibration_benign_rows'])
    selected={a:read_json(folder/'blocked'/f'held_{held}'/f'{a}_thresholds.json') for a in ('binary','multiclass')}
    return subset(both,fitmask),evmask,selected


def select_all():
    lock=verify();inventory=read_json(BASE/'implementation_lock.json')['inventory'];jobs=read_json(PREP/'jobs.json')
    if (OUT/'selections_frozen.json').exists():raise FileExistsError('Selections already frozen; evaluate the frozen selections')
    for j in jobs:
        key=f"{j['fold_id']}_seed_{j['seed']}";target=OUT/'selections'/key
        if (target/'completion.json').exists():frozen_job(target,lock);continue
        if target.exists():raise FileExistsError('Incomplete selection preserved')
        folder=INPUTS/key;m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');frames=frames_for(folder,m,inventory);both=combine(list(frames.values()));primary=sorted(m['devices']).index(m['threshold_devices']['primary']);rows=[]
        for held in [None,*range(5)]:
            cal,evmask,old=context_data(both,held,cfg,folder)
            for arm in ('binary','multiclass'):
                if identity_digest(cal)!=old[arm]['C4_device_block_max']['source_identity_sha256']:raise ValueError('Outer calibration identity differs from frozen record')
                result=select(canonical(cal,arm),primary,cfg['calibration_gap'],cfg['minimum_calibration_benign_rows'])
                original=float(old[arm]['C4_device_block_max']['budgets']['0.01']['E1']['rf_threshold'])
                if float(result['final_candidates']['C4_reference']['cutoff'])!=original:raise ValueError('Reference threshold differs from baseline')
                rows.append(dict(j,arm=arm,held_block=held,**result))
        target.mkdir(parents=True);write_json(target/'selection.json',rows);seal(target,lock)
        print(json.dumps(dict(status='selection_job_complete',job=key,contexts=len(rows),model_validation_loaded=False)),flush=True);del both,frames,cal;gc.collect()
    record=dict(experiment_sha256=lock['sha256'],jobs=27,selections={f"{j['fold_id']}_seed_{j['seed']}":sha256(OUT/'selections'/f"{j['fold_id']}_seed_{j['seed']}"/'completion.json') for j in jobs},all_sealed_before_outer_evaluation=True)
    record['sha256']=digest(record);write_json(OUT/'selections_frozen.json',record)
    print(json.dumps(dict(status='all_27_selections_frozen_before_evaluation')),flush=True)


def verify_selections(lock):
    r=verify_record(read_json(OUT/'selections_frozen.json'))
    if r['experiment_sha256']!=lock['sha256']:raise ValueError('Wrong selection lock')
    for key,h in r['selections'].items():
        folder=OUT/'selections'/key
        if sha256(folder/'completion.json')!=h:raise ValueError('Frozen selection changed')
        frozen_job(folder,lock)
    return r


def count_matches(index,frames,m,j,inventory):
    refs=references(index,m,BASE/'rows'/j['fold_id']/f"seed_{j['seed']}"/'row_manifest.npz',inventory,'hash32')['rf_train']
    from src.common import read_csv
    overlap=read_csv(INPUTS/f"{j['fold_id']}_seed_{j['seed']}"/'overlap.csv');result={}
    for role,frame in frames.items():
        member=match_rows(index.query(frame,'hash32'),refs);result[role]=member
        for i,c in enumerate(CLASSES):
            expected=next(r for r in overlap if r['role']==role and r['precision']=='hash32' and r['reference']=='rf_train' and r['class_id']==c)
            if int(np.sum(member&(frame['classes']==i)))!=int(expected['matching_rows']):raise ValueError('Actual train overlap does not reproduce original counts')
    return result


def evaluate_all():
    lock=verify();freeze=verify_selections(lock);base=read_json(BASE/'implementation_lock.json');inventory=base['inventory'];jobs=read_json(PREP/'jobs.json');index=HashIndex(MEASURED/'fingerprint_index')
    try:
        for j in jobs:
            key=f"{j['fold_id']}_seed_{j['seed']}";dst=OUT/'evaluation'/key
            if (dst/'completion.json').exists():frozen_job(dst,lock);continue
            if dst.exists():raise FileExistsError('Incomplete evaluation preserved')
            folder=INPUTS/key;m=read_json(folder/'split_manifest.json');cfg=read_json(folder/'run_config.json');selections=read_json(OUT/'selections'/key/'selection.json');frames=frames_for(folder,m,inventory)
            frames['validation_model']=load_frame(folder,'validation_model',m,inventory);matches=count_matches(index,frames,m,j,inventory);both=combine([frames['threshold_primary'],frames['threshold_secondary']]);records=[];sensitive=[];recounts=0
            oldvm=read_json(folder/'validation_model_metrics.json');oldheld=read_json(folder/'held_block_metrics.json')
            for held in [None,*range(5)]:
                _,_,old=context_data(both,held,cfg,folder)
                for role in (['validation_model'] if held is None else ['threshold_primary','threshold_secondary']):
                    frame=frames[role];mask=np.ones(len(frame['classes']),dtype=bool) if held is None else frame['blocks']==held;f=subset(frame,mask);match=matches[role][mask];dev=int(f['devices'][0]);scope='model_validation_selection_reuse' if held is None else 'conditional_held_block'
                    ctx=dict(j,role=role,scope=scope,held_block=held,device=sorted(m['devices'])[dev],device_id=dev)
                    for arm in ('binary','multiclass'):
                        sel=next(r for r in selections if r['arm']==arm and r['held_block']==held);curve=TailCounts(f['rf_'+arm],f['classes']);subcurves={g:TailCounts(f['rf_'+arm][mm],f['classes'][mm]) for g,mm in [('matched',match),('unmatched',~match)]}
                        methods={family:family for family in FAMILIES};methods['nested_selected']=sel['selected_family']
                        for method,family in methods.items():
                            cut=float(sel['final_candidates'][family]['cutoff']);value=curve.evaluate(cut);subgroups={g:c.evaluate(cut) for g,c in subcurves.items()}
                            if any(subgroups['matched'][k]+subgroups['unmatched'][k]!=value[k] for k in ('rows','TP','FP','TN','FN')):raise AssertionError('Subgroup partition failed')
                            record=dict(ctx,arm=arm,policy=method,method='E1',budget=.01,rf_threshold=threshold_json(cut),selected_family=family,selection_status=sel['status'],useful=value['macro_attack_recall']>0,
                                **value,subgroups=subgroups);records.append(record)
                            if method=='C4_reference':
                                table=oldvm if held is None else oldheld;expected=next(r for r in table if r['arm']==arm and r['policy']=='C4_device_block_max' and r['budget']==.01 and r['method']=='E1' and (held is None or (r['held_block']==held and r['device_id']==dev)))
                                if any(value[k]!=expected[k] for k in ('TP','FP','TN','FN')):raise ValueError('Reference metrics do not reproduce baseline')
                                recounts+=1
                            if method in ('C4_reference','nested_selected'):
                                probes={p['probe']:p['cutoff'] for p in sel['calibration_sensitivity'][family]['probes']}
                                for name,probe in probes.items():
                                    q=curve.evaluate(float(probe));sensitive.append(dict(ctx,arm=arm,policy=method,probe=name,rf_threshold=probe,FPR_change=q['fpr']-value['fpr'],macro_recall_change=q['macro_attack_recall']-value['macro_attack_recall'],
                                        TP_change=q['TP']-value['TP'],FP_change=q['FP']-value['FP'],maximum_class_recall_change=max(abs(q['per_class'][c]['alert_rate']-value['per_class'][c]['alert_rate']) for c in CLASSES[1:] if value['per_class'][c]['support']),actual_threshold_changed=False))
            gates={}
            for policy in METHODS:
                gate_records=[dict(r,policy='C4_device_block_max') for r in records if r['policy']==policy and r['held_block'] is not None]
                gate_records.extend(r for r in oldheld if r['policy']=='C1_primary' and r['budget']==.01 and r['method']=='E1')
                gate_thresholds={}
                for a in ('binary','multiclass'):
                    full=next(r for r in selections if r['arm']==a and r['held_block'] is None);family=full['selected_family'] if policy=='nested_selected' else policy
                    gate_thresholds[a]={'C4_device_block_max':{'budgets':{'0.01':{'E1':{'useful':full['full_calibration_useful'][family]}}}}}
                gates[policy]=pilot_gate(gate_records,gate_thresholds,cfg)
                if policy=='C4_reference' and gates[policy]!=read_json(folder/'pilot_gate.json'):raise ValueError('Baseline gate differs')
            dst.mkdir(parents=True)
            for name,rows in [('metrics.json',records),('sensitivity.json',sensitive),('gates.json',gates)]:write_json(dst/name,rows)
            write_json(dst/'verification.json',dict(original_points_recounted=recounts,actual_train_overlap_class_counts_reproduced=33,all_selections_frozen_before_evaluation=freeze['sha256'],outer_scores_used_for_selection=False,test_inference=False))
            seal(dst,lock);print(json.dumps(dict(status='evaluation_job_complete',job=key,records=len(records),reference_recounts=recounts)),flush=True);del frames,both,matches;gc.collect()
    finally:index.close()
    write_json(OUT/'numeric_completion.json',dict(status='complete',jobs=27,experiment_sha256=lock['sha256'],selections_frozen_before_evaluation=freeze['sha256'],models_fit=False,test_inference=False,old_cutoffs_replaced=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','verify','select','evaluate']);a=p.parse_args();{'prepare':prepare,'verify':verify,'select':select_all,'evaluate':evaluate_all}[a.command]()
