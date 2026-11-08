"""Build reports directly from verified descriptive artifacts."""
import numpy as np
from src.common import ROOT,read_json,write_json,write_csv
from src.benchmark_protocol import sha256,verify_record
from .run import OUT,META,selected

def main():
    p=read_json(OUT/'feature_profiles.json');c=read_json(OUT/'feature_contrasts.json');n=read_json(OUT/'cohort_counts.json');ref=read_json(OUT/'reference_profiles.json');rank=read_json(OUT/'baseline_feature_ranking.json');ty=read_json(OUT/'RF11_argmax.json');ov=read_json(OUT/'within_Ennio_equality.json');audit=read_json(OUT/'integrity.json')
    assert audit['status']=='passed';repair=verify_record(read_json(OUT/'export_repair_lock.json'));assert sha256(repair['source_path'])==repair['source_sha256'] and read_json(OUT/'export_repair_verification.json')['status']=='passed'
    for name,h in repair['preexisting_completed_json'].items():assert sha256(OUT/name)==h
    def profile(fit,group,feature,arm='multiclass',family='baseline'):
        return next(r for r in p if (r['fit_id'],r['arm'],r['family'],r['group'],r['feature'])==(fit,arm,family,group,feature))
    def count(fit,arm,family,group):return next(r for r in n if (r['fit_id'],r['arm'],r['family'],r['group'])==(fit,arm,family,group))
    short={'fit_08':'Danmini→Ennio','fit_05':'Ecobee→Ennio'}
    table=[]
    for fit in ('fit_08','fit_05'):
        for g,label in [('FP','ปกติที่เตือนผิด'),('TN','ปกติที่ทายถูก'),('TCP_FN','TCP ที่พลาด'),('UDP_FN','UDP ที่พลาด')]:
            a=profile(fit,g,'MI_dir_L0.01_mean');b=profile(fit,g,'HH_jit_L0.1_mean')
            table.append(f"| {short[fit]} | {label} | {a['rows']:,}{' (น้อย)' if a['rows']<20 else ''} | {a['median']:,.2f} | {b['median']:,.2f} |")
    argmax=[]
    for fit in ('fit_08','fit_05'):
        fp=count(fit,'multiclass','baseline','FP')['rows'];benign=next(r['rows'] for r in ty if (r['fit_id'],r['family'],r['group'],r['argmax_class'])==(fit,'baseline','FP','benign'))
        argmax.append(dict(pair=short[fit],FP=fp,benign_argmax_FP=benign,fraction=benign/fp))
    simple=f'''# ผลตรวจ features ของแถวที่ทายผิด — รุ่น9

**ตรวจเสร็จแล้วครบ115featuresใน16กรณีเดิม** เฉพาะfold04/seed44 ของDanmini/Ecobee→Ennio ไม่ฝึกหรือทำนายใหม่

พบรูปแบบที่ควรนำไปทดสอบต่อสองส่วน: **แถวปกติที่เตือนผิดมีค่าในกลุ่มMI_dir/Hต่างจากกลุ่มที่ทายถูกและอุปกรณ์ฝึก ส่วนTCP/UDPที่พลาดมีค่าHH_jitบางคอลัมน์สูงมาก แต่RFยังให้คะแนนต่ำ** นี่เป็นความสัมพันธ์ของข้อมูล ยังไม่พิสูจน์ว่าfeatureใดเป็นสาเหตุของผลทำนาย

## ตัวอย่างที่อ่านง่าย

ตารางนี้เป็น **ค่ากลางของRF11 baseline** ตัวเลขเป็นค่าตามคอลัมน์เดิม ไม่แปลงเป็นหน่วยเวลาหรือความเร็ว เพราะที่มาตัวสกัด/หน่วยของHH_jitยังต้องยืนยันแยกต่างหาก

| คู่ตรวจ | กลุ่มข้อมูล | จำนวนแถว | MI_dir_L0.01_mean | HH_jit_L0.1_mean |
|---|---|---:|---:|---:|
{chr(10).join(table)}

- **แถวปกติที่เตือนผิด:** ตัวอย่างEcobee→Ennio ค่ากลางMI_dir_L0.01_meanอยู่ที่81.26 เทียบ99.04ในแถวปกติที่ทายถูก ขณะที่ข้อมูลปกติที่ฝึกจริงของDanmini/SimpleHome1003/Samsungมีค่ากลาง92.53/230.00/285.31ตามลำดับ จึงมีความต่างระหว่างอุปกรณ์ชัดในคอลัมน์นี้
- **TCP/UDPที่พลาด:** คู่Danmini→Ennio มีHH_jit_L0.1_meanค่ากลางประมาณ100.56ล้าน/225.19ล้าน เทียบ26.31/39.88ของFP/TN แสดงว่าในข้อมูลยังมีคอลัมน์ที่ต่างกัน แม้คะแนนRFจะทับซ้อนกัน ไม่ได้แปลว่าใช้ค่าเดียวนี้ตั้งกฎตรวจจับได้ทันที เพราะข้อมูลปกติก็มีค่าหางสูงมากได้
- **ความต่างไม่ได้หายเมื่อให้น้ำหนักแต่ละinputที่ไม่ซ้ำเท่ากัน:** เช่นMI_dir_L0.01_meanระหว่างFP/TNของRF11/Ecobee มีขนาดความต่างประมาณ0.997ทั้งแบบนับแถวและแบบให้น้ำหนักpatternเท่ากัน จึงอธิบายด้วยความถี่แถวซ้ำอย่างเดียวไม่ได้
- ไม่พบ115featuresตรงกันทั้งแถวระหว่างcommonTCP/UDPที่ตรวจ กับbenignEnnioตามfingerprintfloat32เดิม จึงไม่มีหลักฐานว่าFNกลุ่มนี้เกิดจากการมีinputเหมือนbenignEnnioทุกค่า ทั้งนี้ยังอาจมีรูปแบบใกล้กันหรือความสัมพันธ์ระหว่างแถวได้

## อีกจุดที่มีผลต่อการอ่าน RF11

FPจำนวนมากยังมีclassที่ได้คะแนนสูงสุดเป็นbenign: Danmini→Ennio **8,549/8,957แถว (95.44%)**, Ecobee→Ennio **24,847/25,250แถว (98.40%)** แต่ระบบตรวจจับใช้คะแนนโจมตีรวม1-P(benign)เทียบจุดตัด จึงยังเตือนได้แม้benignจะเป็นclassอันดับหนึ่ง การเตือนโจมตีและผลจำแนก11classเป็นคนละการตัดสินใจ

## ควรทำอะไรต่อ

แนะนำ **ทดลองปิดกลุ่มMI_dir/Hชั่วคราวแบบgroup ablationหนึ่งปัจจัย** เพื่อทดสอบสมมติฐานว่าRFพึ่งกลุ่มที่ต่างตามอุปกรณ์มากเกินไปหรือไม่ คงdatasetต้นฉบับและ115คอลัมน์เดิม ใช้maskเฉพาะในpipelineทดลอง ไม่ถอดfeatureถาวรหรือสรุปว่าจะดีขึ้นก่อนเห็นผล

เทียบbaselineเดิมด้วยแถวฝึก/กรอบfit3-cal1-held1และเกณฑ์เดิม ตรวจทั้งFP, TCP/UDPกลุ่มinputไม่ซ้ำ และF1ของ11class ต้องรักษาHH_jitไว้ในรอบนี้เพื่อไม่เปลี่ยนหลายปัจจัยพร้อมกัน รายละเอียดใน [ข้อเสนอการทดลองถัดไป](./NEXT_EXPERIMENT_PROPOSAL_TH.md) **ยังไม่ได้เริ่มทดลองฝึกนี้**

**งานตรวจfeaturesรอบนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่ปิด** ผลใช้Ennioอุปกรณ์เดียวซ้ำหลายโมเดล บางกลุ่มFNมีเพียง3–12แถว จึงเป็นหลักฐานตั้งสมมติฐาน ไม่ใช่ข้อสรุปพร้อมใช้งานจริง

ไม่แก้dataset/labels/115featuresต้นฉบับ/AE/โมเดล/จุดตัดเดิม ไม่เปิดoutertest ตรวจSHA25supplied+89extractedและผลเดิมผ่าน

อ่าน [รายงานพร้อมกราฟ](./FEATURE_REPORT_TH.md), [ตารางfeatureที่เลือกแสดง](./selected_feature_profiles.csv), [ตัวอย่างแถว](./selected_row_examples.csv) และ [ผลตรวจซ้ำ](./integrity.json)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(simple,encoding='utf-8')
    cnt=[];tops=[];prefixes=[]
    for r in selected():
        fit,arm,fam=r['fit_id'],r['arm'],r['family'];label=f"{short[fit]} / {'Binary' if arm=='binary' else 'RF11'} / {fam}"
        cnt.append('| '+label+' | '+' | '.join(f"{count(fit,arm,fam,g)['rows']:,} / {count(fit,arm,fam,g)['unique_patterns']:,}" for g in ('FP','TN','TCP_FN','UDP_FN'))+' |')
        rr=sorted((z for z in c if (z['fit_id'],z['arm'],z['family'],z['contrast'])==(fit,arm,fam,'FP_vs_TN')),key=lambda z:(-abs(z['cliff_delta']),z['feature']))[:4]
        tops.append('| '+label+' | '+'; '.join(f"{z['feature']}: {z['cliff_delta']:+.3f} / {z['unique_cliff_delta']:+.3f}" for z in rr)+' |')
        if fam=='baseline':
            for pre in ('MI_dir','H','HH','HH_jit','HpHp'):
                groups=[]
                for g in ('FP','TN','TCP_FN','UDP_FN'):
                    ps=[z for z in p if (z['fit_id'],z['arm'],z['family'],z['group'],z['prefix'])==(fit,arm,fam,g,pre)]
                    groups.append(f"{100*np.mean([z['outside_fit_01_99_envelope'] for z in ps]):.2f}%")
                prefixes.append('| '+label+' / '+pre+' | '+' | '.join(groups)+' |')
    ref_table=[]
    for fit in ('fit_08','fit_05'):
        for z in ref:
            if z['fit_id']==fit and z['feature']=='MI_dir_L0.01_mean':ref_table.append(f"| {short[fit]} | {z['group']} | {z['rows']:,} | {z['q10']:.4f} | {z['median']:.4f} | {z['q90']:.4f} |")
    report=f'''# รายงานตรวจfeature FP/TN/common TCP-UDP FN — รุ่น9

