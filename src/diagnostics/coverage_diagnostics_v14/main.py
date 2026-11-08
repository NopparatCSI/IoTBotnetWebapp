import argparse,csv,json,shutil
from collections import Counter
from pathlib import Path
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.overlap import fingerprints
from rf_group_mask_v10.common import BASE,INPUTS,JOB,key,verify as verify10
from rf_group_mask_v10.pipeline import MaskMIH,collision_summary
from rf_inner_device_v4.data import Features,train_frame
from rf_multical_v5.common import dataset_unchanged
from measurements_4_6_v1.run import verify_manifest
from multidevice_v1.data import identity_digest,subset
from .methods import partition,feature_ranges

OUT=ROOT/'results/coverage_diagnostics_v14'
PROTOCOL=ROOT/'COVERAGE_DIAGNOSTICS_V14_PROTOCOL_TH.md'
PARENT=ROOT/'results/rf_group_mask_v10'
SPACES=('original115','masked85')
BANDS=((1,1),(2,5),(6,20),(21,100),(101,1000),(1001,None))


def inputs():
    base=read_json(BASE/'implementation_lock.json');m=read_json(INPUTS/key(JOB)/'split_manifest.json')
    inventory=[r for r in base['inventory'] if m['devices'][r['device_id']]=='train']
    assert len(inventory)==45 and len({r['device_id'] for r in inventory})==5
    return base,m,inventory


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing diagnostics')
    parent=verify10();verify_manifest(PARENT/'REPORT_MANIFEST.json')
    verify_manifest(ROOT/'results/rf_masked_weights_v13/REPORT_MANIFEST.json');dataset_unchanged()
    base,m,inv=inputs();cache=Features();bindings={}
    fixed=[*sorted((ROOT/'coverage_diagnostics_v14').glob('*.py')),*sorted((ROOT/'tests_coverage_diagnostics_v14').glob('*.py')),PROTOCOL,ROOT/'CURRENT_RESEARCH_REFERENCE.json',PARENT/'REPORT_MANIFEST.json',ROOT/'results/rf_masked_weights_v13/REPORT_MANIFEST.json',BASE/'feature_schema.json',BASE/'implementation_lock.json',INPUTS/key(JOB)/'split_manifest.json',BASE/'rows'/JOB['fold_id']/f"seed_{JOB['seed']}"/'row_manifest.npz',ROOT/'src/overlap.py',ROOT/'rf_inner_device_v4/data.py',ROOT/'rf_pattern_v3/data.py',ROOT/'rf_group_mask_v10/pipeline.py']
    control=verify_record(read_json(ROOT/'CURRENT_RESEARCH_REFERENCE.json'))
    assert control['family']=='mask_mih' and control['max_features']=='sqrt'
    for q in control['models']:
        for kind in ('model','reference'):
            assert sha256(q[kind+'_path'])==q[kind+'_sha256']
            fixed.append(Path(q[kind+'_path']))
    for r in inv:
        c=cache.records[r['file_id']];assert c['source_sha256']==r['sha256']
        fixed.append(Path(c['folder'])/'source_identity.json')
        for name,h in c['files'].items():
            p=Path(c['folder'])/name;assert sha256(p)==h;p0=str(p);bindings[p0]=h
    cache.close()
    for p in fixed:bindings[str(p)]=sha256(p)
    OUT.mkdir();(OUT/'hashes').mkdir();(OUT/'source_snapshot').mkdir()
    for p in [*sorted((ROOT/'coverage_diagnostics_v14').glob('*.py')),*sorted((ROOT/'tests_coverage_diagnostics_v14').glob('*.py')),PROTOCOL]:
        dst=OUT/'source_snapshot'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
    lock=dict(job=JOB,runtime=runtime_versions(),bindings=bindings,fitsets=parent['fitsets'],mask_indices=parent['mask_indices'],sources=inv,spaces=SPACES,
        full_pool_rows=sum(r['valid_rows'] for r in inv),role='outer_train_only',models_fitted=0,new_inference=False,outer_validation_or_test_features_read=False,dataset_modified=False,selected_training_rows_changed=False)
    lock['sha256']=digest(lock);write_json(OUT/'experiment_lock.json',lock)
    print(json.dumps(dict(status='prepared',sources=len(inv),pool_rows=lock['full_pool_rows'],sha256=lock['sha256'])),flush=True)


