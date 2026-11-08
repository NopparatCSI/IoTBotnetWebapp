import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import verify_record
from fit_device_comparison_v1.methods import auc_sorted
from rf_rotation_v6.methods import metrics_summary
from .common import OUT,PARENT,verify
from .methods import FAMILIES

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain');ARMS={'binary':'Binary','multiclass':'RF11'}
def mean_device(rows,field):
    rr=[r for r in rows if r[field] is not None]
    if not rr:return None
    return float(np.mean([np.mean([r[field] for r in rr if r['evaluation_device']==d]) for d in sorted({r['evaluation_device'] for r in rr})]))

def main():
    lock=verify();verify_record(read_json(OUT/'all_decisions_frozen.json'));records=read_json(OUT/'route_metrics.json');decisions=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[];effective=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','arm','family','evaluation_device','calibration_device','threshold')};m=r['metrics']
        points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],macro_recall=m['overall']['macro_attack_recall'],type_F1=m['types']['present_class_macro_f1'] if m['types'] is not None else None))
        for group in ('overall','unmatched','common_unmatched'):
            for c in CLASSES:
                q=m[group]['per_class'][c];classes.append(dict(meta,subgroup=group,class_id=c,support=q['support'],alerts=q['alerts'],recall=q['alert_rate']))
        path=(PARENT if r['family']=='baseline' else OUT)/'scores'/r['fit_id']/f"{r['arm']}_{r['family']}"/r['evaluation_device']/'scores.npz'
        with np.load(path,allow_pickle=False) as a:
            negative=np.sort(a['scores'][a['classes']==0])
            for c in TARGETS:
                p=a['common_unmatched']&(a['classes']==CLASSES.index(c));ranking.append(dict(meta,class_id=c,support=int(p.sum()),auc=auc_sorted(negative,a['scores'][p]),score_path=str(path)))
                if r['family']=='mask_mih':
                    original=a['common_unmatched']&(a['classes']==CLASSES.index(c));ec=a['effective_common_unmatched']&(a['classes']==CLASSES.index(c));emask=original&a['effective_matched']
                    effective.append(dict(meta,class_id=c,original_common_rows=int(original.sum()),effective_common_rows=int(ec.sum()),original_common_now_effectively_fit_matched=int(emask.sum()),original_common_matching_some_union_fit_device_after_mask=int(original.sum()-ec.sum()),effective_common_alerts=int(np.sum(ec&(a['scores']>=r['threshold']))),effective_common_recall=float(np.mean(a['scores'][ec]>=r['threshold'])) if ec.any() else None))
    aggregate=[];common=[];paired=[]
    for arm in ARMS:
        for family in FAMILIES:
            rs=[r for r in records if (r['arm'],r['family'])==(arm,family)];flat=[r for r in points if (r['arm'],r['family'])==(arm,family)]
            aggregate.append(dict(arm=arm,family=family,mean_device_FPR=mean_device(flat,'FPR'),type_macro_F1=mean_device(flat,'type_F1'),**metrics_summary(rs),device_FPR_failures=sum(r['FPR']>.012 for r in flat),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in flat)))
            for c in TARGETS:
                cr=[r for r in classes if (r['arm'],r['family'],r['subgroup'],r['class_id'])==(arm,family,'common_unmatched',c) and r['support']>=20];rr=[r for r in ranking if (r['arm'],r['family'],r['class_id'])==(arm,family,c) and r['support']>=20];supports={d:{r['support'] for r in cr if r['evaluation_device']==d} for d in {r['evaluation_device'] for r in cr}};assert all(len(v)==1 for v in supports.values())
                common.append(dict(arm=arm,family=family,class_id=c,eligible_unique_held=len(supports),source_rows_no_rotation_repeat=sum(next(iter(v)) for v in supports.values()),mean_device_recall=mean_device(cr,'recall'),worst_route_recall=min((r['recall'] for r in cr),default=None),mean_device_auc=mean_device(rr,'auc')))
    for r in points:
        if r['family']=='baseline':continue
        b=next(q for q in points if q['family']=='baseline' and all(q[k]==r[k] for k in ('arm','fit_id','evaluation_device','calibration_device')))
        paired.append(dict(arm=r['arm'],fit_id=r['fit_id'],evaluation_device=r['evaluation_device'],calibration_device=r['calibration_device'],FPR_change_pp=100*(r['FPR']-b['FPR']),FP_change=r['FP']-b['FP'],FN_change=r['FN']-b['FN'],type_F1_change=r['type_F1']-b['type_F1'] if r['type_F1'] is not None else None))
    for name,rows in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking),('effective_overlap',effective),('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    collision=[]
    for f in lock['fitsets']:
        d=read_json(OUT/'models'/f['fit_id']/'fit_identity.json')
        for arm in ARMS:
            for group,info in d['label_collisions'][arm].items():collision.append(dict(fit_id=f['fit_id'],arm=arm,representation=group,**info))
    write_json(OUT/'training_pattern_collisions.json',collision);write_csv(OUT/'training_pattern_collisions.csv',collision)
    selected={a:d['selected_family'] for a,d in decisions.items()};eligible={a:[f for f,d in ds['candidates'].items() if d['eligible']] for a,ds in decisions.items()}
    changes=[]
    for a in ARMS:
        b=next(r for r in aggregate if (r['arm'],r['family'])==(a,'baseline'));w=next(r for r in aggregate if (r['arm'],r['family'])==(a,'mask_mih'));changes.append(dict(arm=a,FP_change=w['FP']-b['FP'],FN_change=w['FN']-b['FN'],mean_FPR_change_pp=100*(w['mean_device_FPR']-b['mean_device_FPR']),candidate_eligible=decisions[a]['candidates']['mask_mih']['eligible']))
    write_json(OUT/'findings.json',dict(pilot_complete=True,topic_resolved=False,fold='fold_04',seed=44,new_models=20,new_score_bundles=40,total_route_evaluations=80,selected_families=selected,eligible_families=eligible,changes=changes,outer_test=False,AE_modified=False,dataset_modified=False,original_models_replaced=False,expand_jobs=False,primary_overlap_definition='unchanged original 115 float32',auxiliary_overlap_definition='effective input after masking30features'))
    table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['mean_device_FPR']*100:.2f}% | {r['maximum_device_FPR']*100:.2f}% | {r['device_FPR_failures']}/20 | {r['FP']:,} | {r['FN']:,} |" for r in aggregate)
    ct='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['class_id']} | {r['mean_device_recall']*100:.2f}% | {r['worst_route_recall']*100:.2f}% | {r['mean_device_auc']:.4f} |" for r in common if r['mean_device_recall'] is not None)
    gate='\n'.join(f"| {ARMS[a]} / {f} | {'ผ่าน' if c['eligible'] else 'ไม่ผ่าน'} | {', '.join(k for k,v in c['guards'].items() if not v) or 'ผ่านทุกข้อ'} |" for a,d in decisions.items() for f,c in d['candidates'].items())
    focus=[]
    for r in points:
        if r['evaluation_device']!='Ennio_Doorbell' or r['calibration_device'] not in ('Danmini_Doorbell','Ecobee_Thermostat'):continue
        tc=next(q for q in classes if all(q[k]==r[k] for k in ('fit_id','arm','family')) and q['evaluation_device']==r['evaluation_device'] and q['subgroup']=='common_unmatched' and q['class_id']=='gafgyt_tcp');uc=next(q for q in classes if all(q[k]==r[k] for k in ('fit_id','arm','family')) and q['evaluation_device']==r['evaluation_device'] and q['subgroup']=='common_unmatched' and q['class_id']=='gafgyt_udp')
        focus.append(f"| {r['calibration_device'].split('_')[0]}→Ennio / {ARMS[r['arm']]} / {r['family']} | {r['threshold']:.6f} | {r['FPR']*100:.2f}% | {tc['alerts']}/{tc['support']} | {uc['alerts']}/{uc['support']} |")
    change_text='\n'.join(f"- {ARMS[r['arm']]}: FPเปลี่ยน{r['FP_change']:+,}, FNเปลี่ยน{r['FN_change']:+,}, FPRเฉลี่ยเปลี่ยน{r['mean_FPR_change_pp']:+.2f}pp; candidate{'ผ่าน' if r['candidate_eligible'] else 'ไม่ผ่าน'}guardsครบ" for r in changes)
    qualified=[a for a,d in decisions.items() if d['candidates']['mask_mih']['eligible']]
    conclusion=('candidateผ่านpilotใน '+', '.join(ARMS[a] for a in qualified)+' ต้องยืนยันหลายfolds/seedsก่อนใช้แทนโมเดลเดิม' if qualified else 'candidateยังไม่ผ่านเกณฑ์คุณภาพครบทั้งBinaryและRF11 จึงไม่เลือกแทนbaselineและไม่ขยายfolds/seedsในรอบนี้')
    next_step=('ขั้นถัดไปควรตรึงconfirmationprotocolสำหรับแขนที่ผ่านแล้วตรวจfolds/seedsเพิ่มเติม รักษาguardsและdatasetเดิม' if qualified else 'ขั้นถัดไปควรอ่านtradeoffและroutesที่เสียจากตารางpaired/classmetrics ร่วมกับeffectiveoverlap เพื่อแยกว่าการปิดกลุ่มนี้สูญเสียข้อมูลแยกคลาสมากเพียงใด แล้วกำหนดหนึ่งปัจจัยที่ปรับอิทธิพลอย่างจำกัดก่อนทดลองต่อ ไม่ถอดMI_dir/Hถาวรหรือแก้guardsย้อนหลัง')
    simple=f'''# ผลทดลองปิดกลุ่ม MI_dir/H — รุ่น10

**ทดลองนำร่องเสร็จแล้ว** fold04/seed44 ฝึกใหม่20RF/40ชุดคะแนน ตรวจ20directionsต่อBinary/RF11 เทียบbaselineเดิมบนแถวเดียวกัน {conclusion} หัวข้อความเสถียรยังไม่ปิด

ปิด30คอลัมน์MI_dir/Hด้วย0ในPipelineทดลองทั้งfitและscore ยังคง115คอลัมน์และค่าต้นฉบับในdataset อีก85คอลัมน์/actualtrainingrows/RFparamsคงเดิม

| โมเดล | FPRเฉลี่ยเท่ากัน5held | FPRแย่สุด | directionsเกิน1.2% | FPรวม* | FNรวม* |
|---|---:|---:|---:|---:|---:|
{table}

*FP/FNรวมเป็นผลประเมินซ้ำข้ามcalibrationrotations ไม่ใช่จำนวนเหตุการณ์หรือแถวอิสระใหม่

{change_text}

## ตรวจกลุ่ม input ไม่ซ้ำเดิม

ใช้กลุ่ม115featuresเดิมเพื่อเทียบbaselineตรงกัน ไม่เรียกว่าเป็นinputไม่ซ้ำหลังmask ผลหลังmaskจริงรายงานแยกในeffective_overlap.csv

| โมเดล | กลุ่ม | Recallเฉลี่ยเท่ากันheld | Recallแย่สุด | AUCเฉลี่ยheld |
|---|---|---:|---:|---:|
{ct}

## ผ่านเกณฑ์หรือไม่

| โมเดล | eligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
{gate}

{next_step}

การทดลองนี้ทดสอบผลร่วมของการปิดMI_dir/Hกับการฝึกต้นไม้/เลือกจุดตัดใหม่ตามสูตรเดิม จึงไม่ใช่หลักฐานว่าfeatureใดตัวเดียวเป็นสาเหตุ และไม่ได้ยืนยันความเสถียรจากหนึ่งfold/seed

ไม่ได้แก้dataset/labels/featurecache/AE/โมเดลหรือcutoffใช้งานเดิม โมเดลทดลองแยกoutput และไม่เปิดoutertest

อ่าน [รายงานพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md), [ผลรายdirection](./route_summary.csv), [ผลรายคลาส](./class_metrics.csv), [inputหลังmask](./effective_overlap.csv) และ [ตรวจรับ](./integrity.json)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(simple,encoding='utf-8')
    f1='\n'.join(f"- {r['family']}: RF11present-classargmaxmacroF1เฉลี่ยheld={r['type_macro_F1']*100:.4f}%" for r in aggregate if r['arm']=='multiclass')
    full=simple+f'''
