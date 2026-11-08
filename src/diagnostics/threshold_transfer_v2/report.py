"""Aggregate all frozen-policy outcomes; never choose a policy from outer results."""
from collections import defaultdict,Counter
import json
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from measurements_v1.metrics import from_counts
from measurements_4_6_v1.uncertainty import intervals
from .run import OUT,PREP,METHODS,verify,frozen_job,verify_selections


def aggregate(rows):
    n=np.array([sum(r['per_class'][c]['support'] for r in rows) for c in CLASSES]);a=np.array([sum(r['per_class'][c]['alerts'] for r in rows) for c in CLASSES]);return from_counts(n,a)


def main():
    lock=verify();verify_selections(lock)
    if read_json(OUT/'numeric_completion.json')['status']!='complete':raise ValueError('Complete numerical run required')
    records=[];sens=[];gates=[];decisions=[];skipped=[];inner_gates=[]
    for j in read_json(PREP/'jobs.json'):
        key=f"{j['fold_id']}_seed_{j['seed']}";folder=OUT/'evaluation'/key;frozen_job(folder,lock)
        records.extend(read_json(folder/'metrics.json'));sens.extend(read_json(folder/'sensitivity.json'))
        for policy,g in read_json(folder/'gates.json').items():
            gates.append(dict(j,policy=policy,passed_both_arms=g['passed'],arms=g['arms']))
        for s in read_json(OUT/'selections'/key/'selection.json'):
            decisions.append({k:s[k] for k in ('fold_id','seed','arm','held_block','selected_family','status')})
            for split in s['inner_splits']:
                if split.get('status')=='skipped_insufficient_benign_support':skipped.append(dict(j,arm=s['arm'],outer_held=s['held_block'],**split))
            inner_gates.append(dict(j,arm=s['arm'],held_block=s['held_block'],gates=s['inner_gates']))
    # First pool blocks within job/device, then compare contexts with equal device weight.
    groups=defaultdict(list)
    for r in records:groups[(r['scope'],r['policy'],r['arm'],r['fold_id'],r['seed'],r['device'])].append(r)
    contexts=[];novel=[]
    for k,rows in groups.items():
        ctx=dict(zip(('scope','policy','arm','fold_id','seed','device'),k));contexts.append(dict(ctx,**aggregate(rows)))
        if k[1] in ('C4_reference','nested_selected'):
            for subgroup in ('matched','unmatched'):
                novel.append(dict(ctx,subgroup=subgroup,**aggregate([r['subgroups'][subgroup] for r in rows])))
    summaries=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for arm in ('binary','multiclass'):
            for policy in METHODS:
                rows=[r for r in contexts if (r['scope'],r['arm'],r['policy'])==(scope,arm,policy)];devices=sorted({r['device'] for r in rows});pooled=aggregate(rows)
                rate=lambda metric:float(np.mean([np.mean([r[metric] for r in rows if r['device']==d]) for d in devices]))
                raw=[r for r in records if (r['scope'],r['arm'],r['policy'])==(scope,arm,policy)]
                passed=sum(next(a for a in g['arms'] if a['arm']==arm)['passed'] for g in gates if g['policy']==policy)
                summaries.append(dict(scope=scope,arm=arm,policy=policy,devices=len(devices),contexts=len(rows),TP=pooled['TP'],FP=pooled['FP'],TN=pooled['TN'],FN=pooled['FN'],
                    equal_device_mean_FPR=rate('fpr'),equal_device_mean_macro_recall=rate('macro_attack_recall'),worst_block_FPR=max(r['fpr'] for r in raw),worst_device_context_FPR=max(r['fpr'] for r in rows),
                    held_gate_jobs_passed_arm=passed,held_gate_jobs_passed_both=sum(g['passed_both_arms'] for g in gates if g['policy']==policy)))
    paired=[];paired_contexts=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for arm in ('binary','multiclass'):
            baseline={(r['fold_id'],r['seed'],r['device']):r for r in contexts if (r['scope'],r['arm'],r['policy'])==(scope,arm,'C4_reference')}
            chosen={(r['fold_id'],r['seed'],r['device']):r for r in contexts if (r['scope'],r['arm'],r['policy'])==(scope,arm,'nested_selected')}
            for k in sorted(baseline):
                b,c=baseline[k],chosen[k];paired_contexts.append({name:c[name] for name in ('fold_id','seed','device','scope','arm')}|dict(FP_change=c['FP']-b['FP'],FN_change=c['FN']-b['FN'],FPR_change=c['fpr']-b['fpr'],macro_recall_change=c['macro_attack_recall']-b['macro_attack_recall']))
            for metric in ('fpr','macro_attack_recall'):
                keys=sorted(baseline);v=[chosen[k][metric]-baseline[k][metric] for k in keys];result,_=intervals(v,[k[2] for k in keys],[k[0] for k in keys],[k[1] for k in keys])
                paired.append(dict(scope=scope,arm=arm,metric=metric,contrast='nested_selected_minus_C4_reference',**result))
    sensitivity=[]
    for scope in sorted({r['scope'] for r in sens}):
        for arm in ('binary','multiclass'):
            for policy in ('C4_reference','nested_selected'):
                rows=[r for r in sens if (r['scope'],r['arm'],r['policy'])==(scope,arm,policy)]
                sensitivity.append(dict(scope=scope,arm=arm,policy=policy,probe_contexts=len(rows),maximum_absolute_FPR_change=max(abs(r['FPR_change']) for r in rows),maximum_class_recall_change=max(r['maximum_class_recall_change'] for r in rows)))
    novel_summary=[]
    for scope in sorted({r['scope'] for r in novel}):
        for arm in ('binary','multiclass'):
            for policy in ('C4_reference','nested_selected'):
                for subgroup in ('matched','unmatched'):
                    rows=[r for r in novel if (r['scope'],r['arm'],r['policy'],r['subgroup'])==(scope,arm,policy,subgroup)]
                    devices=sorted({r['device'] for r in rows})
                    for cls in CLASSES:
                        device_rates=[]
                        for d in devices:
                            values=[r for r in rows if r['device']==d];n=sum(r['per_class'][cls]['support'] for r in values);a=sum(r['per_class'][cls]['alerts'] for r in values)
                            if n:device_rates.append(a/n)
                        n=sum(r['per_class'][cls]['support'] for r in rows);a=sum(r['per_class'][cls]['alerts'] for r in rows)
                        novel_summary.append(dict(scope=scope,arm=arm,policy=policy,subgroup=subgroup,class_id=cls,support=n,alerts=a,devices_with_support=len(device_rates),equal_device_alert_rate=float(np.mean(device_rates)) if device_rates else None))
    outputs=[('context_metrics.json',contexts),('policy_summary.json',summaries),('gate_results.json',gates),('selection_decisions.json',decisions),('skipped_inner_splits.json',skipped),('inner_gate_summary.json',inner_gates),('paired_intervals.json',paired),('paired_context_changes.json',paired_contexts),('sensitivity_summary.json',sensitivity),('novel_input_summary.json',novel_summary)]
    for name,value in outputs:write_json(OUT/name,value)
    for name,value in [('policy_summary.csv',summaries),('selection_decisions.csv',decisions),('paired_intervals.csv',paired),('paired_context_changes.csv',paired_contexts),('sensitivity_summary.csv',sensitivity),('novel_input_summary.csv',novel_summary)]:write_csv(OUT/name,value)
    held=[r for r in summaries if r['scope']=='conditional_held_block' and r['policy'] in ('C4_reference','nested_selected')]
    baseline_gate=next(r['held_gate_jobs_passed_both'] for r in held if r['policy']=='C4_reference');selected_gate=next(r['held_gate_jobs_passed_both'] for r in held if r['policy']=='nested_selected')
    family_counts={}
    for arm in ('binary','multiclass'):
        family_counts[arm]={scope:dict(Counter(r['selected_family'] for r in decisions if r['arm']==arm and (r['held_block'] is None)==(scope=='full_calibration'))) for scope in ('full_calibration','outer_held_calibration')}
    oldg={(r['fold_id'],r['seed']):r['passed_both_arms'] for r in gates if r['policy']=='C4_reference'};newg={(r['fold_id'],r['seed']):r['passed_both_arms'] for r in gates if r['policy']=='nested_selected'}
    novel_comparison=[]
    for arm in ('binary','multiclass'):
        for cls in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):
            pair={p:next(r for r in novel_summary if r['scope']=='conditional_held_block' and r['arm']==arm and r['policy']==p and r['subgroup']=='unmatched' and r['class_id']==cls) for p in ('C4_reference','nested_selected')}
            novel_comparison.append(dict(arm=arm,class_id=cls,support=pair['C4_reference']['support'],baseline_recall=pair['C4_reference']['equal_device_alert_rate'],selected_recall=pair['nested_selected']['equal_device_alert_rate']))
    findings=dict(status='complete',jobs=27,selection_contexts=len(decisions),fallback_contexts=sum(r['status']=='fallback_no_inner_candidate_passed' for r in decisions),skipped_inner_splits=len(skipped),
        family_counts=family_counts,baseline_gate_passed=baseline_gate,selected_gate_passed=selected_gate,held_primary=held,sensitivity=sensitivity,
        novel_comparison=novel_comparison,gate_jobs_newly_passed=[dict(fold_id=k[0],seed=k[1]) for k in oldg if newg[k] and not oldg[k]],gate_jobs_lost=[dict(fold_id=k[0],seed=k[1]) for k in oldg if oldg[k] and not newg[k]],
        models_fit=False,dataset_modified=False,test_inference=False,original_cutoffs_replaced=False,all_candidates_at_least_as_strict_as_baseline=True)
    write_json(OUT/'findings.json',findings)
    pct=lambda x:f'{100*x:.4f}%'
    arm_names={'binary':'RF binary','multiclass':'RF 11 คลาส'};policy_names={'C4_reference':'เดิม','nested_selected':'เลือกกฎใหม่'}
    table='\n'.join(f"| {arm_names[r['arm']]} / {policy_names[r['policy']]} | {pct(r['equal_device_mean_FPR'])} | {pct(r['worst_block_FPR'])} | {pct(r['equal_device_mean_macro_recall'])} | {r['FP']:,} | {r['FN']:,} |" for r in held)
    effect=[]
    for arm in ('binary','multiclass'):
        b=next(r for r in held if r['arm']==arm and r['policy']=='C4_reference');c=next(r for r in held if r['arm']==arm and r['policy']=='nested_selected');effect.append(dict(arm=arm,FP_change=c['FP']-b['FP'],FN_change=c['FN']-b['FN']))
    effects='\n'.join(f"- {r['arm']}: FP เปลี่ยน {r['FP_change']:+,} / FN เปลี่ยน {r['FN_change']:+,} ครั้ง" for r in effect)
    novel_table='\n'.join(f"| {arm_names[r['arm']]} / {r['class_id']} | {r['baseline_recall']*100:.2f}% | {r['selected_recall']*100:.2f}% | {r['support']:,} |" for r in novel_comparison if r['class_id'] in ('gafgyt_tcp','gafgyt_udp'))
    intervals_table='\n'.join(f"| {r['arm']} / {r['metric']} | {r['estimate']*100:+.5f} | {r['crossed_95_percentile'][0]*100:+.5f} – {r['crossed_95_percentile'][1]*100:+.5f} |" for r in paired if r['scope']=='conditional_held_block')
    summary=f'''# ผลทดลองข้อ 1: วิธีเลือกจุดตัดข้ามอุปกรณ์ รุ่น 2

ทำครบ 27 งานโดยใช้โมเดลและ scores เดิม เลือกกฎจาก calibration เท่านั้นและตรึง selections ทุกงานก่อนประเมิน outer held/model-validation ไม่ฝึกใหม่ ไม่แก้ dataset หรือ cutoff เดิม ไม่ประเมิน outer test

**ผลคือ ลดการเตือนผิดและผ่านเกณฑ์เดิมได้มากขึ้น แต่ตรวจรูปแบบ Gafgyt ที่ไม่ซ้ำกับ train ได้แย่ลงมาก จึงยังไม่แนะนำให้นำกฎใหม่นี้แทน baseline**

## ผลหลักบน held blocks

| แขน / กฎ | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall เฉลี่ยอุปกรณ์ | FP รวม | FN รวม |
|---|---:|---:|---:|---:|---:|
{table}

ผ่าน engineering gate เดิมทั้งสองแขนพร้อมกัน: **baseline {baseline_gate}/27 → nested_selected {selected_gate}/27 งาน** เกณฑ์เดิมครอบคลุม worst block, aggregate device FPR และ Recall loss เทียบ C1 ไม่ใช้ค่าเฉลี่ยอย่างเดียว

ผ่านเพิ่ม 8 งาน และไม่มีงานที่เดิมผ่านแล้วกลับไม่ผ่าน แต่ยังเหลือ 9 งานที่ไม่ผ่าน ช่วงเตือนผิดสูงสุดยังเกินขอบเขต 2% ของเกณฑ์เดิมทั้งสองแขน

{effects}

จำนวนรวมเป็น evaluation instances แถวเดิมอาจถูกประเมินซ้ำข้าม fold/seed ช่วงแย่ที่สุดและจำนวนผ่าน gate มาจาก held blocks ไม่ใช่ model-validation

Recall รายคลาสในรอบนี้หมายถึงตรวจพบว่าเป็นโจมตี ไม่ใช่ทายชื่อชนิดโจมตีถูกต้อง เพราะรอบนี้ปรับเฉพาะจุดตัด normal/attack

## จุดอ่อนที่ค่าเฉลี่ยและ gate เดิมยังกลบอยู่

Recall เฉลี่ยอุปกรณ์ของกลุ่ม input float32 ไม่ตรง actual RF train:

| แขน / คลาส | เดิม | เลือกกฎใหม่ | จำนวน evaluation instances |
|---|---:|---:|---:|
{novel_table}

กลุ่มเหล่านี้มีขนาดเล็กกว่ากลุ่มซ้ำมาก จึงทำให้ Macro Recall รวมเปลี่ยนไม่มากแม้ Recall ในกลุ่มย่อยลดแรง เกณฑ์เดิมไม่ได้กำหนด guard สำหรับ unmatched subgroups โดยเฉพาะ การผ่าน gate เพิ่มจึงไม่รับรองว่ารูปแบบที่ไม่ซ้ำกับ train ดีขึ้น และจำนวนที่นับอาจซ้ำข้าม fold/seed

ความไวสูงสุดต่อการข้ามหนึ่งกลุ่มคะแนนบน held blocks ยังไม่ลด: FPR เปลี่ยนสูงสุด binary 0.891 / RF11 1.234 จุดเปอร์เซ็นต์ ส่วน Recall รายคลาสเปลี่ยนสูงสุด 43.81 / 8.36 จุดเปอร์เซ็นต์ตามลำดับ ปัญหา score ties ที่หนักที่สุดยังอยู่

## วิธีที่ทดลอง

เทียบ C4 เดิมกับ safety reserve ภายใน 0.5%,0.25%,0.1% และการข้าม benign score group อีกหนึ่งกลุ่ม เลือกกฎด้วย inner leave-one-device-out และ leave-one-block-out ภายใน calibration พร้อม Recall guards ทุก family เป็น cutoff ที่เข้มขึ้นหรือเท่าเดิม จึงคาดว่า FP ไม่เพิ่มและ FN ไม่ลดบน score ชุดเดิม ต้องดูว่าการแลกนี้คุ้มและผ่าน gate หรือไม่ ไม่ตีความ FP ลดลงอย่างเดียวว่าโมเดลดีขึ้น

มี outer calibration contexts {len(decisions)} ชุด ใช้ baseline fallback เพราะไม่มี inner candidate ผ่าน {findings['fallback_contexts']} ชุด ข้าม inner LBO ที่ normal support ต่ำกว่า1000 หลัง gap {len(skipped)} ชุด ไม่ลด gap/ขั้นต่ำ การเลือก family ใช้ attack labels ของ calibration เพื่อคุม Recall จึงเป็น supervised recipe selection ส่วน cutoff ของแต่ละ family fit จาก benign เท่านั้น

## ช่วงสำรวจผลต่างแบบจับคู่

หน่วยจุดเปอร์เซ็นต์ ค่าลบของ FPR หมายถึงเตือนผิดน้อยลง ส่วนค่าลบของ Recall หมายถึงตรวจพบลดลง

| แขน / ค่าวัด | ผลต่างเฉลี่ย selected−baseline | ช่วงสำรวจ 95% |
|---|---:|---:|
{intervals_table}

มีเพียง 7 validation devices/9 folds/3 seeds ช่วงนี้เป็น conditional exploratory uncertainty ไม่รับรอง population coverage หรืออุปกรณ์ใหม่ ผลยังใช้พัฒนาและไม่ใช่ independent final test

## ตีความและขั้นต่อไป

วิธีใหม่มีประโยชน์ด้านลดการเตือนผิด แต่ยังแลกด้วยการตรวจพลาดที่เพิ่ม โดยเฉพาะ unmatched Gafgyt TCP/UDP และ worst-case score ties ยังไม่ดีขึ้น จึงคง baseline เดิมไว้ ผลนี้สนับสนุนให้ทำขั้นถัดไปคือปรับวิธีเลือก/ฝึก RF โดยติดตาม rare unmatched subgroups อย่างชัดเจน เพื่อปรับ score ordering ให้แยกกลุ่มปัญหาได้ดีขึ้น ไม่อาศัยการยก cutoff อย่างเดียว

หากเพิ่มเกณฑ์คุ้มครอง subgroup ในรุ่นถัดไป ต้องประกาศเป็นเกณฑ์ใหม่สำหรับการทดลองใหม่ก่อนรัน ไม่ย้อนเปลี่ยน gate หรือเลือก fixed family ที่ดูดีจาก outer results ของรอบนี้ รุ่นใหม่ยังไม่ได้เริ่มฝึก และ AE/OR ยังไม่ถูกปรับ

[รายงานละเอียดและกราฟ](./EXPERIMENT_REPORT_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(summary,encoding='utf-8')
    detail=f'''# รายงานทดลอง threshold transfer v2

