import argparse,json
import numpy as np
from src.common import read_json,write_json,CLASSES,digest
from src.benchmark_protocol import sha256
from .common import OUT,V37,V36,V23,META,prepare,verify,scored,load_npz,save
from .methods import counts,decomposition,cal_blocks,score_quantiles,metrics,unique_first


def summary(scores,groups,cut):
    s=np.asarray(scores);first=unique_first(groups);boundary=np.nextafter(cut,-np.inf)
    return dict(rows=len(s),patterns=len(first),**score_quantiles(s),FP=int(np.sum(s>=cut)),FPR=float(np.mean(s>=cut)),
                pattern_FP=int(np.sum(s[first]>=cut)),pattern_FPR=float(np.mean(s[first]>=cut)),
                exact_boundary_rows=int(np.sum(s==boundary)),within_1e_minus12_of_cut=int(np.sum(np.abs(s-cut)<=1e-12)))


def analyze(lock):
    cuts={v:read_json((V36 if v=='V36' else V37)/'cutoffs.json') for v in lock['models']}
    roles=load_npz(V23/'groups/groups.npz')['role'];tables={n:[] for n in ('cohort_score_summary','source_CAL_block_summary',
        'held_block_transfer','transfer_summary','CAL_leave_source_sensitivity','CAL_leave_block_sensitivity',
        'fixed_cut_decomposition','cut_shift_intervals','cut_shift_row_cases','frozen_cut_per_class','source_block_cut_changes')}
    plot={};inputs={};frames={};blockcuts={}
    for spec in lock['folds']:
        name=spec['fold_id'];held=spec['evaluation_devices'][0]
        for version in lock['models']:
            c=next(c for c in cuts[version] if c['fold_id']==name);threshold=c['threshold'];cal=[];cut_rows=[]
            assert sorted(c['source_devices'])==sorted(spec['calibration_devices']) and held not in c['source_devices']
            for d in spec['calibration_devices']+[held]:
                role='EVAL' if d==held else 'CAL';path=scored(version,name,d,role);f=load_npz(path);frames[version,name,d,role]=f
                assert np.all(roles[f['group_id']]==(2 if role=='EVAL' else 1))
                assert np.isfinite(f['scores']).all() and np.all((f['scores']>=0)&(f['scores']<=1))
                inputs[str(path)]=sha256(path)
                if version=='V37':
                    old=frames['V36',name,d,role]
                    for k in META:np.testing.assert_array_equal(old[k],f[k])
                if role=='EVAL':continue
                assert np.all(f['classes']==0)
                cb=cal_blocks(f['scores'],f['classes'],f['blocks'],'CAL')
                for r in cb:
                    at=f['blocks']==r['block'];stats=summary(f['scores'][at],f['group_id'][at],threshold)
                    row=dict(version=version,fold_id=name,held_device=held,source_device=d,**r,
                             input_role='CAL',frozen_cut=threshold,is_binding=r['diagnostic_cut']==threshold,**{k:v for k,v in stats.items() if k!='rows'})
                    assert row['FP']<=row['budget'];tables['source_CAL_block_summary'].append(row);cut_rows.append(row)
                tables['cohort_score_summary'].append(dict(version=version,fold_id=name,held_device=held,cohort='source_CAL',device=d,
                    frozen_cut=threshold,**summary(f['scores'],f['group_id'],threshold)))
                cal.append(f)
            assert threshold==max(r['diagnostic_cut'] for r in cut_rows)
            assert {(r['source_device'],r['block']) for r in cut_rows if r['is_binding']}=={(r['device'],r['block']) for r in c['binding_constraints']}
            blockcuts[version,name]=cut_rows
            pooled={k:np.concatenate([f[k] for f in cal]) for k in ('classes','scores','group_id','blocks')}
            ev=frames[version,name,held,'EVAL'];normal=ev['classes']==0;s=ev['scores'][normal];gid=ev['group_id'][normal];bb=ev['blocks'][normal]
            psummary=summary(pooled['scores'],pooled['group_id'],threshold);hsummary=summary(s,gid,threshold)
            tables['cohort_score_summary'].append(dict(version=version,fold_id=name,held_device=held,cohort='pooled_CAL',device='four_sources',frozen_cut=threshold,**psummary))
            tables['cohort_score_summary'].append(dict(version=version,fold_id=name,held_device=held,cohort='held_benign_EVAL',device=held,frozen_cut=threshold,**hsummary))
            held_blocks=[]
            for b in range(5):
                row=dict(version=version,fold_id=name,held_device=held,block=b,frozen_cut=threshold,**summary(s[bb==b],gid[bb==b],threshold))
                tables['held_block_transfer'].append(row);held_blocks.append(row)
            sorted_cal=np.sort(pooled['scores']);rank=(np.searchsorted(sorted_cal,s,'left')+np.searchsorted(sorted_cal,s,'right'))/(2.*len(sorted_cal))
            tables['transfer_summary'].append(dict(version=version,fold_id=name,held_device=held,threshold=threshold,
                binding_constraints=';'.join(r['source_device']+'/block'+str(r['block']) for r in cut_rows if r['is_binding']),
                CAL_rows=len(sorted_cal),CAL_patterns=psummary['patterns'],CAL_FP=psummary['FP'],CAL_FPR=psummary['FPR'],
                CAL_worst_block_FPR=max(r['FPR'] for r in cut_rows),held_normal_rows=len(s),held_patterns=hsummary['patterns'],
                held_FP=hsummary['FP'],held_FPR=hsummary['FPR'],held_pattern_FPR=hsummary['pattern_FPR'],
                held_worst_block_FPR=max(r['FPR'] for r in held_blocks),held_minus_CAL_FPR_pp=100*(hsummary['FPR']-psummary['FPR']),
                held_to_CAL_FPR_ratio=hsummary['FPR']/psummary['FPR'] if psummary['FPR'] else None,
                CAL_q99=psummary['q99'],held_q99=hsummary['q99'],held_q99_minus_CAL_q99=hsummary['q99']-psummary['q99'],
                held_in_CAL_upper1pct_rows=int(np.sum(rank>=.99)),held_above_CAL_score_max_rows=int(np.sum(s>sorted_cal[-1]))))
            plot[version+'__'+name+'__CAL']=sorted_cal;plot[version+'__'+name+'__held']=np.sort(s)
            # Source-CAL sensitivity only. The excluded source remains in model FIT.
            for excluded in spec['calibration_devices']:
                remaining=[r for r in cut_rows if r['source_device']!=excluded];derived=max(r['diagnostic_cut'] for r in remaining)
                q=frames[version,name,excluded,'CAL'];stats=summary(q['scores'],q['group_id'],derived)
                worst=max(float(np.mean(q['scores'][q['blocks']==b]>=derived)) for b in range(5))
                tables['CAL_leave_source_sensitivity'].append(dict(version=version,fold_id=name,held_device=held,excluded_CAL_source=excluded,
                    remaining_CAL_sources=3,diagnostic_cut=derived,official_cut=threshold,cut_drop=threshold-derived,
                    excluded_source_still_in_model_FIT=True,uses_outer_EVAL=False,selected_new_policy=False,
                    excluded_CAL_FP=stats['FP'],excluded_CAL_FPR=stats['FPR'],excluded_CAL_pattern_FPR=stats['pattern_FPR'],
                    excluded_CAL_worst_block_FPR=worst,exceeds_device_reference_limit=stats['FPR']>.012,exceeds_block_reference_limit=worst>.02))
            for row in cut_rows:
                remaining=[r['diagnostic_cut'] for r in cut_rows if (r['source_device'],r['block'])!=(row['source_device'],row['block'])]
                tables['CAL_leave_block_sensitivity'].append(dict(version=version,fold_id=name,source_device=row['source_device'],block=row['block'],
                    was_binding=row['is_binding'],diagnostic_cut_without_block=max(remaining),official_cut=threshold,cut_drop=threshold-max(remaining),uses_EVAL=False))
        a=frames['V36',name,held,'EVAL'];b=frames['V37',name,held,'EVAL']
        c36=next(c['threshold'] for c in cuts['V36'] if c['fold_id']==name);c37=next(c['threshold'] for c in cuts['V37'] if c['fold_id']==name)
        dec=decomposition(a['classes'],a['scores'],b['scores'],c36,c37)
        flat={k:v for k,v in dec.items() if not isinstance(v,dict)}
        flat.update({method+'_'+metric:value for method,result in dec.items() if isinstance(result,dict) for metric,value in result.items()})
        tables['fixed_cut_decomposition'].append(dict(fold_id=name,held_device=held,cut36=c36,cut37=c37,posthoc_path_not_causal=True,**flat))
        before=b['scores']>=c36;after=b['scores']>=c37;changed=before!=after
        for cls,c in enumerate(CLASSES):
            at=a['classes']==cls
            for method,scores,cut in [('B36_at_old',a['scores'],c36),('D37_at_old_diagnostic',b['scores'],c36),('D37_official',b['scores'],c37)]:
                n=int(at.sum());alerts=int(np.sum(at&(scores>=cut)))
                tables['frozen_cut_per_class'].append(dict(fold_id=name,held_device=held,class_id=c,method=method,support=n,alerts=alerts,
                    alert_rate=alerts/n if n else None,misses=n-alerts if cls else None,absent_class=not bool(n)))
        normal=(b['classes']==0)&changed;attack=(b['classes']>0)&changed
        tables['cut_shift_intervals'].append(dict(fold_id=name,held_device=held,cut36=c36,cut37=c37,
            normal_changed_rows=int(normal.sum()),normal_changed_patterns=len(np.unique(b['group_id'][normal])),
            attack_changed_rows=int(attack.sum()),attack_changed_patterns=len(np.unique(b['group_id'][attack])),
            FP_added=int(np.sum(normal&after)),FP_removed=int(np.sum(normal&before)),TP_added=int(np.sum(attack&after)),TP_removed=int(np.sum(attack&before))))
        for i in np.flatnonzero(changed):
            tables['cut_shift_row_cases'].append(dict(fold_id=name,held_device=held,class_id=CLASSES[int(b['classes'][i])],file_id=int(b['file_id'][i]),
                raw_row_id_0based=int(b['row_index'][i]),group_id=int(b['group_id'][i]),block=int(b['blocks'][i]),score37=float(b['scores'][i]),cut36=c36,cut37=c37,
                alert_at_old_cut=bool(before[i]),alert_at_new_cut=bool(after[i]),posthoc_diagnostic_only=True))
        oldrows={(r['source_device'],r['block']):r for r in blockcuts['V36',name]}
        for r in blockcuts['V37',name]:
            q=oldrows[r['source_device'],r['block']]
            tables['source_block_cut_changes'].append(dict(fold_id=name,held_device=held,source_device=r['source_device'],block=r['block'],rows=r['rows'],patterns36=q['patterns'],patterns37=r['patterns'],
                cut36=q['diagnostic_cut'],cut37=r['diagnostic_cut'],delta_cut37_minus36=r['diagnostic_cut']-q['diagnostic_cut'],binding36=q['is_binding'],binding37=r['is_binding']))
        print(json.dumps(dict(status='fold_transfer_analyzed',fold=name,held=held,decomposition=dec)),flush=True)
    assert len(inputs)==30
    return tables,plot,inputs


def run():
    lock=verify(deep=True)
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed transfer diagnostic preserved')
    tables,plot,inputs=analyze(lock)
    for name,rows in tables.items():save(name,rows)
    np.savez_compressed(OUT/'score_CDF_plot_data.npz',**plot);write_json(OUT/'input_score_bindings.json',inputs)
    verify(deep=True);write_json(OUT/'analysis_complete.json',dict(status='computed_awaiting_audit',diagnostic_sha256=lock['sha256'],cached_score_bundles=30,
        new_models=0,new_predictions=0,selected_new_cuts=0,source_CAL_leaveout_not_model_device_holdout=True))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