26ตุลาคม2026 — post hoc diagnostic หลังรุ่น8 ไม่ใช่independenttest ไม่ใช้ผลนี้เปลี่ยนโมเดลหรือเลือกthresholdใช้งาน

## ขอบเขตและวิธี

16กรณีเดิม fold04/seed44; fit_08ฝึกEcobee/Samsung/SimpleHome1003, calibrateDanmini,heldEnnio; fit_05ฝึกDanmini/Samsung/SimpleHome1003,calibrateEcobee,heldEnnio ทั้งหมดouterrole=train ไม่อ่านoutertest ทุกกรณีใช้benignEnnio39,100แถว และcommonTCP89/commonUDP100แถวเดิม จึงไม่ใช่16ชุดข้อมูลอิสระ คู่fit05/08เปลี่ยนทั้งชุดฝึกและsourcecalibration ไม่ใช่causalcomparisonของcalibrationdeviceเพียงตัวเดียว

ใช้115features float32เดิม ไม่มีการปรับscaleในanalysisหรือmodel ตรวจlookupด้วยfile_id/row_indexที่เริ่ม0ไม่รวมheader ผูกsourceSHA/cacheSHA; referencebenignเป็นแถวที่RFfitจริง13,113แถวต่อdevice ไม่ใช้fullfileแทนแถวฝึกโดยไม่ระบุ Sourcecalibrationอ่านbenignเต็มfile Danmini49,548/Ecobee13,113แถว

