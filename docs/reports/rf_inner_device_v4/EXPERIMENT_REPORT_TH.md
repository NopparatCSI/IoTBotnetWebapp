> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# Inner train-device family selection v4

[Protocolก่อนรัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_INNER_DEVICE_V4_PROTOCOL_TH.md) และexperiment_lock.jsonตรึง3jobs/15splits/60innerforests,metadata-onlysplitassignment,guardsและobjectiveก่อนfit ตรวจ10unittestsก่อนรัน

## Inner validation

3actualtrain-devicesfit,1innercalibrationbenign-only,1full-deviceinnerheld หมุนครบ5ต่อjob ทุกrequestมีoriginalouterrole=train fitrowidentitiesมาจากrow_manifestเดิม Fullheldเพิ่มเฉพาะการประเมินภายในtrainไม่เพิ่มfitrows

![Inner transfer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/figures/01_inner_transfer.png)

classcoverageและsupportอยู่inner_summary.csv/evaluation.json NonMiraiheldไม่ถูกคิดmissingclassesเป็น0 ทุกmodelfitยังมีครบ11classes ตัวอ้างhash32สร้างจาก3fitเท่านั้นและweightsrecomputeภายในfitfile ไม่มีfrequencyของheldหรือcalibrationในweights

คู่การถ่ายโอนจุดตัดที่มี FPR สูงสุดภายใน train ของแต่ละรุ่น:

| โมเดล / รุ่น | งาน | อุปกรณ์เลือกจุดตัด | อุปกรณ์ตรวจ | FPR อุปกรณ์ตรวจ |
|---|---|---|---|---:|
| Binary / baseline | fold_05_seed_44 | Danmini_Doorbell | Philips_B120N10_Baby_Monitor | 86.47% |
| Binary / weighted | fold_05_seed_44 | Danmini_Doorbell | Philips_B120N10_Baby_Monitor | 82.22% |
| RF11 / baseline | fold_05_seed_44 | Danmini_Doorbell | Philips_B120N10_Baby_Monitor | 77.36% |
| RF11 / weighted | fold_05_seed_44 | Danmini_Doorbell | Philips_B120N10_Baby_Monitor | 75.01% |

ผลนี้ระบุอาการการถ่ายโอนข้ามอุปกรณ์ ยังไม่แยกเชิงสาเหตุว่ามาจากคุณลักษณะ ความหลากหลายของอุปกรณ์ฝึกที่ลดลง หรือวิธีเลือกจุดตัดเพียงอุปกรณ์เดียว ต้องทดลองแยกปัจจัยก่อนสรุปสาเหตุ

สูตรoverallMacroRecallguardเฉลี่ยdevicesที่มีsupportภายในแต่ละclassก่อน แล้วเฉลี่ยattackclasses ส่วนnovelobjectiveใช้เฉพาะdevice/class support>=20 ดู [คำชี้แจงลำดับaggregation](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_inner_device_v4/AGGREGATION_NOTE_TH.md) ซึ่งระบุสูตรในsource lockเดิม ไม่ได้แก้สูตรหรือผลหลังfit

## Choices

| Job / แขน | Selected family | Failed guards |
|---|---|---|
| fold_01 / 44 / Binary | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2% |
| fold_01 / 44 / RF11 | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2%, Recall บางคลาสลดเกิน 1 จุดเปอร์เซ็นต์, Recall กลุ่ม input ไม่ซ้ำลดเกิน 1 จุดเปอร์เซ็นต์, Macro Recall ลดเกิน 0.1 จุดเปอร์เซ็นต์ |
| fold_04 / 44 / Binary | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2%, Recall กลุ่ม input ไม่ซ้ำลดเกิน 1 จุดเปอร์เซ็นต์ |
| fold_04 / 44 / RF11 | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2% |
| fold_05 / 44 / Binary | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2%, Recall กลุ่ม input ไม่ซ้ำลดเกิน 1 จุดเปอร์เซ็นต์ |
| fold_05 / 44 / RF11 | baseline | เตือนผิดบางช่วงเกิน 2%, เตือนผิดบางอุปกรณ์เกิน 1.2%, Recall กลุ่ม input ไม่ซ้ำลดเกิน 1 จุดเปอร์เซ็นต์ |

![Choices](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/figures/02_selection.png)

Integerrecallguardภายในใช้alertloss<=floor(.01*support+1e-12) ต่างจากการลบfloatที่อาจทำให้loss1ppพอดีถูกอ่านว่าเกิน Outerreplayยังใช้v3guardsemanticsเดิมไม่เปลี่ยนผลรุ่นก่อน

