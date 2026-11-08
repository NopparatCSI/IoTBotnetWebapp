from collections import Counter
import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import verify_record
from .common import OUT,JOBS,key,verify,check

ARMS={'binary':'Binary','multiclass':'RF11'}
GUARDS={'absolute_device_FPR':'FPR อุปกรณ์เกิน1.2%','absolute_block_FPR':'FPR บางช่วงเกิน2%',
        'overall_macro_recall':'Macro Recall เสียเกิน0.1pp','overall_class_recall':'Recall บางคลาสเสียเกิน1pp',
        'unmatched_class_recall':'Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp','own_one_device_recall':'เพิ่ม calibration แล้ว Recall เสียเกิน1pp',
        'type_macro_F1':'F1 จำแนกชนิดเสียเกิน1pp','target_coverage':'support คลาสเป้าหมายไม่พอ','useful':'ตรวจโจมตีไม่ได้'}
TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def main():
    lock=verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));records=[];points=[];classes=[];selections=[];decisions=[]
    for j in JOBS:
        k=key(j)
        if k not in frozen['job_seals']:continue
        check(OUT/'jobs'/k,lock);d=read_json(OUT/'jobs'/k/'decisions.json');decisions.append(d)
        for arm,choice in d['decisions'].items():
            for family,candidate in choice['candidates'].items():selections.append(dict(j,arm=arm,family=family,selected=choice['selected_family']==family,decision_status=choice['status'],**candidate))
        for unit in sorted((OUT/'jobs'/k).glob('*/*')):
            if not unit.is_dir():continue
            r=read_json(unit/'evaluation.json');records.append(r)
            for policy,m in r['policies'].items():
                meta=dict(j,arm=r['arm'],family=r['family'],policy=policy,evaluation_device=r['evaluation_device'],calibration_first=r['calibration_devices'][0],calibration_second=r['calibration_devices'][1],threshold=r['thresholds'][policy])
                points.append(dict(meta,FP=m['overall']['FP'],FN=m['overall']['FN'],normal_rows=m['overall']['FP']+m['overall']['TN'],attack_rows=m['overall']['TP']+m['overall']['FN'],FPR=m['overall']['fpr'],worst_block_FPR=max(b['FPR'] for b in m['normal_blocks']),macro_recall=m['overall']['macro_attack_recall'],type_macro_F1=m['types']['present_class_macro_f1'] if m['types'] is not None else None))
                for subgroup in ('overall','unmatched'):
                    for c in CLASSES:
                        p=m[subgroup]['per_class'][c];classes.append(dict(meta,subgroup=subgroup,class_id=c,support=p['support'],alerts=p['alerts'],recall=p['alert_rate']))
    assert len(records)==frozen['model_units']
    for name,content in [('unit_metrics',points),('class_metrics',classes)]:write_json(OUT/(name+'.json'),content);write_csv(OUT/(name+'.csv'),content)
    write_json(OUT/'selection_decisions.json',selections)
    stages=['pilot_seed44']+(['expanded_seed42_43','all_completed'] if len(decisions)>3 else [])
    aggregate=[];novel=[]
    for stage in stages:
        include=lambda r: r['seed']==44 if stage=='pilot_seed44' else r['seed']!=44 if stage=='expanded_seed42_43' else True
        for arm in ('binary','multiclass'):
            for family in ('baseline','weighted'):
                for policy in ('one','two'):
                    rs=[r for r in points if include(r) and (r['arm'],r['family'],r['policy'])==(arm,family,policy)]
                    if not rs:continue
                    devices=sorted({r['evaluation_device'] for r in rs})
                    mean=lambda f:float(np.mean([np.mean([r[f] for r in rs if r['evaluation_device']==d]) for d in devices]))
                    aggregate.append(dict(stage=stage,arm=arm,family=family,policy=policy,contexts=len(rs),devices=len(devices),mean_device_FPR=mean('FPR'),worst_device_FPR=max(r['FPR'] for r in rs),worst_block_FPR=max(r['worst_block_FPR'] for r in rs),mean_device_macro_recall=mean('macro_recall'),FP=sum(r['FP'] for r in rs),FN=sum(r['FN'] for r in rs),device_FPR_failures=sum(r['FPR']>.012 for r in rs),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in rs)))
                    for c in TARGETS:
                        cs=[r for r in classes if include(r) and (r['arm'],r['family'],r['policy'],r['subgroup'],r['class_id'])==(arm,family,policy,'unmatched',c)]
                        values=[]
                        for d in devices:
                            ds=[r for r in cs if r['evaluation_device']==d];n=sum(r['support'] for r in ds)
                            if n:values.append(sum(r['alerts'] for r in ds)/n)
                        novel.append(dict(stage=stage,arm=arm,family=family,policy=policy,class_id=c,support=sum(r['support'] for r in cs),alerts=sum(r['alerts'] for r in cs),devices_with_support=len(values),equal_device_recall=float(np.mean(values)) if values else None))
    for name,content in [('aggregate_summary',aggregate),('novel_summary',novel)]:write_json(OUT/(name+'.json'),content);write_csv(OUT/(name+'.csv'),content)
    paired=[];losses=[]
    for r in records:
        a,b=r['policies']['one'],r['policies']['two'];meta={k:r[k] for k in ('fold_id','seed','arm','family','evaluation_device','calibration_devices')}
        paired.append(dict(meta,cutoff_one=r['thresholds']['one'],cutoff_two=r['thresholds']['two'],FP_removed=a['overall']['FP']-b['overall']['FP'],extra_FN=b['overall']['FN']-a['overall']['FN'],FPR_one=a['overall']['fpr'],FPR_two=b['overall']['fpr'],macro_recall_one=a['overall']['macro_attack_recall'],macro_recall_two=b['overall']['macro_attack_recall']))
        for subgroup in ('overall','unmatched'):
            for c in CLASSES[1:]:
                before,after=a[subgroup]['per_class'][c],b[subgroup]['per_class'][c];n=before['support']
                if not n:continue
                losses.append(dict(meta,subgroup=subgroup,class_id=c,support=n,alerts_one=before['alerts'],alerts_two=after['alerts'],recall_one=before['alert_rate'],recall_two=after['alert_rate'],recall_drop=before['alert_rate']-after['alert_rate'],supported=n>=20,exceeds_1pp=before['alerts']-after['alerts']>int(np.floor(.01*n+1e-12))))
    write_json(OUT/'paired_effects.json',paired);write_json(OUT/'class_tradeoffs.json',losses);write_csv(OUT/'class_tradeoffs.csv',losses)
    trigger=read_json(OUT/'expansion_decision.json');selected_counts={a:sum(d['decisions'][a]['selected_family'] is not None for d in decisions if a in d['decisions']) for a in ('binary','multiclass')};total_counts={a:sum(a in d['decisions'] for d in decisions) for a in ('binary','multiclass')}
    resolved=all(total_counts[a]==9 and selected_counts[a]==9 for a in selected_counts)
    findings=dict(experiment_complete=True,topic_resolved=resolved,scope='conditional development study; fixed historical VM configurations, not deployment readiness',
        new_models=len(records),completed_jobs=len(decisions),pilot_jobs=3,expansion_trigger=trigger['arms'],selected_jobs=selected_counts,evaluated_jobs=total_counts,
        two_policy_has_no_cutoff_change=sum(r['cutoff_one']==r['cutoff_two'] for r in paired),paired_FP_removed=sum(r['FP_removed'] for r in paired),paired_extra_FN=sum(r['extra_FN'] for r in paired),
        matched_model_training_control=True,fit_devices=2,calibration_devices=2,held_devices=1,outer_test=False,dataset_modified=False,old_models_replaced=False,AE_modified=False)
    write_json(OUT/'findings.json',findings)
    p=[r for r in aggregate if r['stage']=='pilot_seed44'];table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} / {r['policy']} | {r['mean_device_FPR']*100:.4f}% | {r['worst_block_FPR']*100:.2f}% | {r['mean_device_macro_recall']*100:.4f}% | {r['FP']:,} | {r['FN']:,} |" for r in p)
    choices='\n'.join(f"| {r['fold_id']} / {r['seed']} / {ARMS[r['arm']]} / {r['family']} | {'ผ่าน' if r['eligible'] else 'ไม่ผ่าน'} | {', '.join(GUARDS[k] for k,v in r['guards'].items() if not v) or ('เงื่อนไขครบแต่ยังไม่มีประโยชน์เพิ่ม' if not r['improved'] else 'ผ่านพร้อมประโยชน์เพิ่ม')} |" for r in selections)
    novel_table='\n'.join(f"| {ARMS[a]} / {f} / {c} | {next(r['equal_device_recall'] for r in novel if r['stage']=='pilot_seed44' and (r['arm'],r['family'],r['policy'],r['class_id'])==(a,f,'one',c))*100:.2f}% | {next(r['equal_device_recall'] for r in novel if r['stage']=='pilot_seed44' and (r['arm'],r['family'],r['policy'],r['class_id'])==(a,f,'two',c))*100:.2f}% |" for a in ('binary','multiclass') for f in ('baseline','weighted') for c in TARGETS)
    examples=sorted([r for r in losses if r['subgroup']=='unmatched' and r['supported']],key=lambda r:r['recall_drop'],reverse=True)[:8]
    example_table='\n'.join(f"| {r['fold_id']} / {ARMS[r['arm']]} / {r['family']} | {r['evaluation_device']} | {r['class_id']} | {r['support']} | {r['alerts_one']} → {r['alerts_two']} | {r['recall_one']*100:.2f}% → {r['recall_two']*100:.2f}% |" for r in examples)
    conclusion=('วิธีนี้ผ่านเงื่อนไขที่กำหนดในขอบเขต9งานต่อแขนแล้ว จบหัวข้อวิธีเลือกภายใน train ตามขอบเขตนี้ แต่ยังไม่ใช่โมเดลพร้อมใช้งานหรือผลทดสอบอิสระ' if resolved else 'งานพัฒนาและทดลองข้อ1–2ของรุ่นนี้เสร็จแล้ว แต่ **หัวข้อแก้ความเสถียรยังไม่เสร็จ** เพราะยังไม่มีหลักฐานครบว่ามีตัวเลือกที่ผ่านและทำซ้ำได้ตามเกณฑ์ จึงยังไม่แทนโมเดลเดิม')
    expansion_text=('เปิดการขยายเฉพาะแขน '+', '.join(ARMS[a] for a,v in trigger['arms'].items() if v)+' ตามกฎก่อนรัน ผลแยกstage/seedอยู่aggregate_summary.csv และselection_decisions.json' if any(trigger['arms'].values()) else 'ข้อ3 ไม่เปิดการขยาย seeds42/43 เพราะไม่มีแขนใดผ่านพร้อมประโยชน์ครบ3/3foldsนำร่องตามเกณฑ์ก่อนรัน การรันเพิ่มยังไม่ใช่การแก้สาเหตุ')
    text=f'''# ผลปรับจุดตัดหลายอุปกรณ์และเลือกโมเดลภายใน train — รุ่น5

{conclusion}

## ทำอะไรไปแล้ว

1. **ข้อ1: พัฒนาและทดลอง multi-device calibration เสร็จ** ภายใน train5 อุปกรณ์ แบ่ง2ฝึก/2เลือกจุดตัด/1ตรวจ แล้วหมุนตัวตรวจครบ5 ใช้ benign เท่านั้นเลือกจุดตัด ไม่ยืมอุปกรณ์ตรวจหรือ outer validation/test
2. **ข้อ2: ทดลองร่วมกับการเลือก baseline/weighted เสร็จ** นำร่อง3folds01/04/05 seed44 ฝึก60โมเดล และเทียบจุดตัดจาก1กับ2อุปกรณ์บนโมเดลเดียวกัน แถวฝึกเดียวกัน จึงแยกผลของ calibration ได้ ตัวเลือกที่ไม่ผ่านไม่ถูกเรียกว่า baseline ที่ผ่าน
3. {expansion_text}

รอบนี้ fit2 อุปกรณ์เพื่อให้ calibration/evaluation แยกกันครบ การเปรียบเทียบหลักคือ one/two ภายในรุ่น5 ไม่เทียบความต่างกับรุ่น4ที่fit3แล้วสรุปว่าเกิดจาก calibration อย่างเดียว คงค่าตั้งRFเดิมที่เคยเลือกจากVM ไม่ใช่การค้นค่าตั้ง RF ใหม่ทั้งหมดภายในtrain

## ผลนำร่องบน3foldsเดียวกัน

one=จุดตัดจาก5benign blocksของอุปกรณ์แรก; two=maxของ10blocksจาก2อุปกรณ์ งบFP1%ต่อblock ใช้>= ทุกกลุ่มขั้นต่ำ1000แถว

| โมเดล / family / policy | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall | FP | FN |
|---|---:|---:|---:|---:|---:|
{table}

FPR/MacroRecall เฉลี่ยเท่ากันระหว่างอุปกรณ์: เฉลี่ยcontextsภายในอุปกรณ์ก่อนแล้วเฉลี่ยอุปกรณ์ จำนวนFP/FNคือผลประเมินซ้ำตามrounds อาจมีแถวเดิมซ้ำ ไม่ใช่เหตุการณ์อิสระ MacroRecallของอุปกรณ์ไม่มีMiraiใช้เฉพาะคลาสที่มีsupport คลาสที่ไม่มีแสดงN/A

![FPR](./figures/01_FPR.png)

## การเพิ่มอุปกรณ์ calibration มีข้อแลกเปลี่ยนอย่างไร

สองอุปกรณ์ใช้จุดตัดที่ไม่น้อยกว่าอุปกรณ์แรก จึงลดหรือคงFPและเพิ่มหรือคงFNสำหรับโมเดลเดียวกัน ทั้งหมดมี {findings['two_policy_has_no_cutoff_change']}/{len(records)} กรณีที่จุดตัดไม่เปลี่ยน ยอดpairedทุกกรณีFPลด {findings['paired_FP_removed']:,} และFNเพิ่ม {findings['paired_extra_FN']:,} ใช้ดู tradeoff เท่านั้น ไม่ใช่ผลของโมเดลเดียวในงานจริง

![Tradeoff](./figures/02_tradeoff.png)

## ผลเกณฑ์เลือก candidate

เลือกcandidate two-policy ที่ผ่านและมีประโยชน์: Binary **{selected_counts['binary']}/{total_counts['binary']}** งาน และRF11 **{selected_counts['multiclass']}/{total_counts['multiclass']}** งาน ไม่มีการfallbackbaselineโดยอ้างว่าผ่านคุณภาพ ทั้งสองfamilyต้องผ่านFPRdevice1.2%/block2%,Recallmacro loss0.1pp,รายคลาสและunmatched loss1pp เทียบbaseline-oneและown-oneตามprotocolก่อนรัน

| งาน / โมเดล / family | เงื่อนไข | ปัญหาหลัก |
|---|---|---|
{choices}

![Selection guards](./figures/03_selection.png)

## Recall กลุ่มโจมตีที่ input ไม่ตรงแถวฝึกจริงของfit2

| โมเดล / family / คลาส | one | two |
|---|---:|---:|
{novel_table}

ตารางนี้เฉลี่ยRecallเท่ากันระหว่างอุปกรณ์ที่มีsupport โดยรวมซ้ำcontextsภายในdeviceก่อน ค่าเฉลี่ยไม่ใช้แทนรายdevice/class guards ซึ่งต้องผ่านทุกกรณี support>=20 และมีอย่างน้อย2อุปกรณ์สำหรับ TCP/UDP/UDPplain

![Unmatched recall changes](./figures/04_unmatched.png)

ตัวอย่างสูญเสียRecallสูงสุดที่มีsupport>=20 (เลือกแสดงหลังวิเคราะห์เพื่อวินิจฉัย ไม่ใช้เลือกโมเดล):

| งาน / โมเดล / family | อุปกรณ์ตรวจ | คลาส | Support | ตรวจพบ one→two | Recall one→two |
|---|---|---|---:|---:|---:|
{example_table}

## สถานะหัวข้อและสิ่งที่ยังต้องทำ

{conclusion} {expansion_text}

ถ้าไม่ผ่าน ขั้นถัดไปควรแยกปัญหาออกเป็น (ก) ความต่างคะแนนbenignข้ามอุปกรณ์และความหลากหลายfit2ที่ลดลง (ข) การแยกคะแนนกลุ่มโจมตีinputไม่ซ้ำจากbenign การเปลี่ยนวิธีเลือกจุดตัดอย่างเดียวไม่ได้เพิ่มข้อมูลให้ตัวจำแนก หากจุดตัดที่คุมFPต้องแลกกับRecallกลุ่มนี้มาก ต้องออกแบบการทดลองปรับวิธีฝึก/คะแนนก่อนฝึกเพิ่ม โดยยังคงguardและtestแยกไว้ ไม่ปรับเกณฑ์เพื่อทำให้ผ่านย้อนหลัง

## ขอบเขตและตรวจรับ

ผลนี้เป็นdevelopmentที่มีประวัติทราบผลv3/v4/diagnosticแล้ว ค่าตั้ง RF เดิมเคยเลือกบน VM โมเดลใหม่ทั้งหมดเป็น inner-fit2 เท่านั้น ไม่มี fullfit5 model ใหม่หรือ deployment threshold และไม่ใช่fresh test คลาสโจมตีเป็นชนิดที่trainเคยมี กลุ่มunmatchedหมายถึงinput patternไม่ตรงแถวฝึก ไม่ได้หมายถึงbotnetสายพันธุ์ใหม่

ใช้actualrf_train subsetเดิม/115features/seed/configurationเดิมทั้งสองfamily น้ำหนักpatternและhashreferenceคำนวณจากfit2เท่านั้น แถวที่ใช้วัดเป็นทุกvalidrowของอุปกรณ์ที่กันออก ไม่เปลี่ยนdatasetหรือlabels การเลือกcalibrationpairใช้metadataก่อนรัน ไม่มีattacklabelsในcutoff

**Dataset โมเดล/ผลเดิม AE และจุดตัดเดิมไม่เปลี่ยน ไม่ประเมิน outer test เพิ่ม** ผลตรวจซ้ำอยู่integrity.json ตารางครบอยู่unit_metrics.csv,class_metrics.csv,class_tradeoffs.csv และcalibration_direct_counts.csv ดู [protocolก่อนรัน](../../RF_MULTICAL_V5_PROTOCOL_TH.md)

บันทึกการรัน: startup_attempt.log เป็นการเรียกก่อนขั้นprepareสร้างlockเสร็จ จึงหยุดก่อนfit จากนั้นเริ่มworkflowใหม่หลังprepareสำเร็จ โดยเก็บบันทึกเดิมไว้ ไม่มีการแก้sourceที่ล็อกหรือเขียนทับโมเดล/ผลเดิม
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(text,encoding='utf-8')
    paired_table=[]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            one=next(r for r in p if (r['arm'],r['family'],r['policy'])==(arm,family,'one'))
            two=next(r for r in p if (r['arm'],r['family'],r['policy'])==(arm,family,'two'))
            paired_table.append(f"| {ARMS[arm]} / {family} | {one['mean_device_FPR']*100:.4f}% → {two['mean_device_FPR']*100:.4f}% | {one['FN']:,} → {two['FN']:,} | {two['device_FPR_failures']}/{two['contexts']} |")
    short_examples=[]
    for arm in ('binary','multiclass'):
        supported=[r for r in losses if r['arm']==arm and r['subgroup']=='unmatched' and r['supported']]
        r=max(supported,key=lambda r:r['recall_drop'])
        short_examples.append(f"| {ARMS[arm]} / {r['family']} / {r['fold_id']} | {r['evaluation_device']} | {r['class_id']} | {r['alerts_one']}/{r['support']} → {r['alerts_two']}/{r['support']} |")
    short=f'''# สรุปปรับจุดตัดหลายอุปกรณ์ — รุ่น5