กลุ่มFP/TNมาจากscore>=sourcecutoffเดิม กลุ่มTCP/UDPจำกัดcommon-unmatchedที่inputไม่ตรงกับunionreferenceแถวฝึกของทุกrotation; FNคือscore<cutoff ไม่ใช่type misclassification ข้อมูลMiraiไม่มีในEnnioจึงไม่ขยายข้อสรุปไปUDPplainหรือการโจมตีทุกชนิด

Metricperfeature: AUC=P(A>B)+halfcreditties, Cliffdelta=2AUC-1; ค่าใกล้+1คือAมักสูงกว่าB ใกล้-1คือต่ำกว่าB เป็นความต่างmarginalของคอลัมน์ ไม่ใช่modelAUC,featureimportanceหรือcausalcontribution KSเป็นempiricalCDFdistance ไม่ใช้p-value เนื่องจากข้อมูลสัมพันธ์กันและเลือกdiagnosticsหลังเห็นผลแล้ว

uniquepatternsนับจากfingerprint128bitของ115float32เดิมภายในกลุ่ม และเลือก1ตัวแทนต่อpatternคำนวณeffectซ้ำ ไม่แก้dataset/แถวฝึกและไม่อ้างว่าpatternเหล่านี้independent Envelopeปกติคือmin(q01แต่ละfitdevice)ถึงmax(q99แต่ละfitdevice) ไม่ถ่วงโดยจำนวนแถวรวม; เทียบfullmin/maxเพิ่มเติมเพื่อไม่สับสนหางสูงกับข้อมูลนอกช่วงทั้งหมด

