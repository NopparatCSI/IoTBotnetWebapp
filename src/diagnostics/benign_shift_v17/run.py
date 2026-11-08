import argparse,csv,gc,json
from pathlib import Path
import numpy as np
from src.common import read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.overlap import fingerprints
from rf_inner_device_v4.data import Features
from rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_coverage_v15.run import Hashes
from .common import ROOT,OUT,PARENT,BASE,INPUTS,JOB,key,FIELDS,FAMILIES,PRIMARY,prepare,verify,seal,check,score_path
from .methods import QUANTILES,transitions,distribution,tails,ks_direction,crossover,envelope,range_counts,spaced_positions,feature_contrast,log_values

def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)

def normal_scores(fid,device,cap,frame):
    with np.load(score_path(fid,device,FAMILIES[cap]),allow_pickle=False) as a:
        s=a['classes']==0
        for name in FIELDS:np.testing.assert_array_equal(a[name][s],frame[name])
        return a['scores'][s]

def metadata(fid,cap):
    with np.load(PARENT/'samples'/fid/f'rows_{cap}.npz',allow_pickle=False) as a:return {n:a[n] for n in ('classes','devices','file_id','row_index')}

def selected_x(frame,features,m,inventory):
    info={r['file_id']:r for r in inventory};x=np.empty((len(frame['classes']),115),np.float32)
    for fileid in np.unique(frame['file_id']):
        r=info[int(fileid)];s=frame['file_id']==fileid;x[s]=features.selected(m,r['source_file'],int(fileid),frame['row_index'][s],'train')
    return x

def fit_references(definition,frames,features,m,inventory,hashes,masker,lock):
    fid=definition['fit_id'];old=metadata(fid,2000);new=metadata(fid,10000);b0=old['classes']==0;b1=new['classes']==0
    for name in ('classes','devices','file_id','row_index'):np.testing.assert_array_equal(old[name][b0],new[name][b1])
    selected={name:values[b0] for name,values in old.items()};x=selected_x(selected,features,m,inventory);raw=fingerprints(x,'<f4');eff=fingerprints(masker.transform(x),'<f4');cached_raw,cached_eff=hashes.frame(selected);np.testing.assert_array_equal(raw,cached_raw);np.testing.assert_array_equal(eff,cached_eff)
    full=np.concatenate([frames[d]['x'] for d in definition['fit_devices']]);full_raw=fingerprints(full,'<f4');full_eff=fingerprints(masker.transform(full),'<f4');refs=dict(selected_raw=np.unique(raw),selected_effective=np.unique(eff),full_raw=np.unique(full_raw),full_effective=np.unique(full_eff))
    for cap,frame in [(2000,old),(10000,new)]:
        attack={n:v[frame['classes']!=0] for n,v in frame.items()};r,e=hashes.frame(attack);refs[f'attack_{cap}_raw']=np.unique(r);refs[f'attack_{cap}_effective']=np.unique(e)
    es,ef=envelope(x),envelope(full);folder=OUT/'references'/fid;folder.mkdir(parents=True)
    np.savez(folder/'hashes.npz',**refs);np.savez(folder/'selected_envelope.npz',**es);np.savez(folder/'full_envelope.npz',**ef)
    info=dict(fit_id=fid,fit_devices=definition['fit_devices'],excluded_devices=definition['excluded_devices'],selected_benign_rows=len(x),full_fit_benign_rows=len(full),selected_equals_10000_benign=True,selected_raw_patterns=len(refs['selected_raw']),selected_effective_patterns=len(refs['selected_effective']),full_raw_patterns=len(refs['full_raw']),full_effective_patterns=len(refs['full_effective']),selected_benign_conflicting_attack2000_effective=int(np.isin(refs['selected_effective'],refs['attack_2000_effective']).sum()),selected_benign_conflicting_attack10000_effective=int(np.isin(refs['selected_effective'],refs['attack_10000_effective']).sum()))
    write_json(folder/'identity.json',info);seal(folder,lock);return refs,es,ef,info