{conclusion}

| ขั้นตอน | สถานะ |
|---|---|
| 1. พัฒนาวิธีเลือกจุดตัดจากหลายอุปกรณ์ | ทำเสร็จและทดลองจริงแล้ว |
| 2. ทดลองร่วมกับวิธีเลือก baseline/weighted | ทำเสร็จ นำร่อง60โมเดลใน3folds seed44 |
| 3. ตรวจหลาย seeds เมื่อผ่านนำร่อง | {'รันตามเงื่อนไข ผลละเอียดในรายงาน' if any(trigger['arms'].values()) else 'ยังไม่เปิด เพราะไม่ผ่านเงื่อนไขนำร่องครบ3folds'} |

**วิธีที่เปลี่ยน:** ภายใน train5 อุปกรณ์ แบ่ง2ตัวฝึก/2ตัวเลือกจุดตัด/1ตัวตรวจ แล้วหมุนตัวตรวจครบ5 เปรียบเทียบจุดตัดจากอุปกรณ์แรกกับจาก2อุปกรณ์บนโมเดลเดียวกัน ทั้งสองแบบฝึกจากแถวเดียวกัน จึงเห็นผลของการเพิ่มอุปกรณ์เลือกจุดตัดโดยตรง

## ผลบน3foldsนำร่องเดียวกัน

