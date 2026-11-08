from pathlib import Path
from collections import defaultdict
import argparse,gc,json,shutil
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from multidevice_batch_v1.protocol import verify as verify_batch
from measurements_v1.run import load_frame,INPUTS,BASE,PREP
from measurements_v1.metrics import from_counts
from .ranking import ranking
from .uncertainty import intervals

OUT=ROOT/'results/multidevice_measurements_4_6_v1'
OLD=ROOT/'results/multidevice_measurements_v1'
ROLES=('validation_model','threshold_primary','threshold_secondary')


def verify_manifest(path):
    r=verify_record(read_json(path))
    for name,value in r['files'].items():
        value=value['sha256'] if isinstance(value,dict) else value
        if sha256(ROOT/name)!=value:raise ValueError('Prior artifact changed: '+name)
    return r


def bad_cases():
    jobs=read_json(PREP/'jobs.json');metrics=[];chosen=defaultdict(list)
    for j in jobs:
        key=f"{j['fold_id']}_seed_{j['seed']}";folder=INPUTS/key;m=read_json(folder/'split_manifest.json')
        for name in ('validation_model_metrics.json','held_block_metrics.json'):
            for r in read_json(folder/name):
                if r['policy']=='C4_device_block_max' and r['budget']==.01 and r['method']=='E1':metrics.append(dict(r,job=key))
    for arm in ('binary','multiclass'):
        rows=[r for r in metrics if r['arm']==arm]
        r=max((r for r in rows if r['role']=='validation_model'),key=lambda r:r['fpr']);chosen[r['job']].append(dict(criterion='highest_model_validation_FPR',arm=arm,observed_value=r['fpr']))
        r=min(rows,key=lambda r:r['per_class']['mirai_udpplain']['alert_rate']);chosen[r['job']].append(dict(criterion='lowest_mirai_udpplain_context_recall',arm=arm,observed_value=r['per_class']['mirai_udpplain']['alert_rate']))
    # Already measured unmatched weaknesses; aggregate blocks before choosing a job/device.
    sums={}
    for j in jobs:
        key=f"{j['fold_id']}_seed_{j['seed']}"
        for r in read_json(OLD/'jobs'/key/'overlap_metrics.json'):
            if r['fingerprint_precision']=='hash32' and r['reference']=='rf_train' and r['method']=='E1_RF' and r['subgroup']=='unmatched' and r['arm']=='multiclass':
                for c in ('gafgyt_tcp','gafgyt_udp'):
                    k=(key,r['device'],r['scope'],c);a=sums.setdefault(k,[0,0]);a[0]+=r['per_class'][c]['support'];a[1]+=r['per_class'][c]['alerts']
    for c in ('gafgyt_tcp','gafgyt_udp'):
        k,a=min(((k,a) for k,a in sums.items() if k[-1]==c and a[0]>0),key=lambda kv:(kv[1][1]/kv[1][0],kv[0]))
        chosen[k[0]].append(dict(criterion='lowest_unmatched_RF11_'+c+'_recall',device=k[1],scope=k[2],support=a[0],observed_value=a[1]/a[0]))
    return [dict(job=k,reasons=v) for k,v in sorted(chosen.items())]


def prepare():
    if OUT.exists():raise FileExistsError('Preserve existing measurement version')
    verify_batch(PREP);verify_manifest(OLD/'REPORT_MANIFEST.json')
    prior=ROOT/'results/multidevice_development_analysis_v1/REPORT_MANIFEST.json';verify_manifest(prior)
    cases=bad_cases();OUT.mkdir()
    sources=[*sorted((ROOT/'measurements_4_6_v1').glob('*.py')),*sorted((ROOT/'tests_measurements_4_6_v1').glob('*.py')),ROOT/'MEASUREMENTS_4_6_PROTOCOL_TH.md',OLD/'REPORT_MANIFEST.json',PREP/'batch_lock.json',prior]
    bindings={str(p):sha256(p) for p in sources}
    for p in sources:
        q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    base=read_json(BASE/'implementation_lock.json')
    supplied=read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json')
    for r in supplied:
        if sha256(r['path'])!=r['sha256']:raise ValueError('Supplied dataset changed')
    for r in base['inventory']:
        if sha256(Path(base['data_root'])/r['source_file'])!=r['sha256']:raise ValueError('Extracted dataset changed')
    lock=dict(version='measurements-4-6-v1',bindings=bindings,runtime=runtime_versions(),jobs=27,training_diagnostic_cases=cases,
        actual_training=False,cutoffs_changed=False,test_inference=False,bootstrap_replicates=10000,bootstrap_seed=20261025,
        supplied_files=25,extracted_files=89,prepared=True)
    lock['sha256']=digest(lock);write_json(OUT/'measurement_lock.json',lock);print(json.dumps(lock),flush=True)


