> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/NEXT_EXPERIMENT_PROPOSAL_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ข้อเสนอทดลองหลังตรวจfeatures รุ่น9 — ยังไม่ได้เริ่มฝึก

สมมติฐาน: การพึ่งMI_dir/Hที่distributionต่างตามอุปกรณ์ อาจมีส่วนให้benignEnnioถูกเตือน และพลาดcommonTCP/UDPที่มีค่ากลุ่มนี้ใกล้benignfitdevices การตรวจdescriptiveยังไม่พิสูจน์สาเหตุ จึงควรใช้groupablationเพื่อตรวจ ไม่รับรองว่าจะเพิ่มคุณภาพ

เสนอหนึ่งcandidate: mask30คอลัมน์MI_dir/Hเป็นค่าคงที่0ในpipelineทดลองทั้งfitและscore คงrawdataset115คอลัมน์,actualtrainrows,RFarchitecture/parameters,seed,baselineleaf1และclassweightเดิม แยกoutput/version/modelทั้งหมด; modelยังรับ115คอลัมน์แต่30คอลัมน์ไม่ให้ข้อมูล ห้ามแก้CSVหรือfeaturecacheต้นฉบับ กลุ่มHH/HH_jit/HpHp85คอลัมน์คงเดิม ไม่ทดลองweighted/leaf/transformอื่นพร้อมกัน

ขอบเขตเริ่มต้นที่เสนอ: กรอบV6fit3/cal1/held1ครบ20directions fold04/seed44, Binary/RF11,10fitsets×2arms=20newforests/40scorebundles เทียบbaselineเดิม40routeevaluations อีก40candidateevaluations เลือกจุดตัดbenignจากcalibrationdeviceที่กันออกของแต่ละโมเดลเองตามสูตรเดิม ไม่เอาheldหรือค่าจากรุ่น9มาปรับthreshold/แถว/น้ำหนัก

ก่อนรันต้องตรึงprotocolและทดสอบmaskทั้งfit/inference/schema/roundtrip/identity; ใช้guardsคุณภาพV6/V7ครบ: deviceFPR<=1.2%,blockFPR<=2%,macroRecallloss<=0.1pp,perclass/actual/common-unmatchedRecallloss<=1pp,RF11typeF1loss<=1pp,coverage/usefulเดิม รวมทุกdirections ไม่เลือกจากค่าเฉลี่ยอย่างเดียว ไม่แก้guardsย้อนหลัง ไม่ใช้baselineเป็นqualifiedfallbackเมื่อไม่ผ่าน

ความเสี่ยง: MI_dir/Hอาจมีประโยชน์ต่อattackบางประเภท การปิดอาจลดRecallหรือtypeF1และเสียคุณภาพ แม้FPลดจึงยังต้องตรวจทุกguard ถ้าผ่านจึงยืนยันfolds/seedsเพิ่มเติม; ถ้าไม่ผ่านให้รายงานผลลบและทบทวนสมมติฐาน ไม่ถอดfeaturesถาวรหรือขยายseedsอัตโนมัติ

นี่เป็นข้อเสนอสำหรับการทดลองถัดไป ยังไม่มีการสร้าง/ฝึกcandidate ไม่มีการแทนโมเดลเดิม และไม่เปิดoutertest