def group_record(meta,name,mask,scores,cutoffs,coverage,ranges,source_tails):
    n=int(mask.sum());r=dict(meta,group=name,rows=n)
    for cap in (2000,5000,10000):
        values=scores[cap][mask];r[f'score_{cap}_median']=float(np.median(values)) if n else None;r[f'FP_{cap}']=int(np.sum(values>=cutoffs[cap]));r[f'source_tail_{cap}_median']=float(np.median(source_tails[cap][mask])) if n else None
    for field,a in coverage.items():r[field+'_rows']=int(a[mask].sum());r[field+'_fraction']=float(np.mean(a[mask])) if n else None
    for field,a in ranges.items():r[field+'_any_rows']=int(np.sum(a[mask]>0));r[field+'_any_fraction']=float(np.mean(a[mask]>0)) if n else None;r[field+'_median_count']=float(np.median(a[mask])) if n else None
    return r

def profiles(meta,group,x,mask,es,ef,active,names):
    a=np.asarray(x[mask][:,active],dtype=float);n=len(a)
    if not n:return []
    z=log_values(a);q=np.quantile(z,[.05,.5,.95],axis=0);med=np.median(a,axis=0)
    return [dict(meta,group=group,rows=n,feature_index=int(index),feature=names[index],family=names[index].split('_L')[0],raw_median=float(med[j]),signed_log_q05=float(q[0,j]),signed_log_median=float(q[1,j]),signed_log_q95=float(q[2,j]),selected_fit_log_median=float(es['log_quantiles'][3,index]),full_fit_log_median=float(ef['log_quantiles'][3,index]),outside_selected_minmax_fraction=float(np.mean((a[:,j]<es['raw_min'][index])|(a[:,j]>es['raw_max'][index]))),outside_full_minmax_fraction=float(np.mean((a[:,j]<ef['raw_min'][index])|(a[:,j]>ef['raw_max'][index])))) for j,index in enumerate(active)]

def export_raw(examples,inventory,frames,base,names):
    info={r['file_id']:r for r in inventory};raw_rows=[];checked=0
    for fileid in sorted({r['file_id'] for r in examples}):
        r=info[fileid];assert r['class_id']=='benign';path=Path(base['data_root'])/r['source_file'];assert sha256(path)==r['sha256'];wanted={v['row_index']:v for v in examples if v['file_id']==fileid}
        with path.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.reader(stream);assert next(reader)==names
            for row_index,values in enumerate(reader):
                if row_index not in wanted:continue
                e=wanted.pop(row_index);frame=frames[r['device_id']];at=np.searchsorted(frame['row_index'],row_index);assert int(frame['row_index'][at])==row_index;assert len(values)==115;np.testing.assert_array_equal(np.asarray(values,dtype=float).astype(np.float32),frame['x'][at])
                raw_rows.append(dict(group=e['group'],source_file=r['source_file'],data_row_1based=row_index+1,csv_line_1based=row_index+2,**dict(zip(names,values))));checked+=1
                if not wanted:break
        assert not wanted and sha256(path)==r['sha256']
    write_csv(OUT/'examples_primary_raw_strings.csv',raw_rows);return checked

