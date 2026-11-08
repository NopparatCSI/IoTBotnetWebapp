from pathlib import Path
from collections import Counter
import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from .common import OUT,JOBS,key,verify,check
from .replay import selections_frozen,VARIANTS


def main():
    lock=verify();selections_frozen(lock)
    if read_json(OUT/'replay_completion.json')['status']!='complete_outer_development_replay':raise ValueError('Replay not complete')
    summaries=read_json(OUT/'policy_summary.json');novel=read_json(OUT/'novel_input_summary.json');guards=read_json(OUT/'outer_subgroup_guards.json');gates=read_json(OUT/'gate_results.json');inner=[];decisions=[]
    for j in JOBS:
        d=read_json(OUT/'selections'/key(j)/'selection.json');decisions.extend(dict(j,arm=a,**r) for a,r in d.items())
        for folder in sorted((OUT/'inner'/key(j)).iterdir()):
            for unit in sorted(folder.iterdir()):
                if not unit.is_dir():continue
                check(unit,lock);r=read_json(unit/'evaluation.json');inner.append(dict(job=key(j),arm=r['arm'],family=r['family'],evaluation_device=r['evaluation_device'],calibration_device=r['calibration_device'],fit_rows=read_json(folder/'split.json')['fit_rows'],evaluation_rows=r['metrics']['overall']['rows'],FPR=r['metrics']['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in r['metrics']['normal_blocks']),macro_attack_recall=r['metrics']['overall']['macro_attack_recall'],present_type_macro_F1=r['metrics']['types']['present_class_macro_f1'] if r['metrics']['types'] is not None else None,canonical_type_macro_F1=r['metrics']['types']['canonical']['macro_f1'] if r['metrics']['types'] is not None else None,absent_classes=r['metrics']['overall']['absent_classes'],fit_seconds=r['fit_seconds']))
    write_json(OUT/'inner_summary.json',inner);write_csv(OUT/'inner_summary.csv',inner);write_json(OUT/'selection_decisions.json',decisions)
    counts={a:dict(Counter(d['selected_family'] for d in decisions if d['arm']==a)) for a in ('binary','multiclass')};failed={a:dict(Counter(k for d in decisions if d['arm']==a for k,v in d['guards'].items() if not v)) for a in ('binary','multiclass')}
    held=[r for r in summaries if r['scope']=='conditional_held_block'];gatecounts={v:next(r['original_gate_passed_both'] for r in held if r['variant']==v) for v in VARIANTS};novelpasses={a:{v:sum(r['passed'] for r in guards if r['arm']==a and r['variant']==v) for v in VARIANTS} for a in ('binary','multiclass')}
    findings=dict(status='complete',jobs=3,folds=[1,4,5],seeds=[44],inner_splits=15,new_inner_forests=60,reused_full_model_pool=True,new_full_models=0,
        selection_counts=counts,failed_inner_guards=failed,outer_original_gate_counts=gatecounts,outer_subgroup_guard_counts=novelpasses,held_results=held,
        conditional_comparison=True,historical_VM_selected_configurations=True,test_inference=False,dataset_modified=False,old_models_replaced=False,AE_modified=False)
    extrema=[]
    for arm in ('binary','multiclass'):
        for family in ('baseline','weighted'):
            rs=[r for r in inner if r['arm']==arm and r['family']==family]
            worst=max(rs,key=lambda r:r['FPR'])
            extrema.append(dict(arm=arm,family=family,maximum_device_FPR=worst['FPR'],worst_job=worst['job'],worst_device=worst['evaluation_device'],calibration_device=worst['calibration_device'],device_FPR_failures=sum(r['FPR']>.012 for r in rs),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in rs),rounds=len(rs)))
    findings['inner_absolute_FPR_diagnostics']=extrema
    write_json(OUT/'findings.json',findings)
    names={'baseline':'เดิม','VM_selected_v3':'เลือกด้วยVMรุ่น3','inner_selected_v4':'เลือกข้ามtrainรุ่น4'};arms={'binary':'Binary','multiclass':'RF11'}
    table='\n'.join(f"| {arms[r['arm']]} / {names[r['variant']]} | {r['mean_device_FPR']*100:.4f}% | {r['worst_block_FPR']*100:.4f}% | {r['mean_device_macro_recall']*100:.4f}% | {r['FP']:,} | {r['FN']:,} |" for r in held)
    guard_names={'absolute_block_FPR':'เตือนผิดบางช่วงเกิน 2%','absolute_device_FPR':'เตือนผิดบางอุปกรณ์เกิน 1.2%','overall_class_recall':'Recall บางคลาสลดเกิน 1 จุดเปอร์เซ็นต์','unmatched_class_recall':'Recall กลุ่ม input ไม่ซ้ำลดเกิน 1 จุดเปอร์เซ็นต์','type_macro_F1':'คะแนนจำแนกชนิดลดเกิน 1 จุดเปอร์เซ็นต์','target_coverage':'ข้อมูลคลาสเป้าหมายไม่พอ','useful':'ตรวจโจมตีไม่ได้','overall_macro_recall':'Macro Recall ลดเกิน 0.1 จุดเปอร์เซ็นต์'}
    choices='\n'.join(f"| {d['fold_id']} / {d['seed']} / {arms[d['arm']]} | {d['selected_family']} | {', '.join(guard_names[k] for k,v in d['guards'].items() if not v) or ('เงื่อนไขครบ แต่เป้าหมายไม่ดีขึ้น' if not d['objective_improved'] else 'ผ่าน')} |" for d in decisions)
    novel_table='\n'.join(f"| {arms[a]} / {c} | "+' | '.join(f"{next(r['equal_device_recall'] for r in novel if r['scope']=='conditional_held_block' and r['arm']==a and r['class_id']==c and r['variant']==v)*100:.2f}%" for v in VARIANTS)+f" | {next(r['support'] for r in novel if r['scope']=='conditional_held_block' and r['arm']==a and r['class_id']==c and r['variant']=='baseline'):,} |" for a in ('binary','multiclass') for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain'))
    differences=[]
    for arm in ('binary','multiclass'):
        previous=next(r for r in held if r['arm']==arm and r['variant']=='VM_selected_v3')
        current=next(r for r in held if r['arm']==arm and r['variant']=='inner_selected_v4')
        differences.append(dict(arm=arm,FP_change=current['FP']-previous['FP'],FN_change=current['FN']-previous['FN'],FPR_change_pp=100*(current['mean_device_FPR']-previous['mean_device_FPR'])))
    findings['paired_outer_change_vs_VM_v3']=differences
    write_json(OUT/'findings.json',findings)
    changes='\n'.join(f"- {arms[r['arm']]}: FP เปลี่ยน {r['FP_change']:+,} ครั้ง, FN เปลี่ยน {r['FN_change']:+,} ครั้ง และ FPR เฉลี่ยเปลี่ยน {r['FPR_change_pp']:+.4f} จุดเปอร์เซ็นต์" for r in differences)
    inner_table='\n'.join(f"| {arms[r['arm']]} / {r['family']} | {r['maximum_device_FPR']*100:.2f}% | {r['device_FPR_failures']}/{r['rounds']} | {r['block_FPR_failures']}/{r['rounds']} |" for r in extrema)
    all_baseline=all(d['selected_family']=='baseline' for d in decisions)
    outcome=('ทั้ง 6 การตัดสินใจเลือก baseline กลับมา เพราะรุ่นถ่วงน้ำหนักยังไม่ผ่านข้อกำหนดข้ามอุปกรณ์ครบทุกข้อ วิธีเลือกใหม่จึงช่วยปฏิเสธรุ่นที่ยังไม่เสถียร แต่ยังไม่ใช่การปรับโมเดลให้แม่นขึ้นโดยรวม' if all_baseline else 'วิธีเลือกใหม่เลือก family จากอุปกรณ์ในชุด train เท่านั้น ผลแต่ละแขนและข้อแลกเปลี่ยนแสดงด้านล่าง ยังไม่ถือว่าผ่านการรับรองใช้งานจริง')
    summary=f'''# ผลทดลองเลือกโมเดลข้ามอุปกรณ์ภายในชุด train — รุ่น 4

{outcome}

ทดลองนำร่องครบ **3 fold (01/04/05), seed 44** หมุนตรวจ 5 อุปกรณ์ต่อ fold และฝึกโมเดลย่อยใหม่รวม **60 โมเดล** ยังไม่ขยายเป็น 27 งาน

## เปลี่ยนวิธีเลือกอย่างไร

จากเดิมที่เลือกด้วย validation เพียงอุปกรณ์เดียว รอบนี้นำ 5 อุปกรณ์ในชุด train มาแบ่งเป็น **3 อุปกรณ์ฝึก / 1 อุปกรณ์เลือกจุดตัด / 1 อุปกรณ์ตรวจ** แล้วหมุนตัวที่ตรวจจนครบทั้ง 5 อุปกรณ์

รอบนี้เปลี่ยนเฉพาะวิธีเลือก **baseline กับ weighted** โดยคงค่าตั้ง RF เดิมร่วมกัน เพื่อดูผลของวิธีเลือกโดยเฉพาะ ค่าตั้งเดิมเคยถูกเลือกจาก validation มาก่อน จึงยังไม่ใช่การเลือกค่าตั้งโมเดลทั้งหมดใหม่ภายใน train

ใช้ข้อมูลปกติเท่านั้นในการเลือกจุดตัด ตัวที่ฝึก ตัวที่เลือกจุดตัด และตัวที่ตรวจเป็นคนละอุปกรณ์กัน การคำนวณน้ำหนักและการตรวจ input ซ้ำอ้างเฉพาะแถวที่ฝึกจริงในรอบย่อยนั้น คลาสที่อุปกรณ์ไม่มีรายงานว่าไม่มีข้อมูล ไม่คิดเป็นคะแนนศูนย์

## ผลการเลือก

| Fold / seed / โมเดล | รุ่นที่เลือก | เงื่อนไขที่รุ่นถ่วงน้ำหนักไม่ผ่าน |
|---|---|---|
{choices}

เลือก weighted: Binary **{counts['binary'].get('weighted',0)}/3** และ RF11 **{counts['multiclass'].get('weighted',0)}/3** การกลับมาใช้ baseline ไม่ได้แปลว่า baseline ผ่านเงื่อนไขความเสถียรทุกข้อ

## เทียบกับวิธีเลือกเดิมบน 3 งานเดียวกัน

Binary คือแยกปกติ/โจมตี ส่วน RF11 คือแยกปกติและชนิดโจมตีรวม 11 คลาส ตารางนี้เป็นความสามารถตรวจจับโจมตีของแต่ละโมเดล FP คือปกติที่เตือนผิด และ FN คือโจมตีที่ตรวจไม่พบ

| โมเดล / วิธีเลือก | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall ตรวจโจมตี | FP | FN |
|---|---:|---:|---:|---:|---:|
{table}

การเปลี่ยนแปลงเมื่อเทียบวิธีเลือกด้วย validation อุปกรณ์เดียวของรุ่น 3:

{changes}

การกลับไปใช้ baseline ช่วย RF11 ในการเปรียบเทียบนี้ แต่ Binary สูญเสียประโยชน์ของรุ่นถ่วงน้ำหนัก จึงยังไม่ควรใช้ผลนำร่องนี้สรุปว่าวิธีเลือกใหม่ดีกว่าทั้งสองโมเดล

ผ่านเกณฑ์หลักทั้ง Binary และ RF11: baseline **{gatecounts['baseline']}/3**, วิธีเลือกเดิม **{gatecounts['VM_selected_v3']}/3**, วิธีเลือกใหม่ **{gatecounts['inner_selected_v4']}/3** จำนวนนี้เปรียบเทียบภายใน 3 งานเดียวกันเท่านั้น

## สิ่งที่พบจากการตรวจภายใน train

| โมเดล / รุ่น | FPR ของอุปกรณ์ที่แย่ที่สุด | รอบที่ FPR อุปกรณ์เกิน 1.2% | รอบที่มีช่วง FPR เกิน 2% |
|---|---:|---:|---:|
{inner_table}

ตัวเลขส่วนนี้มาจากโมเดลย่อยที่ฝึกเพียง 3 อุปกรณ์และเลือกจุดตัดจากอีก 1 อุปกรณ์ จึงไม่ใช่ FPR ของโมเดลเต็มที่ฝึก 5 อุปกรณ์ พบปัญหาการถ่ายโอนข้ามอุปกรณ์ทั้ง baseline และ weighted การเปลี่ยนวิธีเลือกอย่างเดียวยังไม่แก้สาเหตุนี้

## ข้อมูลโจมตีที่ input ไม่ตรงกับแถวฝึกของโมเดลเต็ม

| โมเดล / คลาส | Baseline | วิธีเลือกเดิม | วิธีเลือกใหม่ | จำนวนครั้งประเมิน |
|---|---:|---:|---:|---:|
{novel_table}

ตัวเลขเป็น Recall เฉลี่ยเท่ากันระหว่างอุปกรณ์ที่มีข้อมูล อ้างแถวฝึกจริงของโมเดลเต็ม 5 อุปกรณ์ และอาจประเมินแถวเดิมซ้ำข้าม fold ไม่ใช่จำนวนเหตุการณ์อิสระ เกณฑ์ไม่ให้ Recall กลุ่มนี้ลดเกิน 1 จุดเปอร์เซ็นต์ผ่าน Binary {novelpasses['binary']['VM_selected_v3']}/3 → {novelpasses['binary']['inner_selected_v4']}/3 และ RF11 {novelpasses['multiclass']['VM_selected_v3']}/3 → {novelpasses['multiclass']['inner_selected_v4']}/3 เมื่อเทียบ baseline เดียวกัน

## ข้อสรุปและขั้นถัดไป

เก็บวิธีตรวจข้ามอุปกรณ์นี้ไว้เป็นด่านตรวจรุ่นใหม่ แต่ยังไม่แทนโมเดลเดิมหรือขยายทดลองเต็ม ขั้นถัดไปควรตรวจคู่ **อุปกรณ์เลือกจุดตัด → อุปกรณ์ตรวจ** ที่ FPR สูง และกรณีที่ Recall ลด เพื่อออกแบบการเลือกเกณฑ์จากหลายอุปกรณ์ภายใน train โดยกำหนดวิธีและเงื่อนไขก่อนทดลองรุ่นถัดไป

ผลนี้ยังเป็นการศึกษาวิธีเลือก baseline/weighted โดยใช้ค่าตั้ง RF ที่เคยเลือกจาก validation มาก่อน ไม่ใช่การค้นค่าตั้งใหม่จาก train อย่างเดียว หลังตรึงผลเลือกทั้ง 3 งานแล้วจึงนำผล development เดิมของโมเดลเต็มมาเทียบ ไม่ได้ทำนายชุดภายนอกใหม่ และไม่ใช่การทดสอบอิสระครั้งใหม่ มีเพียง seed เดียวจึงยังสรุปความเสถียรทุก seed ไม่ได้

**Dataset, labels, 115 features, AE และไฟล์โมเดลเดิมไม่เปลี่ยน ไม่ประเมิน outer test เพิ่ม** ตรวจความครบถ้วนใน integrity.json และอ่าน [รายงานละเอียดพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(summary,encoding='utf-8')
    transfer_pairs='\n'.join(f"| {arms[r['arm']]} / {r['family']} | {r['worst_job']} | {r['calibration_device']} | {r['worst_device']} | {r['maximum_device_FPR']*100:.2f}% |" for r in extrema)
    type_table='\n'.join(f"| {names[r['variant']]} | {r['method']} | {r['mean_device_macro_F1']*100:.4f}% |" for r in read_json(OUT/'RF11_type_summary.json') if r['scope']=='conditional_held_block')
    detail=f'''# Inner train-device family selection v4

[Protocolก่อนรัน](../../RF_INNER_DEVICE_V4_PROTOCOL_TH.md) และexperiment_lock.jsonตรึง3jobs/15splits/60innerforests,metadata-onlysplitassignment,guardsและobjectiveก่อนfit ตรวจ10unittestsก่อนรัน

## Inner validation

3actualtrain-devicesfit,1innercalibrationbenign-only,1full-deviceinnerheld หมุนครบ5ต่อjob ทุกrequestมีoriginalouterrole=train fitrowidentitiesมาจากrow_manifestเดิม Fullheldเพิ่มเฉพาะการประเมินภายในtrainไม่เพิ่มfitrows

![Inner transfer](./figures/01_inner_transfer.png)

classcoverageและsupportอยู่inner_summary.csv/evaluation.json NonMiraiheldไม่ถูกคิดmissingclassesเป็น0 ทุกmodelfitยังมีครบ11classes ตัวอ้างhash32สร้างจาก3fitเท่านั้นและweightsrecomputeภายในfitfile ไม่มีfrequencyของheldหรือcalibrationในweights

คู่การถ่ายโอนจุดตัดที่มี FPR สูงสุดภายใน train ของแต่ละรุ่น:

| โมเดล / รุ่น | งาน | อุปกรณ์เลือกจุดตัด | อุปกรณ์ตรวจ | FPR อุปกรณ์ตรวจ |
|---|---|---|---|---:|
{transfer_pairs}

ผลนี้ระบุอาการการถ่ายโอนข้ามอุปกรณ์ ยังไม่แยกเชิงสาเหตุว่ามาจากคุณลักษณะ ความหลากหลายของอุปกรณ์ฝึกที่ลดลง หรือวิธีเลือกจุดตัดเพียงอุปกรณ์เดียว ต้องทดลองแยกปัจจัยก่อนสรุปสาเหตุ

สูตรoverallMacroRecallguardเฉลี่ยdevicesที่มีsupportภายในแต่ละclassก่อน แล้วเฉลี่ยattackclasses ส่วนnovelobjectiveใช้เฉพาะdevice/class support>=20 ดู [คำชี้แจงลำดับaggregation](./AGGREGATION_NOTE_TH.md) ซึ่งระบุสูตรในsource lockเดิม ไม่ได้แก้สูตรหรือผลหลังfit

## Choices

| Job / แขน | Selected family | Failed guards |
|---|---|---|
{choices}

![Choices](./figures/02_selection.png)

Integerrecallguardภายในใช้alertloss<=floor(.01*support+1e-12) ต่างจากการลบfloatที่อาจทำให้loss1ppพอดีถูกอ่านว่าเกิน Outerreplayยังใช้v3guardsemanticsเดิมไม่เปลี่ยนผลรุ่นก่อน

## Outer replay

| แขน / วิธี | Mean FPR | Worst FPR | Macro Recall | FP | FN |
|---|---:|---:|---:|---:|---:|
{table}

![Replay](./figures/03_outer_replay.png)

ทุกrowcopyจากsealedv3baseline/weightedmodelsที่familyเลือกตรงกันตามjob/arm มีpoolmetricsSHAผูกไว้ ไม่มีouterrecalibrationหรือinferenceใหม่ Per-armoriginalgateถูกประกอบและตรวจrecountด้วยกฎเดิม Modelpoolเดิมไม่เปลี่ยนและเคยเห็นdevelopmentoutcomesมาก่อน

RF11: คะแนนจำแนกชื่อคลาส (แยกจาก Recall ตรวจโจมตีในตารางด้านบน)

| วิธีเลือก | วิธีตัดสินชื่อ | Macro F1 เฉลี่ยอุปกรณ์ |
|---|---|---:|
{type_table}

argmax เลือกคลาสที่ได้คะแนนสูงสุด ส่วน gated ใช้จุดตัดตรวจโจมตีร่วมด้วย นิยามผลภายนอกคงเดิมตามรุ่น 3; present-class F1 ใช้เฉพาะ guard ภายในที่มีอุปกรณ์บางตัวไม่ครบ 11 คลาส

## Novel input recall

| Arm / class | Baseline | VM-v3 | Inner-v4 | Support |
|---|---:|---:|---:|---:|
{novel_table}

![Unmatched](./figures/04_unmatched.png)

Raregroupsมีขนาดเล็กและอาจซ้ำข้ามfold support/N/Aต้องอ่านควบคู่ Originalgateและadditionalnovelguardแยกกัน ไม่เรียกการfallbackหรือFPที่ลดพร้อมFNเพิ่มว่าชนะทุกด้าน

## ข้อจำกัดและตรวจรับ

FixedRFconfigurationsมีhistoricalVMselectionและpoolfullmodelsเป็นv3เดิม จึงเป็นconditionalstudyของfamilyselectionเท่านั้น Innertrain3ต่างจากfulltrain5,classdiversityอาจลดลง ตรวจclassificationMacroF1เฉพาะclassที่heldมีsupportและcanonical11แยก ไม่มีclaimfresh/unbiasedfinaltestหรือpopulationcoverageจาก3jobs/seed44

ตรวจsource locks,rawdataset25/89,SHAmodelpoolเดิม,fit/cal/helddeviceisolation,actualrowsและinnerreferences,weightnormalization,modelparameters/probabilityroundtrip,calibrationcounts,heldcounts/presentF1,selectionreproductionและexactoutercopyในintegrity.json ภาพตรวจด้วยตาก่อนส่ง ไม่ขยาย9/27หรือปรับAE/architectureโดยอัตโนมัติ
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(detail,encoding='utf-8');print(json.dumps(dict(status='reports_written',choices=counts,gates=gatecounts)),flush=True)


if __name__=='__main__':main()
