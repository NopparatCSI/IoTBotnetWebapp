# ตรวจ features ของ FP/TN และ TCP/UDP ที่พลาด — รุ่น9

26ตุลาคม2026: post hoc development diagnostic หลังอ่านผลคะแนนรุ่น8 ไม่ใช่การยืนยันอิสระ

## ขอบเขต

ตรวจ16กรณีเดิม fold04/seed44: fit_08 Danmini→Ennio และ fit_05 Ecobee→Ennio, Binary/RF11 × baseline/weighted/leaf5/leaf20 ใช้คะแนน/จุดตัดเดิมทั้งหมด ไม่มี fit/inference/model selection ใหม่

อ่าน115features float32ที่ใช้กับRFจริงจากcacheเดิม โดยเชื่อม file_id/row_index และตรวจhashกับต้นฉบับ อุปกรณ์ทั้งหมดต้องมีouterrole=train ไม่อ่านoutertest ใช้แถวฝึกRFจริงสร้างreferenceปกติแยก3อุปกรณ์ของแต่ละfitset ไม่ใช้metadataเป็นinput

## กลุ่มและการเปรียบเทียบที่ตรึงก่อนคำนวณ

- Ennio benignทั้งหมด/FP/TN; common-unmatched GafgytTCP/UDP ทั้งหมด/FN/TP; persistedFP/newFP/rescuedFP/bothcorrectเทียบbaselineบนแถวเดียวกัน
- Reference: benignจากsourcecalibrationทั้งหมด และbenignที่ถูกสุ่มฝึกRFจริงของแต่ละ3fitdevices ตรวจidentityfitsetตรงรุ่น6
- Primarycontrast FP_vs_TN; TCP_FN/UDP_FNเทียบFPและTN; TCP_all/UDP_allเทียบFPและTNเพื่ออ่านกรณีFNน้อย; newFP_vs_bothcorrect และ newFP_vs_rescuedFP
- ค่ารายfeature: min/q01/q10/q25/median/q75/q90/q99/max, zero fraction; per-feature empirical AUC=P(A>B)+halfcreditties, Cliff delta=2AUC-1, KS distance ไม่มีp-value/สมมติฐานแถวอิสระ ไม่เรียกตัวชี้วัดนี้ว่าmodel AUCหรือfeature importance
- ตรวจนอกenvelope min(q01ของ3fitdevices) ถึง max(q99ของ3fitdevices) และนอกfull min/maxของsamplebenignที่ฝึกจริง เป็นเพียงempiricalcoverage ไม่พิสูจน์OODหรือcause
- ตรวจความไวต่อแถวซ้ำ: นับunique115inputด้วยhash32float32เดิม และคำนวณeffectโดยให้น้ำหนักแต่ละpatternเท่ากัน ภายในแต่ละกลุ่มเท่านั้น ไม่ลบหรือเปลี่ยนข้อมูลฝึก ไม่อ้างว่าuniqueเท่ากับindependent
- ตรวจexactfeatureequalityระหว่างcommonTCP/UDPกับbenignEnnio และแจกแจงRF11closed_setจากผลเดิม เพื่อช่วยอ่านผลผิด ไม่ตีความว่าfeatureใดเป็นสาเหตุ
- กลุ่มn<20ระบุsmallgroup ห้ามใช้สรุปแรง; กลุ่มว่างรายงานNone; ไม่รวมจำนวนแถวซ้ำข้ามกรณีเป็นข้อมูลใหม่
- จัดอันดับfeaturesตาม|Cliffdelta|ของFP_vs_TN เฉลี่ย4baselineกรณีสำหรับรูปหลัก กรณีเปรียบเทียบอื่นเรียงeffectรายกรณี กลุ่มprefixใช้ค่าเฉลี่ยต่อfeatureไม่ใช่sum เพราะจำนวนคอลัมน์ต่างกัน ไม่คัดfeatureเข้าโมเดลจากรายงานนี้
- แสดงตัวอย่างสูงสุด5แถวต่อFP/TN/TCP_FN/UDP_FN/newFP/rescuedFP เรียงscoreสูงก่อนFP/ต่ำก่อนFN พร้อมfile_id/row_index; เป็นตัวอย่างที่เลือก ไม่ใช่สุ่ม ไม่ส่งออกdatasetทั้งหมด

## ตรวจรับ

เก็บผลในresults/feature_diagnostics_v9 แยกจากผลเดิม ตรวจSHAของV6/V7/V8และcacheที่ใช้/25supplied+89extractedก่อนและหลัง ตรวจlookupตรงrawCSVตัวอย่างต่อsource; countsตรงรุ่น8, partition/identity/featurequantiles/effectเทียบsklearnและscipy ต้องผ่าน จัดรายงานภาษาไทยและตรวจPNGทุกภาพก่อนตรึงmanifest

ไม่แก้dataset/labels/115features/AE/โมเดล/จุดตัดเดิม ไม่เปิดoutertest ไม่ทำablationหรือทดลองฝึกโดยอัตโนมัติ งานนี้ใช้หาสมมติฐานสำหรับการทดลองหนึ่งปัจจัยที่ต้องกำหนดล่วงหน้า
