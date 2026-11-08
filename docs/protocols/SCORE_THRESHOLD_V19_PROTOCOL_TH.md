# ตรวจคะแนนและจุดตัด 10k เดิม — รุ่น19

27 ตุลาคม 2026 · งานวินิจฉัยหลังทดลอง ไม่ใช่การฝึกหรือเลือกโมเดลใหม่

วิเคราะห์สองคู่เดิม: fit_07 Danmini→Samsung และ fit_06 Danmini→SimpleHome_XCS7_1003_WHT เทียบ RF11 mask รุ่น10/2k, รุ่น16/10k และรุ่น18/10k benign×2 รวม6กรณี ใช้12score bundlesเดิม ตรวจ alignment ของ classes/devices/file_id/row_index/blocks และ masks รุ่น16เดิม ห้ามคัดแถวใหม่ ไม่ใช้ outer validation/test

ก่อนวิเคราะห์ตรึง code/tests/protocol/parent manifests/route metrics/cohort masks/model references/score bundles/current reference/runtime ไว้ใน diagnostic_lock พร้อม source snapshot รักษาเอกสารและผลเก่าทุกไฟล์

1. ทำซ้ำจุดตัด source benign 1% integer ต่อ5rank blocks/minimum1000 แถว ด้วย comparator>= และ nextafter เดิม ตรวจ source budget และ actual held FP/FN เทียบผลรุ่น18ทุกค่า
2. เปรียบเทียบการกระจายคะแนน source benign/held benign/held attack แยกคลาสและ fixed_raw_common/joint_effective_common รวม unmatched แต่ละแบบ จำนวนsupportไม่เปลี่ยนระหว่างfamily รายงานROC AUCที่คิดtiesครึ่งคะแนนและROCช่วงFPRต่ำ โดยแยกจากผลที่จุดตัดจริง ไม่ให้คะแนนaggregateที่สูงบดบังTCP/UDPกลุ่มใหม่ขนาดเล็ก
3. คำนวณ **target gate oracle**: จุดตัดต่ำสุดจากheld benignที่ทำให้deviceFPR<=1.2% และทุกblock<=2% และ joint oracle=max(sourcecut,targetgate) แถวปลายทางชุดเดียวกับที่วัดผลถูกใช้หาจุดตัดนี้ จึงเป็นขีดจำกัดเชิงวินิจฉัย ไม่ใช่ผลทดสอบอิสระ ไม่ใช่ค่าพร้อมdeploy ห้ามบันทึกลงmodel referenceหรือthresholdสำหรับinference
4. หาขอบเขตบนของจุดตัดที่รักษาalert countsเทียบทั้ง2kและ10kเดิมต่อattack class ในoverall/fixedrawunmatched/fixedrawcommon/jointeffectiveunmatched/jointeffectivecommon กลุ่มย่อยต้องsupport>=20 ใช้loss0%และ1%แบบintegerแยกกัน ถ้าfloor>ceiling ยืนยันว่าไม่มีจุดตัดเดียวบนคะแนน/แถวเหล่านี้ที่ผ่านcomponent constraintsดังกล่าว ถ้ามีช่วง **ไม่รับรองglobalmacro/type/coverage/qualityทุกข้อ** ไม่ใช้เป็นเกณฑ์รับโมเดลใหม่
5. เปรียบเทียบแถวปกติFP/TNและโจมตีTP/FNที่เปลี่ยนระหว่างfamily พร้อมตัวอย่าง metadata/คะแนน/จุดตัด/novel flags แบบdeterministicสูงสุด8แถวต่อกลุ่ม/คลาส ไม่แก้CSVต้นฉบับ ไม่อ้างfeature causalityจากคะแนนอย่างเดียว
6. crossoverใช้ตัวเลขจุดตัดเก่าที่มีอยู่สลับกับคะแนนต่างfamilyเพื่ออธิบายความไวเท่านั้น คะแนนโมเดลต่างกันไม่มีscale calibrationที่รับรอง decompositionไม่ใช่เหตุเชิงสาเหตุ ไม่เสนอcrossoverเป็นpolicyใช้งาน

ตรวจรับด้วยdirect countsทุกpolicy/group/class, scipy Mann–Whitney AUCและKS, boundary predecessor/successor, exact repeated analysis, parent manifests/source/data hashes พร้อมภาพจริง ปิดด้วยREPORT_MANIFEST เก็บก่อนแก้เอกสารcurrentทุกฉบับ ห้ามแก้ source ที่ตรึงแล้ว หากต้องซ่อมให้แยกรุ่นและเก็บdiff/SHA

ผลต้องระบุว่าหลักฐานสนับสนุนการตรวจcalibrationต่อ หรือควรปรับscore representation/ความครอบคลุมข้อมูลฝึกก่อน โดยไม่รับประกันว่าจะดีขึ้น ไม่เริ่มข้อ2/ฝึกใหม่/ไล่น้ำหนัก/ขยายfolds/seeds/เปลี่ยนcurrent referenceในงานนี้