## Outer replay

| แขน / วิธี | Mean FPR | Worst FPR | Macro Recall | FP | FN |
|---|---:|---:|---:|---:|---:|
| Binary / เดิม | 0.4035% | 1.1823% | 99.4615% | 1,377 | 30,335 |
| Binary / เลือกด้วยVMรุ่น3 | 0.3460% | 1.1823% | 99.9749% | 1,221 | 1,203 |
| Binary / เลือกข้ามtrainรุ่น4 | 0.4035% | 1.1823% | 99.4615% | 1,377 | 30,335 |
| RF11 / เดิม | 0.4149% | 0.9998% | 99.8700% | 1,053 | 7,515 |
| RF11 / เลือกด้วยVMรุ่น3 | 0.4207% | 1.1267% | 99.2477% | 1,137 | 43,678 |
| RF11 / เลือกข้ามtrainรุ่น4 | 0.4149% | 0.9998% | 99.8700% | 1,053 | 7,515 |

![Replay](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/figures/03_outer_replay.png)

ทุกrowcopyจากsealedv3baseline/weightedmodelsที่familyเลือกตรงกันตามjob/arm มีpoolmetricsSHAผูกไว้ ไม่มีouterrecalibrationหรือinferenceใหม่ Per-armoriginalgateถูกประกอบและตรวจrecountด้วยกฎเดิม Modelpoolเดิมไม่เปลี่ยนและเคยเห็นdevelopmentoutcomesมาก่อน

RF11: คะแนนจำแนกชื่อคลาส (แยกจาก Recall ตรวจโจมตีในตารางด้านบน)

| วิธีเลือก | วิธีตัดสินชื่อ | Macro F1 เฉลี่ยอุปกรณ์ |
|---|---|---:|
| เดิม | argmax | 94.7533% |
| เดิม | gated | 94.7799% |
| เลือกด้วยVMรุ่น3 | argmax | 94.7444% |
| เลือกด้วยVMรุ่น3 | gated | 94.3134% |
| เลือกข้ามtrainรุ่น4 | argmax | 94.7533% |
| เลือกข้ามtrainรุ่น4 | gated | 94.7799% |

argmax เลือกคลาสที่ได้คะแนนสูงสุด ส่วน gated ใช้จุดตัดตรวจโจมตีร่วมด้วย นิยามผลภายนอกคงเดิมตามรุ่น 3; present-class F1 ใช้เฉพาะ guard ภายในที่มีอุปกรณ์บางตัวไม่ครบ 11 คลาส

## Novel input recall

| Arm / class | Baseline | VM-v3 | Inner-v4 | Support |
|---|---:|---:|---:|---:|
| Binary / gafgyt_tcp | 57.94% | 55.98% | 57.94% | 510 |
| Binary / gafgyt_udp | 52.52% | 54.15% | 52.52% | 588 |
| Binary / mirai_udpplain | 94.90% | 99.99% | 94.90% | 405,941 |
| RF11 / gafgyt_tcp | 59.12% | 61.83% | 59.12% | 510 |
| RF11 / gafgyt_udp | 60.20% | 65.18% | 60.20% | 588 |
| RF11 / mirai_udpplain | 99.33% | 94.59% | 99.33% | 405,941 |

![Unmatched](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_inner_device_v4/figures/04_unmatched.png)

Raregroupsมีขนาดเล็กและอาจซ้ำข้ามfold support/N/Aต้องอ่านควบคู่ Originalgateและadditionalnovelguardแยกกัน ไม่เรียกการfallbackหรือFPที่ลดพร้อมFNเพิ่มว่าชนะทุกด้าน

## ข้อจำกัดและตรวจรับ

FixedRFconfigurationsมีhistoricalVMselectionและpoolfullmodelsเป็นv3เดิม จึงเป็นconditionalstudyของfamilyselectionเท่านั้น Innertrain3ต่างจากfulltrain5,classdiversityอาจลดลง ตรวจclassificationMacroF1เฉพาะclassที่heldมีsupportและcanonical11แยก ไม่มีclaimfresh/unbiasedfinaltestหรือpopulationcoverageจาก3jobs/seed44

ตรวจsource locks,rawdataset25/89,SHAmodelpoolเดิม,fit/cal/helddeviceisolation,actualrowsและinnerreferences,weightnormalization,modelparameters/probabilityroundtrip,calibrationcounts,heldcounts/presentF1,selectionreproductionและexactoutercopyในintegrity.json ภาพตรวจด้วยตาก่อนส่ง ไม่ขยาย9/27หรือปรับAE/architectureโดยอัตโนมัติ
