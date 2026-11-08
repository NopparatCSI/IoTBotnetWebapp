"""Replay sealed V3 full-model outcomes only after inner-only choices are frozen."""
from collections import defaultdict
import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import sha256,verify_record
from measurements_v1.metrics import from_counts
from rf_pattern_v3.common import verify as verify_v3
from .common import OUT,POOL,INPUTS,JOBS,key,verify,check

VARIANTS=('baseline','VM_selected_v3','inner_selected_v4')


def selections_frozen(lock):
    r=verify_record(read_json(OUT/'all_selections_frozen.json'))
    if r['experiment_sha256']!=lock['sha256'] or len(r['selections'])!=3:raise ValueError('All three inner selections must be frozen first')
    for k,h in r['selections'].items():
        if sha256(OUT/'selections'/k/'completion.json')!=h:raise ValueError('Inner selection seal changed')
        check(OUT/'selections'/k,lock)
    return r


def aggregate(rows):
    n=[sum(r['per_class'][c]['support'] for r in rows) for c in CLASSES];a=[sum(r['per_class'][c]['alerts'] for r in rows) for c in CLASSES];return from_counts(n,a)


def main():
    lock=verify();frozen=selections_frozen(lock);parent=verify_v3();rows=[];types=[];gates=[];choices=[];sens=[];catalog=[]
    for j in JOBS:
        k=key(j);source=POOL/'evaluation'/k;check(source,parent);metrics=read_json(source/'metrics.json');oldg=read_json(source/'gates.json');type_source=read_json(source/'type_metrics.json');s_source=read_json(source/'sensitivity.json');decision=read_json(OUT/'selections'/k/'selection.json');choices.append(dict(j,decisions=decision));oldchoice=read_json(POOL/'models'/k/'model_selection.json')
        source_hash=sha256(source/'metrics.json')
        for arm in ('binary','multiclass'):
            family=decision[arm]['selected_family'];path=INPUTS/k/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib') if family=='baseline' else POOL/'models'/k/f'rf_{arm}_weighted.joblib'
            expected=oldchoice[arm]['baseline_model_sha256' if family=='baseline' else 'weighted_model_sha256']
            if sha256(path)!=expected:raise ValueError('Selected full-model pool artifact changed')
            catalog.append(dict(j,arm=arm,family=family,model_path=str(path),model_sha256=expected,source_thresholds_path=str(source/'thresholds.json'),threshold_source_variant=family,feature_count=115,full_training_devices=5,research_candidate_only=True,old_model_file_replaced=False))
        for variant in VARIANTS:
            arms=[]
            for arm in ('binary','multiclass'):
                pool_variant='baseline' if variant=='baseline' else 'validation_guard_selected' if variant=='VM_selected_v3' else decision[arm]['selected_family']
                family=oldchoice[arm]['decision']['selected_variant'] if pool_variant=='validation_guard_selected' else pool_variant
                for r in metrics:
                    if r['arm']==arm and r['variant']==pool_variant:rows.append(dict(r,variant=variant,source_variant=family,pool_record_variant=pool_variant,pool_metrics_sha256=source_hash))
                for r in s_source:
                    if r['arm']==arm and r['variant']==pool_variant:sens.append(dict(r,variant=variant,pool_record_variant=pool_variant))
                arms.append(dict(next(r for r in oldg[pool_variant]['arms'] if r['arm']==arm)))
                if arm=='multiclass':
                    types.extend(dict(r,variant=variant,pool_record_variant=pool_variant) for r in type_source if r['variant']==pool_variant)
            gates.append(dict(j,variant=variant,passed_both=all(r['passed'] for r in arms),arms=arms))
    grouped=defaultdict(list)
    for r in rows:
        if r['policy']=='C4_device_block_max':grouped[(r['scope'],r['variant'],r['arm'],r['fold_id'],r['seed'],r['device'])].append(r)
    contexts=[];novel=[]
    for k,rs in grouped.items():
        c=dict(zip(('scope','variant','arm','fold_id','seed','device'),k));contexts.append(dict(c,**aggregate(rs)))
        for subgroup in ('matched','unmatched'):novel.append(dict(c,subgroup=subgroup,**aggregate([r['subgroups'][subgroup] for r in rs])))
    summaries=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for arm in ('binary','multiclass'):
            for variant in VARIANTS:
                rs=[r for r in contexts if (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)];devices=sorted({r['device'] for r in rs});v=aggregate(rs);mean=lambda name:float(np.mean([np.mean([r[name] for r in rs if r['device']==d]) for d in devices]));raw=[r for r in rows if r['policy']=='C4_device_block_max' and (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)]
                summaries.append(dict(scope=scope,arm=arm,variant=variant,devices=len(devices),contexts=len(rs),TP=v['TP'],FP=v['FP'],TN=v['TN'],FN=v['FN'],mean_device_FPR=mean('fpr'),mean_device_macro_recall=mean('macro_attack_recall'),worst_block_FPR=max(r['fpr'] for r in raw),original_gate_passed_both=sum(g['passed_both'] for g in gates if g['variant']==variant),original_gate_passed_arm=sum(next(a for a in g['arms'] if a['arm']==arm)['passed'] for g in gates if g['variant']==variant)))
    novel_table=[]
    for scope in sorted({r['scope'] for r in novel}):
        for arm in ('binary','multiclass'):
            for variant in VARIANTS:
                rs=[r for r in novel if (r['scope'],r['arm'],r['variant'],r['subgroup'])==(scope,arm,variant,'unmatched')];devices=sorted({r['device'] for r in rs})
                for c in CLASSES:
                    rates=[]
                    for d in devices:
                        a=[r for r in rs if r['device']==d];n=sum(r['per_class'][c]['support'] for r in a);p=sum(r['per_class'][c]['alerts'] for r in a)
                        if n:rates.append(p/n)
                    novel_table.append(dict(scope=scope,arm=arm,variant=variant,class_id=c,support=sum(r['per_class'][c]['support'] for r in rs),alerts=sum(r['per_class'][c]['alerts'] for r in rs),devices_with_support=len(rates),equal_device_recall=float(np.mean(rates)) if rates else None))
    guards=[]
    for j in JOBS:
        for arm in ('binary','multiclass'):
            base={r['device']:r for r in novel if r['scope']=='conditional_held_block' and r['variant']=='baseline' and r['subgroup']=='unmatched' and r['arm']==arm and r['fold_id']==j['fold_id'] and r['seed']==j['seed']}
            for variant in VARIANTS:
                cand={r['device']:r for r in novel if r['scope']=='conditional_held_block' and r['variant']==variant and r['subgroup']=='unmatched' and r['arm']==arm and r['fold_id']==j['fold_id'] and r['seed']==j['seed']};pairs=[]
                for d,b in base.items():
                    for c in CLASSES[1:]:
                        bp,cp=b['per_class'][c],cand[d]['per_class'][c];assert bp['support']==cp['support']
                        if bp['support']>=20:pairs.append(dict(device=d,class_id=c,support=bp['support'],baseline_recall=bp['alert_rate'],candidate_recall=cp['alert_rate'],recall_drop=bp['alert_rate']-cp['alert_rate']))
                worst=max((r['recall_drop'] for r in pairs),default=None)
                # Use the V3 outer guard semantics unchanged for this replay.
                guards.append(dict(j,arm=arm,variant=variant,maximum_novel_recall_drop=worst,passed=worst is not None and worst<=.01,pairs=pairs))
    type_summary=[]
    for scope in sorted({r['scope'] for r in types}):
        for variant in VARIANTS:
            rs=[r for r in types if r['scope']==scope and r['variant']==variant];devices=sorted({r['device'] for r in rs})
            for method in ('argmax','gated'):type_summary.append(dict(scope=scope,variant=variant,method=method,mean_device_macro_F1=float(np.mean([np.mean([r[method]['macro_f1'] for r in rs if r['device']==d]) for d in devices]))))
    for name,content in [('selected_full_models',catalog),('replayed_metrics',rows),('replayed_type_metrics',types),('replayed_sensitivity',sens),('gate_results',gates),('family_choices',choices),('context_metrics',contexts),('policy_summary',summaries),('novel_input_summary',novel_table),('outer_subgroup_guards',guards),('RF11_type_summary',type_summary)]:
        write_json(OUT/(name+'.json'),content)
        if name in ('policy_summary','novel_input_summary','RF11_type_summary'):write_csv(OUT/(name+'.csv'),content)
    record=dict(status='complete_outer_development_replay',jobs=3,selections_frozen_sha256=frozen['sha256'],experiment_sha256=lock['sha256'],full_model_pool='unchanged v3 baseline/weighted models; same outer C4 outcomes',new_outer_inference=False,outer_test_inference=False)
    write_json(OUT/'replay_completion.json',record);print(json.dumps(dict(status='outer_replay_complete',jobs=3,selections={key(j):{a:read_json(OUT/'selections'/key(j)/'selection.json')[a]['selected_family'] for a in ('binary','multiclass')} for j in JOBS})),flush=True)


if __name__=='__main__':main()
