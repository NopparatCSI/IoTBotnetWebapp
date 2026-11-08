import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from .common import OUT,verify

ARMS={'binary':'Binary','multiclass':'RF11'}
TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def device_mean(rows,field):
    eligible=[r for r in rows if r[field] is not None]
    if not eligible:return None
    ds=sorted({r['evaluation_device'] for r in eligible})
    return float(np.mean([np.mean([r[field] for r in eligible if r['evaluation_device']==d]) for d in ds]))


def main():
    verify();results=read_json(OUT/'paired_results.json');summary=[];classrows=[];cohort_rows=[]
    for r in results:
        meta={k:r[k] for k in ('fold_id','seed','arm','family','evaluation_device','source_calibration_device','added_fit_device','fit2_rows','fit3_rows')}
        row=dict(meta,type_F1_fit2=r['type_macro_F1_fit2'],type_F1_fit3=r['type_macro_F1_fit3'])
        for n in ('2','3'):
            model=r['models'][n]
            for policy in ('source_one','target_benign_oracle'):
                point=model['operating_points'][policy];m=point['cohorts']['all']
                for field in ('fpr','FP','FN','macro_attack_recall'):row[f'{policy}_{field}_fit{n}']=m[field]
                row[f'{policy}_threshold_fit{n}']=point['threshold']
            row['overall_auc_fit'+n]=model['rankings']['all']['attack_auc']
        summary.append(row)
        for cohort in r['fixed_cohort_rows']:
            a,b=r['models']['2']['rankings'][cohort],r['models']['3']['rankings'][cohort]
            cohort_rows.append(dict(meta,cohort=cohort,rows=r['fixed_cohort_rows'][cohort],attack_rows=a['attack_rows'],auc_fit2=a['attack_auc'],auc_fit3=b['attack_auc']))
            for i,c in enumerate(CLASSES[1:],1):
                a,b=r['models']['2']['rankings'][cohort]['classes'][str(i)],r['models']['3']['rankings'][cohort]['classes'][str(i)]
                assert a['support']==b['support'];item=dict(meta,cohort=cohort,class_id=c,support=a['support'],supported=a['support']>=20,auc_fit2=a['auc'],auc_fit3=b['auc'],auc_delta=b['auc']-a['auc'] if a['auc'] is not None else None)
                for n in ('2','3'):
                    for policy in ('source_one','target_benign_oracle'):
                        p=r['models'][n]['operating_points'][policy]['cohorts'][cohort]['per_class'][c]
                        assert p['support']==a['support'];item[f'{policy}_recall_fit{n}']=p['alert_rate'];item[f'{policy}_alerts_fit{n}']=p['alerts']
                classrows.append(item)
    for name,rows in [('pair_summary',summary),('class_comparison',classrows),('cohort_comparison',cohort_rows)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    groups=[];class_summary=[];cohort_summary=[]
    fields=[k for k in summary[0] if k.endswith(('fit2','fit3')) and 'threshold' not in k]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            rs=[r for r in summary if (r['arm'],r['family'])==(arm,family)]
            agg=dict(arm=arm,family=family,pairs=len(rs),devices=len({r['evaluation_device'] for r in rs}))
            for field in fields:agg[field]=sum(r[field] for r in rs) if '_FP_' in field or '_FN_' in field else device_mean(rs,field)
            groups.append(agg)
            for cohort in ('all','matched_both','newly_covered_by_fit3','common_unmatched'):
                cr=[r for r in cohort_rows if (r['arm'],r['family'],r['cohort'])==(arm,family,cohort)]
                cohort_summary.append(dict(arm=arm,family=family,cohort=cohort,evaluation_rows=sum(r['rows'] for r in cr),attack_rows=sum(r['attack_rows'] for r in cr),mean_device_auc_fit2=device_mean(cr,'auc_fit2'),mean_device_auc_fit3=device_mean(cr,'auc_fit3')))
                for cls in CLASSES[1:]:
                    cr=[r for r in classrows if (r['arm'],r['family'],r['cohort'],r['class_id'])==(arm,family,cohort,cls) and r['supported']]
                    item=dict(arm=arm,family=family,cohort=cohort,class_id=cls,eligible_pairs=len(cr),devices=len({r['evaluation_device'] for r in cr}),support=sum(r['support'] for r in cr),
                        auc_improved_pairs=sum(r['auc_delta']>1e-12 for r in cr),auc_worsened_pairs=sum(r['auc_delta']<-1e-12 for r in cr),auc_equal_pairs=sum(abs(r['auc_delta'])<=1e-12 for r in cr))
                    for field in ('auc_fit2','auc_fit3','source_one_recall_fit2','source_one_recall_fit3','target_benign_oracle_recall_fit2','target_benign_oracle_recall_fit3'):item[field]=device_mean(cr,field)
                    class_summary.append(item)
    for name,rows in [('group_summary',groups),('class_summary',class_summary),('cohort_summary',cohort_summary)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    primary=[r for r in class_summary if r['cohort']=='common_unmatched' and r['class_id'] in ('gafgyt_tcp','gafgyt_udp')]
    findings=dict(status='complete',pairs=60,models_read=120,jobs=3,seed=44,distinct_evaluation_devices=len({r['evaluation_device'] for r in results}),
        fixed_unmatched_definition='unmatched to fit3, identical rows for fit2/fit3',primary_target_classes=primary,groups=groups,
        all_8_arm_family_TCP_UDP_mean_AUC_higher_fit3=all(r['auc_fit3']>r['auc_fit2'] for r in primary),
        causal_row_count_vs_device_diversity_separated=False,no_fit=True,new_inference=False,model_or_cutoff_selected=False,topic_resolved=False,outer_test=False)
    write_json(OUT/'findings.json',findings)
    auc_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['class_id']} | {r['auc_fit2']:.4f} → {r['auc_fit3']:.4f} | {r['auc_improved_pairs']}/{r['eligible_pairs']} | {r['support']:,} |" for r in primary)
    recall_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['class_id']} | {r['source_one_recall_fit2']*100:.2f}% → {r['source_one_recall_fit3']*100:.2f}% | {r['target_benign_oracle_recall_fit2']*100:.2f}% → {r['target_benign_oracle_recall_fit3']*100:.2f}% |" for r in primary)
    full_table='\n'.join(f"| {ARMS[r['arm']]} / {r['family']} | {r['source_one_fpr_fit2']*100:.2f}% → {r['source_one_fpr_fit3']*100:.2f}% | {r['source_one_FN_fit2']:,} → {r['source_one_FN_fit3']:,} | {r['target_benign_oracle_FN_fit2']:,} → {r['target_benign_oracle_FN_fit3']:,} |" for r in groups)
    type_table='\n'.join(f"| {r['family']} | {r['type_F1_fit2']*100:.4f}% → {r['type_F1_fit3']*100:.4f}% |" for r in groups if r['arm']=='multiclass')
    # A large miss-count change, chosen after analysis as an illustration, not for selecting a model.
    case=next(r for r in summary if (r['fold_id'],r['evaluation_device'],r['arm'],r['family'])==('fold_05','Ecobee_Thermostat','multiclass','baseline'))
    detailed=f'''# เปรียบเทียบโมเดลฝึก2กับ3อุปกรณ์แบบจับคู่

ตรวจครบ60คู่/120โมเดลเดิม โดยไม่ฝึกหรือทำนายใหม่ ผลนี้เป็นdiagnosticหลังเห็นdevelopmentเดิมแล้ว ไม่ใช่fresh test

## การจับคู่ที่ตรวจแล้ว

3folds01/04/05 seed44 ×5อุปกรณ์ตรวจ×2แขน×2family ใช้แถวตรวจและsourcecalibrationชุดเดียวกันทุกคู่ fit2เป็นactualrow subsetของfit3 ตัดออกเพียงอุปกรณ์ที่รุ่น5ย้ายไปเป็นcalibrationตัวที่สอง configuration/seed/featuresตรงกัน กลุ่มinputไม่ซ้ำหลักใช้ **common_unmatched=ไม่ตรงactualfit3** เดียวกันทั้งสองรุ่น

เพิ่มอุปกรณ์ตัวที่สามแล้วเพิ่มทั้งจำนวนแถว ความหลากหลาย class support และbootstrap composition จึงไม่อ้างว่าแยกสาเหตุจำนวนแถวออกจากชนิดอุปกรณ์ได้ ค่าweightsเพิ่มเติมของweightedบนแถวที่ร่วมกันตรวจว่าเหมือนกัน แต่class_weight balanced_subsample/การสุ่มbootstrapอาจต่างตามtraining mix

## 1. คะแนนแยกTCP/UDPดีขึ้นเมื่อเพิ่มอุปกรณ์ตัวที่สาม

ROC AUC=ความสามารถจัดอันดับคะแนนโจมตีเทียบbenignของอุปกรณ์ตรวจทั้งหมด คะแนนใกล้1แยกได้ดี; .5ใกล้การจัดอันดับแบบสุ่ม ไม่ใช่เปอร์เซ็นต์ตรวจพบและไม่ใช่RF11F1ทายชื่อ ใช้กลุ่มpositiveและnegativeเดียวกันภายในแต่ละคู่ ทุกclassที่นำมาสรุปsupport>=20

| โมเดล / family | Common-unmatched class | AUC fit2→fit3 | คู่ที่AUCดีขึ้น | Supportประเมินซ้ำ |
|---|---|---:|---:|---:|
{auc_table}

![Common AUC pairs](./figures/01_common_AUC.png)

ค่าเฉลี่ยแสดงการเปลี่ยนที่เป็นบวกในทั้ง8arm/family/class combinations แต่ไม่ได้ดีขึ้นทุกคู่ จึงอ่านcountsและclass_comparison.csvร่วมกัน ไม่อ้างpopulationCIจากseedเดียว อุปกรณ์ตรวจต่างกัน8ตัวในsubsetนี้ Datasetต้นทางยัง9ตัว

## 2. ปัญหาจุดตัดยังแยกจากการจัดอันดับคะแนน

Main pointใช้source calibrationอุปกรณ์เดียวกัน สูตรเดียวกัน แต่คำนวณcutoffแยกตามscoremodel Oracleใช้benignปลายทางเองคุมงบ<=1%ทุก5blocks เป็นdiagnosticที่ใช้targetbenignซ้ำเท่านั้น ค่าFPRจริงของสองmodelsอาจไม่เท่ากันเพราะties/worstblock ห้ามเรียกว่าFPRเท่ากันพอดีหรือthresholdใช้งาน

| โมเดล / family | FPR source-one fit2→fit3 | FN source-one fit2→fit3 | FN oracle fit2→fit3 |
|---|---:|---:|---:|
{full_table}

ตัวเลขเป็นinner diagnostic source-one ซึ่งต่างจากโมเดลเต็มfit5/C4และรุ่น5two-device policy ห้ามเทียบเป็นbefore/afterdeployment การเปรียบเทียบแต่ละแถวใช้same-row paired models เท่านั้น

![Operating rules](./figures/02_operating_points.png)

ตัวอย่างRF11baseline fold05/Ecobee: source-one FN {case['source_one_FN_fit2']:,}→{case['source_one_FN_fit3']:,}; oracle FN {case['target_benign_oracle_FN_fit2']:,}→{case['target_benign_oracle_FN_fit3']:,} แสดงว่าจำนวนพลาดมหาศาลที่source pointไม่อาจอธิบายว่าโมเดลfit2แยกโจมตีทุกชนิดไม่ได้ทั้งหมด แต่มีoperating-point transferเกี่ยวข้องมากด้วย ส่วนต่างsource-oracleไม่ใช่causal decomposition

## 3. แม้ใช้งบtargetbenignเดียวกัน commonTCP/UDPยังมีจุดอ่อน

| โมเดล / family | Common-unmatched class | SourceRecall fit2→fit3 | OracleRecall fit2→fit3 |
|---|---|---:|---:|
{recall_table}

![Fixed common recall](./figures/03_common_recall.png)

AUCที่ดีขึ้นไม่ได้รับรองRecallที่งบFPต่ำ การเพิ่มอุปกรณ์ตัวที่สามช่วยคะแนนของกลุ่มคงที่ แต่ยังตรวจได้ไม่ครบในงบ1% การกลับไปfit3จึงยังไม่ใช่การแก้หัวข้อทั้งหมด

## 4. แยกการครอบคลุมinputจากการย้ายกลุ่ม

สามกลุ่มแบ่งทุกแถวครบ: matched_both (ตรงfit2และfit3), newly_covered_by_fit3 (ตรงเฉพาะfit3), common_unmatched (ไม่ตรงทั้งคู่) ดูcohort_summary.csv/cohort_comparison.csv จำนวนแถวในnewlycoveredแสดงผลครอบคลุมpatternของอุปกรณ์ที่เพิ่มมา แต่ห้ามใช้กลุ่มunmatchedคนละนิยามมาสรุปgeneralizationดีขึ้น ค่าสรุปหลักในงานนี้ใช้common_unmatchedเท่านั้น

## 5. RF11ทายชื่อคลาส

MacroF1เฉพาะtrueclassesที่อุปกรณ์มีsupport แบบargmaxไม่ขึ้นกับจุดตัด แยกจากAUCและRecallตรวจโจมตี:

| Family | MacroF1 fit2→fit3 |
|---|---:|
{type_table}

## ข้อเสนอขั้นถัดไป

1. **ปรับแบบการเลือกโมเดลให้รักษาความหลากหลายฝึกก่อน** ใช้fit3เป็นตัวเทียบหลักของรอบถัดไป แทนการลดfitเหลือ2เพื่อเพิ่มcalibrationอย่างเดียว ออกแบบการหมุนcalibration/cross-fittingภายในtrainโดยกันevaluationออกเสมอ ไม่รวมคะแนนคนละโมเดลแล้วถือว่าเป็นcutoffเดียว และไม่ใช้อุปกรณ์ที่โมเดลเคยfitเป็นcalibrationของโมเดลนั้น
2. เมื่อแบบการตรวจตรึงแล้ว ทดลองวิธีฝึก/คะแนนหรือค่าตั้งRFภายในtrainที่มุ่งcommon-unmatchedTCP/UDP โดยรักษา115features/ตัวเทียบและguardsเดิมในรอบแรก ปรับทีละปัจจัย ไม่ยกcutoffอย่างเดียว ไม่เริ่มจากเปลี่ยนสถาปัตยกรรมหรือรันหลายseedsเพื่อหวังผลที่ดี
3. ผ่านpilotทั้งFPRรายdevice/blockและRecallรายclass/common-unmatchedก่อน จึงตรวจหลายfolds/seeds แล้วยืนยันด้วยข้อมูลอิสระและตัวสกัดfeaturesก่อนใช้งานจริง

fit3เป็นbenchmarkที่มีหลักฐานดีกว่าfit2สำหรับcommonTCP/UDPในsubsetนี้ ไม่ใช่ข้อพิสูจน์ว่า3เป็นจำนวนที่ดีที่สุดหรือเพียงพอต่อproduction และยังไม่ได้ค้นRFconfigใหม่ทั้งหมดจากtrainในงานนี้

## ข้อจำกัดและตรวจรับ

จำนวนFP/FN/supportอาจนับแถวเดิมซ้ำข้ามfold/family/seed44 contextsไม่ใช่เหตุการณ์อิสระ ค่าเฉลี่ยcontextsภายในdeviceก่อนแล้วเฉลี่ยdevicesเท่ากัน กลุ่มไม่พบclassเป็นN/A ไม่ใช่0 ไม่ประเมินoutertest ไม่ใช้ผลนี้เลือกfamilyหรือเปลี่ยนthresholdเดิม ค่าตั้งRFทั้งสองรุ่นเคยเลือกจากVM

ตรวจlocks/rawdataset25/89,actualnestedfit identities,cal/heldalignment,fit-onlyreference masks,weightsร่วมกัน,parameters/modelsSHAs,sourcecutoffreproduction,oraclebudgets,independentcountsและAUCกับsklearnก่อนส่ง อ่านintegrity.jsonและ[protocol](../../FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md)
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detailed,encoding='utf-8')
    short=f'''# สรุปเทียบโมเดลฝึก2กับ3อุปกรณ์

