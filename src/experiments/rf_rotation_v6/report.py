import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import verify_record
from .common import OUT,verify
from .methods import TARGETS,metrics_summary

ARMS={'binary':'Binary','multiclass':'RF11'}
SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Samsung_SNH_1011_N_Webcam':'Samsung','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}
GUARDS={'device_FPR':'FPR อุปกรณ์เกิน1.2%','block_FPR':'FPR ช่วงเกิน2%','macro_recall':'Macro Recall เสียเกิน0.1pp','class_recall':'Recall บางคลาสเสียเกิน1pp','actual_unmatched_recall':'Actual-unmatched Recall เสียเกิน1pp','common_unmatched_recall':'Common-unmatched Recall เสียเกิน1pp','type_F1':'Type F1 เสียเกิน1pp','target_coverage':'จำนวนอุปกรณ์/supportไม่พอ','useful':'ตรวจโจมตีไม่ได้'}


def mean_device(rows,field):
    ds=sorted({r['evaluation_device'] for r in rows});return float(np.mean([np.mean([r[field] for r in rows if r['evaluation_device']==d]) for d in ds]))


def main():
    verify();frozen=verify_record(read_json(OUT/'all_decisions_frozen.json'));records=read_json(OUT/'route_metrics.json');decisions=read_json(OUT/'decisions.json');flat=[];classes=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','arm','family','calibration_device','evaluation_device','legacy_v4_direction','threshold')};m=r['metrics']
        flat.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(b['FPR'] for b in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],macro_recall=m['overall']['macro_attack_recall'],present_type_F1=m['types']['present_class_macro_f1'] if m['types'] is not None else None))
        for subgroup in ('overall','unmatched','common_unmatched'):
            for c in CLASSES:
                p=m[subgroup]['per_class'][c];classes.append(dict(meta,subgroup=subgroup,class_id=c,support=p['support'],alerts=p['alerts'],recall=p['alert_rate']))
    for name,rows in [('route_summary',flat),('class_metrics',classes)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    aggregate=[];novel=[];sensitivity=[]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            for scope in ('legacy_five_directions','all_twenty_directions'):
                rs=[r for r in records if (r['arm'],r['family'])==(arm,family) and (scope=='all_twenty_directions' or r['legacy_v4_direction'])];fs=[r for r in flat if (r['arm'],r['family'])==(arm,family) and (scope=='all_twenty_directions' or r['legacy_v4_direction'])];s=metrics_summary(rs)
                aggregate.append(dict(arm=arm,family=family,scope=scope,route_contexts=len(rs),mean_device_FPR=mean_device(fs,'FPR'),**s,device_FPR_failures=sum(r['FPR']>.012 for r in fs),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in fs)))
                for cls in TARGETS:
                    cs=[r for r in classes if (r['arm'],r['family'],r['subgroup'],r['class_id'])==(arm,family,'common_unmatched',cls) and (scope=='all_twenty_directions' or r['legacy_v4_direction'])];eligible=[r for r in cs if r['support']>=20]
                    supports={d:{r['support'] for r in cs if r['evaluation_device']==d} for d in {r['evaluation_device'] for r in cs}}
                    assert all(len(v)==1 for v in supports.values())
                    novel.append(dict(arm=arm,family=family,scope=scope,class_id=cls,support_repeated_routes=sum(r['support'] for r in cs),source_row_identities_no_rotation_repeat=sum(next(iter(v)) for v in supports.values()),eligible_unique_held_devices=len({r['evaluation_device'] for r in eligible}),
                        mean_device_recall=mean_device(eligible,'recall') if eligible else None,worst_route_recall=min((r['recall'] for r in eligible),default=None)))
            for held in sorted({r['evaluation_device'] for r in flat}):
                rs=[r for r in flat if (r['arm'],r['family'],r['evaluation_device'])==(arm,family,held)];worst=max(rs,key=lambda r:r['FPR']);best=min(rs,key=lambda r:r['FPR']);r=dict(arm=arm,family=family,evaluation_device=held,min_FPR=best['FPR'],max_FPR=worst['FPR'],best_calibration=best['calibration_device'],worst_calibration=worst['calibration_device'])
                for cls in TARGETS:
                    cr=[r for r in classes if (r['arm'],r['family'],r['evaluation_device'],r['subgroup'],r['class_id'])==(arm,family,held,'common_unmatched',cls)];assert len(cr)==4 and len({r['support'] for r in cr})==1
                    r[cls+'_support']=cr[0]['support'];r[cls+'_min_recall']=min(q['recall'] for q in cr) if cr[0]['support'] else None;r[cls+'_max_recall']=max(q['recall'] for q in cr) if cr[0]['support'] else None;r[cls+'_mean_recall']=float(np.mean([q['recall'] for q in cr])) if cr[0]['support'] else None
                sensitivity.append(r)
    for name,rows in [('aggregate_summary',aggregate),('common_recall_summary',novel),('rotation_sensitivity',sensitivity)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    findings=dict(step1_core_pilot_complete=True,topic_resolved=False,pilot_jobs=1,fold='fold_04',seed=44,unique_fitsets=10,new_models=20,reused_models=20,score_bundles=80,new_full_predictions=60,reused_full_predictions=20,
        held_devices=5,calibration_choices_per_held=4,directions=20,route_evaluations=80,selected_families={a:d['selected_family'] for a,d in decisions.items()},
        quality_candidates_eligible={a:[f for f,c in d['candidates'].items() if c['eligible']] for a,d in decisions.items()},conditional_historical_VM_configurations=True,old_models_replaced=False,dataset_modified=False,AE_modified=False,outer_test=False)
    write_json(OUT/'findings.json',findings)
    full=[r for r in aggregate if r['scope']=='all_twenty_directions'];table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['mean_device_FPR']*100:.2f}% | {r['maximum_device_FPR']*100:.2f}% | {r['maximum_block_FPR']*100:.2f}% | {r['device_FPR_failures']}/20 | {r['FN']:,} |" for r in full)
    selection='\n'.join(f"| {ARMS[a]} / {f} | {'ผ่าน' if c['eligible'] else 'ไม่ผ่าน'} | {', '.join(GUARDS[g] for g,v in c['guards'].items() if not v) or 'ผ่านทุกข้อ'} |" for a,d in decisions.items() for f,c in d['candidates'].items())
    novel_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} / {r['class_id']} | {r['source_row_identities_no_rotation_repeat']:,} | {r['eligible_unique_held_devices']} | {r['mean_device_recall']*100:.2f}% | {r['worst_route_recall']*100:.2f}% |" for r in novel if r['scope']=='all_twenty_directions' and r['mean_device_recall'] is not None)
    sensitivity_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {SHORT[r['evaluation_device']]} | {r['min_FPR']*100:.2f}%–{r['max_FPR']*100:.2f}% | {SHORT[r['worst_calibration']]} |" for r in sensitivity)
    no_candidate=all(d['selected_family'] is None for d in decisions.values())
    outcome=('ยังไม่มีcandidateผ่านทั้งBinaryและRF11 จึงยังไม่แทนโมเดลเดิมหรือขยายหลายseeds' if no_candidate else 'มีeligible reference/candidateในบางแขน แต่1foldยังไม่รับรองความเสถียรหลายfolds/seedsหรือdeployment')
    detailed=f'''# ขั้น1: เลือกโมเดลโดยรักษาfit3และหมุนcalibration — รุ่น6

**ขั้น1พัฒนาและทดลองนำร่องเสร็จแล้ว** โครงสร้าง/ผลตรวจซ้ำดูintegrity.json ส่วนคุณภาพโมเดล: {outcome}

## แบบทดลองที่เปลี่ยน

นำร่องfold04/seed44เพียง1งานซึ่งเลือกจากกรณีปัญหาที่ทราบแล้ว เพื่อstress-testแบบการเลือก ไม่ใช่ตัวแทน9อุปกรณ์ ภายในoriginaltrain5 กันheld1ตัวคงไว้ หมุนอีก4ตัวเป็นcalibrationทีละตัว เหลือfit3ตลอด รวม20directionsต่อfamily/arm=80routeevaluations

Fit3เปลี่ยนสมาชิกตามcalchoice จึงมีทั้งtrainingcompositionและcalibrationdeviceเปลี่ยนพร้อมกัน ไม่เรียกผลrangeว่าเป็นเหตุจากcutoffอย่างเดียว จำนวนfitdevicesคง3แต่จำนวนแถวและcoverageแต่ละdeviceต่างกัน โมเดลแต่ละตัวเลือกcutoffจากbenignของcalibrationdeviceด้วยตัวเอง ห้ามpoolrawscoresข้ามโมเดล

20directionsมี10unique fitsets ใช้40models โดยreusev4เดิม20และfitใหม่20 คะแนนfull-device80ชุดreuse20และทำนายใหม่60 ไม่fitซ้ำเมื่อสลับบทบาทสองexcludeddevices แต่ยังคำนวณthresholdแยกตามcaldeviceของแต่ละdirection

## คุณภาพครบ20directions

| โมเดล / family | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | FPRblockแย่ที่สุด | directionsที่deviceFPRเกิน1.2% | FNประเมินซ้ำ |
|---|---:|---:|---:|---:|---:|
{table}

FPRเฉลี่ยcalchoicesภายในheldก่อนแล้วเฉลี่ยheld5เท่ากัน จำนวนFN/FPใช้heldrowsเดิมซ้ำ4ครั้งต่อfamily/arm ไม่ใช่เหตุการณ์อิสระ ตัวเลขเป็นinnerfit3 ไม่ใช่ผลโมเดลเต็มfit5/C4

![FPRทุกคู่](./figures/01_transfer_matrix.png)

## เหตุผลที่เลือกหรือไม่เลือกcandidate

เกณฑ์ก่อนรัน: deviceFPR<=1.2%,blockFPR<=2%ทุกdirection,MacroRecall loss<=0.1pp,class/actual-unmatched/common-unmatchedRecall loss<=1ppเทียบbaseline routeเดียวกัน,typeF1loss<=1pp,targetcommoncoverage>=2uniquehelddevicesต่อclass และusefulทุกdirection

| โมเดล / family | Eligible | เงื่อนไขที่ไม่ผ่าน |
|---|---|---|
{selection}

![Selection](./figures/03_selection.png)

Baselineต้องผ่านabsolutegatesด้วย ไม่มีการfallbackbaselineราวกับผ่านคุณภาพ การเลือกในpilotนี้ไม่ใช่การเปลี่ยนproductionmodel/threshold และไม่ปรับguardsเพื่อให้ผลผ่าน

## Common-unmatched: กลุ่มแถวเดียวกันตลอดการหมุน

Commonไม่ตรงunionของactualfitreferencesทั้ง4rotations เท่ากับintersectionของactual-unmatchedทั้ง4 ใช้cohortนี้เปรียบเทียบfamilyและcalchoicesบนheldเดียวกัน ไม่ใช้unionreferenceเป็นtrainingdataของโมเดลใด และไม่ใช้attackrows/labelsเลือกcutoff

| โมเดล / family / class | แถวตามตำแหน่งต้นทางไม่นับซ้ำ4rotations | heldที่support>=20 | Recallเฉลี่ยheld | Recallrouteแย่ที่สุด |
|---|---:|---:|---:|---:|
{novel_table}

จำนวนอุปกรณ์นับuniqueheld ไม่เอา4rotationsเป็น4อุปกรณ์ กลุ่มMiraiที่ไม่มีในEnnio/Samsungเป็นN/A ไม่คิดเป็นRecall0 รายงานactualfit3unmatchedแยกในclass_metrics.csv

![Recall spread](./figures/02_recall_spread.png)

![Support](./figures/04_support.png)

## ความไวต่อคู่fit/calibration

| โมเดล / family | Held | FPRต่ำสุด–สูงสุดจาก4calchoices | Calที่ทำให้FPRสูงสุด |
|---|---|---:|---|
{sensitivity_table}

ทุกคู่source/heldใช้คะแนนจากmodelเดียวกัน แต่เมื่อหมุนcalตัวfit3ก็เปลี่ยน จึงเป็นsensitivityของvalidationrouteทั้งชุด ไม่ใช่การทดลองcalibrationล้วน ข้อมูลนี้ช่วยหาfailurecasesสำหรับปรับการฝึก/คะแนนในขั้น2

## เทียบกับv4อย่างถูกต้อง

Legacy5directions/20evaluationsที่ซ้ำv4ต้องได้threshold,TP/FP/TN/FNและactual-unmatchedperclassตรงเดิมทุกค่า ตรวจในintegrity.json คะแนนcommoncohortเป็นนิยามใหม่ที่คงที่ตลอด4rotations จึงไม่เอาcommonของv6ไปเรียกเป็นunmatchedของv4

aggregate_summary.csvแยกlegacy5กับfull20เพื่อแสดงcoverageที่เพิ่ม ไม่อ้างว่าค่าเฉลี่ยต่างกันคือการปรับmodelดีขึ้น เพราะจำนวนdirections/สมาชิกfitsetsต่างกัน

## ขั้นต่อไป

ขั้น1คือการพัฒนาและตรวจวิธีเลือกที่รักษาfit3 ซึ่งทำครบในpilotนี้แล้ว **หัวข้อความเสถียรยังไม่ปิด** ขั้น2ควรทดลองปรับวิธีฝึก/คะแนนRFแบบจำกัดและตรึงก่อนรัน เช่นregularizationหรือการให้น้ำหนักpattern โดยใช้baseline/115features/actualrowsและguardเดิม เปลี่ยนทีละปัจจัยและประเมินครบทุกdirectionของแบบใหม่นี้ ไม่เลือกเพียงcalibrationที่ได้ผลดี

คงค่าตั้งเดิมไว้เป็นreference และระบุชัดว่าการเลือกค่าตั้งใหม่จะทำเฉพาะinnertrain หากผ่านpilotทั้งFPRและRecallรายกลุ่มจึงขยายfolds/seeds แล้วตรวจข้อมูลอิสระ/featureextractorก่อนใช้งานจริง ในขั้น1นี้ยังไม่เริ่มปรับarchitecture/ค้นhyperparametersใหม่ทั้งหมดหรือรันครบ27งาน

## ขอบเขตและตรวจรับ

RFconfigเดิมเคยเลือกจากVMและผลv4/v5/pairedเคยเห็นแล้ว งานนี้เป็นdevelopmentpilot1foldseed44เท่านั้น ไม่ใช่fresh test ไม่มีCIpopulationจากrowsที่ซ้ำ sourcecalibrationเป็นbenign-only5blocksmin1000budget1%กับ>= ไม่อ่านoutertestfeaturesหรือประเมินtestเพิ่ม

ตรวจ40models/SHA/parameters,actualfitidentity,fit-onlyweights/refs,80scorebundles,commonintersection,400calibrationgroups,legacyv4reproduction,independentmetrics/typeF1/selection และdataset25/89/ผลเก่าคงเดิมในintegrity.json ภาพตรวจด้วยตาก่อนส่ง

Datasetยังครบ9อุปกรณ์ labels/features/AE/โมเดลเต็ม/thresholdเดิมไม่เปลี่ยน [Protocolก่อนfit](../../RF_ROTATION_V6_PROTOCOL_TH.md)
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detailed,encoding='utf-8')
    short=f'''# สรุปขั้น1: วิธีเลือกโมเดลที่รักษาชุดฝึก3อุปกรณ์

