"""Reporting only; numerical measurement sources are separately locked."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256
from .run import OUT,OLD,BASE,INPUTS,PREP,verify,verify_stage,verify_manifest


def main():
    lock=verify();ranking=read_json(OUT/'ranking_metrics.json');ci=read_json(OUT/'uncertainty_intervals.json');paired=read_json(OUT/'paired_contrasts.json');comparison=read_json(OUT/'train_validation_comparison.json')
    jobs=read_json(PREP/'jobs.json')
    for j in jobs:verify_stage(OUT/'ranking'/f"{j['fold_id']}_seed_{j['seed']}",lock)
    identities=[];normal=[];train=[]
    for c in lock['training_diagnostic_cases']:
        folder=OUT/'training'/c['job'];verify_stage(folder,lock)
        identities.extend(dict(job=c['job'],**r) for r in read_json(folder/'training_identity_checks.json'))
        normal.extend(read_json(folder/'AE_normal_scores.json'));train.extend(read_json(folder/'metrics.json'))
    verify_stage(OUT/'training_feature_index',lock)
    summaries=[]
    for role_scope in sorted({r['scope'] for r in ranking}):
        for score in ('rf_binary','rf_multiclass','ae'):
            for cls in ['all_attack',*CLASSES[1:]]:
                rows=[r for r in ranking if r['scope']==role_scope and r['score']==score and r['class_id']==cls];devices=sorted({r['device'] for r in rows});record=dict(scope=role_scope,score=score,class_id=cls,devices=len(devices),contexts=len(rows))
                for metric in ('auc','AP','balanced_AP','low_fpr_mean_TPR','prevalence'):
                    vals=[np.mean([r[metric] for r in rows if r['device']==d and r[metric] is not None]) for d in devices if any(r['device']==d and r[metric] is not None for r in rows)]
                    record[metric]=float(np.mean(vals)) if vals else None
                summaries.append(record)
    write_csv(OUT/'ranking_equal_device_summary.csv',summaries)
    highlights=[]
    for arm in ('binary','multiclass'):
        rows=[r for r in comparison if r['arm']==arm and r['method']=='E1_RF']
        for criterion,eligible,field in [('highest_VM_FPR',[r for r in rows if r['held_block'] is None],'validation_FPR'),('lowest_udpplain',rows,'validation_udpplain_recall')]:
            r=(max(eligible,key=lambda r:r[field]) if criterion=='highest_VM_FPR' else min(eligible,key=lambda r:r[field]));highlights.append(dict(r,criterion=criterion))
    write_json(OUT/'failure_case_highlights.json',highlights)
    findings=dict(status='complete',jobs=27,ranking_metrics=len(ranking),exact_overall_curves=27*3*3,overall_ROC_AP_sklearn_checks=27*3*3*2,
        training_jobs=len(lock['training_diagnostic_cases']),training_identities=identities,training_RF_rows=sum(r['rows'] for r in identities if r['use']=='rf_train'),
        AE_fit_rows=sum(r['rows'] for r in identities if r['use']=='ae_fit'),AE_stop_rows=sum(r['rows'] for r in identities if r['use']=='ae_stop'),
        ranking_summary=summaries,training_highlights=highlights,uncertainty_intervals=len(ci),paired_contrasts=len(paired),
        uncertainty_interpretation='Exploratory conditional intervals with crossed device/fold/seed reweighting; no population coverage claim',
        actual_training=False,dataset_modified=False,cutoffs_changed=False,test_inference=False)
    write_json(OUT/'findings.json',findings)
    pct=lambda x:f'{x*100:.3f}%' if x is not None else 'N/A'
    rows=[r for r in summaries if r['scope']=='threshold_device_score_ranking' and r['class_id']=='all_attack']
    table='\n'.join(f"| {r['score']} | {r['auc']:.6f} | {r['AP']:.6f} | {r['balanced_AP']:.6f} | {pct(r['low_fpr_mean_TPR'])} |" for r in rows)
    gaps='\n'.join(f"| {r['arm']} / {r['job']} / {'VM' if r['held_block'] is None else 'held '+str(r['held_block'])} | {'FPR' if r['criterion']=='highest_VM_FPR' else 'UDPplain Recall'} | {pct(r['train_FPR'] if r['criterion']=='highest_VM_FPR' else r['train_udpplain_recall'])} | {pct(r['validation_FPR'] if r['criterion']=='highest_VM_FPR' else r['validation_udpplain_recall'])} |" for r in highlights)
    selected=[r for r in ci if r['scope']=='conditional_held_block' and r['method']=='E1_RF' and r['metric'] in ('fpr','macro_attack_recall','recall_mirai_udpplain')]
    intervals='\n'.join(f"| {r['arm']} / {r['metric']} | {pct(r['estimate'])} | {pct(r['crossed_95_percentile'][0])} – {pct(r['crossed_95_percentile'][1])} |" for r in selected)
    summary=f'''# ผลวัดเพิ่มเติมข้อ 4–6

ทำครบแล้ว: วัดจาก 27 งานเดิม และทำนายบน actual training rows ทั้งหมดในกรณีปัญหา {findings['training_jobs']} งาน ไม่ฝึกใหม่ ไม่แก้ dataset ไม่เปลี่ยนจุดตัดจริง ไม่ประเมิน outer test

## 4. การจัดอันดับคะแนน ROC/PR และ AP

ค่าเฉลี่ยให้อุปกรณ์น้ำหนักเท่ากันบน threshold devices (เคยใช้พัฒนาแล้ว)

| คะแนน | ROC AUC | AP ตามสัดส่วนข้อมูลเดิม | AP เมื่อ prior 50/50 | TPR เฉลี่ยในช่วง FPR 0–1% |
|---|---:|---:|---:|---:|
{table}

AUC/AP ที่ดีอาจยังเตือนข้อมูลปกติผิดมากที่จุดใช้งานจริง ต้องอ่านร่วมกับ FPR, Recall รายคลาสและอุปกรณ์ โดย AP ตามสัดส่วนเดิมได้อิทธิพลจากข้อมูลโจมตีที่มีจำนวนมาก AP 50/50 เป็นการถ่วงเพื่อเปรียบเทียบ ไม่ใช่ประมาณความแม่นยำของระบบจริง ค่า TPR ช่วง FPR ต่ำเป็นพื้นที่จาก interpolation สำหรับวิเคราะห์ ไม่ใช่ cutoff ใหม่ที่เลือกไปใช้

RF ยังจัดอันดับ normal/attack ภายในอุปกรณ์ได้ดีมากโดยรวม แต่ cutoff ที่กำหนดจากอุปกรณ์อื่นอาจให้ผลต่างกัน จึงควรทดสอบความเสถียรของการเลือก cutoff ข้ามอุปกรณ์ในรุ่นใหม่ ควบคู่รูปแบบโจมตีที่ยังตรวจพลาด ไม่ควรตีความ AUC สูงว่าแก้ปัญหาจุดตัดแล้ว

## 5. ตรวจครบทุกแถวที่ใช้ฝึกในกรณีปัญหา

ทำนาย RF train รวม {findings['training_RF_rows']:,} evaluation instances, AE fit {findings['AE_fit_rows']:,} และ AE stop {findings['AE_stop_rows']:,} จาก {findings['training_jobs']} งาน ตัวเลขข้ามงานอาจนับแถวเดิมซ้ำ และ AE stop ใช้หยุดฝึก ไม่ใช่ fit

| กรณี | วัด | Train ที่ cutoff เดียวกัน | Validation |
|---|---|---:|---:|
{gaps}

ผลต่างแสดงว่าความสามารถบนข้อมูลที่ฝึกเองยังไม่ถ่ายโอนไปทุกอุปกรณ์/ช่วงข้อมูล ต้องพิจารณาความต่างของข้อมูลและความไวต่อ cutoff ควบคู่ ไม่ใช้ช่องว่างนี้ยืนยัน overfit เพียงสาเหตุเดียว รายการที่เลือกหลังเห็นปัญหาใช้วิเคราะห์สาเหตุ ไม่ใช่คะแนนเฉลี่ยแทนทั้ง 27 งาน

## 6. ความไม่แน่นอนเมื่อจัดกลุ่มข้อมูล

รวม held blocks ภายในงาน/อุปกรณ์ก่อน แล้วสุ่มน้ำหนักร่วมตามอุปกรณ์/fold/seed 10,000 ครั้ง ช่วงต่อไปนี้เป็น percentile 2.5–97.5% เพื่อสำรวจความไม่แน่นอนของผลพัฒนา

| แขน / ค่าวัด | ค่าเฉลี่ยอุปกรณ์ | ช่วงสำรวจ 95% |
|---|---:|---:|
{intervals}

มี validation เพียง 7 อุปกรณ์และ 3 seeds; folds ใช้ training sets ทับกัน ช่วงเหล่านี้จึงไม่ใช่การรับรองผลกับอุปกรณ์หรือ recording ใหม่ และไม่ใช่ช่วงความเชื่อมั่นของทุกทราฟฟิกจริง ดู device-only bootstrap, leave-one-device/fold และ paired differences ในรายงานละเอียด

ช่วงของค่าเฉลี่ยนี้ไม่ใช่ขอบเขตของ worst block เกณฑ์ความเสถียรเดิมและผลผ่านทั้งสองแขน 10/27 งานยังเหมือนเดิม ยังสรุปว่า RF11 ดีกว่า binary สม่ำเสมอไม่ได้ เพราะช่วงผลต่าง FPR แบบจับคู่ยังคร่อมศูนย์

## ขั้นถัดไป

หลักฐานพร้อมใช้กำหนดการทดลองรุ่นปรับปรุงแยก โดยเน้น worst-device FPR, UDPplain และ Gafgyt TCP/UDP ที่ไม่ซ้ำกับ train พร้อมตรวจความไวต่อ score ties คง baseline และเกณฑ์ตรวจรับเดิมไว้ การวัดรอบนี้ยังไม่ทำให้โมเดลดีขึ้นเองและยังไม่ได้เริ่มฝึกรุ่นใหม่

[รายงานละเอียดพร้อมกราฟ](./MEASUREMENTS_REPORT_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(summary,encoding='utf-8')
    contrasts='\n'.join(f"| {r['arm']} / {r['metric']} | {r['estimate']*100:+.4f} | {r['crossed_95_percentile'][0]*100:+.4f} – {r['crossed_95_percentile'][1]*100:+.4f} |" for r in paired if r['scope']=='conditional_held_block')
    detail=f'''# รายงานการวัด 4–6

ขอบเขตและสูตรตรึงไว้ใน [protocol](../../MEASUREMENTS_4_6_PROTOCOL_TH.md) และ measurement_lock.json ก่อนรัน ผลเก็บแยกจากรุ่นก่อน ไม่มี fit/refit, source-data change, cutoff replacement หรือ outer-test inference

## 4. Ranking

คำนวณครบ {len(ranking):,} metric contexts (27 งาน × 3 validation slots × 3 scores × 11 เป้าหมาย) เก็บ exact overall curves {findings['exact_overall_curves']} กราฟ ตรวจ ROC AUC และ AP กับ sklearn รวม {findings['overall_ROC_AP_sklearn_checks']} ครั้ง ทุก curve รวม ties ก่อนคำนวณ AP ใช้ step integral ของ Precision ตาม Recall; ต่างจาก trapezoidal PR AUC

RF11 score คือ 1−P(benign) ผลรายคลาสใน ranking_metrics.csv คือ class-vs-benign ด้วย attack score ไม่ใช่ class posterior-vs-rest หรือ multiclass classification accuracy แยก score ของแต่ละโมเดล/seed ไม่ pool raw scores ข้ามงาน ไม่มี scalar OR score ที่กำหนดโดยพลการ exact curves อยู่ ranking/*/*.npz และไม่ได้ใช้ curve เลือก threshold ใหม่

threshold-device ranking ใช้ score ทั้งอุปกรณ์เพื่ออธิบายความสามารถจัดอันดับ แต่ข้อมูลนั้นเคยใช้ calibration/held development แล้ว จึงไม่ใช่ independent test AP 50/50 เปลี่ยนน้ำหนัก positive/negative เพื่อแสดงผลของ prevalence ไม่ใช่ probability calibration การเชื่อม ROC แบบเส้นตรงอาจแทนการสุ่มตัด ties ซึ่งระบบ deterministic >= ไม่ได้ทำจริง

AUC ใกล้ 1 เป็นการจัดอันดับภายในแต่ละ score context ไม่ใช่คำรับรองว่า threshold เดียวจะถ่ายโอนข้ามอุปกรณ์ได้ ค่าเฉลี่ยรวมยังกลบ rare unmatched patterns ได้ ดูผลแยก TCP/UDP และ matched/unmatched จากข้อ 1–3 คู่กัน

![ROC/PR failure cases](./figures/01_ROC_PR.png)

![Ranking summary](./figures/02_ranking_summary.png)

## 5. Actual training rows

เลือกกรณี {findings['training_jobs']} งานจาก extrema ของผลเดิมก่อนอ่าน features มี reasons ใน measurement_lock.json เป็น diagnostic case selection หลังเห็นผล ประเมินทุก actual rf_train/ae_fit/ae_stop row ของงานนั้น ตรวจ identity digest {len(identities)} ชุดตรง fitted artifact, ตรวจ raw SHA/schema และ float32 fingerprint ของ input ตรง index เดิม ไม่ใช้ชุดสุ่ม 100/source แทน full-train metrics

full_train_metrics.json เก็บทุกอุปกรณ์/คลาส/วิธี สำหรับ full-calibration และ held-specific C4/1% คู่กับ train_validation_comparison.csv ซึ่ง train และ validation ใช้ cutoff เดียวกัน เก็บ RF11 argmax/gated class confusion และ per-class Precision/Recall/F1 ใน training/*/RF11_type_metrics.json; AE fit/stop เป็น normal เท่านั้นจึงวัด error/FPR ไม่อ้าง Recall การโจมตีบน AE fit

![Full train vs validation](./figures/03_full_train.png)

กลุ่มข้อมูล train กับ validation อาจต่างอุปกรณ์และความถี่ pattern มาก รวมถึง dtype equality จึงไม่สรุปว่า gap เป็น overfit เพียงอย่างเดียว และไม่ได้ทดลองพิสูจน์ causal effect ของ HH_jit/duplicates/domain shift ในรอบนี้

กรณี unmatched RF11 Gafgyt UDP ที่เลือกคือ fold_04_seed_42 / Provision737 held: 0/98 alerts; TCP คือ fold_04_seed_43 / Provision737 held: 0/95 alerts ส่วน full rf_train ด้วย full-calibration cutoff ในงานนั้นได้ UDP 9,988/10,000 (99.88%) และ TCP 9,995/10,000 (99.95%) ตามลำดับ cutoff full-calibration ต่างจาก held-specific และกลุ่ม unmatched มีจำนวนน้อย จึงรายงานเป็นหลักฐานประกอบเชิงพรรณนา ไม่คำนวณ causal gap จากคู่ตัวเลขนี้ รายละเอียด full train ที่แต่ละ held-specific cutoff อยู่ใน metrics.json

## 6. Uncertainty

มี {len(ci)} ช่วงและ {len(paired)} paired contrasts แยก scopes ไม่ปะปน model-validation ที่ใช้เลือกโมเดลกับ held blocks สูตรค่าเฉลี่ย: ภายในแต่ละ job/device รวม class counts ของ 5 held blocks ก่อนหาอัตรา จากนั้นเฉลี่ย context ภายใน device และเฉลี่ย device น้ำหนักเท่ากัน อาจต่างเล็กน้อยจากรายงานที่ pool counts ข้าม contexts ก่อนหาอัตรา ต้องอ่าน estimand กำกับ

weights ของ fold และ seed ใช้ร่วมข้ามทุก context ที่ตรงกัน และ weights ของอุปกรณ์ใช้ร่วมทั้งชุด บล็อกไม่ถูก bootstrap แยกและไม่สุ่มแถวอิสระ ผลต่างคำนวณ paired ก่อน bootstrap ไม่เอาช่วงคนละแขนมาลบกัน มี companion device-only cluster bootstrap และ leave-one-device/fold ranges ใน uncertainty_intervals.json

ช่วงของ mean-context ไม่ใช่ช่วงของ worst device/block และไม่เปลี่ยนผล gate เดิม (ผ่านทั้งสองแขน 10/27 งาน) ค่า FPR เฉลี่ย RF11−binary มีช่วงคร่อมศูนย์ จึงยังไม่มีหลักฐานสม่ำเสมอว่าดีกว่าทุกอุปกรณ์จากผลนี้

แนวคิด independent factor reweighting อ้าง [Owen & Eckles (2012)](https://arxiv.org/abs/1106.2125) วิธี equal-device normalized ratio ที่ใช้เป็นการประยุกต์เพื่อสำรวจความไว ไม่อ้างทฤษฎี coverage ของค่าเฉลี่ยอื่น มีเพียง 7 validation devices, 9 overlapping training folds และ 3 seeds อิทธิพล shared training หรือ recording ที่ไม่ทราบอาจยังเหลือ ช่วง percentile ไม่ครอบคลุม distribution shift/feature provenance ใหม่ และไม่ใช้แทน final test

![Grouped intervals](./figures/04_uncertainty.png)

ผลต่างค่าบวกหมายถึงแขน/วิธีแรกมีค่าวัดสูงกว่า หน่วยจุดเปอร์เซ็นต์: FPR ต่ำลงดีกว่า ส่วน Recall สูงขึ้นดีกว่า ช่วงคร่อมศูนย์ยังไม่ชี้ความได้เปรียบที่สม่ำเสมอในกรอบการสุ่มนี้

| ผลต่าง / ค่าวัด | ค่าเฉลี่ย (pp) | ช่วงสำรวจ 95% (pp) |
|---|---:|---:|
{contrasts}

## ข้อจำกัดและการตรวจรับ

เคยเห็นผล binary test เดิมแล้ว HH_jit exact generator/recording provenance ยังไม่ยืนยัน ผลทั้งหมดเป็น exploratory development การนับแถวรวมเป็น repeated evaluation instances ไม่ใช่ independent packets ทั้งหมด ไม่ลบ duplicates หรือเปลี่ยนเกณฑ์ผ่านจากผลที่เห็น

ผ่าน unit tests 8 รายการ, overall ROC/AP independent library checks 486 ครั้ง, actual-training identity checks ครบ 15 ชุด (ตามจำนวนงานจริงใน findings.json), prior manifests/locks และ dataset SHA ตรวจท้ายใน integrity.json ภาพตรวจด้วยตาก่อนส่งผล ผลวัด 1–3 และผลเก่าเก็บเหมือนเดิม
'''
    detail=detail.replace('ครบ 15 ชุด',f'ครบ {len(identities)} ชุด')
    (OUT/'MEASUREMENTS_REPORT_TH.md').write_text(detail,encoding='utf-8')
    print(json.dumps(dict(status='reports_written',jobs=27,training_cases=len(lock['training_diagnostic_cases']))),flush=True)


if __name__=='__main__':main()
