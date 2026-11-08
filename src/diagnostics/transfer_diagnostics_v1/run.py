from pathlib import Path
import argparse,json,shutil
import numpy as np
from src.common import ROOT,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from measurements_4_6_v1.run import verify_manifest
from rf_inner_device_v4.common import OUT as PARENT,verify as verify_parent,check
from .methods import analyze

OUT=ROOT/'results/threshold_transfer_diagnostics_v1'
PROTOCOL=ROOT/'THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md'


def verify():
    lock=verify_record(read_json(OUT/'analysis_lock.json'));verify_parent()
    assert lock['runtime']==runtime_versions()
    for name,h in lock['bindings'].items():assert sha256(name)==h,name
    return lock


def prepare():
    if OUT.exists():raise FileExistsError('Existing diagnostic results preserved')
    parent=verify_parent();verify_manifest(PARENT/'REPORT_MANIFEST.json')
    sources=[*sorted((ROOT/'transfer_diagnostics_v1').glob('*.py')),*sorted((ROOT/'tests_transfer_diagnostics_v1').glob('*.py')),PROTOCOL,PARENT/'REPORT_MANIFEST.json']
    OUT.mkdir()
    for p in sources:
        target=OUT/'source_snapshot'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    lock=dict(parent_experiment_sha256=parent['sha256'],runtime=runtime_versions(),bindings={str(p):sha256(p) for p in sources},
        scope='60 previously fitted inner models; 15 prescribed source-target rounds, 3 folds, seed44',
        no_fit=True,no_new_inference=True,no_outer_test=True,no_threshold_adoption=True,
        previously_seen_parent_results=True)
    lock['sha256']=digest(lock);write_json(OUT/'analysis_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)


def run():
    lock=verify();parent=verify_parent();records=[];flat=[]
    if (OUT/'analysis_completion.json').exists():raise FileExistsError('Completed diagnostics preserved')
    for folder in sorted((PARENT/'inner').glob('*/*/*')):
        if not folder.is_dir():continue
        check(folder,parent);meta=read_json(folder/'evaluation.json')
        with np.load(folder/'held_scores.npz',allow_pickle=False) as held,np.load(folder/'calibration_scores.npz',allow_pickle=False) as cal:
            result=analyze(cal['rf_score'],cal['blocks'],held['rf_score'],held['classes'],held['blocks'],held['matched'],meta['rf_threshold'])
        for f in ('TP','FP','TN','FN','per_class'):assert result['target_metrics_frozen'][f]==meta['metrics']['overall'][f]
        assert result['source_blocks']==meta['calibration_group_counts'] or all(a['normal_rows']==b['normal_rows'] and a['FP']==b['FP'] for a,b in zip(result['source_blocks'],meta['calibration_group_counts']))
        identity={k:meta[k] for k in ('fold_id','seed','arm','family','calibration_device','evaluation_device','fit_devices')}
        record=dict(identity,**result,source_folder=str(folder.relative_to(ROOT)),source_model_sha256=meta['model_sha256'],parent_evaluation_sha256=sha256(folder/'evaluation.json'))
        records.append(record);dest=OUT/'pairs'/folder.relative_to(PARENT/'inner');write_json(dest/'diagnostic.json',record)
        old=result['target_metrics_frozen'];oracle=result['target_metrics_oracle']
        flat.append(dict({k:v for k,v in identity.items() if k!='fit_devices'},source_cutoff=result['source_cutoff'],target_oracle_cutoff=result['target_benign_oracle_cutoff'],
            source_FPR=sum(r['FP'] for r in result['source_blocks'])/result['source_benign']['rows'],
            source_worst_block_FPR=max(r['FPR'] for r in result['source_blocks']),target_FPR=old['fpr'],target_worst_block_FPR=max(r['FPR'] for r in result['target_blocks_frozen']),
            target_oracle_FPR=oracle['fpr'],target_oracle_worst_block_FPR=max(r['FPR'] for r in result['target_blocks_oracle']),
            macro_recall_frozen=old['macro_attack_recall'],macro_recall_oracle=oracle['macro_attack_recall'],
            FP_frozen=old['FP'],FP_oracle=oracle['FP'],FN_frozen=old['FN'],FN_oracle=oracle['FN'],
            benign_KS=result['benign_KS']['distance'],attack_score_auc=result['target_attack_score_auc'],
            source_benign_q99=result['source_benign']['quantiles']['0.99'],target_benign_q99=result['target_benign']['quantiles']['0.99']))
        print(json.dumps(dict(status='pair_analyzed',fold=meta['fold_id'],arm=meta['arm'],family=meta['family'],target=meta['evaluation_device'],FPR=old['fpr'],oracle_FPR=oracle['fpr'],FN_change=result['oracle_FN_change'])),flush=True)
    assert len(records)==60
    write_json(OUT/'pair_diagnostics.json',records);write_json(OUT/'pair_summary.json',flat);write_csv(OUT/'pair_summary.csv',flat)
    summaries=[]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            rs=[r for r in flat if r['arm']==arm and r['family']==family];worst=max(rs,key=lambda r:r['target_FPR'])
            summaries.append(dict(arm=arm,family=family,rounds=len(rs),source_block_budget_failures=sum(r['source_worst_block_FPR']>.01 for r in rs),
                target_device_FPR_over_1_2pct=sum(r['target_FPR']>.012 for r in rs),target_block_FPR_over_2pct=sum(r['target_worst_block_FPR']>.02 for r in rs),
                oracle_macro_recall_drop_over_1pp=sum(r['macro_recall_frozen']-r['macro_recall_oracle']>.01 for r in rs),
                maximum_target_FPR=worst['target_FPR'],worst_source=worst['calibration_device'],worst_target=worst['evaluation_device'],worst_fold=worst['fold_id']))
    write_json(OUT/'group_summary.json',summaries)
    write_json(OUT/'analysis_completion.json',dict(status='complete',models=60,source_target_rounds=15,analysis_sha256=lock['sha256'],fit=False,new_inference=False,outer_test=False,thresholds_adopted=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
