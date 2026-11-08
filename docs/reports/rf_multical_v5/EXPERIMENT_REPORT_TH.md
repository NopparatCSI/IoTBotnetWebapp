> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลปรับจุดตัดหลายอุปกรณ์และเลือกโมเดลภายใน train — รุ่น5

งานพัฒนาและทดลองข้อ1–2ของรุ่นนี้เสร็จแล้ว แต่ **หัวข้อแก้ความเสถียรยังไม่เสร็จ** เพราะยังไม่มีหลักฐานครบว่ามีตัวเลือกที่ผ่านและทำซ้ำได้ตามเกณฑ์ จึงยังไม่แทนโมเดลเดิม

## ทำอะไรไปแล้ว

1. **ข้อ1: พัฒนาและทดลอง multi-device calibration เสร็จ** ภายใน train5 อุปกรณ์ แบ่ง2ฝึก/2เลือกจุดตัด/1ตรวจ แล้วหมุนตัวตรวจครบ5 ใช้ benign เท่านั้นเลือกจุดตัด ไม่ยืมอุปกรณ์ตรวจหรือ outer validation/test
2. **ข้อ2: ทดลองร่วมกับการเลือก baseline/weighted เสร็จ** นำร่อง3folds01/04/05 seed44 ฝึก60โมเดล และเทียบจุดตัดจาก1กับ2อุปกรณ์บนโมเดลเดียวกัน แถวฝึกเดียวกัน จึงแยกผลของ calibration ได้ ตัวเลือกที่ไม่ผ่านไม่ถูกเรียกว่า baseline ที่ผ่าน
3. ข้อ3 ไม่เปิดการขยาย seeds42/43 เพราะไม่มีแขนใดผ่านพร้อมประโยชน์ครบ3/3foldsนำร่องตามเกณฑ์ก่อนรัน การรันเพิ่มยังไม่ใช่การแก้สาเหตุ

รอบนี้ fit2 อุปกรณ์เพื่อให้ calibration/evaluation แยกกันครบ การเปรียบเทียบหลักคือ one/two ภายในรุ่น5 ไม่เทียบความต่างกับรุ่น4ที่fit3แล้วสรุปว่าเกิดจาก calibration อย่างเดียว คงค่าตั้งRFเดิมที่เคยเลือกจากVM ไม่ใช่การค้นค่าตั้ง RF ใหม่ทั้งหมดภายในtrain

## ผลนำร่องบน3foldsเดียวกัน

one=จุดตัดจาก5benign blocksของอุปกรณ์แรก; two=maxของ10blocksจาก2อุปกรณ์ งบFP1%ต่อblock ใช้>= ทุกกลุ่มขั้นต่ำ1000แถว

| โมเดล / family / policy | FPR เฉลี่ยอุปกรณ์ | FPR ช่วงแย่ที่สุด | Macro Recall | FP | FN |
|---|---:|---:|---:|---:|---:|
| Binary / baseline / one | 22.2937% | 99.79% | 99.9671% | 247,766 | 2,878 |
| Binary / baseline / two | 2.7148% | 59.19% | 99.9593% | 21,676 | 3,838 |
| Binary / weighted / one | 22.0436% | 99.76% | 99.9723% | 244,067 | 2,450 |
| Binary / weighted / two | 2.4572% | 52.30% | 99.9642% | 19,587 | 3,485 |
| RF11 / baseline / one | 21.6564% | 99.21% | 97.1654% | 241,735 | 308,992 |
| RF11 / baseline / two | 3.1220% | 73.26% | 97.1492% | 26,236 | 310,341 |
| RF11 / weighted / one | 20.9210% | 99.44% | 97.6106% | 234,598 | 382,707 |
| RF11 / weighted / two | 1.6502% | 24.30% | 97.5967% | 12,505 | 384,053 |

FPR/MacroRecall เฉลี่ยเท่ากันระหว่างอุปกรณ์: เฉลี่ยcontextsภายในอุปกรณ์ก่อนแล้วเฉลี่ยอุปกรณ์ จำนวนFP/FNคือผลประเมินซ้ำตามrounds อาจมีแถวเดิมซ้ำ ไม่ใช่เหตุการณ์อิสระ MacroRecallของอุปกรณ์ไม่มีMiraiใช้เฉพาะคลาสที่มีsupport คลาสที่ไม่มีแสดงN/A

![FPR](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5/figures/01_FPR.png)

## การเพิ่มอุปกรณ์ calibration มีข้อแลกเปลี่ยนอย่างไร

