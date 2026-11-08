import argparse,csv,gc,json
from pathlib import Path
import numpy as np
from scipy.stats import ks_2samp
from src.common import read_json,read_csv,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from rf_inner_device_v4.data import Features
from .common import ROOT,OUT,PARENT,BASE,INPUTS,JOB,key,FIELDS,FAMILIES,PRIMARY,verify,check,dataset_unchanged,verify_manifest
from .run import metadata,selected_x,normal_scores

def audit():
    lock=verify(deep=True);frozen=verify_record(read_json(OUT/'analysis_frozen.json'));assert frozen['diagnostic_sha256']==lock['sha256']
    for name,h in frozen['outputs'].items():assert sha256(OUT/name)==h,name
    assert sha256(OUT/'primary/score_curves.npz')==frozen['primary_curves_sha256']
    for fid,h in frozen['reference_units'].items():check(OUT/'references'/fid,lock);assert sha256(OUT/'references'/fid/'completion.json')==h
    base=read_json(BASE/'implementation_lock.json');inv=base['inventory'];byid={r['file_id']:r for r in inv};m=read_json(INPUTS/key(JOB)/'split_manifest.json');features=Features();frames={d:features.full_device(JOB,d,inv,benign_only=True) for d,role in m['devices'].items() if role=='train'};rows=read_json(OUT/'paired_transitions.json');cross=read_json(OUT/'crossover_counts.json');groups=read_json(OUT/'group_summary.json');dist=read_json(OUT/'score_distributions.json');parent_rows=read_json(PARENT/'route_metrics.json');n=ks_checks=cal_checks=coverage_checks=0
    try:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];old=metadata(fid,2000);new=metadata(fid,10000);s=old['classes']==0;t=new['classes']==0
            for field in ('classes','devices','file_id','row_index'):np.testing.assert_array_equal(old[field][s],new[field][t])
            selected={field:a[s] for field,a in old.items()};x=selected_x(selected,features,m,inv);full=np.concatenate([frames[d]['x'] for d in definition['fit_devices']]);se=np.load(OUT/'references'/fid/'selected_envelope.npz');fe=np.load(OUT/'references'/fid/'full_envelope.npz')
            for data,env in [(x,se),(full,fe)]:
                np.testing.assert_array_equal(data.min(axis=0),env['raw_min']);np.testing.assert_array_equal(data.max(axis=0),env['raw_max']);z=np.sign(data.astype(float))*np.log1p(np.abs(data.astype(float)));np.testing.assert_array_equal(np.quantile(z,[0,.01,.25,.5,.75,.99,1],axis=0),env['log_quantiles'])
            with np.load(OUT/'references'/fid/'hashes.npz',allow_pickle=False) as refs:
                for cap in (2000,10000):
                    af=metadata(fid,cap);keep=af['classes']!=0;af={field:v[keep] for field,v in af.items()};raw_parts=[];effective_parts=[]
                    for fileid in np.unique(af['file_id']):
                        record=byid[int(fileid)];assert record['device_id'] in definition['fit_devices'] and record['class_id']!='benign';arr=features.arrays_for(m,record['source_file'],int(fileid));positions=np.searchsorted(arr['rows'],af['row_index'][af['file_id']==fileid]);np.testing.assert_array_equal(arr['rows'][positions],af['row_index'][af['file_id']==fileid]);xx=arr['x'][positions].copy();raw_parts.append(fingerprints(xx,'<f4'));xx[:,lock['mask_indices']]=0;effective_parts.append(fingerprints(xx,'<f4'))
                    np.testing.assert_array_equal(np.unique(np.concatenate(raw_parts)),refs[f'attack_{cap}_raw']);np.testing.assert_array_equal(np.unique(np.concatenate(effective_parts)),refs[f'attack_{cap}_effective'])
                for tag,data in [('selected',x),('full',full)]:
                    np.testing.assert_array_equal(np.unique(fingerprints(data,'<f4')),refs[tag+'_raw']);projected=data.copy();projected[:,lock['mask_indices']]=0;np.testing.assert_array_equal(np.unique(fingerprints(projected,'<f4')),refs[tag+'_effective'])
                for route in (r for r in lock['routes'] if r['fit_id']==fid):
                    held=route['evaluation_device'];cal=route['calibration_device'];assert held not in definition['fit_devices'] and cal not in definition['fit_devices'];folder=OUT/'routes'/fid/held;check(folder,lock);assert sha256(folder/'completion.json')==frozen['route_units'][str(folder.relative_to(OUT))];case=read_json(folder/'case.json');frame=frames[held];values={cap:normal_scores(fid,held,cap,frame) for cap in FAMILIES};source={cap:normal_scores(fid,cal,cap,frames[cal]) for cap in FAMILIES};cuts={int(k):v for k,v in case['cutoffs'].items()};o=values[2000]>=cuts[2000];a=values[10000]>=cuts[10000];expected_masks=dict(added_FP=(~o)&a,resolved_FP=o&(~a),persistent_FP=o&a,stable_TN=(~o)&(~a));tr=next(r for r in rows if r['fit_id']==fid and r['held']==held)
                    for cap in FAMILIES:assert cuts[cap]==next(r['threshold'] for r in parent_rows if r['fit_id']==fid and r['evaluation_device']==held and r['family']==FAMILIES[cap])
                    assert tr['normal_rows']==len(o) and tr['old_FP']==int(o.sum()) and tr['new_FP']==int(a.sum()) and tr['new_FP']-tr['old_FP']==tr['added_FP']-tr['resolved_FP']
                    with np.load(folder/'benign_rows.npz',allow_pickle=False) as stored:
                        for field in FIELDS:np.testing.assert_array_equal(stored[field],frame[field])
                        for cap in FAMILIES:
                            np.testing.assert_array_equal(stored[f'score_{cap}'],values[cap]);tail=(source[cap][:,None]>=values[cap][None,:]).mean(axis=0) if len(values[cap])<10 else (len(source[cap])-np.searchsorted(np.sort(source[cap]),values[cap],side='left'))/len(source[cap]);np.testing.assert_array_equal(stored[f'source_tail_{cap}'],tail)
                            ks=float(ks_2samp(source[cap],values[cap]).statistic);dd=[r for r in dist if r['fit_id']==fid and r['held']==held and r['cap']==cap];assert len(dd)==12
                            for r in dd:
                                v=source[cap] if r['role']=='calibration' else values[cap];blocks=frames[cal]['blocks'] if r['role']=='calibration' else frame['blocks'];v=v if r['block']==-1 else v[blocks==r['block']];assert r['n']==len(v) and r['FP']==int(np.sum(v>=cuts[cap])) and abs(r['KS']-ks)<1e-12
                            ks_checks+=1
                            for b in range(5):
                                v=source[cap][frames[cal]['blocks']==b];budget=int(np.floor(.01*len(v)+1e-12));fp=int(np.sum(v>=cuts[cap]));assert fp<=budget;cal_checks+=1
                        for name,mask in expected_masks.items():np.testing.assert_array_equal(mask,stored[name]);assert int(mask.sum())==tr[name]
                        projected=frame['x'].copy();projected[:,lock['mask_indices']]=0
                        for space,vector in [('raw',frame['x']),('effective',projected)]:
                            hashes=fingerprints(vector,'<f4')
                            for label,reference in [('selected_benign','selected'),('full_fit_benign','full'),('attack_2000','attack_2000'),('attack_10000','attack_10000')]:
                                expected=np.isin(hashes,refs[reference+'_'+space]);np.testing.assert_array_equal(expected,stored[label+'_'+space]);coverage_checks+=1
                        active=[i for i in range(115) if i not in lock['mask_indices']];xx=np.asarray(frame['x'][:,active],dtype=float);zz=np.sign(xx)*np.log1p(np.abs(xx))
                        for label,env in [('selected',se),('full',fe)]:
                            q=env['log_quantiles'];cnt=((xx<env['raw_min'][active])|(xx>env['raw_max'][active])).sum(axis=1);np.testing.assert_array_equal(cnt,stored[label+'_outside_minmax']);cnt=((zz<q[1,active])|(zz>q[5,active])).sum(axis=1);np.testing.assert_array_equal(cnt,stored[label+'_outside_q01_q99'])
                        for r in (r for r in groups if r['fit_id']==fid and r['held']==held):
                            mask=expected_masks[r['group']];assert r['rows']==int(mask.sum())
                            for field in stored.files:
                                if field+'_rows' in r:assert r[field+'_rows']==int(stored[field][mask].sum())
                        for cap in (5000,10000):
                            r=next(r for r in cross if r['fit_id']==fid and r['held']==held and r['cap']==cap);A=int((values[2000]>=cuts[2000]).sum());B=int((values[cap]>=cuts[2000]).sum());C=int((values[cap]>=cuts[cap]).sum());D=int((values[2000]>=cuts[cap]).sum());assert (A,B,C,D)==tuple(r[k] for k in ('old_score_old_cut','new_score_old_cut','new_score_new_cut','old_score_new_cut'));assert r['average_order_score_component']+r['average_order_cut_component']==C-A
                    n+=1;gc.collect()
            se.close();fe.close();del x,full,z;gc.collect()
        exported=read_csv(OUT/'examples_primary.csv');raw_export=read_csv(OUT/'examples_primary_raw_strings.csv');assert len(exported)==len(raw_export)==frozen['raw_examples_verified'];names=read_json(BASE/'feature_schema.json')['feature_names'];frame=frames[PRIMARY['evaluation_device']];byline={int(r['csv_line_1based']):r for r in exported};raw_byline={int(r['csv_line_1based']):r for r in raw_export};assert len(byline)==len(exported)
        record=next(r for r in inv if r['device_id']==PRIMARY['evaluation_device'] and r['class_id']=='benign');path=Path(base['data_root'])/record['source_file'];found=0
        with path.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.reader(stream);assert next(reader)==names
            for index,values in enumerate(reader):
                line=index+2
                if line not in byline:continue
                e=byline[line];raw=raw_byline[line];assert int(e['row_index'])==index and int(e['data_row_1based'])==index+1 and raw['group']==e['group'];assert [raw[name] for name in names]==values;at=np.searchsorted(frame['row_index'],index);np.testing.assert_array_equal(np.array(values,dtype=float).astype(np.float32),frame['x'][at]);np.testing.assert_array_equal(np.array([e[name] for name in names],dtype=float).astype(np.float32),frame['x'][at]);found+=1
        assert found==len(exported) and sha256(path)==record['sha256']
        contrast=read_json(OUT/'feature_contrasts.json');assert all(r['feature_index'] not in lock['mask_indices'] and r['added_FP_rows']>=20 and r['stable_TN_rows']>=20 and r['association_only'] for r in contrast)
        assert sum(r['old_FP'] for r in rows)==9091 and sum(r['new_FP'] for r in rows)==10443 and sum(r['added_FP']-r['resolved_FP'] for r in rows)==1352
        assert n==20 and ks_checks==60 and cal_checks==300 and coverage_checks==160
        verify_manifest(PARENT/'REPORT_MANIFEST.json');dataset_unchanged();verify(deep=True)
    finally:features.close()
    result=dict(status='passed',routes=n,benign_score_vectors_reused_and_checked=60,KS_scipy_checks=ks_checks,source_calibration_blocks=cal_checks,coverage_vectors_reproduced=coverage_checks,all_transition_partitions_and_crossover_identities_verified=True,all_10_fit_benign_references_and_envelopes_reproduced=True,raw_CSV_examples_verified=found,masked_columns_excluded_from_ranges_and_feature_ranking=30,parent_artifacts_and_dataset_unchanged=True,new_models=0,new_inference=False,new_deployable_threshold=False,outer_validation_or_test=False,diagnostic_sha256=lock['sha256']);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

def finalize():
    lock=verify(deep=True);integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json');assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    path=OUT/'REPORT_MANIFEST.json'
    if path.exists():raise FileExistsError('Completed diagnosis preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified_post_hoc_benign_shift_diagnosis',routes=20,new_models=0,new_inference=False,new_deployable_threshold=False,old_models_replaced=False,outer_test=False,diagnostic_sha256=lock['sha256']));write_json(OUT/'workflow_status.json',dict(status='verified_delivery'))
    r=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=path},integrity=integrity);r['sha256']=digest(r);write_json(path,r);verify_manifest(path);print(json.dumps(dict(status='complete_verified',sha256=r['sha256'])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));a=p.parse_args();audit() if a.command=='audit' else finalize()