| โมเดล / วิธีฝึก | อัตราเตือนผิดเฉลี่ย จาก1→2อุปกรณ์ | โจมตีที่ตรวจพลาด จาก1→2อุปกรณ์ | รอบที่FPRรวมยังเกิน1.2% เมื่อใช้2ตัว |
|---|---:|---:|---:|
{chr(10).join(paired_table)}

เลือกตัวเลือกที่ผ่านและมีประโยชน์: Binary **{selected_counts['binary']}/{total_counts['binary']}** และRF11 **{selected_counts['multiclass']}/{total_counts['multiclass']}** งาน ไม่ถือว่าการกลับbaselineแปลว่าผ่านเงื่อนไขแล้ว

**สิ่งที่ต้องดูควบคู่:** การยกจุดตัดลดเตือนผิดได้บางกรณี แต่ก็อาจทำให้พลาดกลุ่มโจมตีที่ input ไม่ซ้ำกับแถวฝึก ตัวอย่างที่เสียRecallมากที่สุดของแต่ละโมเดล:

| โมเดล / วิธีฝึก / งาน | อุปกรณ์ตรวจ | กลุ่ม input ไม่ซ้ำ | จำนวนตรวจพบ จาก1→2อุปกรณ์ |
|---|---|---|---:|
{chr(10).join(short_examples)}