def verify(full=True):
    lock=verify_record(read_json(OUT/'experiment_lock.json'));assert runtime_versions()==lock['runtime']
    for p,h in lock['bindings'].items():
        if full or 'train_device_features' not in p:assert sha256(p)==h,p
    return lock


def run():
    lock=verify();base,m,inv=inputs();features=Features();schema=read_json(BASE/'feature_schema.json')['feature_names'];active=np.ones(115,bool);active[lock['mask_indices']]=False
    if (OUT/'run_complete.json').exists():raise FileExistsError('Preserve completed diagnostics')
    outer,_=train_frame(JOB,features,base['inventory']);devices=sorted(m['devices'])
    for f in lock['fitsets']:
        actual=subset(outer,np.isin(outer['devices'],[devices.index(d) for d in f['fit_devices']]))
        old=read_json(PARENT/'models'/f['fit_id']/'fit_identity.json')
        assert identity_digest(actual)==old['fit_identity_sha256'] and len(actual['classes'])==old['fit_rows']
    del outer,actual
    entries={e['source_file']:e for e in m['entries'] if e['role']=='train' and e['use']=='rf_train'}
    cover=[];blocks=[];bands=[];ranges=[];examples=[];indices=[]
    rows_path=BASE/'rows'/JOB['fold_id']/f"seed_{JOB['seed']}"/'row_manifest.npz'
    with np.load(rows_path,allow_pickle=False) as rows:
        for r in inv:
            a=features.arrays_for(m,r['source_file'],r['file_id']);x=a['x'];rawrows=np.asarray(a['rows']);chosen=rows[entries[r['source_file']]['rows_key']];at=np.searchsorted(rawrows,chosen)
            assert len(at)==len(np.unique(at)) and np.array_equal(rawrows[at],chosen)
            selected=np.zeros(len(x),bool);selected[at]=True;remaining=~selected
            raw=fingerprints(x,'<f4');np.testing.assert_array_equal(raw,a['hash32'])
            masked=fingerprints(MaskMIH(tuple(lock['mask_indices'])).transform(x),'<f4')
            np.savez(OUT/'hashes'/f"file_{r['file_id']:03d}.npz",original115=raw,masked85=masked,selected=selected)
            lo,hi,outside,any115=feature_ranges(x,selected);any85=0
            for start in range(0,len(x),10000):
                v=np.asarray(x[start:start+10000])[remaining[start:start+10000]][:,active]
                any85+=int(np.any((v<lo[active])|(v>hi[active]),axis=1).sum())
            meta={k:r[k] for k in ('file_id','source_file','device_id','class_id')}
            for j,name in enumerate(schema):
                ranges.append(dict(meta,feature=name,masked=not bool(active[j]),train_min=float(lo[j]),train_max=float(hi[j]),remaining_rows=int(remaining.sum()),remaining_outside_rows=int(outside[j]),remaining_outside_fraction=float(outside[j]/remaining.sum()) if remaining.any() else None))
            rankblocks=np.minimum(np.arange(len(x))*5//len(x),4)
            for space,h in zip(SPACES,(raw,masked)):
                row,d=partition(h,selected)
                cover.append(dict(meta,space=space,**row,remaining_outside_any_feature_rows=any115 if space=='original115' else any85))
                for b in range(5):
                    s=rankblocks==b;rest=s&remaining;n=int(rest.sum())
                    blocks.append(dict(meta,space=space,valid_rank_block=b,pool_rows=int(s.sum()),selected_rows=int(np.sum(s&selected)),remaining_rows=n,remaining_missing_rows=int(np.sum(rest&~d['covered'])),remaining_row_coverage=float(d['covered'][rest].mean()) if n else None))
                for lower,upper in BANDS:
                    s=(d['counts']>=lower)&((d['counts']<=upper) if upper else True)
                    bands.append(dict(meta,space=space,frequency_lower=lower,frequency_upper=upper,pool_patterns=int(s.sum()),missing_patterns=int(np.sum(s&~d['seen'])),pool_rows=int(d['counts'][s].sum()),missing_rows=int(d['counts'][s&~d['seen']].sum())))
                missing=np.flatnonzero(~d['seen']);order=missing[np.argsort(-d['counts'][missing],kind='stable')[:3]]
                for group in order:
                    pos=int(np.flatnonzero(d['inverse']==group)[0]);full=np.asarray(x[pos]).copy();effective=full.copy()
                    if space=='masked85':effective[lock['mask_indices']]=0
                    assert fingerprints(effective[None,:],'<f4')[0]==h[pos]
                    examples.append(dict(meta,space=space,fingerprint=bytes(h[pos]).hex(),pool_frequency=int(d['counts'][group]),raw_row_index=int(rawrows[pos]),csv_line_number=int(rawrows[pos])+2,features_original115={k:float(v) for k,v in zip(schema,full)}))
            indices.append(dict(meta,pool_rows=len(x),selected_rows=int(selected.sum()),selected_raw_rows_sha256=digest([int(v) for v in chosen])))
            print(json.dumps(dict(status='file_checked',file_id=r['file_id'],class_id=r['class_id'],pool_rows=len(x),selected_rows=len(chosen))),flush=True)
    features.close()
    for name,rr in [('file_coverage',cover),('block_coverage',blocks),('frequency_coverage',bands),('feature_range_coverage',ranges),('file_identities',indices)]:write_json(OUT/(name+'.json'),rr);write_csv(OUT/(name+'.csv'),rr)
    write_json(OUT/'missing_examples.json',examples);write_csv(OUT/'missing_examples.csv',[{k:v for k,v in r.items() if k!='features_original115'} for r in examples])
    fit_records=[];fit_summary=[]
    for f in lock['fitsets']:
        src=[r for r in inv if r['device_id'] in f['fit_devices']];assert len(f['fit_devices'])==3 and not set(f['excluded_devices'])&set(f['fit_devices'])
        data={r['file_id']:dict(np.load(OUT/'hashes'/f"file_{r['file_id']:03d}.npz",allow_pickle=False)) for r in src}
        for space in SPACES:
            all_h=np.concatenate([data[r['file_id']][space] for r in src]);all_y=np.concatenate([np.full(r['valid_rows'],CLASSES.index(r['class_id']),np.uint8) for r in src]);all_s=np.concatenate([data[r['file_id']]['selected'] for r in src]);train_ref=np.unique(all_h[all_s])
            summ=dict(fit_id=f['fit_id'],space=space,fit_devices=f['fit_devices'],pool_rows=len(all_h),selected_rows=int(all_s.sum()),selected_conflicts=collision_summary(all_h[all_s],all_y[all_s]),full_pool_conflicts=collision_summary(all_h,all_y),selected_binary_conflicts=collision_summary(all_h[all_s],(all_y[all_s]!=0).astype(np.uint8)),full_pool_binary_conflicts=collision_summary(all_h,(all_y!=0).astype(np.uint8)))
            old=read_json(PARENT/'models'/f['fit_id']/'fit_identity.json');assert summ['selected_rows']==old['fit_rows']
            assert summ['selected_conflicts']['unique_patterns']==old['original_patterns' if space=='original115' else 'effective_patterns']
            fit_summary.append(summ)
            for ci,cls in enumerate(CLASSES):
                s=all_y==ci;h=all_h[s];chosen=all_s[s];row,part=partition(h,chosen);rest=~chosen
                same=part['covered'][rest];any_label=np.isin(h[rest],train_ref)
                fit_records.append(dict(fit_id=f['fit_id'],space=space,class_id=cls,**row,remaining_covered_any_label=int(any_label.sum()),remaining_covered_only_other_label=int(np.sum(any_label&~same))))
        print(json.dumps(dict(status='fitset_checked',fit_id=f['fit_id'])),flush=True)
    write_json(OUT/'fit_class_coverage.json',fit_records);write_csv(OUT/'fit_class_coverage.csv',fit_records);write_json(OUT/'fit_summary.json',fit_summary)
    aggregate=[]
    for space in SPACES:
        for cls in CLASSES:
            rr=[r for r in cover if r['space']==space and r['class_id']==cls]
            fields=['pool_rows','selected_rows','remaining_rows','pool_patterns','selected_patterns','missing_patterns','remaining_covered_rows','remaining_missing_rows','additional_patterns_upper_bound','max_pool_covered_rows_at_same_budget','pool_covered_rows']
            q={k:sum(r[k] for r in rr) for k in fields}
            aggregate.append(dict(space=space,class_id=cls,source_files=len(rr),**q,pattern_coverage=q['selected_patterns']/q['pool_patterns'],remaining_row_coverage=q['remaining_covered_rows']/q['remaining_rows'],all_files_patterns_fit_same_budget=all(r['all_patterns_fit_same_budget'] for r in rr)))
    write_json(OUT/'class_summary.json',aggregate);write_csv(OUT/'class_summary.csv',aggregate)
    write_json(OUT/'run_complete.json',dict(status='analyzed',sources=45,spaces=2,fitsets=10,models_fitted=0,new_inference=False,experiment_sha256=lock['sha256']))


def audit():
    lock=verify();base,m,inv=inputs();features=Features();cover=read_json(OUT/'file_coverage.json');examples=read_json(OUT/'missing_examples.json');cache_records=features.records
    checks=0;sample_hashes=0;csv_examples=0
    for r in inv:
        a=features.arrays_for(m,r['source_file'],r['file_id']);path=OUT/'hashes'/f"file_{r['file_id']:03d}.npz"
        with np.load(path,allow_pickle=False) as z:
            selected=z['selected'];assert selected.dtype==bool
            for space in SPACES:
                h=z[space];cnt=Counter(bytes(v) for v in h);seen=set(bytes(v) for v in h[selected]);rest_count=Counter(bytes(v) for v in h[~selected]);row=next(q for q in cover if q['file_id']==r['file_id'] and q['space']==space)
                assert len(cnt)==row['pool_patterns'] and len(seen)==row['selected_patterns']
                assert sum(v for k,v in rest_count.items() if k not in seen)==row['remaining_missing_rows']
                assert sum(sorted(cnt.values(),reverse=True)[:int(selected.sum())])==row['max_pool_covered_rows_at_same_budget']
                idx=np.unique(np.r_[np.linspace(0,len(h)-1,min(257,len(h)),dtype=int),np.flatnonzero(selected)[:3]])
                x=np.asarray(a['x'][idx]).copy()
                if space=='masked85':x[:,lock['mask_indices']]=0
                np.testing.assert_array_equal(fingerprints(x,'<f4'),h[idx]);sample_hashes+=len(idx);checks+=1
        wanted={e['raw_row_index']:[] for e in examples if e['file_id']==r['file_id']}
        for e in examples:
            if e['file_id']==r['file_id']:wanted[e['raw_row_index']].append(e)
        p=Path(base['data_root'])/r['source_file'];assert m['devices'][r['device_id']]=='train'
        with p.open('rb') as stream:
            schema=next(csv.reader([stream.readline().decode('utf-8-sig')]))
            remaining=set(wanted)
            for rawrow,line in enumerate(stream):
                if rawrow not in remaining:continue
                x=np.asarray(next(csv.reader([line.decode('utf-8-sig')])),np.float64).astype(np.float32)
                for e in wanted[rawrow]:
                    np.testing.assert_array_equal(x,np.array([e['features_original115'][k] for k in schema],np.float32));effective=x.copy()
                    if e['space']=='masked85':effective[lock['mask_indices']]=0
                    assert bytes(fingerprints(effective[None,:],'<f4')[0]).hex()==e['fingerprint'];csv_examples+=1
                remaining.remove(rawrow)
                if not remaining:break
            assert not remaining
    features.close()
    # Verify fit/class row counts with source-file additive identities, independently
    # checking selected sample provenance again through the original row loader.
    features=Features();outer,_=train_frame(JOB,features,base['inventory']);di=sorted(m['devices']);fit_records=read_json(OUT/'fit_class_coverage.json')
    for f in lock['fitsets']:
        src=[r for r in inv if r['device_id'] in f['fit_devices']]
        actual=subset(outer,np.isin(outer['devices'],[di.index(d) for d in f['fit_devices']]))
        assert identity_digest(actual)==read_json(PARENT/'models'/f['fit_id']/'fit_identity.json')['fit_identity_sha256']
        for q in [q for q in fit_records if q['fit_id']==f['fit_id']]:
            rr=[v for v in cover if v['device_id'] in f['fit_devices'] and v['class_id']==q['class_id'] and v['space']==q['space']]
            for field in ('pool_rows','selected_rows','remaining_rows'):assert q[field]==sum(v[field] for v in rr)
            assert q['remaining_missing_rows']<=sum(v['remaining_missing_rows'] for v in rr)
            assert q['remaining_covered_rows']<=q['remaining_covered_any_label']<=q['remaining_rows']
        data={}
        for r in src:
            with np.load(OUT/'hashes'/f"file_{r['file_id']:03d}.npz",allow_pickle=False) as z:data[r['file_id']]={k:z[k] for k in (*SPACES,'selected')}
        for space in SPACES:
            refs={cls:set() for cls in CLASSES}
            for r in src:
                z=data[r['file_id']];refs[r['class_id']].update(bytes(v) for v in z[space][z['selected']])
            any_ref=set().union(*refs.values())
            for cls in CLASSES:
                cnt=Counter()
                for r in src:
                    if r['class_id']==cls:cnt.update(bytes(v) for v in data[r['file_id']][space])
                q=next(q for q in fit_records if q['fit_id']==f['fit_id'] and q['space']==space and q['class_id']==cls)
                missing=set(cnt)-refs[cls]
                assert len(cnt)==q['pool_patterns'] and len(refs[cls])==q['selected_patterns']
                assert len(missing)==q['missing_patterns'] and sum(cnt[h] for h in missing)==q['remaining_missing_rows']
                assert sum(cnt[h] for h in missing&any_ref)==q['remaining_covered_only_other_label']
        print(json.dumps(dict(status='independent_fit_class_check',fit_id=f['fit_id'])),flush=True)
    features.close();dataset_unchanged()
    for p in (PARENT/'REPORT_MANIFEST.json',ROOT/'results/rf_masked_weights_v13/REPORT_MANIFEST.json'):verify_manifest(p)
    result=dict(status='passed',file_space_counter_checks=checks,independent_projection_hash_checks=sample_hashes,examples_verified_against_original_CSV=csv_examples,actual_fitset_identities_checked=10,fit_class_records_checked=len(fit_records),cache_bytes_unchanged=True,dataset_supplied25_extracted89_unchanged=True,models_unchanged=True,reference_unchanged=True,models_fitted=0,new_inference=False,outer_validation_or_test_features_read=False,experiment_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();a=read_json(OUT/'integrity.json');v=read_json(OUT/'visual_review.json');assert a['status']==v['status']=='passed'
    for name,h in v['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'REPORT_MANIFEST.json').exists():raise FileExistsError('Preserve completed diagnostics')
    write_json(OUT/'completion.json',dict(status='complete_verified_training_coverage_diagnostics',topic_resolved=False,training_experiment_started=False,models_fitted=0,experiment_sha256=lock['sha256']))
    record=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},bindings=lock['bindings'],integrity=a);record['sha256']=digest(record);write_json(OUT/'REPORT_MANIFEST.json',record);verify_manifest(OUT/'REPORT_MANIFEST.json');print(json.dumps(dict(status='complete_verified',sha256=record['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','audit','finalize'));a=p.parse_args();globals()[a.command]()