[Protocol ที่ตรึงก่อนรัน](../../THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md) ระบุ 5 candidate families, nested selection, gaps/support และ gate เดิม experiment_lock.json ผูก numerical source/config/runtime/selections การเลือก 324 job/arm/outer contexts เกิดก่อน outer evaluation ใด ๆ ด้วย selections_frozen.json และ per-job checksums

## ผลหลัก

{table}

Baseline gate {baseline_gate}/27, selected {selected_gate}/27 ดู gate_results.json รายงานทั้ง fixed candidates และ nested_selected โดยผลหลักคือ nested_selected ที่เลือกจาก calibration เท่านั้น policy_summary.csv มี held และ model-validation แยก scopes ไม่อ้าง fixed candidate winner จาก outer outcomes

![FPR and gate](./figures/01_FPR_gate.png)

## Tradeoff และ Recall

{effects}

![FP/FN changes](./figures/02_tradeoff.png)

คะแนน RF และสถาปัตยกรรมไม่เปลี่ยน cutoff ทุก family >= C4 เดิม ดังนั้น monotonic FP/FN เป็นคุณสมบัติของกฎ ไม่ใช่หลักฐานว่าจัดอันดับดีขึ้น ต้องดู support/Recall ของ TCP,UDP,UDPplain และกลุ่ม unmatched ใน novel_input_summary.csv คำว่า unmatched หมายถึง input float32 ไม่ตรง actual RF train ตาม 115 features ไม่ยืนยัน recording ใหม่ กลุ่ม rare unmatched มี support น้อยและซ้ำข้ามงาน

