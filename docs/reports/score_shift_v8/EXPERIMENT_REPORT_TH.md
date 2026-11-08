> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/EXPERIMENT_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานตรวจ score shift รุ่น8

วันที่26ตุลาคม2026 — post hoc development diagnostic หลังเห็นผลรุ่น7; ไม่ใช่การยืนยันอิสระ ไม่มีการเลือกโมเดลหรือจุดตัดใหม่

## ขอบเขตและนิยาม

- fold04/seed44,16กรณี,32score bundles, source benign Danmini49,548หรือEcobee13,113แถว; Ennio benign39,100และattack316,400แถวต่อกรณี ใช้ซ้ำข้ามโมเดล ห้ามบวกเป็นจำนวนข้อมูลอิสระ
- fit_08 ฝึก Ecobee/Samsung/SimpleHome1003; calibrateDanmini,heldEnnio ส่วนfit_05ฝึกDanmini/Samsung/SimpleHome1003; calibrateEcobee,heldEnnio ทั้งหมดเป็นอุปกรณ์role=trainของouterfold ไม่ใช้outertest
- Baseline/weightedอ่านscoresรุ่น6 ส่วนleaf5/20อ่านรุ่น7 ไม่โหลด/ทำนายจากmodelใหม่ การจับคู่ทุกfamilyตรวจ classes/devices/file_id/row_index/blocks/matched/common_unmatchedตรงbaseline
- commonTCP89แถว/commonUDP100แถวเดิมทุกโมเดล/คู่: inputไม่ตรงreferenceRFtrainในทุกrotationที่เปรียบเทียบ ไม่ได้พิสูจน์unseenbehaviorหรือindependentattackevents
- attack scoreยิ่งสูงยิ่งเตือน: Binaryเป็นscoreโจมตี, RF11เป็น1-P(benign) ไม่ใช่ความน่าจะเป็นที่ปรับcalibrationให้เชื่อถือได้บนอุปกรณ์จริง
- จุดตัดต้นทาง=max5บล็อก สูตรexactfloor1%และnextafter/ตัดสิน>= บล็อกเป็นvalid-row-rankต่อไฟล์ ไม่ใช่timewindow ค่าแสดงในตารางปัดเพื่ออ่านเท่านั้นการคำนวณใช้float64เต็ม
- oracleคำนวณด้วยbenignEnnioสูตรเดียวกันโดยไม่ใช้attacklabels แต่ใช้benignชุดเดียวกันวัดผล จึงเป็นdiagnosticonly ห้ามนำไปอ้างgeneralizationหรือเลือกdeploy ค่าFPRรวมอาจต่ำกว่า1%เพราะใช้maxของบล็อกและscoreties
- AUC=P(scoreattack>scorebenign)+halfcreditเมื่อเท่ากัน เทียบcommonattackกับbenignEnnioทั้งหมด; KSเป็นขนาดความต่างECDF ไม่รายงานp-valueเพราะแถวอาจสัมพันธ์กัน

## จุดตัดและผลการเตือน