**ขั้น1พัฒนาและทดลองนำร่องเสร็จแล้ว** {outcome} หัวข้อความเสถียรยังไม่ปิด

## ทำอะไรไปแล้ว

- กันอุปกรณ์ตรวจออก1ตัว แล้วหมุนอีก4ตัวเป็นตัวเลือกจุดตัดทีละตัว อีก3ตัวใช้ฝึกตลอด
- แต่ละคู่ใช้โมเดลและจุดตัดของตัวเอง ไม่เอาคะแนนต่างโมเดลมารวมเป็นจุดตัดเดียว
- ทดลองครบ20คู่ทิศทางในfold04/seed44 รวม80ผลประเมิน ใช้40โมเดลไม่ซ้ำ โดยนำของเดิม20ตัวมาใช้และฝึกเพิ่ม20ตัว
- ตรวจกลุ่มinputไม่ซ้ำด้วยแถวชุดเดียวกันตลอด4การหมุนของอุปกรณ์ตรวจแต่ละตัว พร้อมรายงานกลุ่มที่ไม่ซ้ำกับชุดฝึกจริงของแต่ละmodelแยกด้วย

## ผลคุณภาพโมเดล

| โมเดล / วิธีฝึก | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | FPRblockแย่ที่สุด | คู่ที่deviceFPRเกิน1.2% | โจมตีที่พลาดซ้ำตามการหมุน |
|---|---:|---:|---:|---:|---:|
{table}