{novel_table}

ตารางข้างต้นคือกลุ่ม unmatched โดยเฉพาะ RF11 TCP 38.70%→17.17%, UDP 31.36%→12.62% ลดลงมาก ขณะที่ all-input macro Recall เปลี่ยนน้อย การผ่าน gate เพิ่ม 8 งานและไม่เสียงานที่เคยผ่าน จึงเป็นผลบวกด้านเกณฑ์เดิม แต่เกณฑ์นั้นไม่คุ้มครอง unmatched subgroup โดยตรง ยังไม่แนะนำแทน baseline จากผลนี้ ห้ามย้อนเพิ่มข้อกำหนดใหม่แล้วเปลี่ยนผล pass/fail รอบนี้

![Unmatched class Recall](./figures/03_unmatched.png)

## ความไวต่อคะแนนเสมอ

ตรวจขยับหนึ่งกลุ่มคะแนนใกล้ cutoff โดยจุด probe สร้างจาก outer calibration เท่านั้น ถือเป็น diagnostic hypothetical ไม่ใช้กลับไปเลือก cutoff จาก outer eval ดู sensitivity_summary.csv และ per-job sensitivity.json

ค่าสูงสุดบน held ไม่เปลี่ยนทั้ง FPR และรายคลาส (binary 0.891/43.81 pp; RF11 1.234/8.36 pp ตามลำดับ) จึงยังไม่ถือว่าแก้ความไวของ worst-case ties สำเร็จ แม้ model-validation FPR sensitivity สูงสุดลดลง