| คู่/โมเดล | source cutoff | oracle cutoff | source FPR | Ennio FPRเดิม | oracle FPR | FPเดิม→oracle | FNทุกattackเดิม→oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| Danmini→Ennio / Binary / baseline | 0.290000 | 0.656667 | 0.741% | 28.417% | 0.583% | 11,111→228 | 90→170 |
| Danmini→Ennio / Binary / weighted | 0.283333 | 0.606667 | 0.712% | 15.762% | 0.583% | 6,163→228 | 86→154 |
| Danmini→Ennio / Binary / leaf5 | 0.260857 | 0.589126 | 0.731% | 43.757% | 0.616% | 17,109→241 | 108→214 |
| Danmini→Ennio / Binary / leaf20 | 0.247166 | 0.564782 | 0.753% | 34.281% | 0.604% | 13,404→236 | 178→216 |
| Danmini→Ennio / RF11 / baseline | 0.336667 | 0.706667 | 0.727% | 22.908% | 0.560% | 8,957→219 | 98→199 |
| Danmini→Ennio / RF11 / weighted | 0.320000 | 0.720000 | 0.702% | 12.941% | 0.586% | 5,060→229 | 95→202 |
| Danmini→Ennio / RF11 / leaf5 | 0.357061 | 0.801090 | 0.680% | 30.923% | 0.586% | 12,091→229 | 98→221 |
| Danmini→Ennio / RF11 / leaf20 | 0.358572 | 0.782530 | 0.690% | 51.258% | 0.593% | 20,042→232 | 113→231 |
| Ecobee→Ennio / Binary / baseline | 0.043333 | 0.613333 | 0.275% | 64.921% | 0.588% | 25,384→230 | 13→191 |
| Ecobee→Ennio / Binary / weighted | 0.036667 | 0.590000 | 0.404% | 64.941% | 0.588% | 25,392→230 | 14→180 |
| Ecobee→Ennio / Binary / leaf5 | 0.057956 | 0.566318 | 0.671% | 64.581% | 0.588% | 25,251→230 | 10→216 |
| Ecobee→Ennio / Binary / leaf20 | 0.085624 | 0.571256 | 0.824% | 64.742% | 0.601% | 25,314→235 | 51→214 |
| Ecobee→Ennio / RF11 / baseline | 0.093333 | 0.786667 | 0.633% | 64.578% | 0.524% | 25,250→205 | 17→217 |
| Ecobee→Ennio / RF11 / weighted | 0.106667 | 0.740000 | 0.770% | 64.031% | 0.417% | 25,036→163 | 19→210 |
| Ecobee→Ennio / RF11 / leaf5 | 0.223975 | 0.810950 | 0.496% | 64.133% | 0.586% | 25,076→229 | 28→227 |
| Ecobee→Ennio / RF11 / leaf20 | 0.309864 | 0.827042 | 0.686% | 47.821% | 0.547% | 18,698→214 | 83→244 |

FNทุกattackรวม316,400แถวต่อกรณี อาจเปลี่ยนเพียงเล็กน้อยเมื่อคิดเปอร์เซ็นต์รวม แต่commonTCP/UDPมีsupportเล็กและอาจสูญเสียRecallมาก จึงต้องอ่านรายกลุ่มร่วมกัน

## คะแนนปกติต้นทางและปลายทาง

| คู่/โมเดล | median source / Ennio | q99 source / Ennio | KS distance | Ennio worst-block FPRเดิม |
|---|---:|---:|---:|---:|
| Danmini→Ennio / Binary / baseline | 0.05667 / 0.23667 | 0.27667 / 0.61337 | 0.6621 | 40.00% |
| Danmini→Ennio / Binary / weighted | 0.07333 / 0.20667 | 0.27000 / 0.57667 | 0.6429 | 22.67% |
| Danmini→Ennio / Binary / leaf5 | 0.04815 / 0.24585 | 0.25068 / 0.56326 | 0.6526 | 60.90% |
| Danmini→Ennio / Binary / leaf20 | 0.04203 / 0.22776 | 0.23964 / 0.53207 | 0.6639 | 48.38% |
| Danmini→Ennio / RF11 / baseline | 0.08000 / 0.29000 | 0.31667 / 0.69333 | 0.6261 | 32.31% |
| Danmini→Ennio / RF11 / weighted | 0.12667 / 0.22333 | 0.30333 / 0.69333 | 0.4650 | 18.01% |
| Danmini→Ennio / RF11 / leaf5 | 0.10985 / 0.34460 | 0.33792 / 0.74960 | 0.6567 | 44.68% |
| Danmini→Ennio / RF11 / leaf20 | 0.14327 / 0.35937 | 0.34919 / 0.74466 | 0.6603 | 70.92% |
| Ecobee→Ennio / Binary / baseline | 0.00000 / 0.18667 | 0.02667 / 0.54000 | 0.7416 | 89.07% |
| Ecobee→Ennio / Binary / weighted | 0.00000 / 0.16667 | 0.02667 / 0.52667 | 0.7287 | 89.05% |
| Ecobee→Ennio / Binary / leaf5 | 0.00000 / 0.21933 | 0.05192 / 0.48716 | 0.7712 | 88.59% |
| Ecobee→Ennio / Binary / leaf20 | 0.00040 / 0.21558 | 0.07448 / 0.51063 | 0.7342 | 88.53% |
| Ecobee→Ennio / RF11 / baseline | 0.00000 / 0.31000 | 0.08000 / 0.69010 | 0.6899 | 88.61% |
| Ecobee→Ennio / RF11 / weighted | 0.00000 / 0.23667 | 0.08960 / 0.64347 | 0.6747 | 87.76% |
| Ecobee→Ennio / RF11 / leaf5 | 0.00175 / 0.36285 | 0.18862 / 0.73562 | 0.6816 | 87.90% |
| Ecobee→Ennio / RF11 / leaf20 | 0.00421 / 0.30728 | 0.28853 / 0.75426 | 0.6737 | 67.53% |

