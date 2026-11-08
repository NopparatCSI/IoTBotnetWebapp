"""Describe measured results; never select or replace an operating threshold."""
from collections import defaultdict
from pathlib import Path
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from .run import OUT
from .metrics import from_counts


def main():
    completion=read_json(OUT/'completion.json')
    if completion['status']!='complete_verified_measurements' or completion['jobs']!=27 or completion['test_inference']:raise PermissionError('Complete development-only measurements required')
    ae=defaultdict(lambda:dict(TP_shift=0,TP_AE_increment=0,TP_net=0,FP_shift=0,FP_AE_increment=0,FP_net=0,E1_TP=0,RF3_TP=0,OR_TP=0,E1_FP=0,RF3_FP=0,OR_FP=0))
    sensitivity_rows=[];overlap_sums={};device_sums={};class_gain=defaultdict(lambda:np.zeros(11,dtype=np.int64));frozen_count=0
    for folder in sorted((OUT/'jobs').iterdir()):
        for r in read_json(folder/'ae_attribution.json'):
            if r['budget']!=.01:continue
            key=(r['fold_id'],r['seed'],r['scope'],r['arm']);v=ae[key]
            for metric in ('TP','FP'):
                v[metric+'_shift']+=r['deltas'][metric]['RF_cutoff_shift'];v[metric+'_AE_increment']+=r['deltas'][metric]['AE_increment_at_fixed_RF'];v[metric+'_net']+=r['deltas'][metric]['net_OR_vs_E1']
                for method,name in [('E1_RF','E1'),('RF_at_E3_cutoff','RF3'),('OR_at_E3_pair','OR')]:v[name+'_'+metric]+=r['metrics'][method][metric]
            class_gain[(r['scope'],r['arm'])]+=np.array([r['quadrants']['AE_only'][c]['alerts'] for c in CLASSES])
        source=read_json(folder/'sensitivity.json');frozen={}
        def sk(r):return (r['role'],r['held_block'],r['arm'],r['budget'],r['mode'])
        for r in source:
            if r['probe']=='frozen':frozen[sk(r)]=r;frozen_count+=1
        for r in source:
            if r['budget']!=.01 or r['probe'] not in ('relax_1_score_groups','strict_1_score_groups'):continue
            baseline=frozen[sk(r)]
            changes=[abs(r['per_class'][c]['alert_rate']-baseline['per_class'][c]['alert_rate']) for c in CLASSES[1:] if r['per_class'][c]['support']]
            sensitivity_rows.append({k:r[k] for k in ('fold_id','seed','scope','role','held_block','device','arm','mode','probe','cutoff','delta_TP','delta_FP','delta_FN','calibration_groups_exceeded')}|
                dict(FPR_delta_pp=(r['fpr']-baseline['fpr'])*100,macro_recall_delta_pp=(r['macro_attack_recall']-baseline['macro_attack_recall'])*100,maximum_class_alert_rate_change_pp=max(changes)*100 if changes else None))
        for r in read_json(folder/'overlap_metrics.json'):
            key=(r['scope'],r['arm'],r['method'],r['fingerprint_precision'],r['reference'],r['subgroup']);support=np.array([r['per_class'][c]['support'] for c in CLASSES]);alert=np.array([r['per_class'][c]['alerts'] for c in CLASSES])
            if key not in overlap_sums:overlap_sums[key]=[np.zeros(11,dtype=np.int64),np.zeros(11,dtype=np.int64)]
            overlap_sums[key][0]+=support;overlap_sums[key][1]+=alert
            dk=key+(r['device'],)
            if dk not in device_sums:device_sums[dk]=[np.zeros(11,dtype=np.int64),np.zeros(11,dtype=np.int64)]
            device_sums[dk][0]+=support;device_sums[dk][1]+=alert
    ae_rows=[dict(fold_id=k[0],seed=k[1],scope=k[2],arm=k[3],**v) for k,v in ae.items()];write_csv(OUT/'ae_fixed_RF_by_job.csv',ae_rows)
    ae_summary=[]
    for scope in sorted({r['scope'] for r in ae_rows}):
        for arm in ('binary','multiclass'):
            rows=[r for r in ae_rows if r['scope']==scope and r['arm']==arm];totals={k:sum(r[k] for r in rows) for k in rows[0] if k not in ('fold_id','seed','scope','arm')}
            ae_summary.append(dict(scope=scope,arm=arm,jobs=len(rows),**totals,AE_positive_TP_jobs=sum(r['TP_AE_increment']>0 for r in rows),net_positive_TP_jobs=sum(r['TP_net']>0 for r in rows),
                AE_only_precision=totals['TP_AE_increment']/(totals['TP_AE_increment']+totals['FP_AE_increment']) if totals['TP_AE_increment']+totals['FP_AE_increment'] else None))
    write_csv(OUT/'ae_fixed_RF_summary.csv',ae_summary)
    write_csv(OUT/'ae_only_class_contribution.csv',[dict(scope=k[0],arm=k[1],class_id=c,AE_only_alert_evaluation_instances=int(v[i])) for k,v in class_gain.items() for i,c in enumerate(CLASSES)])
    write_csv(OUT/'sensitivity_neighbor_groups.csv',sensitivity_rows)
    ss=[]
    for scope in sorted({r['scope'] for r in sensitivity_rows}):
        for arm in ('binary','multiclass'):
            for mode in sorted({r['mode'] for r in sensitivity_rows}):
                rows=[r for r in sensitivity_rows if r['scope']==scope and r['arm']==arm and r['mode']==mode]
                ss.append(dict(scope=scope,arm=arm,mode=mode,probe_contexts=len(rows),contexts_with_changed_FN=sum(r['delta_FN']!=0 for r in rows),
                    maximum_absolute_FPR_change_pp=max(abs(r['FPR_delta_pp']) for r in rows),maximum_absolute_macro_recall_change_pp=max(abs(r['macro_recall_delta_pp']) for r in rows),
                    maximum_class_alert_rate_change_pp=max(r['maximum_class_alert_rate_change_pp'] for r in rows),hypothetical_probes_exceeding_calibration_budget=sum(r['calibration_groups_exceeded']>0 for r in rows)))
    write_csv(OUT/'sensitivity_summary.csv',ss)
    fields=('scope','arm','method','fingerprint_precision','reference','subgroup');overlap_summary=[];class_rows=[]
    for key,(support,alert) in overlap_sums.items():
        metrics=from_counts(support,alert);device=[v for k,v in device_sums.items() if k[:-1]==key];class_rates=[]
        for i,c in enumerate(CLASSES):
            rates=[a[i]/n[i] for n,a in device if n[i]];rate=float(np.mean(rates)) if rates else None
            class_rows.append(dict(zip(fields,key))|dict(class_id=c,support_evaluation_instances=int(support[i]),alerts_evaluation_instances=int(alert[i]),
                pooled_alert_rate=float(alert[i]/support[i]) if support[i] else None,equal_device_alert_rate=rate,devices_with_support=len(rates)))
            if i and rate is not None:class_rates.append(rate)
        overlap_summary.append(dict(zip(fields,key))|{k:v for k,v in metrics.items() if k not in ('per_class','absent_classes')}|
            dict(equal_device_macro_attack_recall=float(np.mean(class_rates)) if class_rates else None,supported_attack_classes=len(class_rates),absent_classes=';'.join(metrics['absent_classes'])))
    write_csv(OUT/'overlap_subgroup_summary.csv',overlap_summary);write_csv(OUT/'overlap_by_class.csv',class_rows)
    comparisons=[]
    for arm in ('binary','multiclass'):
        for method,reference in [('E1_RF','rf_train'),('E2_AE','ae_fit'),('E3_OR','fit_union')]:
            chosen={r['subgroup']:r for r in overlap_summary if r['scope']=='conditional_held_block' and r['arm']==arm and r['method']==method and r['reference']==reference and r['fingerprint_precision']=='hash32'}
            common=[];rates={}
            for c in CLASSES[1:]:
                pair={g:next(r for r in class_rows if r['scope']=='conditional_held_block' and r['arm']==arm and r['method']==method and r['reference']==reference and r['fingerprint_precision']=='hash32' and r['subgroup']==g and r['class_id']==c) for g in ('matched','unmatched')}
                if all(r['support_evaluation_instances'] for r in pair.values()):common.append(c);rates[c]={g:r['equal_device_alert_rate'] for g,r in pair.items()}
            comparisons.append(dict(arm=arm,method=method,reference=reference,matched_rows=chosen['matched']['rows'],unmatched_rows=chosen['unmatched']['rows'],
                matched_benign=chosen['matched']['FP']+chosen['matched']['TN'],unmatched_benign=chosen['unmatched']['FP']+chosen['unmatched']['TN'],common_attack_classes=common,
                matched_common_class_recall=float(np.mean([v['matched'] for v in rates.values()])) if rates else None,
                unmatched_common_class_recall=float(np.mean([v['unmatched'] for v in rates.values()])) if rates else None,per_class=rates))
    write_json(OUT/'matched_unmatched_comparison.json',comparisons)
    findings=dict(status='complete',jobs=27,scope='development_only',AE_attribution=ae_summary,sensitivity=ss,overlap_comparisons=comparisons,
        frozen_sensitivity_points_checked=frozen_count,original_overlap_class_counts_reproduced=completion['original_overlap_class_counts_reproduced'],
        prior_test_results_seen=True,provenance_unresolved=True,models_fit=False,actual_cutoffs_changed=False,test_inference=False)
    write_json(OUT/'findings.json',findings)
    simple=['# ผลวัดเพิ่มเติมข้อ 1–3 ก่อนปรับรุ่น','', '**ทำครบทั้ง 27 งานแล้ว โดยไม่ฝึกโมเดลใหม่ ไม่เปลี่ยนจุดตัดจริง และไม่แก้ dataset ไม่ประเมิน outer test**','',
        '## 1. AE ช่วยเท่าไรเมื่อคงจุดตัด RF','', '| แขน | RF cutoff shift: TP เปลี่ยน | AE เพิ่ม TP ที่ cutoff RF เดิม | ผลรวม OR เทียบ E1 | AE เพิ่ม FP ที่ RF เดิม |','|---|---:|---:|---:|---:|']
    for r in ae_summary:
        if r['scope']=='conditional_held_block':simple.append(f"| {r['arm']} | {r['TP_shift']:+,} | {r['TP_AE_increment']:,} | {r['TP_net']:+,} | {r['FP_AE_increment']:,} |")
    simple+=['','จำนวนเป็น evaluation instances ซึ่งแถวเดิมอาจถูกประเมินซ้ำข้าม seed/fold การเพิ่ม AE ที่ RF cutoff คงเดิมทำให้มีแต่ alert เพิ่ม ส่วนผลรวม OR เทียบ E1 มีผลจากการเลื่อน RF cutoff รวมอยู่ด้วย','',
        '## 2. ความไวของจุดตัด','', 'ตรวจจุดตัด frozen และการผ่อน/เข้มขึ้น 1–2 กลุ่มคะแนนที่มีจริง โดยสร้างจุดตรวจจาก calibration เท่านั้น ไม่ใช้ held/model-validation เลือกจุดตรวจ ดู sensitivity_summary.csv และกราฟสำหรับการเปลี่ยน FP/Recall ของกลุ่มข้างเคียง จุดที่เกินงบถูกระบุไว้และไม่มีการนำไปแทน cutoff เดิม','',
        '## 3. แถวซ้ำกับ train และแถวที่ไม่ซ้ำ','', '| แขน / วิธี | แถว matched float32 | แถว unmatched float32 | คลาสโจมตีที่มีข้อมูลทั้งคู่ | Recall matched / unmatched บนคลาสร่วม |','|---|---:|---:|---:|---:|']
    pct=lambda v:f'{v*100:.4f}%' if v is not None else 'N/A'
    for r in comparisons:simple.append(f"| {r['arm']} / {r['method']} | {r['matched_rows']:,} | {r['unmatched_rows']:,} | {len(r['common_attack_classes'])} | {pct(r['matched_common_class_recall'])} / {pct(r['unmatched_common_class_recall'])} |")
    simple+=['', 'matched ของ RF อ้าง rf_train; AE อ้าง ae_fit; OR อ้าง union RF+AE-fit กลุ่มที่ไม่มี normal/class support รายงาน N/A ผลรายคลาสและ float64 อยู่ในรายงานละเอียด การที่ unmatched ทำได้ดีไม่ได้ยืนยัน recording ใหม่อิสระ และ overlap ไม่ได้ยืนยันข้อมูลรั่วไหลโดยลำพัง','',
        '[รายงานละเอียดพร้อมกราฟ](./MEASUREMENTS_REPORT_TH.md)']
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text('\n'.join(simple)+'\n',encoding='utf-8')
    report='''# รายงานการวัดเพิ่มเติม 1–3

## วิธีและขอบเขต

ใช้ scores/thresholds/row manifests ของ 27 development jobs เดิม ตรวจ checksum ของผลเดิมก่อนเริ่ม C4/1% เป็นหลัก งบ 0.1% และ 0.5% เป็นผลประกอบข้อ 1–2 ไม่ fit/refit ไม่เลือก cutoff ใหม่ไปใช้จริง ไม่ประเมิน outer test การประเมิน model-validation เคยใช้เลือกโมเดลแล้ว; held blocks ใช้ cutoff จากช่วงอื่นพร้อม gap และตรวจ calibration source identity ตรง frozen record

## AE ที่คง RF cutoff

เปรียบเทียบ E1-RF กับ RF-only ที่ RF cutoff ของ E3 แล้วจึงเพิ่ม AE ด้วย AE cutoff ของ E3 ตรวจสมการ ΔTP และ ΔFP: ผลเลื่อน RF + ผลเพิ่ม AE = OR − E1 ทุกจุด แยก both/RF-only/AE-only/neither รายคลาส ทวน E1/E3 ให้ตรง metrics เดิม บันทึก ae_fixed_RF_by_job.csv, ae_fixed_RF_summary.csv และ ae_only_class_contribution.csv

![AE attribution](./figures/01_AE_attribution.png)

## ความไวของจุดตัด

ใช้คะแนน calibration สร้างจุดตรวจรอบ E1-RF, E2-AE และแต่ละองค์ประกอบ E3 เมื่ออีกองค์ประกอบคงเดิม การผ่อนรวมกลุ่มคะแนนก่อนเกณฑ์หนึ่ง/สองกลุ่ม การเข้มขึ้นตัดกลุ่มคะแนนที่เดิมรวมหนึ่ง/สองกลุ่มด้วย comparator >= คำนวณ calibration constraints แบบ integer FP budget ที่แต่ละจุด บันทึก sensitivity_neighbor_groups.csv และ sensitivity_summary.csv พร้อม per-class metrics เต็มใน jobs/*/sensitivity.json ไม่มีการเลือกจุดจากผล held และไม่มีการเปลี่ยน frozen cutoff

![Sensitivity](./figures/02_threshold_sensitivity.png)

## Overlap subgroups

สร้าง BLAKE2b-128 fingerprint ของ features 115 ตัวแบบ raw float64 และ input float32 ตามโค้ดเดิม normalize signed zero guard ทุก source/row request ว่าเป็น train/validation ใน job นั้นก่อนอ่าน features เก็บ fingerprint ตาม raw row index จึงไม่เลื่อนแถว invalid ตรวจ schema/count/SHA256 และความครบถ้วนของ requested rows ทุก source

ใช้ actual rf_train/ae_fit/ae_stop rows ของแต่ละ job โดย ae_stop เป็นข้อมูลที่ใช้ early stopping ไม่ใช่แถว fit เพิ่ม fit_union และ exposure_union_including_stop แยกชัดเจน จำนวน matching รายคลาสของทั้งสอง precision ต้องตรง overlap.csv เดิมทุกจุดก่อนรายงาน subgroup metrics ไม่ dedup แถว evaluation และไม่ใช้ overlap เลือกโมเดลหรือ cutoff

![Matched and unmatched](./figures/03_overlap_recall.png)

overlap_subgroup_summary.csv มี counts และอัตรารวม; overlap_by_class.csv มี support/alert rate รายคลาสและค่าเฉลี่ยอุปกรณ์น้ำหนักเท่ากัน ภายในอุปกรณ์รวม counts ของบริบทที่เกี่ยวข้องก่อน matched_unmatched_comparison.json เปรียบเทียบเฉพาะคลาสที่มี support ทั้งสองกลุ่ม กลุ่มไม่มี normal ทำให้ FPR เป็น N/A ไม่ใช่ 0 ค่าเฉลี่ยของกลุ่มที่มีคลาสไม่เหมือนกันไม่ควรเปรียบเทียบโดยตรง

## ข้อจำกัด

จำนวนรวมเป็น evaluation instances แถวอาจซ้ำหลาย seed/fold และอุปกรณ์ train ใน fold หนึ่งอาจมีบทบาทอื่นในอีก fold แต่ไม่ใช้ test role ของ job นั้น ไม่มีการประเมิน recording อิสระใหม่; unmatched ไม่ยืนยัน independence และ matched ไม่ยืนยัน shared recording/leakage แหล่งสร้าง HH_jit ตรงรุ่นยัง unresolved และเคยเห็นผล binary test เดิมแล้ว ผลจึงเป็น exploratory ทุกข้อเสนอปรับรุ่นต้องสร้างการทดลองแยก ไม่แก้ artifacts เดิม
'''
    (OUT/'MEASUREMENTS_REPORT_TH.md').write_text(report,encoding='utf-8')
    print('Measurement tables, findings and Thai reports written',flush=True)


if __name__=='__main__':main()