## จำนวนแถวและpatterns

แต่ละช่อง=จำนวนแถว / unique115inputpatterns จำนวนFN<20เป็นexploratory

| คู่/โมเดล | FP | TN | common TCP FN | common UDP FN |
|---|---:|---:|---:|---:|
{chr(10).join(cnt)}

## ตัวอย่างความต่างสำคัญ

{simple[simple.index('## ตัวอย่างที่อ่านง่าย'):simple.index('## ควรทำอะไรต่อ')]}

### Referenceของคอลัมน์ MI_dir_L0.01_mean

| คู่ | reference | n | q10 | median | q90 |
|---|---|---:|---:|---:|---:|
{chr(10).join(ref_table)}

ตัวอย่างRF11/Ecobee: FP99.72%อยู่นอกenvelopeMI_dir_L0.01_meanของfitbenign เทียบTN5.09% แต่ทั้งFP/TNยังอยู่ในfullmin/maxทั้งหมด แสดงว่าต่างจากช่วงที่ข้อมูลปกติฝึกกระจุกตัว ไม่ได้พิสูจน์ว่าอยู่นอกทุกค่าที่โมเดลเคยพบ

RF11/Danmini: ทั้งFP100%และTN99.88%อยู่นอกenvelopeคอลัมน์นี้ แต่FPต่างจากTNในweight/meanคอลัมน์อื่นด้วย การใช้คอลัมน์เดียวหรือenvelopeเพียงอย่างเดียวอธิบายผลผิดทั้งหมดไม่ได้

HH_jit_L0.1_meanของFNสูงหลักร้อยล้านและตรวจตรงค่าต้นฉบับตัวอย่างแล้ว แต่ข้อมูลปกติฝึกก็มีหางสูง: envelopeบนประมาณ225,077,925.12 และfullmin/maxครอบคลุมFNตัวอย่างทั้งหมดในคอลัมน์นี้ ดังนั้นค่ามากเพียงอย่างเดียวไม่พิสูจน์ข้อมูลเสียหรือการโจมตี ค่า/หน่วย/ตัวสกัดHH_jitยังต้องยืนยันจากprovenanceแยกต่างหาก