ทุกกรณีmedian/q99Ennioสูงกว่าต้นทาง คะแนนปกติเลื่อนไปอยู่ฝั่งโจมตีมากขึ้น ตัวอย่างbaselineEcobee→Ennio Binary block0–4มีFPR9.81/58.98/78.41/89.07/88.34%; RF11มี9.36/58.86/77.86/88.61/88.20% เป็นความต่างตามลำดับแถว ไม่สรุปว่าเป็นdriftตามเวลาจริงเพราะไม่มีtimestampยืนยัน

## TCP/UDP inputไม่ตรงreferenceเดิม

| คู่/โมเดล | TCP AUC | TCPตรวจพบsource→oracle | UDP AUC | UDPตรวจพบsource→oracle |
|---|---:|---:|---:|---:|
| Danmini→Ennio / Binary / baseline | 0.6701 | 50/89→9/89 | 0.6887 | 58/100→25/100 |
| Danmini→Ennio / Binary / weighted | 0.6919 | 49/89→14/89 | 0.7322 | 60/100→31/100 |
| Danmini→Ennio / Binary / leaf5 | 0.5109 | 38/89→1/89 | 0.6174 | 52/100→3/100 |
| Danmini→Ennio / Binary / leaf20 | 0.3142 | 10/89→1/89 | 0.4119 | 20/100→1/100 |
| Danmini→Ennio / RF11 / baseline | 0.6099 | 44/89→0/89 | 0.6546 | 54/100→9/100 |
| Danmini→Ennio / RF11 / weighted | 0.6447 | 43/89→0/89 | 0.7261 | 58/100→8/100 |
| Danmini→Ennio / RF11 / leaf5 | 0.5621 | 34/89→0/89 | 0.6912 | 64/100→0/100 |
| Danmini→Ennio / RF11 / leaf20 | 0.4840 | 29/89→0/89 | 0.6071 | 55/100→0/100 |
| Ecobee→Ennio / Binary / baseline | 0.7703 | 86/89→4/89 | 0.7560 | 90/100→10/100 |
| Ecobee→Ennio / Binary / weighted | 0.7951 | 86/89→10/89 | 0.7908 | 89/100→13/100 |
| Ecobee→Ennio / Binary / leaf5 | 0.5748 | 84/89→0/89 | 0.5766 | 95/100→1/100 |
| Ecobee→Ennio / Binary / leaf20 | 0.3734 | 62/89→0/89 | 0.4332 | 76/100→7/100 |
| Ecobee→Ennio / RF11 / baseline | 0.6168 | 85/89→0/89 | 0.5333 | 88/100→3/100 |
| Ecobee→Ennio / RF11 / weighted | 0.7126 | 83/89→0/89 | 0.7089 | 88/100→4/100 |
| Ecobee→Ennio / RF11 / leaf5 | 0.6568 | 73/89→0/89 | 0.5832 | 88/100→0/100 |
| Ecobee→Ennio / RF11 / leaf20 | 0.7274 | 57/89→0/89 | 0.6460 | 51/100→0/100 |

ที่oracle RF11 TCPเป็น0/89ครบทั้ง8กรณี ส่วนUDP0–9/100: การลดFPด้วยจุดตัดเพียงอย่างเดียวไม่รักษาRecallกลุ่มนี้ AUCอาจดีขึ้นแต่ไม่รับรองประสิทธิภาพณจุดตัดFPRต่ำ เช่นRF11/Ecobeeleaf20 TCP AUC0.7275สูงกว่าbaseline0.6168 แต่oracleTCPยัง0/89