def verify():
    lock=verify_record(read_json(OUT/'measurement_lock.json'))
    if lock['runtime']!=runtime_versions():raise ValueError('Runtime changed')
    for p,h in lock['bindings'].items():
        if sha256(p)!=h:raise ValueError('Bound source changed: '+p)
    verify_batch(PREP);return lock


def seal_stage(folder,lock,extra=None):
    record=dict(measurement_lock_sha256=lock['sha256'],files={p.name:sha256(p) for p in folder.iterdir() if p.is_file() and p.name!='completion.json'},**(extra or {}))
    record['sha256']=digest(record);write_json(folder/'completion.json',record)


def verify_stage(folder,lock):
    r=verify_record(read_json(folder/'completion.json'))
    if r['measurement_lock_sha256']!=lock['sha256']:raise ValueError('Wrong stage lock')
    for p,h in r['files'].items():
        if sha256(folder/p)!=h:raise ValueError('Stage output changed')


def rank_all():
    lock=verify();inventory=read_json(BASE/'implementation_lock.json')['inventory'];all_rows=[]
    for j in read_json(PREP/'jobs.json'):
        key=f"{j['fold_id']}_seed_{j['seed']}";dst=OUT/'ranking'/key
        if (dst/'completion.json').exists():verify_stage(dst,lock);all_rows.extend(read_json(dst/'metrics.json'));continue
        if dst.exists():raise FileExistsError('Incomplete stage retained: '+str(dst))
        dst.mkdir(parents=True);folder=INPUTS/key;m=read_json(folder/'split_manifest.json');rows=[];files={}
        for role in ROLES:
            f=load_frame(folder,role,m,inventory);classes=f['classes'];device=sorted(m['devices'])[int(f['devices'][0])]
            for field in ('rf_binary','rf_multiclass','ae'):
                for cls in ['all_attack',*CLASSES[1:]]:
                    mask=np.ones(len(classes),dtype=bool) if cls=='all_attack' else ((classes==0)|(classes==CLASSES.index(cls)))
                    value,curve=ranking(classes[mask]!=0,f[field][mask]);ctx=dict(j,role=role,device=device,scope='model_validation_selection_reuse' if role=='validation_model' else 'threshold_device_score_ranking',score=field,class_id=cls,**value)
                    if cls=='all_attack':
                        name=f'{role}_{field}.npz';np.savez_compressed(dst/name,**curve);ctx['curve_file']=str((dst/name).relative_to(ROOT))
                        # Independent library cross-check on every overall curve.
                        from sklearn.metrics import roc_auc_score,average_precision_score
                        if not np.isclose(value['auc'],roc_auc_score(classes!=0,f[field]),atol=1e-12,rtol=0) or not np.isclose(value['AP'],average_precision_score(classes!=0,f[field]),atol=1e-12,rtol=0):raise AssertionError('Ranking differs from independent sklearn metric')
                    else:ctx['curve_file']=None
                    rows.append(ctx)
            del f;gc.collect()
        write_json(dst/'metrics.json',rows);seal_stage(dst,lock);all_rows.extend(rows)
        print(json.dumps(dict(status='ranking_complete',job=key,metrics=len(rows))),flush=True)
    write_json(OUT/'ranking_metrics.json',all_rows);write_csv(OUT/'ranking_metrics.csv',all_rows)


