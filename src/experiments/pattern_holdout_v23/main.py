"""Freeze global roles before inspecting support; never fit or score a model."""
import argparse,json
import numpy as np
from rf_inner_device_v4.data import Features
from src.experiments.rf_coverage_v15.run import Hashes
from src.experiments.rf_learning_curve_v16.run import inputs
from src.benchmark_protocol import sha256
from src.common import read_json,write_json,digest
from .common import OUT,CLASSES,prepare,verify,seal,check,save_table,load_npz,assignments
from .partition import group_index,fit_positions,rank_blocks,ROLE_NAMES,eligibility

def freeze(lock):
    if (OUT/'all_assignments_frozen.json').exists():raise FileExistsError('Frozen partition preserved')
    inventory,m=inputs();features=Features();hashes=Hashes(features,m,inventory);files=lock['files'];parts=[];row_ids=[]
    try:
        for r in files:
            a=features.arrays_for(m,r['source_file'],r['file_id']);h=hashes.file(r['file_id'])['masked85'];assert len(h)==len(a['rows'])==r['valid_rows'];assert np.all(np.diff(a['rows'])>0);parts.append(h);row_ids.append(a['rows'].copy())
        g=group_index(parts,[CLASSES.index(r['class_id']) for r in files],[lock['devices'].index(r['device_id']) for r in files]);folder=OUT/'groups'
        if folder.exists():raise FileExistsError('Partial groups preserved')
        folder.mkdir();np.savez_compressed(folder/'groups.npz',**{k:g[k] for k in ('hashes','row_counts','label_masks','device_masks','anchors','role')});write_json(folder/'strata.json',g['strata']);anchors=[dict(**a,**{k:files[a['file_position']][k] for k in ('file_id','source_file','device_id','class_id')}) for a in g['source_anchors']];write_json(folder/'anchors.json',anchors);seal(folder,lock);units={'groups':sha256(folder/'completion.json')}
        for i,r in enumerate(files):
            folder=assignments(r['file_id'])
            if folder.exists():raise FileExistsError('Partial file assignment preserved')
            folder.mkdir(parents=True);ids=g['inverse'][g['offsets'][i]:g['offsets'][i+1]];roles=g['role'][ids];np.testing.assert_array_equal(g['hashes'][ids],parts[i]);np.savez_compressed(folder/'rows.npz',row_index=row_ids[i],group_id=ids,role=roles,block=rank_blocks(roles),fit_positions=fit_positions(roles));write_json(folder/'identity.json',dict(**{k:r[k] for k in ('file_id','source_file','device_id','class_id','valid_rows','sha256')},device_bit_index=lock['devices'].index(r['device_id']),class_index=CLASSES.index(r['class_id']),group_space=lock['group_space'],raw_csv_modified=False));seal(folder,lock);units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json')
        record=dict(preparation_sha256=lock['sha256'],units=units,source_files=len(files),global_groups=len(g['hashes']),rows=sum(map(len,parts)),before_support_audit=True,new_models=0,new_predictions=0);record['sha256']=digest(record);write_json(OUT/'all_assignments_frozen.json',record);print(json.dumps(dict(status='global_roles_and_45_files_frozen',rows=record['rows'],groups=record['global_groups'])),flush=True)
    finally:features.close()

def support_tables(lock,arrays,g):
    file_rows=[];device_rows=[];class_rows=[];global_rows=[];class_device=[]
    for r in lock['files']:
        a=arrays[r['file_id']]
        for code,name in enumerate(ROLE_NAMES):
            s=a['role']==code;file_rows.append(dict(file_id=r['file_id'],device=r['device_id'],class_id=r['class_id'],role=name,rows=int(s.sum()),groups=len(np.unique(a['group_id'][s])),block_rows=[int(np.sum(s&(a['block']==b))) for b in range(5)]))
    for code,name in enumerate(ROLE_NAMES):
        select=g['role']==code;global_rows.append(dict(role=name,rows=int(g['row_counts'][select].sum()),groups=int(select.sum()),anchor_groups=int(np.sum(select&g['anchors'])),multiclass_conflict_groups=int(np.sum(select&((g['label_masks']&(g['label_masks']-1))!=0))),binary_conflict_groups=int(np.sum(select&((g['label_masks']&1)!=0)&(g['label_masks']>1)))))
        for dev in lock['devices']:
            ids=[a['group_id'][a['role']==code] for r in lock['files'] if r['device_id']==dev for a in [arrays[r['file_id']]]];device_rows.append(dict(device=dev,role=name,rows=sum(len(x) for x in ids),groups=len(np.unique(np.concatenate(ids)))))
        for cls in CLASSES:
            subset=[r for r in file_rows if r['class_id']==cls and r['role']==name];ids=[arrays[r['file_id']]['group_id'][arrays[r['file_id']]['role']==code] for r in lock['files'] if r['class_id']==cls];class_rows.append(dict(class_id=cls,role=name,rows=sum(r['rows'] for r in subset),groups=len(np.unique(np.concatenate(ids))),devices_with_rows=sum(r['rows']>0 for r in subset)))
            for dev in lock['devices']:
                s=[r for r in subset if r['device']==dev];class_device.append(dict(device=dev,class_id=cls,role=name,rows=sum(r['rows'] for r in s),groups=sum(r['groups'] for r in s)))
    for name,rows in [('file_role_counts',file_rows),('device_role_counts',device_rows),('class_role_counts',class_rows),('global_role_counts',global_rows),('class_device_role_counts',class_device)]:save_table(name,rows)
    return file_rows