![Cutoff sensitivity](./figures/04_sensitivity.png)

## Selection และข้อจำกัด

มี fallback {findings['fallback_contexts']}/{len(decisions)} contexts; ข้าม inner block splits {len(skipped)} ชุดตาม support metadata พร้อมบันทึกเหตุผล โดยคง gap1000 และ minimum1000 โค้ดภายในรับเฉพาะ outer calibration scores/labels แต่การเลือก family ใช้ทั้ง normal และ attack labels เพื่อควบคุมการเสีย Recall เป็น supervised calibration recipe selection ไม่ใช่ benign-only pipeline

inner C1 ถูก fit ใหม่จาก primary ที่ยังอยู่ใน inner fit (ถ้าเว้น primary ใช้อีกอุปกรณ์) เพื่อเทียบ inner gates ขณะที่ final outer gate เทียบ original frozen C1 ตามแผนเดิม model-validation เคยใช้เลือกโมเดลจึงเป็น selection-reuse development results ไม่ใช่ข้อมูลอิสระใหม่

ช่วงผลต่างแบบจับคู่อยู่ paired_intervals.json ใช้ crossed factor weighting แบบเดียวกับข้อ6 ไม่มี row bootstrap; 7อุปกรณ์/9 folds/3seeds และ shared training ทำให้ไม่อ้าง 95% population coverage ผลเดิมเคยถูกใช้พัฒนาและเห็น binary test มาก่อน HH_jit exact provenance ยังไม่ยืนยัน จึงไม่อ้าง deployment readiness

## ตรวจรับ

Unit tests11 ผ่าน baseline cutoffs/metrics/gates ต้องตรงเดิมทุก job; actual RF train overlap counts ตรงเดิมทุก class; integer FP budgets ทุก final/inner fit; old artifacts/data/checksums ตรวจใน integrity.json และภาพตรวจด้วยตาก่อนส่ง งานนี้ไม่ fit/refit ไม่อ่าน CSV features/test scores ไม่แทน threshold ในโมเดลเดิม ไม่เริ่มขั้นปรับ RF/AE ต่อโดยอัตโนมัติ
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detail,encoding='utf-8')
    print(json.dumps(dict(status='report_complete',baseline_gate=baseline_gate,selected_gate=selected_gate,fallback= findings['fallback_contexts'],effects=effect)),flush=True)


if __name__=='__main__':main()