## คู่ที่ใช้ตั้งสมมติฐานจากรุ่น8–9

| คู่ / โมเดล | sourcecutoff | EnnioFPR | commonTCPพบ/ทั้งหมด | commonUDPพบ/ทั้งหมด |
|---|---:|---:|---:|---:|
{chr(10).join(focus)}

## รายละเอียดการตีความ

{f1}

F1นี้เป็นการตั้งชื่อclassแบบargmax ไม่ใช่detectionF1; ไม่ใช้แทนRecall/FPR เกณฑ์ทุกข้อเหมือนV6/V7 primarycommon-unmatchedเป็นinputไม่ตรงRFtrainingreferenceตาม115float32เดิม ไม่ยืนยันattackbehaviorใหม่หรือindependentrecording; maskedinputequality/collisionsเป็นauxiliary ไม่เปลี่ยนcohortหลักหลังเห็นผล

maskทำให้featureconstant บันทึกในPipelineเดียวกับRFเพื่อไม่ลืมapplyตอนscore; clonedRFparamsเดิม300trees/depth20/leaf1/max_featuressqrt/classweightbalanced_subsample/seed44 ไม่มีsampleweightsเพิ่ม maskอาจทำให้เส้นทางต้นไม้และลำดับสุ่มsplitเปลี่ยน เป็นส่วนหนึ่งของablation ไม่อ้างว่าต้นไม้เดิมคงรูป