Binaryleaf20มีAUCต่ำกว่า0.5ทั้งTCP/UDPทั้งสองคู่ ไม่ได้หมายความว่าควรกลับทิศscoreทั้งโมเดล เพราะนี่เป็นเพียงกลุ่มattackและอุปกรณ์ที่เลือกวินิจฉัย

## จับคู่แถว FP กับbaseline

| คู่/โมเดล | FPคงอยู่ | FPใหม่ | FPเดิมที่แก้ได้ | candidate FPRเมื่อคงcutoffbaseline |
|---|---:|---:|---:|---:|
| Danmini→Ennio / Binary / weighted | 6,149 | 14 | 4,962 | 15.527% |
| Danmini→Ennio / Binary / leaf5 | 10,991 | 6,118 | 120 | 24.000% |
| Danmini→Ennio / Binary / leaf20 | 7,256 | 6,148 | 3,855 | 31.481% |
| Danmini→Ennio / RF11 / weighted | 5,031 | 29 | 3,926 | 12.409% |
| Danmini→Ennio / RF11 / leaf5 | 8,932 | 3,159 | 25 | 58.450% |
| Danmini→Ennio / RF11 / leaf20 | 8,929 | 11,113 | 28 | 63.366% |
| Ecobee→Ennio / Binary / weighted | 25,342 | 50 | 42 | 64.614% |
| Ecobee→Ennio / Binary / leaf5 | 25,225 | 26 | 159 | 65.100% |
| Ecobee→Ennio / Binary / leaf20 | 25,169 | 145 | 215 | 70.125% |
| Ecobee→Ennio / RF11 / weighted | 25,035 | 1 | 215 | 64.455% |
| Ecobee→Ennio / RF11 / leaf5 | 25,073 | 3 | 177 | 68.721% |
| Ecobee→Ennio / RF11 / leaf20 | 18,688 | 10 | 6,562 | 69.146% |

- RF11/Danminileaf20: FPใหม่11,113และแก้FP28 จึงเพิ่มสุทธิ11,085 ทั้งที่cutoffเพิ่ม0.336667→0.358572 คะแนนปกติบางแถวจึงสูงขึ้นจริง ตัวอย่างdata-row-index0ของEnnio/benign_traffic.csv: score0→0.798536 (แถวสุดขั้วที่เลือกแสดง ไม่ใช่ตัวอย่างสุ่มหรือภาพแทนทั้งกลุ่ม)
- Binary/Danminileaf5: ใช้cutoffตัวเองFPR43.757% แต่ถ้าคงcutoffbaselineเป็น24.000% เทียบbaseline28.417% ชี้ว่าการลดcutoffมีส่วนสำคัญกับFPเพิ่มในกรณีนี้ อย่างไรก็ดีTCP/UDP AUCลดด้วย จึงไม่ใช่ปัญหาcutoffอย่างเดียว
- RF11/Ecobeeleaf20: FPR47.821%ดูดีขึ้นจาก64.578% แต่เมื่อคงcutoffbaselineFPR69.146% การเปลี่ยนจุดตัดมีส่วนกับFPRที่ลดลง ไม่ใช่หลักฐานว่าแยกคะแนนดีขึ้นในช่วงFPRต่ำ
- การคงcutoffข้ามfamilyเป็นการสลับค่าจุดตัดเชิงพรรณนา ไม่ใช่ตัวเลือกใช้งาน เพราะscaleคะแนนของแต่ละโมเดลต่างกัน
- FP_examples.csvเลือกสูงสุด10แถวต่อกลุ่มnew/rescuedตามขนาดการเปลี่ยนscore (tieเรียงfile_id/row_index) ไม่ใช่การสุ่ม; file_id22=Ennio_Doorbell/benign_traffic.csv, row_indexเริ่ม0เฉพาะข้อมูล ไม่รวมheader ไม่ส่งออกหรือแก้rawdataset

## ข้อสรุปและงานถัดไป

## ควรทำอะไรต่อ