def make_plans(lock,file_rows):
    lookup={(r['file_id'],r['role']):r for r in file_rows};files=lock['files'];plans=[];fit_summary=[];route_rows=[]
    for d in lock['fitsets']:
        own=[r for r in files if r['device_id'] in d['fit_devices']];budgets={}
        for cls in CLASSES:
            sources=[r for r in own if r['class_id']==cls];assert sources,('Missing fit class',d['fit_id'],cls);counts=[lookup[(r['file_id'],'fit')]['rows'] for r in sources];cap=13113 if cls=='benign' else 10000;budgets[cls]=min(cap,min(counts))
            for r in sources:plans.append(dict(fit_id=d['fit_id'],file_id=r['file_id'],device=r['device_id'],class_id=cls,fit_pool_rows=lookup[(r['file_id'],'fit')]['rows'],fit_pool_groups=lookup[(r['file_id'],'fit')]['groups'],budget=budgets[cls],requested_cap=cap,reserved_rows_excluded=True,common_budget_from_fit3_only=True,arms=['uniform10k','coverage10k']))
        own_plans=[r for r in plans if r['fit_id']==d['fit_id']];fit_summary.append(dict(fit_id=d['fit_id'],fit_devices=d['fit_devices'],source_files=len(own),planned_training_rows=sum(r['budget'] for r in own_plans),planned_benign_rows=sum(r['budget'] for r in own_plans if r['class_id']=='benign'),class_file_budgets=budgets,minimum_file_budget=min(budgets.values()),all_11_classes=True,all_attack_files_have_10k_budget=all(budgets[c]==10000 for c in CLASSES[1:]),samples_selected=False))
    for route in lock['routes']:
        fit=next(r for r in fit_summary if r['fit_id']==route['fit_id']);cal=next(r for r in files if r['device_id']==route['calibration_device'] and r['class_id']=='benign');ev=next(r for r in files if r['device_id']==route['evaluation_device'] and r['class_id']=='benign');c=lookup[(cal['file_id'],'calibration')];e=lookup[(ev['file_id'],'evaluation')];attack_rows={cls:sum(lookup[(r['file_id'],'evaluation')]['rows'] for r in files if r['device_id']==route['evaluation_device'] and r['class_id']==cls) for cls in CLASSES[1:]};attack_groups={cls:sum(lookup[(r['file_id'],'evaluation')]['groups'] for r in files if r['device_id']==route['evaluation_device'] and r['class_id']==cls) for cls in CLASSES[1:]};route_rows.append(dict(**route,calibration_benign_rows=c['rows'],calibration_benign_groups=c['groups'],calibration_benign_block_rows=c['block_rows'],calibration_min_benign_block_rows=min(c['block_rows']),evaluation_benign_rows=e['rows'],evaluation_benign_groups=e['groups'],evaluation_benign_block_rows=e['block_rows'],evaluation_min_benign_block_rows=min(e['block_rows']),evaluation_attack_rows=attack_rows,evaluation_attack_groups=attack_groups,minimum_fit_file_budget=fit['minimum_file_budget'],all_attack_files_have_10k_budget=fit['all_attack_files_have_10k_budget'],planned_training_rows=fit['planned_training_rows'],all_11_fit_classes=True))
    save_table('fit_pool_plan',plans);save_table('fit_summary',fit_summary);save_table('route_plan',route_rows);result=eligibility(route_rows);result.update(preparation_sha256=lock['sha256'],all_11_classes_in_every_fitset=all(r['all_11_classes'] for r in fit_summary),all_assignments_frozen_before_support_audit=True);write_json(OUT/'readiness.json',result);return result

def analyze(lock):
    marker=read_json(OUT/'all_assignments_frozen.json');assert marker['before_support_audit'] and marker['preparation_sha256']==lock['sha256']
    for rel,h in marker['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    g=load_npz(OUT/'groups/groups.npz');arrays={r['file_id']:load_npz(assignments(r['file_id'])/'rows.npz') for r in lock['files']};file_rows=support_tables(lock,arrays,g);result=make_plans(lock,file_rows)
    conflict=np.flatnonzero((g['label_masks']&(g['label_masks']-1))!=0);examples=[]
    for gid in conflict[:25]:
        examples.append(dict(group_id=int(gid),hash_hex=g['hashes'][gid].tobytes().hex(),role=ROLE_NAMES[g['role'][gid]],labels=[c for i,c in enumerate(CLASSES) if int(g['label_masks'][gid])&(1<<i)],devices=[d for i,d in enumerate(lock['devices']) if int(g['device_masks'][gid])&(1<<i)],rows=int(g['row_counts'][gid])))
    write_json(OUT/'conflict_examples.json',examples);write_json(OUT/'workflow_status.json',dict(status='design_prepared_awaiting_independent_audit',new_models=0,new_predictions=0));print(json.dumps(result,ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('prepare','run'));args=parser.parse_args()
    if args.command=='prepare':prepare()
    else:
        lock=verify(deep=True);freeze(lock);analyze(lock)