Sourcecutoffเลือกจากbenigncaldeviceที่กันออกเท่านั้น max5blocks/floor1%/n>=1000/>=/nextafter Blocksเป็นvalid-row-rank ไม่ใช่เวลา scoreAUCเป็นdescriptive ไม่ใช้เลือกfamily meanFPR/Recall/AUCเฉลี่ยcalrotationsภายในheldแล้วให้น้ำหนักheldเท่ากัน; supportedmacroRecallตามhierarchyclass/held/rotationเดิม

การพบmaskedpatternมีlabelsต่างกันหมายถึงinformationลดเมื่อปิดfeatures ไม่ยืนยันlabelผิดหรือdatasetเสีย commonreferenceหลังmaskรวมactualtrainingreferenceของpotential4fitdevicesexcludingheld อาจมีinputตรงunionแม้ไม่ตรงfit3ปัจจุบัน จึงรายงานeffective-fitmatchedแยก

## กราฟ

![FPR](./01_FPR.png)

![Recall](./02_common_recall.png)

![Route FP-FN changes](./03_FP_FN_changes.png)

![Pattern information](./04_masked_patterns.png)

## การตรวจรับ

ดูintegrity.jsonสำหรับจำนวนที่ตรวจจริง:20serializedpipelines,40fullnewscorebundlesreproduced,6000treesไม่มีsplitบน30maskedindices,roundtrip/maskinvariance,actualrows/RFparamsตรงbaseline,sourcecalibration200groups,perclasscounts/argmaxF1/AUC/selectorและbaselineguardsเดิมตรงกัน ตรวจSHAผล/โมเดลเดิมและ25supplied+89extractedก่อนหลัง ไม่มีdataset/AE/outertestchange

ไม่ทำconfirmationหรือเปลี่ยนdeploymodelอัตโนมัติ protocol/sourceถูกตรึงก่อนfitในexperiment_lock.json ข้อเสนอเกิดหลังเห็นdiagnosticsรุ่น9 จึงเป็นdevelopmentpilot ไม่ใช่independentconfirmation
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(full,encoding='utf-8');print(json.dumps(dict(status='reports_ready',candidate_eligible={a:decisions[a]['candidates']['mask_mih']['eligible'] for a in ARMS},changes=changes)),flush=True)

if __name__=='__main__':main()