**วิเคราะห์ข้อ1เสร็จแล้ว:** ตรวจครบ60คู่ โดยใช้แถวตรวจ ข้อมูลปกติสำหรับเลือกจุดตัด และกลุ่มinputไม่ซ้ำชุดเดียวกัน ผลชี้ว่าการเพิ่มอุปกรณ์ฝึกตัวที่สามช่วยแยกTCP/UDPดีขึ้น แต่ปัญหาจุดตัดข้ามอุปกรณ์ยังมีอยู่ทั้งสองรุ่น

## หลักฐานจากกลุ่มinputที่ไม่ซ้ำกับชุดฝึกทั้งสองรุ่น

| โมเดล / family | กลุ่ม | AUC ฝึก2→3อุปกรณ์ | คู่ที่ดีขึ้น | Supportประเมินซ้ำ |
|---|---|---:|---:|---:|
{auc_table}

AUCวัดความสามารถจัดอันดับคะแนนโดยไม่เลือกจุดตัด ค่าสูงขึ้นดีกว่า ไม่ใช่เปอร์เซ็นต์ตรวจจับ และไม่ใช่คะแนนทายชื่อ11คลาส ดังนั้นหลักฐานนี้ไม่ได้เกิดจากการปรับจุดตัดเพียงอย่างเดียว

