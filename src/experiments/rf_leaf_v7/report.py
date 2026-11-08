import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import verify_record
from fit_device_comparison_v1.methods import auc_sorted
from rf_rotation_v6.methods import metrics_summary
from .common import OUT,PARENT,verify
from .methods import FAMILIES

ARMS={'binary':'Binary','multiclass':'RF11'}
NAMES={'baseline':'เดิม leaf1','weighted':'weighted เดิม','leaf5':'leaf5','leaf20':'leaf20'}
TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def mean_device(rows,field):
    eligible=[r for r in rows if r[field] is not None]
    if not eligible:return None
    devices=sorted({r['evaluation_device'] for r in eligible});return float(np.mean([np.mean([r[field] for r in eligible if r['evaluation_device']==d]) for d in devices]))


def main():
    verify();verify_record(read_json(OUT/'all_decisions_frozen.json'));records=read_json(OUT/'route_metrics.json');decisions=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','arm','family','evaluation_device','calibration_device','threshold')};m=r['metrics']
        points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],macro_recall=m['overall']['macro_attack_recall'],type_F1=m['types']['present_class_macro_f1'] if m['types'] is not None else None))
        for subgroup in ('overall','unmatched','common_unmatched'):
            for c in CLASSES:
                p=m[subgroup]['per_class'][c];classes.append(dict(meta,subgroup=subgroup,class_id=c,support=p['support'],alerts=p['alerts'],recall=p['alert_rate']))
        path=(PARENT if r['family'] in ('baseline','weighted') else OUT)/'scores'/r['fit_id']/f"{r['arm']}_{r['family']}"/r['evaluation_device']/'scores.npz'
        with np.load(path,allow_pickle=False) as a:
            negative=np.sort(a['scores'][a['classes']==0])
            for c in TARGETS:
                pos=a['common_unmatched']&(a['classes']==CLASSES.index(c));ranking.append(dict(meta,class_id=c,support=int(pos.sum()),auc=auc_sorted(negative,a['scores'][pos]),score_path=str(path)))
    for name,rows in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    aggregate=[];common=[];paired=[]
    for arm in ('binary','multiclass'):
        for family in FAMILIES:
            rs=[r for r in records if (r['arm'],r['family'])==(arm,family)];flat=[r for r in points if (r['arm'],r['family'])==(arm,family)];s=metrics_summary(rs)
            aggregate.append(dict(arm=arm,family=family,min_samples_leaf=5 if family=='leaf5' else 20 if family=='leaf20' else 1,extra_pattern_weights=family=='weighted',mean_device_FPR=mean_device(flat,'FPR'),type_macro_F1=mean_device(flat,'type_F1'),**s,device_FPR_failures=sum(r['FPR']>.012 for r in flat),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in flat)))
            for c in TARGETS:
                cr=[r for r in classes if (r['arm'],r['family'],r['subgroup'],r['class_id'])==(arm,family,'common_unmatched',c) and r['support']>=20];rr=[r for r in ranking if (r['arm'],r['family'],r['class_id'])==(arm,family,c) and r['support']>=20]
                supports={d:{r['support'] for r in cr if r['evaluation_device']==d} for d in {r['evaluation_device'] for r in cr}};assert all(len(v)==1 for v in supports.values())
                common.append(dict(arm=arm,family=family,class_id=c,eligible_unique_held=len(supports),source_rows_no_rotation_repeat=sum(next(iter(v)) for v in supports.values()),mean_device_recall=mean_device(cr,'recall'),worst_route_recall=min((r['recall'] for r in cr),default=None),mean_device_auc=mean_device(rr,'auc')))
    for r in points:
        if r['family']=='baseline':continue
        b=next(q for q in points if q['family']=='baseline' and all(q[k]==r[k] for k in ('arm','fit_id','evaluation_device','calibration_device')))
        paired.append(dict(arm=r['arm'],family=r['family'],fit_id=r['fit_id'],evaluation_device=r['evaluation_device'],calibration_device=r['calibration_device'],FPR_change_pp=100*(r['FPR']-b['FPR']),FP_change=r['FP']-b['FP'],FN_change=r['FN']-b['FN'],type_F1_change=r['type_F1']-b['type_F1'] if r['type_F1'] is not None else None))
    for name,rows in [('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    selected={a:d['selected_family'] for a,d in decisions.items()};findings=dict(step2_experiment_complete=True,topic_resolved=False,pilot_jobs=1,fold='fold_04',seed=44,new_models=40,new_score_bundles=80,total_route_evaluations=160,training_factor='min_samples_leaf',candidate_values=[5,20],baseline_value=1,
        selected_families=selected,eligible_families={a:[f for f,c in d['candidates'].items() if c['eligible']] for a,d in decisions.items()},reference_models_unchanged=True,dataset_modified=False,AE_modified=False,outer_test=False)
    write_json(OUT/'findings.json',findings)
    table='\n'.join(f"| {ARMS[r['arm']]} / {NAMES[r['family']]} | {r['mean_device_FPR']*100:.2f}% | {r['maximum_device_FPR']*100:.2f}% | {r['device_FPR_failures']}/20 | {r['FN']:,} |" for r in aggregate)
    guard_names={'device_FPR':'FPRอุปกรณ์','block_FPR':'FPRช่วง','macro_recall':'MacroRecall','class_recall':'Recallรายclass','actual_unmatched_recall':'actual-unmatchedRecall','common_unmatched_recall':'common-unmatchedRecall','type_F1':'typeF1','target_coverage':'targetsupport','useful':'useful'}
    choices='\n'.join(f"| {ARMS[a]} / {NAMES[f]} | {'ผ่าน' if c['eligible'] else 'ไม่ผ่าน'} | {', '.join(guard_names[k] for k,v in c['guards'].items() if not v) or 'ผ่านทุกข้อ'} |" for a,d in decisions.items() for f,c in d['candidates'].items())
    common_table='\n'.join(f"| {ARMS[r['arm']]} / {NAMES[r['family']]} | {r['class_id']} | {r['mean_device_recall']*100:.2f}% | {r['worst_route_recall']*100:.2f}% | {r['mean_device_auc']:.4f} |" for r in common if r['class_id'] in ('gafgyt_tcp','gafgyt_udp') and r['mean_device_recall'] is not None)
    outcomes=('ยังไม่มีcandidate/referenceผ่านเกณฑ์ครบในทั้งสองแขน จึงยังไม่แทนโมเดลเดิมและไม่ขยายหลายseeds' if all(v is None for v in selected.values()) else 'มีeligiblecandidate/referenceในบางแขน ต้องยืนยันในfolds/seedsอื่นก่อนใช้แทนโมเดลเดิม')
    # Report every fixed candidate; numerical improvements do not bypass any gate.
    changes=[]
    for arm in ('binary','multiclass'):
        base=next(r for r in aggregate if (r['arm'],r['family'])==(arm,'baseline'))
        for family in ('leaf5','leaf20'):
            r=next(r for r in aggregate if (r['arm'],r['family'])==(arm,family));changes.append(dict(arm=arm,family=family,FPR_change_pp=100*(r['mean_device_FPR']-base['mean_device_FPR']),FP_change=r['FP']-base['FP'],FN_change=r['FN']-base['FN'],worst_device_FPR_change_pp=100*(r['maximum_device_FPR']-base['maximum_device_FPR'])))
    write_json(OUT/'candidate_changes_vs_baseline.json',changes)
    changes_text='\n'.join(f"- {ARMS[r['arm']]} / {r['family']}: FPRเฉลี่ยเปลี่ยน{r['FPR_change_pp']:+.2f}pp, FP{r['FP_change']:+,}, FN{r['FN_change']:+,}; worst-device FPRเปลี่ยน{r['worst_device_FPR_change_pp']:+.2f}pp" for r in changes)
    both_worse=all(r['FP_change']>0 and r['FN_change']>0 for r in changes)
    interpretation=('ทั้งค่า5และ20ทำให้FPและFNรวมสูงกว่าbaselineในpilotนี้ แม้worstFPRบางกรณีลดลงเล็กน้อย จึงยังไม่มีหลักฐานให้เพิ่มleafต่อหรือใช้แทนรุ่นเดิม' if both_worse else 'ผลมีข้อแลกเปลี่ยน ต้องอ่านFP/FNและguardsทุกข้อร่วมกัน ไม่สรุปจากค่าเฉลี่ยหรือAUCเพียงตัวเดียว')
    negative_cases=[]
    for arm in ('binary','multiclass'):
        for family in ('leaf5','leaf20'):
            r=max((r for r in paired if (r['arm'],r['family'])==(arm,family)),key=lambda r:r['FP_change']);negative_cases.append(r)
    write_json(OUT/'largest_added_FP_cases.json',negative_cases)
    failure_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['calibration_device']} → {r['evaluation_device']} | {r['FPR_change_pp']:+.2f}pp | {r['FP_change']:+,} | {r['FN_change']:+,} |" for r in negative_cases)
    detailed=f'''# ข้อ2: ทดลองเพิ่มmin_samples_leaf — รุ่น7

**ข้อ2ในขอบเขตsingle-factor pilotเสร็จแล้ว** {outcomes} หัวข้อความเสถียรยังไม่ปิด

{interpretation}

## การทดลองก่อนดูผล

fold04/seed44/10fitsets/fit3-cal1-held1/20directionsตามรุ่น6ทุกค่า เปลี่ยนเฉพาะmin_samples_leafจาก1เป็น5และ20เทียบunweightedbaseline ไม่เพิ่มsampleweights คง300trees,max_depth20,max_features=sqrt,balanced_subsample,bootstrap,actualrows,115float32featuresและseed ค่าตั้งอื่นเคยเลือกจากVMมาก่อน จึงเป็นconditionalstudy ไม่ใช่train-onlyRFsearchทั้งหมดใหม่

ฝึกใหม่40forests ทำนายใหม่80full-device bundles ใช้baseline/weighted80routeoutcomesเดิมแบบexact รวม160routeevaluations Weightedเป็นcontextreferenceที่เปลี่ยนweightsจากbaseline ไม่ใช่controlที่ต่างจากleafcandidateเพียงค่าเดียว

Calใช้benignเท่านั้น5blocks min1000 งบFP1%/blockและ>=เหมือนเดิม คำนวณcutoffตามคะแนนแต่ละmodel ไม่poolข้ามmodels เมื่อเปลี่ยนcal สมาชิกfit3เปลี่ยนด้วย แต่candidate/controlภายในrouteเดียวกันใช้fit/cal/heldและrowsชุดเดียวกัน

## ผลทุกcandidateที่กำหนดไว้

| โมเดล / รุ่น | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | directionsที่FPRเกิน1.2% | FNประเมินซ้ำ |
|---|---:|---:|---:|---:|
{table}

FPRเฉลี่ยcalviewsภายในheldก่อนแล้วเฉลี่ยheldเท่ากัน จำนวนFP/FNประเมินแถวเดิมซ้ำ4calrotationsและหลายfamilies ไม่ใช่เหตุการณ์อิสระ ตัวเลขเป็นinnerfit3source-one ไม่ใช่โมเดลเต็มfit5/C4

![FPRทุกcandidate](./figures/01_FPR.png)

เปรียบเทียบpairedกับbaselineบนrows/rotationsเดียวกัน:

{changes_text}

![ข้อแลกเปลี่ยน](./figures/02_tradeoff.png)

## เกณฑ์คุณภาพและการเลือก

deviceFPR<=1.2%,block<=2%ทุกdirection,MacroRecallloss<=0.1pp,class/actual/common-unmatchedRecallloss<=1ppเทียบbaseline,typeF1loss<=1pp,targetcommoncoverage>=2uniquehelddevices/class,usefulทุกroute เกณฑ์เท่าเดิม ไม่ปรับหลังเห็นผล Candidateต้องผ่านครบก่อนจัดอันดับworstcommon-targetRecall/commonMacroRecall/worstFPR และtieลำดับที่ตรึงไว้

| โมเดล / รุ่น | Eligible | เงื่อนไขที่ไม่ผ่าน |
|---|---|---|
{choices}

![Quality gates](./figures/03_selection.png)

selectedfamilyจากinnerpilot: {json.dumps(selected,ensure_ascii=False)} ค่าnullหมายถึงไม่มีcandidateผ่าน ไม่ใช่เลือกbaselineโดยอัตโนมัติ

## TCP/UDPบนcommoncohortเดียวกันทุกmodel

| โมเดล / รุ่น | Common-unmatched class | Recallเฉลี่ยheld | Recallrouteแย่ที่สุด | ROC AUCเฉลี่ยheld |
|---|---|---:|---:|---:|
{common_table}

![Fixed common recall](./figures/04_common.png)

Support/rowmasksต้องตรงv6ทุกค่า Actualunmatchedอ้างactualfit3แต่ละroute Commonอ้างintersectionของ4rotationต่อheld ทั้งสองมีguard support>=20เหมือนเดิม ไม่มีMiraiในบางdeviceแสดงN/A ไม่คิดเป็น0 คะแนนAUCใช้allbenignของheldชุดเดียวกันเป็นnegativeและcommonclassเป็นpositive เป็นreportingเสริมไม่ใช้เลือกcandidate ดูREPORTING_NOTE_TH.md ซึ่งกำหนดหลังcorelockแต่ก่อนคำนวณcandidateoutcomes ไม่อ้างAUCสูงเป็นการรับรองcutofftransfer

## ข้อเสนอหลังการทดลองนี้

{interpretation} ไม่ปรับguardsหรือเลือกsubsetcalที่ดูดีเพื่ออ้างว่าผ่าน ข้อมูลนี้ไม่สนับสนุนให้เพิ่มleafอีกหลายระดับโดยไม่ตรวจสาเหตุ

กรณีที่เพิ่มFPมากที่สุดของแต่ละcandidate:

| โมเดล / candidate | Calibration → held | FPRเปลี่ยน | FPเพิ่ม | FNเปลี่ยน |
|---|---|---:|---:|---:|
{failure_table}

BinaryมีAUCcommonTCP/UDPเฉลี่ยลดลงเมื่อเพิ่มleaf ส่วนRF11มีAUCเฉลี่ยดีขึ้นเล็กน้อยแต่FPR/FNที่sourcecutoffแย่ลง จึงต้องแยกความสามารถจัดอันดับจากการถ่ายโอนoperatingpointและคะแนนbenign การที่typeF1ดีขึ้นเล็กน้อยก็ไม่ชดเชยผลตรวจจับที่เสีย

ขั้นถัดไปที่แนะนำคือวินิจฉัย **Danmini→Ennio** ซึ่งเพิ่มFPมากที่สุดในทั้ง4arm/candidate comparisons และ **Ecobee→Ennio** ซึ่งยังมีFPRสูง โดยใช้คะแนน/โมเดล/featurecacheที่มีอยู่ เปรียบเทียบsourcebenign,heldbenign,commonTCPUDP และตรวจfeature/เส้นทางต้นไม้ของแถวที่เตือนผิด เพื่อเลือกสมมติฐานการปรับคะแนน/กลุ่มfeaturesหรือน้ำหนักเพียงปัจจัยเดียวก่อนfitต่อ ไม่อ้างว่าfeatureต่างกันคือข้อมูลเสียหรือสาเหตุที่พิสูจน์แล้ว เมื่อมีcandidateผ่านครบจึงfreezeค่าและประเมินfoldsอื่น ก่อนหลายseeds/ข้อมูลอิสระ

## ขอบเขตและตรวจรับ

งานนี้1stressfold/seed44ที่เคยเห็นdevelopmentoutcomesแล้ว ไม่ทำCIpopulationจากแถวที่ซ้ำ ไม่เลือกdeploymentmodelหรือประเมินoutertest ไม่เปลี่ยนสถาปัตยกรรม/AE/CSV/labels/featuresหรือโมเดล/thresholdเดิม

ตรวจ40modelsและทุกtreeมีขั้นต่ำleafตามค่าที่ตั้ง,parametersต่างเฉพาะleaf,actualfitrows/scoreidentities/masks,400candidatecalibrationgroups,80parentmetricsexactcopy,independentcounts/typeF1/AUC,selectorและparentguardsตรงเดิม รวมSHAข้อมูล25/89และผลv6/v4unchangedในintegrity.json ภาพตรวจด้วยตาก่อนส่ง

[Protocolก่อนfit](../../RF_LEAF_V7_PROTOCOL_TH.md)
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detailed,encoding='utf-8')
    short=f'''# สรุปข้อ2: ทดลองปรับRFให้ใบต้นไม้ใหญ่ขึ้น

