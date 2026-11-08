> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# เปรียบเทียบโมเดลฝึก2กับ3อุปกรณ์แบบจับคู่

ตรวจครบ60คู่/120โมเดลเดิม โดยไม่ฝึกหรือทำนายใหม่ ผลนี้เป็นdiagnosticหลังเห็นdevelopmentเดิมแล้ว ไม่ใช่fresh test

## การจับคู่ที่ตรวจแล้ว

3folds01/04/05 seed44 ×5อุปกรณ์ตรวจ×2แขน×2family ใช้แถวตรวจและsourcecalibrationชุดเดียวกันทุกคู่ fit2เป็นactualrow subsetของfit3 ตัดออกเพียงอุปกรณ์ที่รุ่น5ย้ายไปเป็นcalibrationตัวที่สอง configuration/seed/featuresตรงกัน กลุ่มinputไม่ซ้ำหลักใช้ **common_unmatched=ไม่ตรงactualfit3** เดียวกันทั้งสองรุ่น

เพิ่มอุปกรณ์ตัวที่สามแล้วเพิ่มทั้งจำนวนแถว ความหลากหลาย class support และbootstrap composition จึงไม่อ้างว่าแยกสาเหตุจำนวนแถวออกจากชนิดอุปกรณ์ได้ ค่าweightsเพิ่มเติมของweightedบนแถวที่ร่วมกันตรวจว่าเหมือนกัน แต่class_weight balanced_subsample/การสุ่มbootstrapอาจต่างตามtraining mix

## 1. คะแนนแยกTCP/UDPดีขึ้นเมื่อเพิ่มอุปกรณ์ตัวที่สาม

ROC AUC=ความสามารถจัดอันดับคะแนนโจมตีเทียบbenignของอุปกรณ์ตรวจทั้งหมด คะแนนใกล้1แยกได้ดี; .5ใกล้การจัดอันดับแบบสุ่ม ไม่ใช่เปอร์เซ็นต์ตรวจพบและไม่ใช่RF11F1ทายชื่อ ใช้กลุ่มpositiveและnegativeเดียวกันภายในแต่ละคู่ ทุกclassที่นำมาสรุปsupport>=20

| โมเดล / family | Common-unmatched class | AUC fit2→fit3 | คู่ที่AUCดีขึ้น | Supportประเมินซ้ำ |
|---|---|---:|---:|---:|
| Binary / baseline | gafgyt_tcp | 0.7521 → 0.8972 | 11/15 | 1,324 |
| Binary / baseline | gafgyt_udp | 0.7660 → 0.8853 | 10/15 | 1,548 |
| Binary / weighted | gafgyt_tcp | 0.7742 → 0.9202 | 11/15 | 1,324 |
| Binary / weighted | gafgyt_udp | 0.7816 → 0.9002 | 10/15 | 1,548 |
| RF11 / baseline | gafgyt_tcp | 0.7554 → 0.9042 | 11/15 | 1,324 |
| RF11 / baseline | gafgyt_udp | 0.7691 → 0.9003 | 11/15 | 1,548 |
| RF11 / weighted | gafgyt_tcp | 0.7944 → 0.9169 | 10/15 | 1,324 |
| RF11 / weighted | gafgyt_udp | 0.8004 → 0.9180 | 12/15 | 1,548 |

![Common AUC pairs](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1/figures/01_common_AUC.png)

ค่าเฉลี่ยแสดงการเปลี่ยนที่เป็นบวกในทั้ง8arm/family/class combinations แต่ไม่ได้ดีขึ้นทุกคู่ จึงอ่านcountsและclass_comparison.csvร่วมกัน ไม่อ้างpopulationCIจากseedเดียว อุปกรณ์ตรวจต่างกัน8ตัวในsubsetนี้ Datasetต้นทางยัง9ตัว

## 2. ปัญหาจุดตัดยังแยกจากการจัดอันดับคะแนน

Main pointใช้source calibrationอุปกรณ์เดียวกัน สูตรเดียวกัน แต่คำนวณcutoffแยกตามscoremodel Oracleใช้benignปลายทางเองคุมงบ<=1%ทุก5blocks เป็นdiagnosticที่ใช้targetbenignซ้ำเท่านั้น ค่าFPRจริงของสองmodelsอาจไม่เท่ากันเพราะties/worstblock ห้ามเรียกว่าFPRเท่ากันพอดีหรือthresholdใช้งาน

| โมเดล / family | FPR source-one fit2→fit3 | FN source-one fit2→fit3 | FN oracle fit2→fit3 |
|---|---:|---:|---:|
| Binary / baseline | 22.29% → 15.46% | 2,878 → 2,408 | 2,142 → 1,946 |
| Binary / weighted | 22.04% → 14.07% | 2,450 → 1,849 | 2,061 → 1,766 |
| RF11 / baseline | 21.66% → 13.39% | 308,992 → 9,592 | 2,603 → 1,949 |
| RF11 / weighted | 20.92% → 13.39% | 382,707 → 20,971 | 2,415 → 1,963 |

ตัวเลขเป็นinner diagnostic source-one ซึ่งต่างจากโมเดลเต็มfit5/C4และรุ่น5two-device policy ห้ามเทียบเป็นbefore/afterdeployment การเปรียบเทียบแต่ละแถวใช้same-row paired models เท่านั้น

![Operating rules](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1/figures/02_operating_points.png)

ตัวอย่างRF11baseline fold05/Ecobee: source-one FN 223,625→859; oracle FN 367→59 แสดงว่าจำนวนพลาดมหาศาลที่source pointไม่อาจอธิบายว่าโมเดลfit2แยกโจมตีทุกชนิดไม่ได้ทั้งหมด แต่มีoperating-point transferเกี่ยวข้องมากด้วย ส่วนต่างsource-oracleไม่ใช่causal decomposition