## อีกปัญหาคือการย้ายจุดตัด

ตัวอย่างRF11baselineบนEcobee เมื่อใช้จุดตัดจากอุปกรณ์ต้นทาง ตรวจพลาดฝึก2/3อุปกรณ์ {case['source_one_FN_fit2']:,}/{case['source_one_FN_fit3']:,} แถว แต่เมื่อลองใช้benignของEcobeeเองเลือกจุดตัดเพื่อวินิจฉัย ลดเหลือ {case['target_benign_oracle_FN_fit2']:,}/{case['target_benign_oracle_FN_fit3']:,} แถว จึงมีปัญหาoperating pointร่วมด้วย ไม่ใช่ว่าfit2แยกโจมตีทุกชนิดไม่ได้ทั้งหมด

การลองจุดตัดจากปลายทางนี้ใช้ข้อมูลปกติซ้ำ จึงไม่ใช่ผลทดสอบอิสระและไม่นำไปใช้จริง แม้ให้งบเตือนผิด1%ทุกช่วงเดียวกัน กลุ่มcommonTCP/UDPของfit3ยังตรวจได้ไม่ครบ อ่านตารางRecallในรายงาน

## ควรทำอะไรต่อ

**ขั้นถัดไปที่แนะนำคือออกแบบวิธีเลือกโมเดลใหม่โดยรักษาชุดฝึก3อุปกรณ์เป็นตัวเทียบ และหมุนอุปกรณ์เลือกจุดตัดโดยแยกอุปกรณ์ตรวจเสมอ** การกัน2ตัวไว้calibrationจนเหลือ2ตัวfitทำให้การตรวจรุ่นใหม่มีผลจากชุดฝึกที่อ่อนลงปะปนอยู่ ข้อมูลนี้ยังไม่พิสูจน์ว่า3เป็นจำนวนที่ดีที่สุด