จำนวนเป็นแถวที่ประเมินตามรอบ อาจซ้ำข้ามfold และไม่ใช่จำนวนเหตุการณ์อิสระ FPRเฉลี่ยเท่ากันระหว่างอุปกรณ์ ไม่ใช้ค่าเฉลี่ยแทนเงื่อนไขรายอุปกรณ์/รายคลาส

## แล้วหัวข้อนี้เสร็จหรือยัง

{conclusion} {expansion_text}

หากยังไม่ผ่าน ต้องออกแบบการทดลองที่แยกผลของความหลากหลายอุปกรณ์ฝึก และปรับวิธีฝึก/คะแนนที่ใช้แยกกลุ่มโจมตี input ไม่ซ้ำจากข้อมูลปกติ ก่อนทดลองเพิ่ม การเพิ่มอุปกรณ์เลือกจุดตัดเพียงอย่างเดียวไม่ได้เพิ่มความสามารถแยกแยะให้โมเดล

**Datasetยังครบ9อุปกรณ์และไม่เปลี่ยน** ตัวเลข2ตัวฝึกเป็นบทบาทย่อยของการทดลองนี้ ไม่ได้นำข้อมูลออก โมเดลใหม่เป็นโมเดลย่อย ไม่ได้แทนโมเดลเต็มที่ฝึก5อุปกรณ์ ค่าตั้งRFยังเป็นของเดิมที่เคยเลือกจากVM และผลรอบนี้ไม่ใช่การทดสอบอิสระใหม่

โมเดล/ผลเดิม AE และจุดตัดเดิมไม่เปลี่ยน ไม่ประเมิน outer test เพิ่ม อ่าน [รายงานละเอียดพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md), [เกณฑ์ก่อนรัน](../../RF_MULTICAL_V5_PROTOCOL_TH.md) และผลตรวจซ้ำในintegrity.json
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(short,encoding='utf-8');print(json.dumps(findings),flush=True)


if __name__=='__main__':main()