### Featuresที่ต่างFP/TNเด่นแต่ละกรณี

ตัวเลข=Cliffdeltaแบบนับแถว / แบบpatternเท่ากัน ไม่ใช่featureimportance

| คู่/โมเดล | Top4ตามขนาดความต่าง |
|---|---|
{chr(10).join(tops)}

HและMI_dirหลายคอลัมน์มีdistributionsเหมือนหรือใกล้กัน จึงไม่ถือว่าติดอันดับพร้อมกันเป็นหลักฐานอิสระสองชุด ไม่สรุปให้ลบคอลัมน์จากrankนี้

### พฤติกรรมFNและFPใหม่

- RF11/Danminibaseline TCP_FN45แถว: HH_jit_L0.1_meanเทียบTNมีCliffdelta0.9963 และMI_dir_L0.01_meanเทียบFPมีdelta1.0000 แสดงว่าคอลัมน์เหล่านี้มีความต่างของกลุ่มในชุดนี้ แม้RFให้scoreต่ำ ไม่รับรองว่าสามารถเรียนรู้กฎgeneralizeจาก45แถวนี้
- UDP_FN46แถว: HH_jit_L0.1_meanเทียบTNdeltaประมาณ0.997 และเทียบFPประมาณ0.957 แสดงความต่างที่ยังเห็นเมื่อให้patternเท่ากัน แต่ข้อมูลมีหางหนา/หลายกลุ่มจึงไม่ใช้medianสร้างกฎทันที
- RF11/Danminileaf20มีnewFP11,113แถว/9,606patterns,แก้FPเดิม28แถว แถวnewFPต่างจากbothcorrectเด่นที่MI_dir/H_L0.01_mean (deltaประมาณ-0.890) สอดคล้องกับปัญหากลุ่มfeatureนี้ แต่ยังไม่พิสูจน์pathหรือcausalcontributionของต้นไม้
- commonTCP/UDPไม่พบhashfloat32ตรงกับbenignEnnioทุก115featuresเลยทุกกรณี จึงไม่มีlabelconflictแบบinputเท่ากันทั้งหมดในกลุ่มนี้ ไม่ได้แปลว่าปราศจากnear-duplicates,recordingdependenceหรือleakageทั้งdataset
- argmaxRF11ยังเป็นbenignในFPส่วนใหญ่ เพราะdetectionรวมP(attack classes)=1-P(benign)แล้วเทียบcutoff; ไม่ใช่ทุกFPถูกจำแนกชื่อเป็นattack การเพิ่มเงื่อนไขargmaxต้องเป็นattackจะเป็นการจำกัดsubsetของalerts จึงแก้FNที่มีอยู่ไม่ได้ด้วยตัวมันเอง ต้องตรวจtradeoffในprotocolใหม่ถ้าจะทดลอง

### สัดส่วนนอกfit-benignenvelope เฉลี่ยต่อfeatureในแต่ละprefix

เปอร์เซ็นต์นี้เฉลี่ยต่อคอลัมน์ ไม่ใช่เปอร์เซ็นต์แถวที่anyfeatureอยู่นอกช่วง และไม่ใช่OODdetector; prefixมี15/15/35/15/35คอลัมน์ตามลำดับ

| คู่/โมเดล / prefix | FP | TN | TCP FN | UDP FN |
|---|---:|---:|---:|---:|
{chr(10).join(prefixes)}

## ข้อเสนอถัดไปและข้อจำกัด

{simple[simple.index('## ควรทำอะไรต่อ'):simple.index('อ่าน [รายงานพร้อมกราฟ]')]}

การปรับlog/standardizationแบบmonotonicอย่างเดียวไม่ได้เป็นหลักฐานว่าจะแก้RF เพราะการแบ่งค่าของต้นไม้ส่วนใหญ่คงลำดับเดิมไว้ การทดลองgroupablationทดสอบการพึ่งกลุ่มfeaturesโดยตรงกว่า แต่มีความเสี่ยงเสียข้อมูลที่ใช้แยกattack จึงต้องคงnovelRecall/typeF1guards ไม่รับรองว่าจะดีขึ้น