จากนั้นจึงทดลองปรับวิธีฝึก/คะแนนของcommonTCP/UDPตามแบบที่ตรึงไว้ก่อนรัน เมื่อผ่านทั้งเตือนผิดและRecallรายกลุ่มจึงขยายหลายfolds/seeds ยังไม่ควรขยายการทดลองเพียงเพราะค่าเฉลี่ยดูดี

ยังแยกไม่ได้ว่าที่ดีขึ้นมาจากจำนวนแถวหรือความหลากหลายของอุปกรณ์เท่าใด เพราะเพิ่มทั้งสองอย่างพร้อมกัน ต้องมีการฝึกแบบควบคุมแถวเท่ากันหากต้องการแยกสองสาเหตุนั้นโดยตรง งานนี้เป็นseed44/3folds ใช้ข้อมูลเดิม จึงยังไม่ปิดหัวข้อความเสถียรหรือรับรองโมเดลเต็มfit5

**ไม่มีการฝึกหรือทำนายใหม่ Datasetครบ9อุปกรณ์ โมเดล AE และจุดตัดเดิมไม่เปลี่ยน ไม่ประเมินoutertestเพิ่ม**

[รายงานละเอียดพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md) · [protocol](../../FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(short,encoding='utf-8');print(json.dumps(dict(status='reports_written',groups=groups,primary=primary)),flush=True)


if __name__=='__main__':main()
