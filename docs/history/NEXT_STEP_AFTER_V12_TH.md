# ขั้นถัดไปหลังคง RF11mask/sqrt เป็นฐาน

## รุ่นที่ใช้ต่อ

ยืนยันใช้RF11maskรุ่น10 max_features=sqrt เป็นฐานวิจัย มี10inner-fitsetmodelsของfold04/seed44ตาม CURRENT_RESEARCH_REFERENCE.json ตรวจSHAของmodelและreferenceครบแล้ว โมเดล0.30ของรุ่น12ไม่ถูกเลือกและยังเก็บผลแยกไว้ ไม่มีการcopyทับหรือเปลี่ยนdataset โมเดลเหล่านี้เป็นinner-developmentreference ยังไม่ใช่โมเดลที่ผ่านเกณฑ์ใช้งานจริง

## สิ่งที่ยังต้องแก้

RF11mask/sqrtมีFPRเฉลี่ย1.295%,commonTCPRecall87.42%,commonUDPRecall76.73%,present-classmacroF198.250% แต่deviceFPRแย่สุด6.088%/block12.196% และรุ่น11พบ5คู่ไม่มีthresholdที่ผ่านtargetFP+Recallcountguardsพร้อมกันบนคะแนนเดิม อีก1คู่ติดsourcebudget จึงยังยืนยันความเสถียรหรือแก้ทั้งหมดด้วยการยก/ลดcutoffอย่างเดียวไม่ได้

## ทดลองที่แนะนำต่อ — ยังไม่ได้เริ่มฝึก

**ทดลองปรับsample weightsตามความถี่patternของinputหลังmask ภายในtrainเท่านั้น** เป็นหนึ่งปัจจัยบนRF11mask/sqrt คงRFparams/actualrows/labels/schema/maskเดิม ไม่ลบแถวซ้ำหรือแก้CSV

เหตุผล: RF11maskให้representationที่ดีขึ้นแล้ว แต่ยังมีตัวอย่างโจมตีที่ได้คะแนนใกล้benign การเปลี่ยนน้ำหนักpatternมีเป้าหมายให้patternที่ซ้ำมากมีอิทธิพลน้อยลงและpatternที่พบน้อยมีบทบาทมากขึ้น โดยยังเก็บinformationและทุกแถวไว้ เป็นสมมติฐานการทดลอง ไม่รับรองว่าจะลดFPหรือFN

เคยทดลองpattern weightingก่อนmaskในรุ่น3/6แล้วและRF11ยังไม่ผ่านคุณภาพ การทดลองที่เสนอนี้ต่างตรงที่ใช้RF11mask/sqrtเป็นcontrolและนับfrequencyในeffective masked-inputspace จึงต้องถือเป็นcandidateใหม่และตรวจซ้ำ ไม่อ้างผลเดิมว่าweightingดีกว่าแล้ว

ข้อเสนอหนึ่งcandidateเพื่อให้reviewได้ก่อนfit:

1. fingerprintจาก115float32หลังmask30columnsที่ใช้จริง นับfrequencyภายในsourcefileของแต่ละfit3เท่านั้น (sourcefileแยกdevice/classอยู่แล้ว) ไม่ใช้calibration/held/testคำนวณweights
2. น้ำหนักแปรตาม1/sqrt(frequency),clip0.25–4,ปรับให้mean1ในแต่ละsourcefile ตามสูตรเดิมที่เคยตรวจโปรแกรมแล้ว เพื่อคงมวลน้ำหนักรวมต่อfile ไม่มีการresample/ลบrows/แก้labels; class_weightbalanced_subsampleเดิมยังอยู่ ต้องบันทึกeffectiveweightsเพื่อaudit
3. คงmax_features=sqrt,300trees/depth20/leaf1/seed44และMaskMIHเดิมทั้งหมด เปลี่ยนเฉพาะsample_weightตอนfit
4. เริ่มfold04/seed44,10fitsets/20directions RF11อย่างเดียว เทียบcurrentmask/sqrtและbaseline115เดิม ใช้sourcebenigncalibrationสูตรเดิมหลังmodel/scoresถูกตรึง ไม่เอาoracleรุ่น11หรือheldlabelsไปเลือกcutoff/แถว/น้ำหนัก
5. ตรึงprotocol/weights/การเลือกก่อนfit ใช้originalguardsเดิมและpreservationเทียบcurrentmaskแบบรุ่น12 ดูFPRทั้งmean/worst/blocks,Recallทุกclassและoriginal/effectivecommon,MiraiUDP,FP/FNและtypeF1 ห้ามเลือกเพียงเพราะFPRหรือAUCเฉลี่ยดีขึ้น

หากpilotยังไม่ผ่านให้เก็บผลลบและคงcontrol ไม่ผ่อนguards/เพิ่มfactorหรือขยายseedsอัตโนมัติ หากผ่านครบจึงยืนยันหลายfolds/seedsก่อนพิจารณาเว็บ/ทราฟฟิกจริง หัวข้อความเสถียรยังไม่ปิด

งานในรอบปัจจุบันเป็นการยืนยันรุ่นอ้างอิงและเตรียมข้อเสนอเท่านั้น ยังไม่ได้สร้างweightsหรือฝึกcandidateนี้ ไม่เปิดoutertest