## 3. แม้ใช้งบtargetbenignเดียวกัน commonTCP/UDPยังมีจุดอ่อน

| โมเดล / family | Common-unmatched class | SourceRecall fit2→fit3 | OracleRecall fit2→fit3 |
|---|---|---:|---:|
| Binary / baseline | gafgyt_tcp | 51.06% → 53.58% | 36.34% → 43.02% |
| Binary / baseline | gafgyt_udp | 48.88% → 52.06% | 34.93% → 41.30% |
| Binary / weighted | gafgyt_tcp | 55.74% → 57.21% | 39.75% → 48.18% |
| Binary / weighted | gafgyt_udp | 49.72% → 54.16% | 36.74% → 45.83% |
| RF11 / baseline | gafgyt_tcp | 46.94% → 53.12% | 34.14% → 46.36% |
| RF11 / baseline | gafgyt_udp | 43.36% → 52.39% | 28.62% → 41.17% |
| RF11 / weighted | gafgyt_tcp | 49.46% → 56.54% | 37.98% → 47.27% |
| RF11 / weighted | gafgyt_udp | 50.30% → 54.80% | 32.96% → 42.08% |

![Fixed common recall](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_device_comparison_v1/figures/03_common_recall.png)

AUCที่ดีขึ้นไม่ได้รับรองRecallที่งบFPต่ำ การเพิ่มอุปกรณ์ตัวที่สามช่วยคะแนนของกลุ่มคงที่ แต่ยังตรวจได้ไม่ครบในงบ1% การกลับไปfit3จึงยังไม่ใช่การแก้หัวข้อทั้งหมด

## 4. แยกการครอบคลุมinputจากการย้ายกลุ่ม

สามกลุ่มแบ่งทุกแถวครบ: matched_both (ตรงfit2และfit3), newly_covered_by_fit3 (ตรงเฉพาะfit3), common_unmatched (ไม่ตรงทั้งคู่) ดูcohort_summary.csv/cohort_comparison.csv จำนวนแถวในnewlycoveredแสดงผลครอบคลุมpatternของอุปกรณ์ที่เพิ่มมา แต่ห้ามใช้กลุ่มunmatchedคนละนิยามมาสรุปgeneralizationดีขึ้น ค่าสรุปหลักในงานนี้ใช้common_unmatchedเท่านั้น

## 5. RF11ทายชื่อคลาส

MacroF1เฉพาะtrueclassesที่อุปกรณ์มีsupport แบบargmaxไม่ขึ้นกับจุดตัด แยกจากAUCและRecallตรวจโจมตี:

| Family | MacroF1 fit2→fit3 |
|---|---:|
| baseline | 90.4888% → 90.7963% |
| weighted | 90.6025% → 90.7669% |

## ข้อเสนอขั้นถัดไป

1. **ปรับแบบการเลือกโมเดลให้รักษาความหลากหลายฝึกก่อน** ใช้fit3เป็นตัวเทียบหลักของรอบถัดไป แทนการลดfitเหลือ2เพื่อเพิ่มcalibrationอย่างเดียว ออกแบบการหมุนcalibration/cross-fittingภายในtrainโดยกันevaluationออกเสมอ ไม่รวมคะแนนคนละโมเดลแล้วถือว่าเป็นcutoffเดียว และไม่ใช้อุปกรณ์ที่โมเดลเคยfitเป็นcalibrationของโมเดลนั้น
2. เมื่อแบบการตรวจตรึงแล้ว ทดลองวิธีฝึก/คะแนนหรือค่าตั้งRFภายในtrainที่มุ่งcommon-unmatchedTCP/UDP โดยรักษา115features/ตัวเทียบและguardsเดิมในรอบแรก ปรับทีละปัจจัย ไม่ยกcutoffอย่างเดียว ไม่เริ่มจากเปลี่ยนสถาปัตยกรรมหรือรันหลายseedsเพื่อหวังผลที่ดี
3. ผ่านpilotทั้งFPRรายdevice/blockและRecallรายclass/common-unmatchedก่อน จึงตรวจหลายfolds/seeds แล้วยืนยันด้วยข้อมูลอิสระและตัวสกัดfeaturesก่อนใช้งานจริง

fit3เป็นbenchmarkที่มีหลักฐานดีกว่าfit2สำหรับcommonTCP/UDPในsubsetนี้ ไม่ใช่ข้อพิสูจน์ว่า3เป็นจำนวนที่ดีที่สุดหรือเพียงพอต่อproduction และยังไม่ได้ค้นRFconfigใหม่ทั้งหมดจากtrainในงานนี้

## ข้อจำกัดและตรวจรับ

จำนวนFP/FN/supportอาจนับแถวเดิมซ้ำข้ามfold/family/seed44 contextsไม่ใช่เหตุการณ์อิสระ ค่าเฉลี่ยcontextsภายในdeviceก่อนแล้วเฉลี่ยdevicesเท่ากัน กลุ่มไม่พบclassเป็นN/A ไม่ใช่0 ไม่ประเมินoutertest ไม่ใช้ผลนี้เลือกfamilyหรือเปลี่ยนthresholdเดิม ค่าตั้งRFทั้งสองรุ่นเคยเลือกจากVM

ตรวจlocks/rawdataset25/89,actualnestedfit identities,cal/heldalignment,fit-onlyreference masks,weightsร่วมกัน,parameters/modelsSHAs,sourcecutoffreproduction,oraclebudgets,independentcountsและAUCกับsklearnก่อนส่ง อ่านintegrity.jsonและ[protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md)
