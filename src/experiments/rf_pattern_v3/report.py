"""Report fixed-model alternatives and the validation-only selected model separately."""
from collections import defaultdict,Counter
import json
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from measurements_v1.metrics import from_counts
from measurements_4_6_v1.uncertainty import intervals
from .common import OUT,JOBS,key,verify,check,models_frozen
from .evaluate import VARIANTS


def aggregate(rows):
    n=np.array([sum(r['per_class'][c]['support'] for r in rows) for c in CLASSES]);a=np.array([sum(r['per_class'][c]['alerts'] for r in rows) for c in CLASSES]);return from_counts(n,a)


def main():
    lock=verify();models_frozen(lock)
    if read_json(OUT/'numeric_completion.json')['status']!='complete':raise ValueError('Numerical experiment not complete')
    raw=[];sensitive=[];gates=[];selections=[];weights=[];classmetrics=[]
    for j in JOBS:
        folder=OUT/'evaluation'/key(j);check(folder,lock);raw.extend(read_json(folder/'metrics.json'));sensitive.extend(read_json(folder/'sensitivity.json'));classmetrics.extend(read_json(folder/'type_metrics.json'))
        for variant,g in read_json(folder/'gates.json').items():gates.append(dict(j,variant=variant,passed_both=g['passed'],arms=g['arms']))
        for arm,s in read_json(OUT/'models'/key(j)/'model_selection.json').items():selections.append(dict(j,arm=arm,**s))
        weights.extend(dict(j,**s) for s in read_json(OUT/'models'/key(j)/'weights_summary.json'))
    groups=defaultdict(list)
    for r in raw:
        if r['policy']=='C4_device_block_max':groups[(r['scope'],r['variant'],r['arm'],r['fold_id'],r['seed'],r['device'])].append(r)
    contexts=[];novel=[]
    for k,rows in groups.items():
        ctx=dict(zip(('scope','variant','arm','fold_id','seed','device'),k));contexts.append(dict(ctx,**aggregate(rows)))
        for subgroup in ('matched','unmatched'):novel.append(dict(ctx,subgroup=subgroup,**aggregate([r['subgroups'][subgroup] for r in rows])))
    summaries=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for arm in ('binary','multiclass'):
            for variant in VARIANTS:
                rows=[r for r in contexts if (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)];devices=sorted({r['device'] for r in rows});pooled=aggregate(rows)
                mean=lambda field:float(np.mean([np.mean([r[field] for r in rows if r['device']==d]) for d in devices]))
                cases=[r for r in raw if r['policy']=='C4_device_block_max' and (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)]
                gs=[g for g in gates if g['variant']==variant]
                summaries.append(dict(scope=scope,arm=arm,variant=variant,devices=len(devices),contexts=len(rows),TP=pooled['TP'],FP=pooled['FP'],TN=pooled['TN'],FN=pooled['FN'],
                    mean_device_FPR=mean('fpr'),mean_device_macro_recall=mean('macro_attack_recall'),worst_block_FPR=max(r['fpr'] for r in cases),original_gate_passed_both=sum(g['passed_both'] for g in gs),original_gate_passed_arm=sum(next(a for a in g['arms'] if a['arm']==arm)['passed'] for g in gs)))
    novel_summary=[]
    for scope in sorted({r['scope'] for r in novel}):
        for arm in ('binary','multiclass'):
            for variant in VARIANTS:
                for subgroup in ('matched','unmatched'):
                    rows=[r for r in novel if (r['scope'],r['arm'],r['variant'],r['subgroup'])==(scope,arm,variant,subgroup)];devices=sorted({r['device'] for r in rows})
                    for cls in CLASSES:
                        rates=[]
                        for d in devices:
                            records=[r for r in rows if r['device']==d];n=sum(r['per_class'][cls]['support'] for r in records);a=sum(r['per_class'][cls]['alerts'] for r in records)
                            if n:rates.append(a/n)
                        novel_summary.append(dict(scope=scope,arm=arm,variant=variant,subgroup=subgroup,class_id=cls,support=sum(r['per_class'][cls]['support'] for r in rows),alerts=sum(r['per_class'][cls]['alerts'] for r in rows),devices_with_support=len(rates),equal_device_recall=float(np.mean(rates)) if rates else None))
    # Additional preregistered guard on the same job/device and unchanged group support.
    subgroup_guards=[]
    for j in JOBS:
        for arm in ('binary','multiclass'):
            baseline={r['device']:r for r in novel if r['scope']=='conditional_held_block' and r['variant']=='baseline' and r['subgroup']=='unmatched' and r['arm']==arm and r['fold_id']==j['fold_id'] and r['seed']==j['seed']}
            for variant in VARIANTS:
                candidate={r['device']:r for r in novel if r['scope']=='conditional_held_block' and r['variant']==variant and r['subgroup']=='unmatched' and r['arm']==arm and r['fold_id']==j['fold_id'] and r['seed']==j['seed']};pairs=[];target_changes=[]
                for d,b in baseline.items():
                    for c in CLASSES[1:]:
                        bp,cp=b['per_class'][c],candidate[d]['per_class'][c]
                        if bp['support']!=cp['support']:raise ValueError('Novel support changed between models')
                        if bp['support']>=20:
                            drop=bp['alert_rate']-cp['alert_rate'];pairs.append(dict(device=d,class_id=c,support=bp['support'],baseline_recall=bp['alert_rate'],candidate_recall=cp['alert_rate'],recall_drop=drop))
                            if c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'):target_changes.append(-drop)
                worst=max((p['recall_drop'] for p in pairs),default=None);gate=next(next(a for a in g['arms'] if a['arm']==arm)['passed'] for g in gates if g['variant']==variant and g['fold_id']==j['fold_id'] and g['seed']==j['seed']);target_gain=float(np.mean(target_changes)) if target_changes else None
                subgroup_guards.append(dict(j,arm=arm,variant=variant,supported_device_class_pairs=len(pairs),maximum_supported_novel_recall_drop=worst,subgroup_guard_passed=worst is not None and worst<=.01,targeted_novel_mean_recall_gain=target_gain,
                    original_engineering_gate_passed=gate,exploratory_success=bool(gate and worst is not None and worst<=.01 and target_gain is not None and target_gain>1e-12),pairs=pairs))
    paired=[]
    for scope in sorted({r['scope'] for r in contexts}):
        for arm in ('binary','multiclass'):
            for variant in ('weighted','validation_guard_selected'):
                baseline={(r['fold_id'],r['seed'],r['device']):r for r in contexts if (r['scope'],r['arm'],r['variant'])==(scope,arm,'baseline')};candidate={(r['fold_id'],r['seed'],r['device']):r for r in contexts if (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)}
                for field in ('fpr','macro_attack_recall'):
                    keys=sorted(baseline);v=[candidate[k][field]-baseline[k][field] for k in keys];result,_=intervals(v,[k[2] for k in keys],[k[0] for k in keys],[k[1] for k in keys]);paired.append(dict(scope=scope,arm=arm,variant=variant,metric=field,contrast='minus_baseline',**result))
    sens=[]
    for scope in sorted({r['scope'] for r in sensitive}):
        for arm in ('binary','multiclass'):
            for variant in VARIANTS:
                rows=[r for r in sensitive if (r['scope'],r['arm'],r['variant'])==(scope,arm,variant)];sens.append(dict(scope=scope,arm=arm,variant=variant,maximum_FPR_change=max(abs(r['FPR_change']) for r in rows),maximum_class_change=max(r['maximum_class_change'] for r in rows)))
    typetable=[]
    for scope in sorted({r['scope'] for r in classmetrics}):
        for variant in VARIANTS:
            values=[r for r in classmetrics if r['scope']==scope and r['variant']==variant];devices=sorted({r['device'] for r in values})
            for kind in ('argmax','gated'):
                typetable.append(dict(scope=scope,variant=variant,kind=kind,equal_device_mean_macro_F1=float(np.mean([np.mean([r[kind]['macro_f1'] for r in values if r['device']==d]) for d in devices]))))
    for name,rows in [('policy_summary',summaries),('context_metrics',contexts),('novel_input_summary',novel_summary),('subgroup_guards',subgroup_guards),('paired_intervals',paired),('sensitivity_summary',sens),('RF11_type_summary',typetable)]:
        write_json(OUT/(name+'.json'),rows)
        if name not in ('context_metrics','subgroup_guards'):write_csv(OUT/(name+'.csv'),rows)
    write_json(OUT/'validation_model_selections.json',selections);write_json(OUT/'training_weight_summary.json',weights)
    selection_counts={a:dict(Counter(s['decision']['selected_variant'] for s in selections if s['arm']==a)) for a in ('binary','multiclass')};held=[r for r in summaries if r['scope']=='conditional_held_block'];baseline_gate=next(r['original_gate_passed_both'] for r in held if r['variant']=='baseline');chosen_gate=next(r['original_gate_passed_both'] for r in held if r['variant']=='validation_guard_selected')
    findings=dict(status='complete',jobs=9,folds=[1,4,5],seeds=[42,43,44],new_models_trained=18,selection_counts=selection_counts,baseline_original_gate_passed_both=baseline_gate,selected_original_gate_passed_both=chosen_gate,
        held_results=held,subgroup_guard_passes={a:sum(r['subgroup_guard_passed'] for r in subgroup_guards if r['arm']==a and r['variant']=='validation_guard_selected') for a in ('binary','multiclass')},
        exploratory_successes={a:sum(r['exploratory_success'] for r in subgroup_guards if r['arm']==a and r['variant']=='validation_guard_selected') for a in ('binary','multiclass')},
        training_rows=sum(read_json(OUT/'models'/key(j)/'training_identity.json')['rows'] for j in JOBS),test_inference=False,dataset_modified=False,original_models_replaced=False,AE_modified=False)
    failed_pairs=[]
    for r in subgroup_guards:
        if r['variant']=='validation_guard_selected' and not r['subgroup_guard_passed']:
            failed_pairs.extend({k:r[k] for k in ('fold_id','seed','arm')}|p for p in r['pairs'] if p['recall_drop']>.01)
    rf11_by_job=[]
    for j in JOBS:
        values=[r for r in contexts if r['scope']=='conditional_held_block' and r['arm']=='multiclass' and r['fold_id']==j['fold_id'] and r['seed']==j['seed']]
        selection=next(s for s in selections if s['arm']=='multiclass' and s['fold_id']==j['fold_id'] and s['seed']==j['seed'])
        rf11_by_job.append(dict(j,selected_variant=selection['decision']['selected_variant'],VM_type_macro_F1_drop=selection['decision']['type_macro_f1_drop'],held_FN={v:sum(r['FN'] for r in values if r['variant']==v) for v in VARIANTS}))
    write_json(OUT/'failure_diagnostics.json',dict(failed_selected_novel_device_class_pairs=failed_pairs,RF11_job_FN_comparison=rf11_by_job))
    findings['failed_selected_novel_pairs']=failed_pairs
    findings['conclusion']='Binary weighting promising on the nine diagnostic jobs, but subgroup/worst-FPR stability still incomplete; RF11 validation-selected variant not acceptable as a replacement'
    write_json(OUT/'findings.json',findings)
    pct=lambda x:f'{x*100:.4f}%' if x is not None else 'N/A';names={'baseline':'เดิม','weighted':'ฝึกถ่วงน้ำหนัก','validation_guard_selected':'เลือกบน validation'};arms={'binary':'RF binary','multiclass':'RF11'}
    table='\n'.join(f"| {arms[r['arm']]} / {names[r['variant']]} | {pct(r['mean_device_FPR'])} | {pct(r['worst_block_FPR'])} | {pct(r['mean_device_macro_recall'])} | {r['FP']:,} | {r['FN']:,} |" for r in held)
    nt='\n'.join(f"| {arms[a]} / {c} | "+' | '.join(f"{next(r['equal_device_recall'] for r in novel_summary if r['scope']=='conditional_held_block' and r['arm']==a and r['subgroup']=='unmatched' and r['class_id']==c and r['variant']==v)*100:.2f}%" for v in VARIANTS)+f" | {next(r['support'] for r in novel_summary if r['scope']=='conditional_held_block' and r['arm']==a and r['subgroup']=='unmatched' and r['class_id']==c and r['variant']=='baseline'):,} |" for a in ('binary','multiclass') for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'))
    selection_text='\n'.join(f"- {arms[a]} เลือก weighted {selection_counts[a].get('weighted',0)}/9 งาน; subgroup guard ผ่าน {findings['subgroup_guard_passes'][a]}/9; exploratory success ตามทุกเงื่อนไข {findings['exploratory_successes'][a]}/9" for a in ('binary','multiclass'))
    summary=f'''# ผลทดลองข้อ 2: RF pattern weighting รุ่น3

ฝึก RF ใหม่18โมเดล ครบ9งาน (folds01,04,05 × seeds42–44) ใช้ actual training rows เดิม รวม {findings['training_rows']:,} evaluation instances; ไม่ลบ/แก้ dataset หรือ labels/features โมเดลเดิมและ AE ไม่เปลี่ยน ไม่ประเมิน test

**Binary ได้ผลดีขึ้นชัดด้านลดการตรวจพลาด แต่ยังไม่ผ่านความเสถียรทุกงาน ส่วน RF11 ที่เลือกบน validation ยังแย่ลงบน held จึงยังไม่ใช้รุ่นนี้แทน baseline**

## สิ่งที่เปลี่ยน

ปรับ sample weights ให้ pattern ที่พบไม่บ่อยใน actual train มีอิทธิพลเพิ่ม โดยนับความซ้ำภายใน device/class เท่านั้น น้ำหนักอยู่0.25–4และเฉลี่ย1ในแต่ละ source file โครงสร้าง/parameters RF ใช้ของ selected baseline เดิม ไม่ขยาย gridหรือเลือกจาก threshold devices

เลือก V0/V1 บน validation-model พร้อมคุ้มครอง overall/class/unmatched Recall และ RF11 Macro F1 จากนั้นตรึงทุกโมเดลก่อน calibration ใช้วิธี C4 เดิมทั้งรุ่นเก่าและใหม่ (ค่าจุดตัดคำนวณแยกตามคะแนนแต่ละโมเดล) จึงไม่ปะปนกับ threshold-transfer-v2

## ผลบน held blocks ของ9งานนี้

| แขน / วิธี | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall การตรวจโจมตี | FP | FN |
|---|---:|---:|---:|---:|---:|
{table}

ผ่าน original engineering gate ทั้งสองแขนพร้อมกัน: **baseline {baseline_gate}/9 → validation-selected {chosen_gate}/9** ต้องเทียบกับ9งานชุดเดียวกัน ไม่เทียบจำนวนนี้ตรง ๆ กับ10/27หรือ18/27รุ่นก่อน

{selection_text}

subgroup guard รุ่นนี้แยกจาก original gate: supported unmatched class>=20 ต้อง Recall ไม่เสียเกิน1ppทุกdevice/class; exploratory success ยังต้องผ่าน engineering gate และ targeted unmatched Recall เพิ่มด้วย การ fallback baseline ไม่ถือว่าโมเดลใหม่ชนะ

## กลุ่ม features ไม่ซ้ำ actual RF train

| แขน / คลาส | เดิม | Weighted ที่ฝึกใหม่ | เลือกบน validation | จำนวนครั้งประเมิน |
|---|---:|---:|---:|---:|
{nt}

ตัวเลขเป็น equal-device Recall สำหรับตรวจว่าเป็นโจมตี ไม่ใช่ทายชื่อชนิดถูก กลุ่มไม่ซ้ำมีขนาดเล็กกว่ากลุ่มซ้ำมาก ดู support ใน novel_input_summary.csv และ subgroup_guards.json แถวเดิมอาจถูกประเมินซ้ำข้ามseeds/folds

## สิ่งที่ได้เรียนรู้และข้อเสนอถัดไป

- **Binary เป็น candidate ที่ควรเก็บพัฒนาต่อ:** รุ่นที่เลือกบน validation ลด FN 32,327→2,921 ครั้ง พร้อม FPR เฉลี่ย0.4102→0.3719% และ unmatched UDPplain Recall98.29→99.99% แต่ worst-block FPRยัง3.1242% เกินเกณฑ์2% และมี3/9งานไม่ผ่าน novel subgroup guard ตัวอย่าง TCP ของกลุ่ม support79–88แถวเสีย1–4การตรวจพบ ไม่ผ่อนเกณฑ์หลังเห็นผล
- **RF11 ยังไม่ควรแทน baseline:** รุ่นที่เลือกบน validation มี FN88,325→124,416 และ unmatched UDPplain Recall97.11→95.53% แม้ TCP/UDPเฉลี่ยเพิ่ม จึงไม่ได้ดีขึ้นทุกคลาส
- **การเลือกจาก validation-model อุปกรณ์เดียวมีข้อจำกัด:** fold04/seed44 ผ่าน guardsบนVM แต่บน Provision737 held กลุ่ม UDPplainไม่ซ้ำtrain support56,681ครั้ง Recall93.47→46.86% ขณะที่ weightedของseed42/43ช่วยheld detection แต่ถูกปฏิเสธจากVMเพราะtype Macro F1เสีย3.90/8.16pp (seed43ยังเสียnovel classRecallด้วย) จึงไม่เปลี่ยนไปเลือกweightedทุกงานย้อนหลังจากผลheld
- **ขั้นถัดไปที่แนะนำ:** คงbinary weightedเป็นcandidate แล้ววิเคราะห์/แก้กรณีTCPguardไม่ผ่านและnormalFPRสูงก่อนขยาย27งาน สำหรับRF11ให้ทดลองวิธีเลือกโมเดลที่ตรวจการถ่ายโอนข้ามอุปกรณ์ในinner splitsของtrain โดยคงvalidation/threshold/testแยกเดิม เพื่อไม่พึ่งVMอุปกรณ์เดียว ยังไม่เพิ่มAEหรือปรับหลายปัจจัยพร้อมกัน รอบนี้ยังไม่ได้เริ่มขั้นถัดไป

ด้านscore ties: binaryมีmaximum classRecall jumpลด43.81→0.65pp แต่maximum FPR jumpเพิ่ม0.891→1.299pp; RF11ที่เลือกมีclassRecall jump8.36→22.00pp จึงยังสรุปว่าเสถียรขึ้นทุกด้านไม่ได้

## ข้อจำกัด

นี่เป็น diagnostic experiment9งานที่เลือกจากปัญหาเดิม ไม่ใช่ผลครบ27งานหรือ independent final test validation-model เคยใช้เลือก baseline มาก่อน มี shared training/recordings และ HH_jit provenance ยังไม่ยืนยัน เก็บ paired grouped uncertaintyและclassification F1แยก ไม่อ้าง population coverage

[รายงานละเอียดและกราฟ](./EXPERIMENT_REPORT_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(summary,encoding='utf-8')
    detail=f'''# RF pattern weighting v3 — รายงานการทดลอง

[Protocol ที่ตรึงก่อนfit](../../RF_PATTERN_V3_PROTOCOL_TH.md) และ experiment_lock.json ระบุ9งาน,18fits,น้ำหนัก/guards/เกณฑ์ก่อนรัน เปรียบเทียบ V0 selected baseline เดิม, V1 clone RFที่เปลี่ยนเฉพาะ sample weights และ validation_guard_selectedที่เลือกก่อน calibration

## ผล held

| แขน / วิธี | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall การตรวจโจมตี | FP | FN |
|---|---:|---:|---:|---:|---:|
{table}

![Held FPR and Recall](./figures/01_held_results.png)

## รูปแบบที่ไม่ซ้ำ actual train

| แขน / คลาส | เดิม | Weighted ที่ฝึกใหม่ | เลือกบน validation | จำนวนครั้งประเมิน |
|---|---:|---:|---:|---:|
{nt}

![Unmatched patterns](./figures/02_unmatched.png)

เกณฑ์subgroup guardใช้supported>=20ต่อjob/device/classหลังรวมheld5blocks และloss<=1ppเทียบV0 ค่าเฉลี่ยในตารางรวมsupportที่มีจริงและแสดงsupportในCSV ไม่ตีความN/Aเป็น0 การใช้weightsไม่ได้ลบแถวหรือพิสูจน์ว่าoverlapเป็นข้อมูลรั่วไหล

## การเลือกบน validation

{selection_text}

![Validation decisions and guards](./figures/03_selection_guards.png)

เลือกmodelบนvalidation_modelเท่านั้น ด้วยprovisionalcutoffสูตรเดิมที่งบ1%เพื่อเปรียบเทียบcandidateทิ้งcutoffนั้นก่อนfinalcalibration guardsคุ้มครองloss overallMacroRecall0.1pp,ทุกclass1pp,ทุกsupportedunmatchedclass1pp และRF11closedsetMacroF1 1pp objectiveคือworsttargetunmatchedRecallแล้วnovelMacroRecall ต้องเพิ่มจริงจึงเลือกweighted รายละเอียด model_selection.json ของแต่ละงาน

## ข้อสรุปหลังเห็นผล

Binary validation-selected ลดFN32,327→2,921และFP2,964→2,712 แต่worstFPRยัง3.1242% และnovelguardไม่ผ่าน3งาน: Ecobee TCP seed43 fold01 support88 (เสีย2แถว), SimpleHome1002 TCP seed42 fold04 support79 (เสีย1แถว), Provision838 TCP seed44 fold05 support79 (เสีย4แถว) เป็นกลุ่มเล็กแต่ไม่ย้อนผ่อนguard

RF11 validation-selected FNเพิ่ม88,325→124,416ผลเสียหลักคือfold04seed44: baselineFN7,405 / weighted43,609 ซึ่งถูกเลือกจากVM ขณะที่seed42 baseline33,419 / weighted8,349และseed43 baseline47,065 / weighted3,471ถูกfallbackbaselineจากVMguards จึงเกิดกรณีเลือกแล้วแย่กว่าค่าเฉลี่ยของfixedweighted การเห็นheldนี้ไม่ใช่เหตุผลให้เลือกweightedย้อนหลัง

Seed44 Provision737 UDPplainunmatchedมีsupport56,681ทั้งสองโมเดล Recall93.4669→46.8570% C4 cutoffbaselineอยู่0.866667ส่วนweighted0.900000–0.903333ตามheldblock คะแนนและcutoffเปลี่ยนร่วมกันในโมเดลใหม่ จึงไม่สรุปว่าเกิดจากthresholdอย่างเดียว เป็นหลักฐานว่าการฝึก/เลือก/ถ่ายโอนคะแนนยังไม่เสถียร ดู failure_diagnostics.json และ per-job metrics/thresholds

RF11held argmax MacroF1เฉลี่ยbaseline95.2278% / weighted94.8168% / validation-selected95.2261% ส่วนgated94.9169/94.6789/94.7626% ตามลำดับ ต้องแยกจากdetectionRecallเสมอ

BinarymaximumclassRecalljumpจากone-score-group probesลด43.807→0.653ppแต่FPRjump0.891→1.299pp ส่วนRF11selectedclassjump8.363→22.001pp นโยบายฝึกนี้จึงช่วยบางด้านแต่ไม่แก้worstcaseทุกมิติ

ข้อเสนอคือเก็บbinaryweightedเป็นcandidateโดยยังไม่แทนbaseline และแก้failurecases/normalFPRก่อนขยาย27 ส่วนRF11ต้องพัฒนาการเลือกจากหลายtrain-device innerholdoutsเพื่อประเมินtransferพร้อมกันกับVMguard ไม่ใช้thresholdheldlabelsย้อนกลับไปfitหรือเลือกmodel และยังไม่ปรับAEในรอบนี้

## กลไกน้ำหนักและการกันข้อมูล

คำนวณmultiplicityในactual rf_trainภายในfileเท่านั้นและตรวจtrainingidentityตรงbaseline; weights=clip(lambda*m^-0.5,.25,4) เลือกlambdaให้source mean1 ทุกแถวคงอยู่ ใช้weightsเดียวกันสำหรับbinary/RF11 sklearn1.8.0คูณsample_weightกับbalanced_subsample class weights ไม่เปลี่ยนbootstraprowdrawให้เป็นuniformpattern ดู [API รุ่น1.8](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.RandomForestClassifier.html) และhashของimplementationที่ตรึงในlock ไม่อ้างว่ากลไกนี้จะช่วยnewrecordingsแน่นอน

Stagedcacheอ่านเฉพาะtrain/VMrequestsก่อนfit และเปิดthresholdroleหลังall_models_frozen9งานเท่านั้น guardทุกjob/roleแม้sourceเดียวกันเคยเป็นบทบาทอื่นในอีกfold ไม่อ่านtestของjobนั้น featurevalue/index/schema/rawSHA/float32fingerprintsต้องตรงเดิม ไม่มีmetadataเป็นfeatures

## Calibration, sensitivity และ classification

ใช้C4 exact benign-only group cutoffสูตรเดิมทั้งสองโมเดล งบ1%และheldgap1000/ขั้นต่ำ1000; C1single-deviceเป็นcontrolสำหรับengineeringgateเดิม Originalgateและadditionalnovelguardรายงานแยก ไม่ปรับpass/failรุ่นก่อน modelใหม่เปลี่ยนสเกลคะแนนได้จึงไม่ใช้ตัวเลขcutoffเก่าแทนcutoffที่calibrateจากmodelนั้น

![Threshold sensitivity](./figures/04_sensitivity.png)

RF11type_metrics.json มีclosedsetargmax/gatedconfusionsและMacroF1แยกจากattackdetection ตารางnovelRecallไม่ได้หมายถึงทายชื่อattackถูก ดู RF11_type_summary.csv paired_intervals.jsonใช้crosseddevice/fold/seedweighting10,000ครั้งตามวิธีข้อ6 เป็นexploratoryconditionalintervalsไม่ใช่populationCI

## การตรวจรับและข้อจำกัด

Unit tests10ผ่าน การตรวจคืนmodel serializationและweights/train identityทำก่อนfreezeทุกjob baselinecalibrationcutoffs/metrics/gatesต้องตรงเดิม independentrecounts/oldfileSHAอยู่integrity.json ภาพตรวจด้วยตาก่อนส่ง

ข้อค้นพบนี้ยังไม่ใช่การทดสอบอิสระ ทั้งสามfoldเลือกจากปัญหาที่เห็นแล้ว มีเพียง3seedsและอุปกรณ์validationบางรุ่น ไม่ขยายครบ27โดยอัตโนมัติ ไม่ปรับAE ไม่deployหรือแทนbaseline ต้องรายงานweightedที่ไม่ถูกเลือกด้วยเพื่อเห็นว่าการฝึกเปลี่ยนผลอย่างไร
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detail,encoding='utf-8');print(json.dumps(dict(status='reports_written',selection_counts=selection_counts,baseline_gate=baseline_gate,selected_gate=chosen_gate)),flush=True)


if __name__=='__main__':main()