def run():
    lock=verify(deep=True)
    if (OUT/'analysis_frozen.json').exists():raise FileExistsError('Completed analysis preserved')
    base=read_json(BASE/'implementation_lock.json');inventory=base['inventory'];m=read_json(INPUTS/key(JOB)/'split_manifest.json');names=read_json(BASE/'feature_schema.json')['feature_names'];active=np.array([i for i in range(115) if i not in lock['mask_indices']]);assert len(active)==85
    parent_records=read_json(PARENT/'route_metrics.json');features=Features();hashes=Hashes(features,m,inventory);masker=MaskMIH(tuple(lock['mask_indices']));frames={};score_cache={};transition_rows=[];group_rows=[];dist_rows=[];cross_rows=[];cal_rows=[];contrast_rows=[];profile_rows=[];reference_rows=[];examples=[];route_units={};reference_units={}
    try:
        for device,role in m['devices'].items():
            if role!='train':continue
            frames[device]=features.full_device(JOB,device,inventory,benign_only=True);assert np.all(frames[device]['classes']==0)
        def scores(fid,device,cap):
            token=(fid,device,cap)
            if token not in score_cache:score_cache[token]=normal_scores(fid,device,cap,frames[device])
            return score_cache[token]
        for definition in lock['fitsets']:
            fid=definition['fit_id'];refs,es,ef,ref_info=fit_references(definition,frames,features,m,inventory,hashes,masker,lock);reference_rows.append(ref_info);reference_units[fid]=sha256(OUT/'references'/fid/'completion.json')
            for route in (r for r in lock['routes'] if r['fit_id']==fid):
                held=route['evaluation_device'];cal=route['calibration_device'];assert held not in definition['fit_devices'] and cal not in definition['fit_devices'] and held!=cal
                meta=dict(fit_id=fid,held=held,calibration=cal);frame=frames[held];x=frame['x'];values={cap:scores(fid,held,cap) for cap in (2000,5000,10000)};source={cap:scores(fid,cal,cap) for cap in (2000,5000,10000)};cutoffs={cap:next(r['threshold'] for r in parent_records if r['family']==FAMILIES[cap] and r['fit_id']==fid and r['evaluation_device']==held) for cap in values};source_tail={cap:tails(source[cap],values[cap]) for cap in values}
                for cap in values:
                    old=next(r for r in parent_records if r['family']==FAMILIES[cap] and r['fit_id']==fid and r['evaluation_device']==held);assert int(np.sum(values[cap]>=cutoffs[cap]))==old['metrics']['overall']['FP']
                    for b in range(5):
                        s=frames[cal]['blocks']==b;n=int(s.sum());fp=int(np.sum(source[cap][s]>=cutoffs[cap]));budget=int(np.floor(.01*n+1e-12));assert old['calibration_groups'][b]==dict(block=b,normal_rows=n,FP=fp,FP_budget=budget) and fp<=budget
                        cal_rows.append(dict(meta,cap=cap,block=b,rows=n,FP=fp,budget=budget,threshold=cutoffs[cap]))
                    ks=ks_direction(source[cap],values[cap])
                    for role,v,blocks in [('calibration',source[cap],frames[cal]['blocks']),('held',values[cap],frame['blocks'])]:
                        for b in [-1,0,1,2,3,4]:
                            a=v if b==-1 else v[blocks==b];dist_rows.append(dict(meta,cap=cap,role=role,block=b,threshold=cutoffs[cap],FP=int(np.sum(a>=cutoffs[cap])),FPR=float(np.mean(a>=cutoffs[cap])),**distribution(a),**ks))
                for cap in (5000,10000):cross_rows.append(dict(meta,cap=cap,old_cut=cutoffs[2000],new_cut=cutoffs[cap],**crossover(values[2000],values[cap],cutoffs[2000],cutoffs[cap])))
                groups=transitions(values[2000],values[10000],cutoffs[2000],cutoffs[10000]);tr=dict(meta,normal_rows=len(x),old_FP=int(np.sum(values[2000]>=cutoffs[2000])),new_FP=int(np.sum(values[10000]>=cutoffs[10000])),**{name:int(mask.sum()) for name,mask in groups.items()});assert tr['new_FP']-tr['old_FP']==tr['added_FP']-tr['resolved_FP'];transition_rows.append(tr)
                raw=fingerprints(x,'<f4');eff=fingerprints(masker.transform(x),'<f4');coverage={}
                for space,h in [('raw',raw),('effective',eff)]:
                    coverage['selected_benign_'+space]=np.isin(h,refs['selected_'+space]);coverage['full_fit_benign_'+space]=np.isin(h,refs['full_'+space]);assert np.all(~coverage['selected_benign_'+space]|coverage['full_fit_benign_'+space])
                    for cap in (2000,10000):coverage[f'attack_{cap}_'+space]=np.isin(h,refs[f'attack_{cap}_'+space])
                ranges={}
                for name,env in [('selected',es),('full',ef)]:ranges.update({name+'_'+k:v for k,v in range_counts(x,env,active).items()})
                for name,mask in groups.items():group_rows.append(group_record(meta,name,mask,values,cutoffs,coverage,ranges,source_tail));profile_rows.extend(profiles(meta,name,x,mask,es,ef,active,names))
                profile_rows.extend(profiles(meta,'held_all',x,np.ones(len(x),bool),es,ef,active,names));profile_rows.extend(profiles(meta,'calibration_all',frames[cal]['x'],np.ones(len(frames[cal]['x']),bool),es,ef,active,names));contrast_rows.extend(dict(meta,**r) for r in feature_contrast(x,groups['added_FP'],groups['stable_TN'],es,active,names))
                folder=OUT/'routes'/fid/held;folder.mkdir(parents=True)
                np.savez_compressed(folder/'benign_rows.npz',**{n:frame[n] for n in FIELDS},**{f'score_{cap}':v for cap,v in values.items()},**{f'source_tail_{cap}':v for cap,v in source_tail.items()},**groups,**coverage,**ranges)
                write_json(folder/'case.json',dict(meta,transition=tr,cutoffs={str(k):v for k,v in cutoffs.items()},feature_raw_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),fit_devices=definition['fit_devices']));seal(folder,lock);route_units[str(folder.relative_to(OUT))]=sha256(folder/'completion.json')
                if all(route[k]==v for k,v in PRIMARY.items()):
                    primary=OUT/'primary';primary.mkdir();np.savez_compressed(primary/'score_curves.npz',**{f'source_{cap}':v for cap,v in source.items()},**{f'held_{cap}':v for cap,v in values.items()},**{f'cut_{cap}':v for cap,v in cutoffs.items()})
                    for group,mask in groups.items():
                        for pos in spaced_positions(mask,lock['examples_per_transition']):
                            e=dict(group=group,file_id=int(frame['file_id'][pos]),row_index=int(frame['row_index'][pos]),data_row_1based=int(frame['row_index'][pos])+1,csv_line_1based=int(frame['row_index'][pos])+2,**{f'score_{cap}':float(values[cap][pos]) for cap in values},**{f'cut_{cap}':cutoffs[cap] for cap in values},**{n:bool(v[pos]) for n,v in coverage.items()},**{n:int(v[pos]) for n,v in ranges.items()})
                            examples.append(dict(e,**{name:float(x[pos,i]) for i,name in enumerate(names)}))
                print(json.dumps(dict(status='route_analyzed',**tr)),flush=True);gc.collect()
        for name,rows in [('paired_transitions',transition_rows),('group_summary',group_rows),('score_distributions',dist_rows),('crossover_counts',cross_rows),('calibration_direct_counts',cal_rows),('feature_contrasts',contrast_rows),('feature_profiles',profile_rows),('benign_references',reference_rows)]:save(name,rows)
        write_csv(OUT/'examples_primary.csv',examples);raw_checked=export_raw(examples,inventory,frames,base,names)
        frozen=dict(diagnostic_sha256=lock['sha256'],route_units=route_units,reference_units=reference_units,primary_curves_sha256=sha256(OUT/'primary/score_curves.npz'),raw_examples_verified=raw_checked,routes=len(transition_rows),new_fit=False,new_inference=False,new_cutoff=False,outputs={str(p.relative_to(OUT)):sha256(p) for p in sorted(OUT.glob('*')) if p.is_file() and p.name!='analysis_frozen.json'});frozen['sha256']=digest(frozen);write_json(OUT/'analysis_frozen.json',frozen);write_json(OUT/'workflow_status.json',dict(status='analysis_complete',awaiting_audit=True));print(json.dumps(dict(status='analysis_complete',routes=20,raw_examples=raw_checked)),flush=True)
    finally:features.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));args=p.parse_args();prepare() if args.command=='prepare' else run()