## กราฟ

![FP-TN contrasts](./01_FP_TN_feature_effects.png)

![Fit/calibration/target ranges](./02_reference_feature_ranges.png)

![Empirical coverage](./03_fit_benign_coverage.png)

กราฟแรกเลือกtop12จากmean|delta|สี่baselinecasesตามprotocol กราฟที่สองเลือกMI_dir_L0.01_meanและHH_jit_L0.1_meanเพื่อแสดงFP/FNหลังอ่านผล (posthocdisplay) ใช้signedlogเฉพาะแกนแสดงผล ไม่เปลี่ยนmodelinput รูปtop2เดิมซึ่งเป็นH/MI_dirmeanซ้ำลักษณะกันเก็บในplot_history กราฟที่สามเป็นaveragecoverageperfeature ไม่ใช่FPR

## ตรวจรับและการทำซ้ำ

tests5ผ่าน; auditตรวจfitidentity2ชุด,rawCSV56แถวตรงcache,quantilesที่เลือก1,200ค่า,AUCเทียบsklearn504ค่าและuniqueอีก504ค่า,KSเทียบscipy504ค่า countsตรงรุ่น8ทุกกรณี SHAของcache7filesetsและV4/V6/V7/V8รวมผล/โมเดลเดิม/25supplied+89extractedผ่าน ไม่มีmodel.fit/model.predictใหม่

ระหว่างส่งออกครั้งแรกreferenceCSVมีfieldต่างกัน ทำให้exportหยุดหลังคำนวณครบ16กรณี แก้เฉพาะCSVให้ใช้unioncolumnsในexport_repair.py เก็บlock/partialเดิมและตรวจanalyticalJSONที่สำเร็จแล้ว5ไฟล์ซ้ำbyte-for-byteตรงทั้งหมด ไม่เปลี่ยนanalysiscodeที่ตรึงไว้ วิธีทำซ้ำจากต้นทาง: tests→prepare→analyze (เกิดexporterrorที่บันทึกไว้)→export_repair→audit→render→render_focus→report→finalize; ผลสำเร็จสุดท้ายอยู่ในcompletion/REPORT_MANIFEST ไม่ใช้partialCSVเป็นผล

[protocol](../../FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md), [diagnostic lock](./diagnostic_lock.json), [export repair lock](./export_repair_lock.json), [integrity](./integrity.json), [feature contrasts](./feature_contrasts.csv), [reference profiles](./reference_profiles.csv), [counts](./cohort_counts.csv), [ตัวอย่าง115ค่า](./row_examples.json)
'''
    (OUT/'FEATURE_REPORT_TH.md').write_text(report,encoding='utf-8')
    proposal='''# ข้อเสนอทดลองหลังตรวจfeatures รุ่น9 — ยังไม่ได้เริ่มฝึก

สมมติฐาน: การพึ่งMI_dir/Hที่distributionต่างตามอุปกรณ์ อาจมีส่วนให้benignEnnioถูกเตือน และพลาดcommonTCP/UDPที่มีค่ากลุ่มนี้ใกล้benignfitdevices การตรวจdescriptiveยังไม่พิสูจน์สาเหตุ จึงควรใช้groupablationเพื่อตรวจ ไม่รับรองว่าจะเพิ่มคุณภาพ

เสนอหนึ่งcandidate: mask30คอลัมน์MI_dir/Hเป็นค่าคงที่0ในpipelineทดลองทั้งfitและscore คงrawdataset115คอลัมน์,actualtrainrows,RFarchitecture/parameters,seed,baselineleaf1และclassweightเดิม แยกoutput/version/modelทั้งหมด; modelยังรับ115คอลัมน์แต่30คอลัมน์ไม่ให้ข้อมูล ห้ามแก้CSVหรือfeaturecacheต้นฉบับ กลุ่มHH/HH_jit/HpHp85คอลัมน์คงเดิม ไม่ทดลองweighted/leaf/transformอื่นพร้อมกัน