1. **ตรวจ features ของแถวปกติที่เตือนผิด เทียบกับปกติที่ทายถูกและ TCP/UDP ที่พลาด** โดยใช้ตัวอย่าง/ตำแหน่งแถวที่จัดไว้ เทียบข้อมูลฝึกของแต่ละ fitset ด้วย เพื่อหากลุ่ม features ที่เปลี่ยนข้ามอุปกรณ์หรือพาคะแนนปกติขึ้นสูง ขั้นนี้ยังไม่ต้องเปลี่ยน dataset หรือฝึกใหม่
2. ใช้หลักฐานนั้นกำหนดการปรับเพียงหนึ่งปัจจัยล่วงหน้า แล้วทดลองบนกรอบ fit3/cal1/held1 และแถวเดิม พร้อมตรวจ FPR, Recall กลุ่ม input ไม่ซ้ำ และคุณภาพ11คลาส เกณฑ์เดิมต้องคงไว้ ยังไม่ควรเพิ่ม leaf หรือยกจุดตัดต่อโดยไม่มีหลักฐาน
3. เมื่อ pilot ผ่านเกณฑ์ครบ จึงยืนยันหลาย folds/seeds ก่อนสรุปความเสถียร

**ตรวจคะแนนรอบนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่เสร็จ และยังไม่พร้อมสรุปใช้งานจริง** ข้อค้นพบนี้มาจาก Ennio อุปกรณ์เดียวซ้ำหลายโมเดล ไม่ใช่16ตัวอย่างอิสระ ทั้งสองคู่ใช้ fitset ต่างกันจึงไม่ใช่การแยกผลของ calibration device เพียงปัจจัยเดียว

ไม่ได้แก้ dataset/labels/features/AE/โมเดล/จุดตัดใช้งานเดิม และไม่เปิด outer test ตรวจ SHA ของ dataset25 supplied/89 extracted และผลเดิมผ่าน



สำหรับการตรวจfeaturesรอบถัดไป ควรใช้กลุ่มFPใหม่/คงอยู่/แก้ได้/ทายถูกและcommonTCP/UDPที่พลาด เทียบfit3benignแยกdevice/classบนfeatures115เดิม ตรวจrobustquantilesและกลุ่มfeaturesร่วมกัน ระวังค่าศูนย์/หางหนาและแถวซ้ำ ผลเชิงสัมพันธ์ใช้ตั้งสมมติฐาน ไม่อ้างfeatureใดเป็นสาเหตุจนกว่าจะมีablationที่กำหนดล่วงหน้า

## กราฟ

ECDF: เส้นอยู่ขวามาก=ได้คะแนนสูงกว่า; เส้นดำคือsourcecutoff เส้นม่วงคือoracle ห้ามรวมscaleข้ามโมเดล

![Danmini ECDF](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/01_ECDF_Danmini.png)

![Ecobee ECDF](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/02_ECDF_Ecobee.png)

![Recall tradeoff](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/03_oracle_tradeoff.png)

## การตรวจรับ

- tests4ผ่าน รวมties/nextafter/>=/FPpartition/AUCties
- sourcecutoffตรง16/16,นับบล็อกซ้ำ240กลุ่ม,ต้นทางและoracleผ่านbudget160/160บล็อก
- AUCเทียบsklearn32ค่า,KSเทียบscipy16ค่า,จับคู่identity32ครั้ง
- ตรวจSHAparentV6/V7รวมโมเดล/ผล/คะแนนเดิม และdataset25supplied+89extractedก่อน/หลังผ่าน ไม่มีfit/inferenceใหม่ ไม่เปิดoutertest
- protocolและsourceถูกตรึงก่อนคำนวณdiagnostics; การเลือกสองคู่เป็นposthocจากผลรุ่น7ที่เห็นแล้ว ไม่เปลี่ยนเกณฑ์คุณภาพ

รายละเอียด [lock](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/diagnostic_lock.json), [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/integrity.json), [block counts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/block_counts.csv), [paired FP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/paired_FP.csv), [examples](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/FP_examples.csv) และ [JSONเต็ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_shift_v8/case_diagnostics.json)
