> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/INTERPRETATION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผลขั้น1: masked-pattern sample weighting รุ่น13

**ทดลองขั้น1เสร็จแล้ว ผลยังไม่ดีขึ้น จึงคง RF11mask/sqrt รุ่น10แบบไม่เพิ่มsample weightsเป็นฐานวิจัยต่อ** class_weightbalanced_subsampleเดิมยังใช้อยู่ คำว่าไม่เพิ่มsample weightsไม่ได้แปลว่าไม่มีclass weights

| ตัววัด | RF11mask/sqrtเดิม | เพิ่มmasked-pattern weights |
|---|---:|---:|
| FPRเฉลี่ยเท่ากันheld | 1.295% | 1.939% |
| FPRแย่สุดdevice | 6.088% | 15.710% |
| FPRแย่สุดblock | 12.196% | 16.965% |
| commonTCPRecallเฉลี่ย | 87.42% | 86.19% |
| commonUDPRecallเฉลี่ย | 76.73% | 74.76% |
| present-classmacroF1เฉลี่ย | 98.250% | 98.241% |
| FPรวมการประเมินซ้ำ | 9,091 | 11,100 |
| FNรวมการประเมินซ้ำ | 4,947 | 5,737 |

currentmaskดีกว่าweightedในตัววัดสรุปเหล่านี้ แม้AUCของcommonTCPบางส่วนดีขึ้น การดูAUCหรือF1ที่ใกล้เคียงกันอย่างเดียวจะพลาดปัญหาการเตือนผิด/Recall จึงไม่เลือกweightedตามoriginalguardsและpreservationที่ตรึงก่อนfit ผลจำกัดfold04/seed44 ไม่พิสูจน์ว่าweightingทุกรูปแบบจะด้อยกว่าเสมอ

## คู่ที่เตือนผิดเพิ่มเด่น

fit_09 Danmini→Ecobee: FP286→2,060จากbenignEcobee13,113แถว หรือFPR2.18→15.71% ขณะFN59→34ในคู่นี้ แต่ภาพรวมFNของทุกclassบวกข้ามroutesเพิ่ม790แถว ดูFN_by_class_changes.csv จำนวนรวมข้ามrotationsไม่ใช่uniqueincidents

sourcecutoffจากbenignDanminiลด0.076667→0.053333 ค่าq99scoreปกติDanminiลด0.053333→0.036667 แต่q99ของbenignEcobeeเพิ่ม0.106667→0.120000 แสดงว่าคะแนนต้นทาง/ปลายทางยังถ่ายโอนไม่สม่ำเสมอหลังweighting แม้sourcebudget1%ยังผ่านทุกblock ไม่ควรยืมcutoffcontrolหรือใช้targetlabelsย้อนเลือกจุดตัดจริง

นี่เป็นความต่างของคะแนนบนข้อมูลเดิมจากการเปลี่ยนการเรียนรู้ ไม่ใช่การแก้dataset ไม่สรุปfeatureใดเป็นสาเหตุเชิงกลไกจากกรณีเดียว

## สิ่งที่ตรวจยืนยัน

- weights10fitsetsตรึงก่อนfitแรก นับfrequencyของmaskedfloat32inputภายในsourcefileของfit3เท่านั้น ไม่ใช้held/calibration/test
- clip0.25–4,mean1ต่อfileครบ270source-file groups น้ำหนักเป็นsampleweightsเพิ่ม ส่วนclass_weightbalanced_subsampleยังคูณตามbootstrapเดิม ไม่ลบ/resampletrainingrows
- ตรวจeffectiveweightedrootmass30treesจาก10forestsตรงสูตรsampleweight×bootstrapcounts×classweight จึงยืนยันว่าweightsถูกใช้จริง
- 3000treesยังmax_features10(sqrt)และไม่splitบน30maskedcolumns;RFparams/actualrows/labels/115schema/maskอื่นเหมือนcontrol
- full20scorebundlesทำซ้ำตรง/sourcecal100blocks/counts/F1/AUC312/selectorผ่าน SHAparentและdataset25supplied+89extractedไม่เปลี่ยน

## รุ่นที่เก็บต่อ

คงRF11mask/sqrtรุ่น10เป็นcandidateวิจัยหลักตามCURRENT_RESEARCH_REFERENCE.json และresearch_recommendation.json ของรอบนี้ รุ่นweightedเก็บแยกเป็นผลทดลองลบ ไม่มีqualified/deployedmodelใหม่ ไม่เพิ่มclip/exponent/candidateอื่นหรือขยายseeds/foldsอัตโนมัติ

หัวข้อความเสถียรยังไม่เสร็จ: controlเดิมยังมีworstFPR/novelRecallบางคู่ไม่ผ่านตามรุ่น11 การทดลองขั้น1ครั้งนี้เสร็จแล้วโดยยังไม่แก้ปัญหานั้น ไม่เปลี่ยนdataset/labels/cache/AE/โมเดลหรือcutoffใช้งานเดิม และไม่เปิดoutertest
