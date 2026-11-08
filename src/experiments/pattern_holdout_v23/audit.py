"""Independently reconstruct assignments and budgets from bound input caches."""
import json
import numpy as np
from rf_inner_device_v4.data import Features
from src.experiments.rf_learning_curve_v16.run import inputs
from src.common import CLASSES,read_json,write_json
from src.benchmark_protocol import sha256,verify_record
from .common import OUT,HASH_ROOT,verify,seal,check,load_npz,assignments
from .partition import assign_roles,ROLE_NAMES,eligibility

def audit():
    lock=verify(deep=True);marker=verify_record(read_json(OUT/'all_assignments_frozen.json'));assert marker['preparation_sha256']==lock['sha256'] and marker['before_support_audit'] and len(marker['units'])==46
    for rel,h in marker['units'].items():check(OUT/rel,lock);assert sha256(OUT/rel/'completion.json')==h
    g=load_npz(OUT/'groups/groups.npz');N=len(g['hashes']);assert len(np.unique(g['hashes']))==N;assert np.isin(g['role'],[0,1,2]).all();counts=np.zeros(N,np.int64);labels=np.zeros(N,np.uint16);devs=np.zeros(N,np.uint8);anchors=np.zeros(N,bool);observed=[];files=lock['files'];inv,m=inputs();f=Features();rows=0
    try:
        for r in files:
            a=load_npz(assignments(r['file_id'])/'rows.npz');raw=f.arrays_for(m,r['source_file'],r['file_id']);np.testing.assert_array_equal(a['row_index'],raw['rows']);ids=a['group_id'];role=a['role'];assert len(ids)==r['valid_rows'];assert int(ids.max())<N
            with np.load(HASH_ROOT/f"file_{r['file_id']:03d}.npz",allow_pickle=False) as cache:np.testing.assert_array_equal(cache['masked85'],g['hashes'][ids])
            np.testing.assert_array_equal(role,g['role'][ids]);np.testing.assert_array_equal(a['fit_positions'],np.where(role==0)[0]);assert len(a['fit_positions'])==len(np.unique(a['fit_positions']));np.testing.assert_array_equal(a['block'][role==0],np.full(np.sum(role==0),255,np.uint8))
            for code in (1,2):
                where=np.where(role==code)[0];np.testing.assert_array_equal(a['block'][where],np.arange(len(where))*5//max(1,len(where)))
            u,n=np.unique(ids,return_counts=True);counts[u]+=n;np.bitwise_or.at(labels,u,np.uint16(1<<CLASSES.index(r['class_id'])));np.bitwise_or.at(devs,u,np.uint8(1<<lock['devices'].index(r['device_id'])));anchors[int(u[np.argmax(n)])]=True
            for code,name in enumerate(ROLE_NAMES):
                s=role==code;observed.append(dict(file_id=r['file_id'],device=r['device_id'],class_id=r['class_id'],role=name,rows=int(s.sum()),groups=len(np.unique(ids[s])),block_rows=[int(np.sum(s&(a['block']==b))) for b in range(5)]))
            rows+=len(ids)
    finally:f.close()
    for actual,expected in [(counts,g['row_counts']),(labels,g['label_masks']),(devs,g['device_masks']),(anchors,g['anchors'])]:np.testing.assert_array_equal(actual,expected)
    roles,strata=assign_roles(labels,anchors);np.testing.assert_array_equal(roles,g['role']);assert strata==read_json(OUT/'groups/strata.json');assert observed==read_json(OUT/'file_role_counts.json');lookup={(r['file_id'],r['role']):r for r in observed}
    overlaps={}
    for i,j in [(0,1),(0,2),(1,2)]:overlaps[ROLE_NAMES[i]+'__'+ROLE_NAMES[j]]=len(np.intersect1d(g['hashes'][roles==i],g['hashes'][roles==j]));assert overlaps[ROLE_NAMES[i]+'__'+ROLE_NAMES[j]]==0
    plans=read_json(OUT/'fit_pool_plan.json');summary=read_json(OUT/'fit_summary.json');assert len(summary)==10 and len(plans)==270
    for d in lock['fitsets']:
        own=[r for r in files if r['device_id'] in d['fit_devices']];s=next(r for r in summary if r['fit_id']==d['fit_id']);total=benign=0
        for c in CLASSES:
            sources=[r for r in own if r['class_id']==c];assert sources;cap=13113 if c=='benign' else 10000;budget=min(cap,min(lookup[(r['file_id'],'fit')]['rows'] for r in sources));assert s['class_file_budgets'][c]==budget
            for r in sources:
                p=next(p for p in plans if p['fit_id']==d['fit_id'] and p['file_id']==r['file_id']);assert p['budget']==budget and p['fit_pool_rows']==lookup[(r['file_id'],'fit')]['rows'] and p['fit_pool_groups']==lookup[(r['file_id'],'fit')]['groups'];assert p['arms']==['uniform10k','coverage10k'];total+=budget;benign+=budget if c=='benign' else 0
        assert s['planned_training_rows']==total and s['planned_benign_rows']==benign
    routes=read_json(OUT/'route_plan.json');assert len(routes)==20
    for original,r in zip(lock['routes'],routes):
        for k,v in original.items():assert r[k]==v
        s=next(s for s in summary if s['fit_id']==r['fit_id']);assert r['planned_training_rows']==s['planned_training_rows'] and r['minimum_fit_file_budget']==s['minimum_file_budget'] and r['all_attack_files_have_10k_budget']==s['all_attack_files_have_10k_budget']
        for prefix,device,role in [('calibration',r['calibration_device'],'calibration'),('evaluation',r['evaluation_device'],'evaluation')]:
            file=next(f for f in files if f['device_id']==device and f['class_id']=='benign');v=lookup[(file['file_id'],role)];assert r[prefix+'_benign_rows']==v['rows'] and r[prefix+'_benign_groups']==v['groups'] and r[prefix+'_benign_block_rows']==v['block_rows'] and r[prefix+'_min_benign_block_rows']==min(v['block_rows'])
        for c in CLASSES[1:]:
            for metric in ('rows','groups'):assert r['evaluation_attack_'+metric][c]==sum(lookup[(f['file_id'],'evaluation')][metric] for f in files if f['device_id']==r['evaluation_device'] and f['class_id']==c)
    for device in lock['devices']:
        rv=[r for r in routes if r['evaluation_device']==device];assert len(rv)==4
        for r in rv[1:]:assert r['evaluation_attack_rows']==rv[0]['evaluation_attack_rows'] and r['evaluation_attack_groups']==rv[0]['evaluation_attack_groups']
    gate=read_json(OUT/'readiness.json')
    for k,v in eligibility(routes).items():assert gate[k]==v
    assert rows==3435722 and not (OUT/'models').exists() and not (OUT/'scores').exists();verify(deep=True)
    result=dict(status='passed',preparation_sha256=lock['sha256'],source_files=45,source_rows=rows,global_groups=N,hash_role_intersections=overlaps,deterministic_global_roles_reproduced=True,all_labels_devices_counts_and_anchors_rebuilt=True,all_file_assignments_and_fit_eligible_positions_verified=True,all_20_routes_and_270_fit_budgets_verified=True,all_11_fit_classes_preserved=True,rank_blocks_verified=True,parent_models_caches_and_current_reference_unchanged=True,new_models=0,new_predictions=0,outer_validation_or_test=False)
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':audit()