**ทดลองข้อ2เสร็จแล้วในขอบเขตนำร่อง1fold** {outcomes} ยังไม่ถือว่าหัวข้อความเสถียรเสร็จ

{interpretation}

ปรับเพียงจำนวนตัวอย่างขั้นต่ำในใบต้นไม้จากเดิม1เป็น5และ20 คงแถวฝึก3อุปกรณ์/115features/300trees/พารามิเตอร์อื่นและวิธีเลือกจุดตัดเดิม ประเมินครบ20คู่ทิศทางในfold04/seed44 ใช้โมเดลใหม่40ตัวและคะแนนใหม่80ชุด พร้อมผลตัวเทียบเดิม

| โมเดล / รุ่น | FPRเฉลี่ยheld | FPRdeviceแย่ที่สุด | คู่ที่FPRเกิน1.2% | โจมตีที่พลาดซ้ำตามการหมุน |
|---|---:|---:|---:|---:|
{table}

ค่าด้านบนเป็นโมเดลย่อยfit3 ไม่ใช่โมเดลเต็มfit5 แต่ละแถวใช้ข้อมูลheldเดิมซ้ำ4calrotations จำนวนตรวจพลาดจึงไม่ใช่จำนวนเหตุการณ์อิสระ Weightedเดิมเป็นข้อมูลประกอบ การเทียบผลของการเพิ่มleafโดยตรงใช้baselineเดิมที่ไม่เพิ่มweights

