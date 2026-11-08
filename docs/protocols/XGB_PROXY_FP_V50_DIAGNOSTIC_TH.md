# วินิจฉัย50 — กลุ่มเตือนผิดจากคะแนนpilot49เดิม

30 ตุลาคม 2026 · ตรึงขอบเขตก่อนอ่านค่าคะแนนจริงในรอบ50

เป้าหมาย: อธิบายว่าdepth3เพิ่มFPจาก25เป็น42อย่างไร กลุ่มใดเกิดซ้ำ/เกิดใหม่/หายไป และdepth6ยังมีปัญหาที่ใด ก่อนกำหนดสูตรทดลองใหม่ เจ้าของการตัดสินใจคือผู้ใช้ รอบนี้ไม่มีการเลือกสูตรหรือจุดตัดใหม่

อ่านค่าตัวเลขได้เฉพาะ12scores.npzของ49: 3fold × depth3/6 × PROXY_CAL/MODEL_DEV ผูกSHAกับREPORT_MANIFEST49ก่อนเปิด อ่านJSONสัญญา/จุดตัด/metrics/decision49และรายงานเดิมเพื่อเทียบหลักฐานได้ ไม่เปิดrawfeatures, FITarrays47/weights44, modelobjects, officialCAL/EVAL, outer4 หรือไฟล์คะแนนของรุ่นอื่น ไม่ฝึก/predict/bootstrap/ค้นหาจุดตัด

## ลำดับและข้อตรวจ

1. ตรวจparent49/เอกสารร่วมก่อนแก้ เก็บฉบับก่อน5ไฟล์และpreservationbaseline ทดสอบโปรแกรมบนsyntheticก่อนอ่าน12bundlesจริง ตรึงsource/tests/config/SHAก่อนanalysis_001; ถ้าผิดให้เก็บattemptเดิม ไม่แก้ผลเก่า
2. ตรวจpairedidentityทุกmetadata, labelbinary/score/headคงที่ภายในinputgroup, ค่าfinite/dtype/shape, CALnormalเท่านั้น และderive6cutsด้วยnextafterจากCALเดิมเพื่อยืนยันตรง49เท่านั้น ไม่สร้างcutใช้งานใหม่
3. คำนวณrow/pattern FP-FN ต่อfold/source/block; patternหนึ่งvote/groupต่อfold แยกgroup-classpairsและclosedtypeerrors ไม่เปลี่ยนmixedlabels ไม่หักirreduciblebound
4. แยกpairedFP/FN depth6→3เป็นshared/new/resolved; เก็บcaseidentityและทั้งสองscore/head/owncut/ownmargin เพื่อย้อนกลับครบทุกcase
5. วิเคราะห์normaltailของCAL→MODEL_DEVต่อsourceและpooled: q50/q90/q95/q99/max, FPRที่cutเดิม, patternFPR, above-CALmaxแบบstrict, FPmargin≤0.01/(0.01,0.1]/>0.1, score≥0.5, closedbenign/closedattack และcandidateclass การกระจุกแยกsource/block/pattern พร้อมsupportทุกcell; denominator0ให้null ไม่แทนอัตราศูนย์
6. ตรวจrawrow/groupที่ปรากฏข้ามfoldและCAL/DEV overlapภายในfold ไม่บวก12sourcecellsเป็น12เครื่องอิสระ การจัดกลุ่มใช้group_idที่มีอยู่แล้ว ไม่อ่านfeaturesเพื่ออธิบายสาเหตุเชิงfeature
7. ตัวตรวจอิสระใช้scalar/Counter/sets/sorted-listคำนวณprofiles/pairedcases/tails/quantiles/calibrationซ้ำ เทียบmetricsเดิม49และglobaldecisionเดิม ไม่มีทดสอบปรับcutบนDEV
8. สรุปข้อเท็จจริง/ข้อจำกัด/สมมติฐานสำหรับงานถัดไปแยกกัน อัปเดตHistorychat/SummarySimple50/History/Status/index พร้อมarchive/seal ไม่มีสร้างtrainingprotocolหรือเลือกcandidateใหม่ในขั้นวินิจฉัยนี้

## ข้อจำกัดในการตีความ

คะแนนสองdepthต่างสเกล จึงไม่ใช้ขนาดrawcut/scoreเทียบตรงเพื่ออ้างสาเหตุ เพียงการสูงกว่าcutของตัวเองหรือtailCALของตัวเองบอกความผิดพลาดเชิงการตัดสินใจได้ ยังแยกเหตุจากweights/features/optimizationไม่ได้ ข้อมูลDEVยังเป็นsourceที่พบในINNER_FIT กลุ่มใหญ่53028/578924ไม่ถูกheldout และหลายcellมีnormalเพียงประมาณ229–260แถว ไม่อ้างqualificationหรือสาเหตุของunseen-device shift จากผลนี้

ฐานยังเป็นdepth6/fullFIT44 ส่วนreference10/WebApp36/datasetคงเดิม รุ่นฝึกล่าสุด49 งานวินิจฉัยใหม่50 ไม่เปลี่ยนผล49ที่depth3ถูกปฏิเสธ
