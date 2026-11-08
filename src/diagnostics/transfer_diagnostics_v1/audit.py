import argparse,json
from pathlib import Path
import numpy as np
from scipy.stats import ks_2samp
from sklearn.metrics import roc_auc_score
from src.common import ROOT,CLASSES,read_json,write_json,digest
from src.benchmark_protocol import sha256,verify_record
from rf_inner_device_v4.common import BASE,verify as verify_parent,check,OUT as PARENT
from measurements_4_6_v1.run import verify_manifest
from .run import OUT,verify


def audit():
    lock=verify();parent=verify_parent();rs=read_json(OUT/'pair_diagnostics.json');groups=0;class_counts=0;auc_count=0;ks_count=0
    worst={}
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            worst[(arm,family)]=max((r for r in rs if (r['arm'],r['family'])==(arm,family)),key=lambda r:r['target_metrics_frozen']['fpr'])['source_folder']
    for r in rs:
        folder=ROOT/r['source_folder'];check(folder,parent)
        assert sha256(folder/'evaluation.json')==r['parent_evaluation_sha256']
        assert sha256(folder/'model.joblib')==r['source_model_sha256']
        old=read_json(folder/'evaluation.json')
        with np.load(folder/'held_scores.npz',allow_pickle=False) as held,np.load(folder/'calibration_scores.npz',allow_pickle=False) as cal:
            source=cal['rf_score'];sb=cal['blocks'];scores=held['rf_score'];classes=held['classes'];blocks=held['blocks'];matched=held['matched'];neg=scores[classes==0];nb=blocks[classes==0]
            for field,norm,bb,key in [('source_cutoff',source,sb,'source_blocks'),('target_benign_oracle_cutoff',neg,nb,'target_blocks_oracle')]:
                cut=r[field];previous=float(np.max(norm[norm<cut]));violates=False
                for b in range(5):
                    mask=bb==b;n=int(mask.sum());actual=int(np.sum(norm[mask]>=cut));budget=int(np.floor(.01*n+1e-12));assert n>=1000 and actual<=budget
                    assert actual==r[key][b]['FP'] and n==r[key][b]['normal_rows']
                    violates|=int(np.sum(norm[mask]>=previous))>budget;groups+=1
                assert violates,'Cutoff does not sit immediately above an active block boundary'
            for variant,cutfield in [('frozen','source_cutoff'),('oracle','target_benign_oracle_cutoff')]:
                pred=scores>=r[cutfield]
                for subgroup,mask in [('target_metrics',np.ones(len(classes),dtype=bool)),('target_unmatched',~matched)]:
                    m=r[subgroup+'_'+variant]
                    for i,c in enumerate(CLASSES):
                        z=mask&(classes==i);assert m['per_class'][c]['support']==int(z.sum());assert m['per_class'][c]['alerts']==int(np.sum(pred&z));class_counts+=1
                    assert m['FP']==m['per_class']['benign']['alerts']
                    assert m['FN']==sum(p['support']-p['alerts'] for c,p in m['per_class'].items() if c!='benign')
            for field in ('TP','FP','TN','FN','per_class'):assert old['metrics']['overall'][field]==r['target_metrics_frozen'][field]
            target=(classes!=0).astype(np.uint8);actual=roc_auc_score(target,scores);assert abs(actual-r['target_attack_score_auc'])<1e-12;auc_count+=1
            actual=ks_2samp(source,neg,method='asymp').statistic;assert abs(actual-r['benign_KS']['distance'])<1e-12;ks_count+=1
            if worst[(r['arm'],r['family'])]==r['source_folder']:
                for i in range(1,11):
                    positive=scores[classes==i]
                    if not len(positive):continue
                    actual=roc_auc_score(np.r_[np.zeros(len(neg),dtype=np.uint8),np.ones(len(positive),dtype=np.uint8)],np.r_[neg,positive]);assert abs(actual-r['per_attack_score_auc'][str(i)])<1e-12;auc_count+=1
        assert r['oracle_FN_change']==r['target_metrics_oracle']['FN']-r['target_metrics_frozen']['FN']
        print(json.dumps(dict(status='independently_checked',fold=r['fold_id'],arm=r['arm'],family=r['family'],target=r['evaluation_device'])),flush=True)
    verify_manifest(PARENT/'REPORT_MANIFEST.json')
    base=read_json(BASE/'implementation_lock.json')
    for row in read_json(ROOT/'results/new_dataset_recheck_v1/supplied_source_manifest.json'):assert sha256(row['path'])==row['sha256']
    for row in base['inventory']:assert sha256(Path(base['data_root'])/row['source_file'])==row['sha256']
    result=dict(status='passed',models_and_score_pairs_checked=len(rs),source_and_oracle_benign_groups_checked=groups,class_support_and_alert_counts_checked=class_counts,
        sklearn_AUC_checks=auc_count,scipy_KS_checks=ks_count,parent_v4_manifest_unchanged=True,dataset_supplied_files_unchanged=25,extracted_CSV_files_unchanged=89,
        source_models_unchanged=True,new_fit=False,new_inference=False,outer_test=False,thresholds_adopted=False,analysis_sha256=lock['sha256'])
    write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)


def finalize():
    lock=verify();integrity=read_json(OUT/'integrity.json');visual=read_json(OUT/'visual_review.json')
    assert integrity['status']==visual['status']=='passed' and visual['figures_reviewed']==3
    for name,h in visual['figures'].items():assert sha256(OUT/name)==h
    if (OUT/'completion.json').exists():raise FileExistsError('Completed delivery preserved')
    write_json(OUT/'completion.json',dict(status='complete_verified',analysis_sha256=lock['sha256'],models=60,source_target_rounds=15,seed=44,thresholds_adopted=False,new_fit=False,outer_test=False))
    record=dict(files={str(p.relative_to(ROOT)):sha256(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='REPORT_MANIFEST.json'},
        sources={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'transfer_diagnostics_v1').glob('*.py'))},
        checks={str(p.relative_to(ROOT)):sha256(p) for p in sorted((ROOT/'results/threshold_transfer_diagnostics_v1_checks').glob('*')) if p.is_file() and p.name!='finalize.log'},integrity=integrity)
    record['sha256']=digest(record);write_json(OUT/'REPORT_MANIFEST.json',record);print(json.dumps(dict(status='verified_delivery',sha256=record['sha256'])),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('audit','finalize'));args=p.parse_args();audit() if args.command=='audit' else finalize()