## เปลี่ยนจากbaselineอย่างไร

{changes_text}

## ผ่านเกณฑ์ครบหรือไม่

| โมเดล / รุ่น | ผ่านครบ | เงื่อนไขที่ยังไม่ผ่าน |
|---|---|---|
{choices}

การที่ค่าเฉลี่ยดีขึ้นไม่ได้ชดเชยการเตือนผิดบางอุปกรณ์หรือRecallกลุ่มinputไม่ซ้ำที่ลดลง โมเดลต้องผ่านทุกเงื่อนไขเดิมก่อนจึงเลือกได้

## ขั้นต่อไป

แนะนำวิเคราะห์คู่ **Danmini→Ennio** ที่เพิ่มเตือนผิดมากที่สุด และ **Ecobee→Ennio** ที่ยังเตือนผิดสูง จากคะแนนและfeaturesที่มีอยู่ก่อน เปรียบเทียบข้อมูลปกติต้นทาง/ปลายทางกับcommonTCPUDP และตรวจแถวที่เตือนผิด เพื่อเลือกปัจจัยปรับคะแนนหรือวิธีฝึกจากหลักฐาน ไม่เพิ่มleafหรือขยายหลายseedsต่อโดยยังไม่แก้สาเหตุ

Datasetครบ9อุปกรณ์และไม่เปลี่ยน โมเดล/ผลเดิม AE และthresholdเดิมคงเดิม ไม่ประเมินoutertestเพิ่ม การทดลองนี้มีโมเดลย่อยใหม่40ตัวแยกโฟลเดอร์

[รายงานละเอียดพร้อมกราฟและTCP/UDP AUC](./EXPERIMENT_REPORT_TH.md) · [protocol](../../RF_LEAF_V7_PROTOCOL_TH.md) · ผลตรวจซ้ำในintegrity.json
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(short,encoding='utf-8');print(json.dumps(findings),flush=True)


if __name__=='__main__':main()
