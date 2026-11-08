# เปรียบเทียบ fit2 กับ fit3 แบบจับคู่จากผลเดิม

26 ตุลาคม 2026 — ผู้ใช้อนุญาตให้เริ่มข้อ1 แยกผลของจำนวน/ความหลากหลายอุปกรณ์ฝึกออกจากการถ่ายโอนจุดตัด แล้วเสนอขั้นถัดไป

## ขอบเขต

ใช้คะแนนที่บันทึกไว้ของรุ่น4 (fit3) และรุ่น5 (fit2) รวม60คู่/120models: folds01/04/05 seed44 ×5evaluationdevices×Binary/RF11×baseline/weighted ตรวจครบไม่เลือกเฉพาะกรณีดี/แย่ ไม่fit/ทำนายใหม่ ไม่แก้dataset,models,AE,sourceหรือcutoffเดิม ไม่ประเมินoutertest

ผลเดิมเคยเห็นแล้ว จึงเป็นdiagnostic development ไม่ใช่การยืนยันอิสระใหม่ และไม่เลือกfamilyหรือปรับthresholdใช้งานจากงานนี้

## เงื่อนไขการจับคู่

- evaluation device และ file_id/raw row_index/classes/device/blocks ต้องเท่ากันและลำดับตรงทุกแถว
- source calibrationตัวแรกต้องเป็นอุปกรณ์และvalidbenignrowsชุดเดียวกันทั้งสองรุ่น
- fit2ต้องเป็นactualrow subsetของfit3ที่ตัดออกเพียง1อุปกรณ์ ซึ่งเป็นcalibrationตัวที่สองของรุ่น5 ต้องไม่มีheld/sourcecalibrationปะปน
- RF configuration/seed/115featuresเหมือนกัน ตรวจparametersและSHAmodels; weightsและhashreferenceต้องมาจากactualfitที่ถูกต้อง
- seedเดียวกันไม่ได้ทำให้bootstrapแต่ละแถวตรงกันเมื่อจำนวนแถวฝึกต่างกัน การเพิ่มอุปกรณ์เพิ่มทั้งจำนวนแถวและความหลากหลาย จึงไม่แยกสองปัจจัยนี้เชิงสาเหตุจากงานนี้เพียงอย่างเดียว

## กลุ่มแถวคงที่

ตรวจmatched2เป็นsubsetmatched3ก่อนแบ่งกลุ่ม: matched_both=matched2, newly_covered_by_fit3=matched3&~matched2, common_unmatched=~matched3 สามกลุ่มแบ่งallrowsครบโดยไม่ทับกัน

**Primaryกลุ่มinputไม่ซ้ำใช้common_unmatchedเดียวกันทั้งสองmodels** ไม่เทียบunmatchedของแต่ละรุ่นโดยตรง เพราะสมาชิกเปลี่ยนเมื่อเพิ่มอุปกรณ์ เก็บsupportทุกคลาส Missing/zero-support=N/A และใช้support>=20สำหรับสรุปpaired class changesหลัก ไม่ถือว่าunmatchedเป็นชนิดโจมตีหรือrecordingใหม่

## การวัด

1. Main operating point: source-one ใช้benignอุปกรณ์เดียวกันและexact max5blocksงบ1%สูตรเดิม แต่คำนวณthresholdแยกตามคะแนนของแต่ละmodel ต้องสร้างซ้ำตรงผลเดิม
2. Target-benign oracle: เลือกจากbenignของอุปกรณ์ตรวจเองด้วยmax5blocksงบ1% และวัดRecallบนแถวเดิม ใช้เพื่อวินิจฉัยtransferเท่านั้น ข้อมูลbenignถูกใช้ซ้ำ จึงไม่ใช่holdout performance ไม่ใช้attacklabelsเลือกcutoff ค่าFPRจริงอาจไม่เท่ากันระหว่างmodelsเพราะtiesและworstblock ต่างกัน ให้เรียกว่า**งบเดียวกัน** ไม่ใช่FPRเท่ากันพอดี
3. Ranking: ROC AUCของคะแนนโจมตีแต่ละcohort/classเทียบกับ**allbenignของevaluationdeviceชุดเดียวกัน** ในทั้งสองรุ่น นับtiesครึ่งหนึ่ง ไม่มีp-values/การอนุมานpopulationจากแถวที่พึ่งพากัน
4. FP/FN, MacroRecall, Recallรายclass/cohortและsource/targetbenignscore distribution แยกmodel/point เก็บRF11present-classargmaxMacroF1ที่มีอยู่แยกจากdetectionAUC/Recall

การเทียบsourceกับoracleช่วยแสดงความต่างของoperatingrule ไม่อ้างว่าแยกสาเหตุได้หมด หรือส่วนต่างสองmodeเป็นcausal decomposition AUCสูงของโจมตีรวมยังอาจกลบTCP/UDPกลุ่มเล็ก

## การรายงานและตรวจรับ

รายงานครบ60คู่ ตารางจับคู่และdeltafit3-minus-fit2บนแถวคงที่ แยกBinary/RF11/family เฉลี่ยcontextsภายในdeviceก่อนเฉลี่ยdevicesเท่ากัน รายคลาสเฉลี่ยเฉพาะdeviceที่มีsupport เก็บcountดีขึ้น/แย่ลง/เท่าเดิมพร้อมsupport ไม่ทำCIpopulationจากseed44เดียว ไม่ใช้ผลนี้รับรองโมเดลเต็มfit5

ตรวจsource/runtime/inputlocksก่อนคำนวณ, actual fit/cal/evaluation identity/reference masks, reproductionของsourcecutoffและคะแนนเดิม, exactoraclebudgets, AUCเทียบsklearn, cohortpartition, classcounts, oldmanifestsและdataset25/89unchanged ตรวจภาพก่อนส่ง สรุปสิ่งที่ข้อมูลรองรับ/ยังแยกไม่ได้ และเสนอการทดลองถัดไปโดยไม่ฝึกใหม่ในรอบนี้
