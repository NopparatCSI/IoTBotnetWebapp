import json
from src.common import CLASSES,read_json,write_json,write_csv
from .run import OUT,verify

SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio',
       'Philips_B120N10_Baby_Monitor':'Philips','Provision_PT_737E_Security_Camera':'Provision737',
       'Provision_PT_838_Security_Camera':'Provision838','Samsung_SNH_1011_N_Webcam':'Samsung',
       'SimpleHome_XCS7_1002_WHT_Security_Camera':'SimpleHome1002','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}
ARMS={'binary':'Binary','multiclass':'RF11'}


def main():
    verify();rs=read_json(OUT/'pair_diagnostics.json');summary=read_json(OUT/'group_summary.json');losses=[]
    for r in rs:
        for prefix in ('target_metrics','target_unmatched'):
            before=r[prefix+'_frozen']['per_class'];after=r[prefix+'_oracle']['per_class']
            for c in CLASSES[1:]:
                b,a=before[c],after[c]
                if not b['support']:continue
                losses.append(dict(fold_id=r['fold_id'],seed=r['seed'],arm=r['arm'],family=r['family'],source=r['calibration_device'],target=r['evaluation_device'],
                    subgroup='all' if prefix=='target_metrics' else 'unmatched',class_id=c,support=b['support'],detected_frozen=b['alerts'],detected_oracle=a['alerts'],
                    recall_frozen=b['alert_rate'],recall_oracle=a['alert_rate'],recall_drop=b['alert_rate']-a['alert_rate'],
                    supported=b['support']>=20,loss_exceeds_1pp=b['alerts']-a['alerts']>int(.01*b['support']+1e-12)))
    write_json(OUT/'class_tradeoffs.json',losses);write_csv(OUT/'class_tradeoffs.csv',losses)
    totals=[]
    for s in summary:
        rows=[r for r in rs if r['arm']==s['arm'] and r['family']==s['family']]
        failing=lambda g:len({(r['fold_id'],r['target']) for r in losses if r['arm']==s['arm'] and r['family']==s['family'] and r['subgroup']==g and r['supported'] and r['loss_exceeds_1pp']})
        totals.append(dict(s,oracle_supported_unmatched_class_loss_rounds=failing('unmatched'),oracle_supported_all_class_loss_rounds=failing('all'),
            minimum_attack_score_auc=min(r['target_attack_score_auc'] for r in rows),source_block_constraints=len(rows)*5))
    findings=dict(status='complete',models=60,rounds=15,folds=[1,4,5],seeds=[44],source_constraints_passed=300,
        groups=totals,source_target_pairs_are_prescribed_not_full_matrix=True,oracle_diagnostic_only=True,no_model_or_cutoff_adopted=True)
    write_json(OUT/'findings.json',findings)
    table='\n'.join(f"| {ARMS[s['arm']]} / {s['family']} | 0/15 | {s['target_device_FPR_over_1_2pct']}/15 | {s['target_block_FPR_over_2pct']}/15 | {s['oracle_supported_unmatched_class_loss_rounds']}/15 |" for s in totals)
    examples=[]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            r=max((r for r in rs if r['arm']==arm and r['family']==family),key=lambda r:r['target_metrics_frozen']['fpr']);examples.append(r)
    example_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {SHORT[r['calibration_device']]} → {SHORT[r['evaluation_device']]} | {r['source_cutoff']:.4f} → {r['target_benign_oracle_cutoff']:.4f} | {r['target_metrics_frozen']['fpr']*100:.2f}% → {r['target_metrics_oracle']['fpr']*100:.4f}% | {r['oracle_FN_change']:+,} |" for r in examples)
    novel_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {c} | {r['target_unmatched_frozen']['per_class'][c]['support']} | {r['target_unmatched_frozen']['per_class'][c]['alert_rate']*100:.2f}% | {r['target_unmatched_oracle']['per_class'][c]['alert_rate']*100:.2f}% |" for r in examples for c in ('gafgyt_tcp','gafgyt_udp'))
    # The largest FPR examples are chosen for diagnosis after seeing results, never for model selection.
    selected=[dict(fold_id=r['fold_id'],arm=r['arm'],family=r['family'],source_folder=r['source_folder']) for r in examples]
    write_json(OUT/'illustrative_cases.json',selected)
    text=f'''# ผลตรวจการถ่ายโอนจุดตัดระหว่างอุปกรณ์

**พบปัญหาการถ่ายโอนจริง:** จุดตัดคุมการเตือนผิดบนอุปกรณ์ที่ใช้เลือกได้ แต่เมื่อนำโมเดลและจุดตัดเดิมไปตรวจอีกอุปกรณ์ คะแนนข้อมูลปกติเปลี่ยนไปมากในบางคู่ จึงเกิดการเตือนผิดสูงทั้ง baseline และ weighted

ตรวจครบ **15 รอบต้นทาง→ปลายทาง × 2 โมเดล × 2 วิธีฝึก = 60 กรณี** จาก folds01/04/05, seed44 ทุกคู่ใช้คะแนนจากโมเดลเดียวกันที่ฝึก 3 อุปกรณ์ ทั้งต้นทางและปลายทางไม่เคยใช้ฝึกโมเดลนั้น อยู่ภายในชุด train ของ fold เดิม ไม่ใช่ทุกคู่ของ dataset 9 อุปกรณ์

## ต้นทางทำถูก แต่ยังถ่ายโอนไม่สม่ำเสมอ

จุดตัดต้นทางสร้างซ้ำตรงผลเดิมทุกกรณี และคุม FP ได้ตามงบ 1% ครบ **300/300 benign blocks** ตารางต่อไปนับรอบที่มีปัญหาจาก 15 รอบต่อโมเดล/วิธีฝึก

| โมเดล / รุ่น | ต้นทางมี block เกิน 1% | ปลายทาง FPR รวมเกิน 1.2% | ปลายทางมี block เกิน 2% | ถ้าใช้ oracle: บางคลาส unmatched เสีย Recall >1 จุดเปอร์เซ็นต์ |
|---|---:|---:|---:|---:|
{table}

![ครบทุกคู่](./figures/01_pair_transfer.png)

## ตัวอย่างที่ชัดที่สุด: Danmini → Philips ใน fold05

เมื่อใช้จุดตัดจาก Danmini คะแนนข้อมูลปกติของ Philips สูงกว่าจุดตัดจำนวนมาก ตัวอย่าง Binary baseline จุดตัดเดิมประมาณ 0.04 แต่ percentile99 ของ benign เปลี่ยนจาก **0.0233 บน Danmini เป็น 0.2900 บน Philips** ช่วงที่แย่ที่สุดของ Philips ต้องใช้จุดตัดประมาณ 0.80 จึงคุม FP ทุก block ได้ตามงบ

ตารางนี้ลองใช้ **target-benign oracle**: คำนวณจุดตัดจาก benign ของปลายทางเองเพื่อดูข้อแลกเปลี่ยน ไม่ได้นำไปใช้จริง และค่า FPR นี้ใช้ข้อมูลซ้ำกับที่เลือกจุดตัด จึงไม่ใช่ผลทดสอบอิสระ

| โมเดล / รุ่น | คู่ | จุดตัดเดิม → oracle | FPR ปลายทางเดิม → oracle | โจมตีที่พลาดเพิ่ม |
|---|---|---:|---:|---:|
{example_table}

![คะแนนข้อมูลปกติและกลุ่มโจมตี](./figures/02_score_distributions.png)

## ทำไมยกจุดตัดอย่างเดียวจึงยังไม่พอ

แม้ Recall รวมยังสูงมากและ ROC AUC ของคะแนนโจมตีรวมสูง แต่กลุ่มโจมตีที่ input ไม่ตรงแถวฝึกมีคะแนนต่ำกว่าการโจมตีส่วนใหญ่ จึงหายไปมากเมื่อยกจุดตัด ตัวอย่างบน Philips เดียวกัน:

| โมเดล / รุ่น | คลาส unmatched | จำนวนแถว | Recall จุดตัดเดิม | Recall oracle |
|---|---|---:|---:|---:|
{novel_table}

เช่น RF11 baseline ตรวจ TCP กลุ่มนี้ได้ **85/85 → 0/85** และ UDP **101/103 → 0/103** หลังยกจุดตัด ขณะที่ Recall รวมยังเกือบ 100% จึงต้องตรวจกลุ่ม input ไม่ซ้ำควบคู่ทุกครั้ง จำนวนเหล่านี้เป็นแถว ไม่ใช่เหตุการณ์โจมตีอิสระ

![ข้อแลกเปลี่ยนกลุ่ม input ไม่ซ้ำ](./figures/03_novel_tradeoff.png)

## ควรทำอะไรต่อ

1. คงเกณฑ์และโมเดลเดิมไว้ก่อน ผลนี้ยังไม่ใช่เหตุผลให้ยกจุดตัดหรือเลือก weighted อัตโนมัติ
2. ออกแบบการเลือกจุดตัดจากหลายอุปกรณ์ภายใน train โดยทุกอุปกรณ์ calibration ต้องไม่อยู่ใน fit ของโมเดลนั้น และกันอีกอุปกรณ์ไว้ตรวจจริง ต้องระวังว่าการกันอุปกรณ์เพิ่มจะลดความหลากหลายของชุดฝึก
3. ตรึงเกณฑ์ก่อนทดลอง: FPR รายอุปกรณ์/ราย block, Recall รายคลาสและ unmatched TCP/UDP พร้อม support และแยก Binary/RF11 ไม่ยอมให้ค่าเฉลี่ยที่ดีชดเชยการตรวจพลาดกลุ่มเล็ก
4. หากหลายอุปกรณ์ยังต้องใช้จุดตัดสูงจน TCP/UDP หาย ควรทดลองปรับคะแนน/วิธีฝึกให้แยก benign กับกลุ่มนี้ดีขึ้น แทนการปรับจุดตัดเพียงอย่างเดียว

## ขอบเขตและหลักฐาน

นี่คือการวินิจฉัยหลังเห็นผลรุ่น4แล้ว ใช้เฉพาะคะแนนที่บันทึกไว้ของ inner models ซึ่ง fit3 อุปกรณ์ จึงไม่ใช่ FPR ของโมเดลเต็มที่ fit5 และไม่ยืนยันว่าปัญหาเกิดจากจุดตัดเพียงปัจจัยเดียว คะแนนอาจเปลี่ยนเพราะความต่างอุปกรณ์และความหลากหลายของ train ที่ลดลงด้วย ค่าตั้ง RF เดิมเคยเลือกจาก VM และมี seedเดียว จึงไม่อ้างผลยืนยันอิสระหรือความครอบคลุมทุกอุปกรณ์ใหม่

Oracle ใช้ benign ปลายทางซ้ำ ไม่ใช้ attack labels เลือกจุดตัด และไม่เลือก family ใหม่จากผลนี้ การจำแนกชื่อ RF11 ไม่ได้ถูกแก้ไข; AUC/Recall ในงานนี้เป็นคะแนนตรวจโจมตี แยกจากคะแนนจำแนกชื่อ

**ไม่มีการฝึกหรือทำนายใหม่ ไม่แก้ dataset, โมเดล, AE หรือ threshold เดิม และไม่ประเมิน outer test เพิ่ม** ผลตรวจรับอยู่ integrity.json; ตารางครบอยู่ pair_summary.csv และ class_tradeoffs.csv; สูตรและขอบเขตอยู่ [protocol](../../THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(text,encoding='utf-8')
    print(json.dumps(dict(status='report_written',groups=totals)),flush=True)


if __name__=='__main__':main()