สองอุปกรณ์ใช้จุดตัดที่ไม่น้อยกว่าอุปกรณ์แรก จึงลดหรือคงFPและเพิ่มหรือคงFNสำหรับโมเดลเดียวกัน ทั้งหมดมี 29/60 กรณีที่จุดตัดไม่เปลี่ยน ยอดpairedทุกกรณีFPลด 888,162 และFNเพิ่ม 4,690 ใช้ดู tradeoff เท่านั้น ไม่ใช่ผลของโมเดลเดียวในงานจริง

![Tradeoff](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5/figures/02_tradeoff.png)

## ผลเกณฑ์เลือก candidate

เลือกcandidate two-policy ที่ผ่านและมีประโยชน์: Binary **0/3** งาน และRF11 **0/3** งาน ไม่มีการfallbackbaselineโดยอ้างว่าผ่านคุณภาพ ทั้งสองfamilyต้องผ่านFPRdevice1.2%/block2%,Recallmacro loss0.1pp,รายคลาสและunmatched loss1pp เทียบbaseline-oneและown-oneตามprotocolก่อนรัน

| งาน / โมเดล / family | เงื่อนไข | ปัญหาหลัก |
|---|---|---|
| fold_01 / 44 / Binary / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2% |
| fold_01 / 44 / Binary / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_01 / 44 / RF11 / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall บางคลาสเสียเกิน1pp, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_01 / 44 / RF11 / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_04 / 44 / Binary / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_04 / 44 / Binary / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_04 / 44 / RF11 / baseline | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_04 / 44 / RF11 / weighted | ไม่ผ่าน | FPR อุปกรณ์เกิน1.2%, FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_05 / 44 / Binary / baseline | ไม่ผ่าน | Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_05 / 44 / Binary / weighted | ไม่ผ่าน | Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_05 / 44 / RF11 / baseline | ไม่ผ่าน | FPR บางช่วงเกิน2%, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |
| fold_05 / 44 / RF11 / weighted | ไม่ผ่าน | FPR บางช่วงเกิน2%, Macro Recall เสียเกิน0.1pp, Recall บางคลาสเสียเกิน1pp, Recall กลุ่ม input ไม่ซ้ำเสียเกิน1pp, เพิ่ม calibration แล้ว Recall เสียเกิน1pp |

![Selection guards](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5/figures/03_selection.png)

## Recall กลุ่มโจมตีที่ input ไม่ตรงแถวฝึกจริงของfit2

| โมเดล / family / คลาส | one | two |
|---|---:|---:|
| Binary / baseline / gafgyt_tcp | 51.21% | 22.99% |
| Binary / baseline / gafgyt_udp | 49.29% | 23.72% |
| Binary / baseline / mirai_udpplain | 99.98% | 99.97% |
| Binary / weighted / gafgyt_tcp | 56.05% | 26.94% |
| Binary / weighted / gafgyt_udp | 50.09% | 23.76% |
| Binary / weighted / mirai_udpplain | 99.99% | 99.99% |
| RF11 / baseline / gafgyt_tcp | 47.07% | 21.99% |
| RF11 / baseline / gafgyt_udp | 43.78% | 19.48% |
| RF11 / baseline / mirai_udpplain | 91.10% | 91.09% |
| RF11 / weighted / gafgyt_tcp | 49.76% | 21.27% |
| RF11 / weighted / gafgyt_udp | 50.68% | 19.66% |
| RF11 / weighted / mirai_udpplain | 98.00% | 97.99% |

ตารางนี้เฉลี่ยRecallเท่ากันระหว่างอุปกรณ์ที่มีsupport โดยรวมซ้ำcontextsภายในdeviceก่อน ค่าเฉลี่ยไม่ใช้แทนรายdevice/class guards ซึ่งต้องผ่านทุกกรณี support>=20 และมีอย่างน้อย2อุปกรณ์สำหรับ TCP/UDP/UDPplain

![Unmatched recall changes](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multical_v5/figures/04_unmatched.png)

ตัวอย่างสูญเสียRecallสูงสุดที่มีsupport>=20 (เลือกแสดงหลังวิเคราะห์เพื่อวินิจฉัย ไม่ใช้เลือกโมเดล):