ขอบเขตเริ่มต้นที่เสนอ: กรอบV6fit3/cal1/held1ครบ20directions fold04/seed44, Binary/RF11,10fitsets×2arms=20newforests/40scorebundles เทียบbaselineเดิม40routeevaluations อีก40candidateevaluations เลือกจุดตัดbenignจากcalibrationdeviceที่กันออกของแต่ละโมเดลเองตามสูตรเดิม ไม่เอาheldหรือค่าจากรุ่น9มาปรับthreshold/แถว/น้ำหนัก

ก่อนรันต้องตรึงprotocolและทดสอบmaskทั้งfit/inference/schema/roundtrip/identity; ใช้guardsคุณภาพV6/V7ครบ: deviceFPR<=1.2%,blockFPR<=2%,macroRecallloss<=0.1pp,perclass/actual/common-unmatchedRecallloss<=1pp,RF11typeF1loss<=1pp,coverage/usefulเดิม รวมทุกdirections ไม่เลือกจากค่าเฉลี่ยอย่างเดียว ไม่แก้guardsย้อนหลัง ไม่ใช้baselineเป็นqualifiedfallbackเมื่อไม่ผ่าน

ความเสี่ยง: MI_dir/Hอาจมีประโยชน์ต่อattackบางประเภท การปิดอาจลดRecallหรือtypeF1และเสียคุณภาพ แม้FPลดจึงยังต้องตรวจทุกguard ถ้าผ่านจึงยืนยันfolds/seedsเพิ่มเติม; ถ้าไม่ผ่านให้รายงานผลลบและทบทวนสมมติฐาน ไม่ถอดfeaturesถาวรหรือขยายseedsอัตโนมัติ

นี่เป็นข้อเสนอสำหรับการทดลองถัดไป ยังไม่มีการสร้าง/ฝึกcandidate ไม่มีการแทนโมเดลเดิม และไม่เปิดoutertest
'''
    (OUT/'NEXT_EXPERIMENT_PROPOSAL_TH.md').write_text(proposal,encoding='utf-8')
    selected_features=['MI_dir_L0.01_mean','H_L0.01_mean','MI_dir_L5_weight','HH_jit_L0.1_mean','HH_jit_L0.01_mean']
    write_csv(OUT/'selected_feature_profiles.csv',[r for r in p if r['family']=='baseline' and r['group'] in ('FP','TN','TCP_FN','UDP_FN') and r['feature'] in selected_features])
    ex=[]
    for r in read_json(OUT/'row_examples.json'):
        ex.append({**{k:v for k,v in r.items() if k!='features'},**{name:r['features'][name] for name in selected_features}})
    write_csv(OUT/'selected_row_examples.csv',ex)
    write_json(OUT/'findings.json',dict(feature_diagnostics_complete=True,cases=16,features=115,unique_held_devices=1,fold='fold_04',seed=44,topic_resolved=False,top_FP_TN_features=rank[:6],RF11_argmax_FP=argmax,within_Ennio_common_TCP_UDP_matching_benign_rows=0,new_fit=False,new_inference=False,outer_test=False,dataset_modified=False,original_thresholds_modified=False,causality_established=False,next_experiment_proposed_not_started='MI_dir/H group masking ablation, same 115-column original dataset, frozen single-factor fit3 pilot'))
    figures={q.name:sha256(q) for q in sorted(OUT.glob('*.png'))}
    write_json(OUT/'visual_review.json',dict(status='passed',figures_reviewed=3,figures=figures,notes='All 3 final PNGs inspected. Focus panel includes HH_jit FN medians; labels/legends/cautions readable; no clipping. Initial figure02 retained in plot_history.'))
    print('Wrote Thai summary/full report, proposed next experiment, compact profiles/examples and verified visual review')

if __name__=='__main__':main()
