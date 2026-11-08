"""Summaries from verified output archives; no feature reads or policy selection."""
from collections import defaultdict
import numpy as np
from src.common import read_json,write_csv
from multidevice_v1.protocol import resolved
from .queue import check_job_context
from .storage import atomic_json,archive_json


def summarize(preparation):
    lock=read_json(resolved(preparation)/'batch_lock.json');root=resolved(lock['config']['output_root'])
    state=read_json(root/'queue_state.json')
    if state['protocol_sha256']!=lock['sha256']:raise ValueError('Queue differs from preparation')
    outer=state['with_outer_test'];records=[];classes=[];gates=[]
    for job in state['jobs']:
        if job['status']!='complete':continue
        archive=job['archive'];manifest=check_job_context(archive,lock,job,outer)
        filename='outer_test/metrics.json' if outer else 'held_block_metrics.json'
        for r in archive_json(archive,filename,manifest):records.append(dict(fold_id=job['fold_id'],seed=job['seed'],**r))
        if outer:
            for r in archive_json(archive,'outer_test/gated_type_metrics.json',manifest):classes.append(dict(fold_id=job['fold_id'],seed=job['seed'],**r))
        gates.append(dict(fold_id=job['fold_id'],seed=job['seed'],**archive_json(archive,'pilot_gate.json',manifest)))
    directory=root/'summary';directory.mkdir(exist_ok=True)
    atomic_json(directory/'detection_records.json',records);atomic_json(directory/'type_records.json',classes);atomic_json(directory/'development_gates.json',gates)
    # Collapse held blocks by device before averaging; outer records already have one device/job.
    grouped=defaultdict(list)
    for r in records:grouped[(r['fold_id'],r['seed'],r['device_id'],r['arm'],r['policy'],r['budget'],r['method'])].append(r)
    device_records=[]
    for key,rows in grouped.items():
        fold,seed,device,arm,policy,budget,method=key;counts={k:sum(r[k] for r in rows) for k in ('TP','FP','TN','FN')}
        per_class={}
        for name in rows[0]['per_class']:
            n=sum(r['per_class'][name]['support'] for r in rows)
            tp=sum(r['per_class'][name]['support']*(r['per_class'][name]['alert_rate'] or 0) for r in rows)
            per_class[name]=dict(support=n,alert_rate=tp/n if n else None)
        recalls=[v['alert_rate'] for name,v in per_class.items() if name!='benign' and v['support']]
        device_records.append(dict(fold_id=fold,seed=seed,device_id=device,arm=arm,policy=policy,budget=budget,method=method,**counts,
            fpr=counts['FP']/(counts['FP']+counts['TN']),macro_attack_recall=float(np.mean(recalls)) if recalls else None,per_class=per_class))
    atomic_json(directory/'device_records.json',device_records)
    by_seed=defaultdict(list)
    for r in device_records:by_seed[(r['fold_id'],r['seed'],r['arm'],r['policy'],r['budget'],r['method'])].append(r)
    seed_records=[]
    for key,rows in by_seed.items():
        fold,seed,arm,policy,budget,method=key
        seed_records.append(dict(fold_id=fold,seed=seed,arm=arm,policy=policy,budget=budget,method=method,
            fpr=float(np.mean([r['fpr'] for r in rows])),macro_attack_recall=float(np.mean([r['macro_attack_recall'] for r in rows]))))
    seed_groups=defaultdict(list)
    for r in seed_records:seed_groups[(r['fold_id'],r['arm'],r['policy'],r['budget'],r['method'])].append(r)
    seed_variation=[]
    for key,rows in seed_groups.items():
        fold,arm,policy,budget,method=key;value=dict(fold_id=fold,arm=arm,policy=policy,budget=budget,method=method,seeds=len(rows))
        for metric in ('fpr','macro_attack_recall'):
            a=np.array([r[metric] for r in rows]);value.update({metric+'_mean':float(a.mean()),metric+'_std_across_seeds':float(a.std(ddof=1)) if len(a)>1 else None,metric+'_min':float(a.min()),metric+'_max':float(a.max())})
        seed_variation.append(value)
    write_csv(directory/'seed_means.csv',seed_records);write_csv(directory/'seed_variation.csv',seed_variation)
    # Seeds first, then equal device/fold means, so rows and repeated calibration appearances cannot dominate.
    by_fold=defaultdict(list)
    for r in device_records:by_fold[(r['fold_id'],r['arm'],r['policy'],r['budget'],r['method'])].append(r)
    fold_records=[]
    for key,rows in by_fold.items():
        fold,arm,policy,budget,method=key
        fold_records.append(dict(fold_id=fold,arm=arm,policy=policy,budget=budget,method=method,
            fpr=float(np.mean([r['fpr'] for r in rows])),macro_attack_recall=float(np.mean([r['macro_attack_recall'] for r in rows])),jobs=len({r['seed'] for r in rows})))
    by_policy=defaultdict(list)
    for r in fold_records:by_policy[(r['arm'],r['policy'],r['budget'],r['method'])].append(r)
    aggregate=[]
    for key,rows in by_policy.items():
        arm,policy,budget,method=key;value=dict(arm=arm,policy=policy,budget=budget,method=method,folds=len(rows))
        for metric in ('fpr','macro_attack_recall'):
            a=np.array([r[metric] for r in rows]);value.update({metric+'_mean':float(a.mean()),metric+'_std_across_folds':float(a.std(ddof=1)) if len(a)>1 else None,metric+'_min':float(a.min()),metric+'_max':float(a.max())})
        aggregate.append(value)
    write_csv(directory/'aggregate.csv',aggregate);write_csv(directory/'fold_means.csv',fold_records)
    complete=sum(j['status']=='complete' for j in state['jobs']);summary=dict(status='complete' if complete==27 else 'partial',completed_jobs=complete,expected_jobs=27,
        scope='outer_test' if outer else 'conditional_held_block_development',detection_records=len(records),primary_policy=lock['primary_policy'],primary_budget=lock['primary_budget'],
        policy_selection_from_test=False,prior_test_results_seen=True,provenance_unresolved=True,
        interpretation='Exploratory; earlier binary test results already seen; development blocks are conditional evidence and not independent recordings',
        aggregation='Within job: pooled held counts per device; then equal calibration-device/seed means per fold; then equal fold means. Outer scope: one test device per fold.')
    atomic_json(directory/'summary.json',summary)
    (directory/'SUMMARY_TH.md').write_text(f"# ผลหลาย folds\n\nสถานะ: {summary['status']} — เสร็จ {complete}/27 งาน\n\nขอบเขต: {summary['scope']}\n\nดู aggregate.csv และ fold_means.csv สำหรับค่าเฉลี่ยและการกระจายราย fold โดยให้น้ำหนักแต่ละ fold เท่ากัน เกณฑ์หลัก C4 และงบ 1% กำหนดไว้ก่อนเปิดชุดทดสอบ ไม่มีการเลือกเกณฑ์จากผล test\n\nผลยังเป็นการสำรวจ เพราะเคยเห็นผล test ของ binary เดิมแล้ว และยังยืนยันแหล่งสร้าง HH_jit ตรงรุ่นไม่ได้ ผล held blocks เป็นหลักฐานเฉพาะอุปกรณ์พัฒนา ไม่ใช่ข้อมูลบันทึกใหม่อิสระ\n",encoding='utf-8')
    return summary