| โมเดล / วิธีฝึก | ผ่านคุณภาพครบหรือไม่ | เงื่อนไขที่ไม่ผ่าน |
|---|---|---|
{selection}

**โครงสร้างการตรวจที่ถูกต้องไม่ได้ทำให้ตัวโมเดลแม่นขึ้นโดยตัวมันเอง** รอบนี้ทำให้เห็นผลจากการหมุนคู่fit/calibrationครบ แทนการเลือกเพียงคู่ที่ดูดี ตัวเลขนี้เป็นโมเดลย่อยfit3 ไม่ใช่โมเดลเต็มfit5 และมีเพียง1foldseed44

## ขั้นต่อไปที่แนะนำ

**เริ่มขั้น2: ทดลองปรับวิธีฝึกหรือคะแนนRFแบบจำกัด โดยใช้แบบหมุนนี้เป็นตัวตรวจ** คงbaseline/115features/แถวฝึกและเกณฑ์FPR/Recallเดิม เปลี่ยนทีละปัจจัย มุ่งทั้งคะแนนbenignข้ามอุปกรณ์และTCP/UDPกลุ่มinputไม่ซ้ำ ก่อนขยายหลายfolds/seeds

การเลือกcalibrationแต่ละตัวทำให้สมาชิกfit3เปลี่ยนด้วย จึงยังไม่อ้างว่าสาเหตุทั้งหมดคือcutoff จำนวนfitdevicesคง3ตลอดเพื่อรักษาตัวเทียบที่เหมาะกว่าfit2 แต่ไม่ใช่ข้อพิสูจน์ว่า3เป็นจำนวนที่ดีที่สุด

Datasetครบ9อุปกรณ์และไม่เปลี่ยน โมเดล/ผลเดิม AE และจุดตัดเดิมคงเดิม ไม่ประเมินoutertestเพิ่ม รอบนี้มีการฝึกโมเดลย่อยใหม่20ตัวและทำนายใหม่60ชุดเฉพาะอุปกรณ์ในoriginaltrain

[รายงานละเอียดพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md) · [protocolก่อนรัน](../../RF_ROTATION_V6_PROTOCOL_TH.md) · ผลตรวจซ้ำในintegrity.json
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(short,encoding='utf-8');print(json.dumps(findings),flush=True)


if __name__=='__main__':main()