def uncertainty_all():
    lock=verify();bucket={}
    for j in read_json(PREP/'jobs.json'):
        key=f"{j['fold_id']}_seed_{j['seed']}"
        for r in read_json(OLD/'jobs'/key/'overlap_metrics.json'):
            refs={'E1_RF':'rf_train','E2_AE':'ae_fit','E3_OR':'fit_union'}
            if r['fingerprint_precision']!='hash32' or r['reference']!=refs[r['method']] or r['subgroup']!='all':continue
            k=(r['scope'],r['arm'],r['method'],r['fold_id'],r['seed'],r['device']);a=bucket.setdefault(k,[np.zeros(11,dtype=np.int64),np.zeros(11,dtype=np.int64)])
            a[0]+=np.array([r['per_class'][c]['support'] for c in CLASSES]);a[1]+=np.array([r['per_class'][c]['alerts'] for c in CLASSES])
    contexts=[]
    for k,(n,a) in bucket.items():
        v=from_counts(n,a);base=dict(zip(('scope','arm','method','fold_id','seed','device'),k))
        for metric in ('fpr','recall','precision','macro_attack_recall'):
            if v[metric] is not None:contexts.append(dict(base,metric=metric,value=v[metric]))
        for c in CLASSES[1:]:
            if v['per_class'][c]['support']:contexts.append(dict(base,metric='recall_'+c,value=v['per_class'][c]['alert_rate']))
    for r in read_json(OUT/'ranking_metrics.json'):
        if r['class_id']!='all_attack':continue
        for metric in ('auc','AP','balanced_AP','low_fpr_mean_TPR'):
            if r[metric] is not None:contexts.append({k:r[k] for k in ('scope','fold_id','seed','device')}|dict(arm=r['score'],method='ranking',metric=metric,value=r[metric]))
    groups=defaultdict(list)
    for r in contexts:groups[(r['scope'],r['arm'],r['method'],r['metric'])].append(r)
    results=[]
    def summarize(key,rows):
        val,samples=intervals([r['value'] for r in rows],[r['device'] for r in rows],[r['fold_id'] for r in rows],[r['seed'] for r in rows],lock['bootstrap_replicates'],lock['bootstrap_seed'])
        return dict(zip(('scope','arm','method','metric'),key))|val
    for key,rows in groups.items():results.append(summarize(key,rows))
    # Paired model/method contrasts retain the same context; never compare independent bootstrap draws.
    contrasts=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for metric in ('fpr','macro_attack_recall','recall_mirai_udpplain'):
            for name,a,b in [('RF11_minus_binary',('multiclass','E1_RF'),('binary','E1_RF')),('RF11_OR_minus_RF',('multiclass','E3_OR'),('multiclass','E1_RF')),('binary_OR_minus_RF',('binary','E3_OR'),('binary','E1_RF'))]:
                aa={(r['fold_id'],r['seed'],r['device']):r for r in contexts if r['scope']==scope and r['metric']==metric and (r['arm'],r['method'])==a}
                bb={(r['fold_id'],r['seed'],r['device']):r for r in contexts if r['scope']==scope and r['metric']==metric and (r['arm'],r['method'])==b}
                rows=[dict(aa[k],value=aa[k]['value']-bb[k]['value']) for k in sorted(aa.keys()&bb.keys())]
                if rows:contrasts.append(summarize((scope,name,'paired_difference',metric),rows))
    write_json(OUT/'uncertainty_contexts.json',contexts);write_json(OUT/'uncertainty_intervals.json',results);write_json(OUT/'paired_contrasts.json',contrasts)
    write_csv(OUT/'uncertainty_intervals.csv',results);write_csv(OUT/'paired_contrasts.csv',contrasts)
    print(json.dumps(dict(status='uncertainty_complete',intervals=len(results),paired_contrasts=len(contrasts),rows_bootstrapped=False)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','verify','rank','uncertainty']);a=p.parse_args()
    {'prepare':prepare,'verify':verify,'rank':rank_all,'uncertainty':uncertainty_all}[a.command]()