| งาน / โมเดล / family | อุปกรณ์ตรวจ | คลาส | Support | ตรวจพบ one→two | Recall one→two |
|---|---|---|---:|---:|---:|
| fold_04 / Binary / weighted | Danmini_Doorbell | gafgyt_tcp | 89 | 82 → 0 | 92.13% → 0.00% |
| fold_05 / Binary / baseline | Danmini_Doorbell | gafgyt_tcp | 89 | 83 → 1 | 93.26% → 1.12% |
| fold_04 / Binary / baseline | Danmini_Doorbell | gafgyt_tcp | 89 | 81 → 0 | 91.01% → 0.00% |
| fold_05 / Binary / weighted | Danmini_Doorbell | gafgyt_tcp | 89 | 82 → 2 | 92.13% → 2.25% |
| fold_04 / Binary / baseline | Danmini_Doorbell | gafgyt_udp | 107 | 95 → 2 | 88.79% → 1.87% |
| fold_04 / Binary / weighted | Ecobee_Thermostat | gafgyt_tcp | 89 | 75 → 0 | 84.27% → 0.00% |
| fold_04 / Binary / weighted | Danmini_Doorbell | gafgyt_udp | 107 | 95 → 5 | 88.79% → 4.67% |
| fold_05 / Binary / weighted | Danmini_Doorbell | gafgyt_udp | 107 | 99 → 9 | 92.52% → 8.41% |

## สถานะหัวข้อและสิ่งที่ยังต้องทำ

งานพัฒนาและทดลองข้อ1–2ของรุ่นนี้เสร็จแล้ว แต่ **หัวข้อแก้ความเสถียรยังไม่เสร็จ** เพราะยังไม่มีหลักฐานครบว่ามีตัวเลือกที่ผ่านและทำซ้ำได้ตามเกณฑ์ จึงยังไม่แทนโมเดลเดิม ข้อ3 ไม่เปิดการขยาย seeds42/43 เพราะไม่มีแขนใดผ่านพร้อมประโยชน์ครบ3/3foldsนำร่องตามเกณฑ์ก่อนรัน การรันเพิ่มยังไม่ใช่การแก้สาเหตุ

ถ้าไม่ผ่าน ขั้นถัดไปควรแยกปัญหาออกเป็น (ก) ความต่างคะแนนbenignข้ามอุปกรณ์และความหลากหลายfit2ที่ลดลง (ข) การแยกคะแนนกลุ่มโจมตีinputไม่ซ้ำจากbenign การเปลี่ยนวิธีเลือกจุดตัดอย่างเดียวไม่ได้เพิ่มข้อมูลให้ตัวจำแนก หากจุดตัดที่คุมFPต้องแลกกับRecallกลุ่มนี้มาก ต้องออกแบบการทดลองปรับวิธีฝึก/คะแนนก่อนฝึกเพิ่ม โดยยังคงguardและtestแยกไว้ ไม่ปรับเกณฑ์เพื่อทำให้ผ่านย้อนหลัง

## ขอบเขตและตรวจรับ

ผลนี้เป็นdevelopmentที่มีประวัติทราบผลv3/v4/diagnosticแล้ว ค่าตั้ง RF เดิมเคยเลือกบน VM โมเดลใหม่ทั้งหมดเป็น inner-fit2 เท่านั้น ไม่มี fullfit5 model ใหม่หรือ deployment threshold และไม่ใช่fresh test คลาสโจมตีเป็นชนิดที่trainเคยมี กลุ่มunmatchedหมายถึงinput patternไม่ตรงแถวฝึก ไม่ได้หมายถึงbotnetสายพันธุ์ใหม่

ใช้actualrf_train subsetเดิม/115features/seed/configurationเดิมทั้งสองfamily น้ำหนักpatternและhashreferenceคำนวณจากfit2เท่านั้น แถวที่ใช้วัดเป็นทุกvalidrowของอุปกรณ์ที่กันออก ไม่เปลี่ยนdatasetหรือlabels การเลือกcalibrationpairใช้metadataก่อนรัน ไม่มีattacklabelsในcutoff

**Dataset โมเดล/ผลเดิม AE และจุดตัดเดิมไม่เปลี่ยน ไม่ประเมิน outer test เพิ่ม** ผลตรวจซ้ำอยู่integrity.json ตารางครบอยู่unit_metrics.csv,class_metrics.csv,class_tradeoffs.csv และcalibration_direct_counts.csv ดู [protocolก่อนรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_MULTICAL_V5_PROTOCOL_TH.md)

บันทึกการรัน: startup_attempt.log เป็นการเรียกก่อนขั้นprepareสร้างlockเสร็จ จึงหยุดก่อนfit จากนั้นเริ่มworkflowใหม่หลังprepareสำเร็จ โดยเก็บบันทึกเดิมไว้ ไม่มีการแก้sourceที่ล็อกหรือเขียนทับโมเดล/ผลเดิม
