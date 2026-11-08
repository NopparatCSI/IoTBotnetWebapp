> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf11_transfer_v11/INTERPRETATION_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# สรุปความหมายของผลตรวจรุ่น11

**ตรวจคะแนนและการถ่ายโอนจุดตัดรอบนี้เสร็จแล้ว** ใช้RF11รุ่น10และbaselineเดิม ไม่มีfit/inferenceใหม่ ผลจำกัดfold04/seed44และแถวdevelopmentเดิม

## พบปัญหาสองส่วน

1. **คะแนนปกติเปลี่ยนเมื่อข้ามอุปกรณ์** เช่นSimpleHome1003ต้องใช้sourcecutoff0.57667เพื่อคุมbenignต้นทาง แต่เมื่อนำไปDanminiจะพลาดUDPมาก การลองลดเป็น0.09667บนtargetเองทำUDP62/102→98/102 และFPRtarget0.002→0.72%ได้ ทว่าถ้านำcutoffเดียวกันกลับไปsourceSimpleHome1003จะเตือนผิด15.45%และผิดงบ1%ครบทั้ง5blocks จึงไม่ใช่cutoffเดียวที่ย้ายใช้ได้โดยตรง
2. **คะแนนโจมตีบางแถวทับซ้อนbenign** เช่นDanmini→Samsung: เพื่อคุมtargetFPตามเกณฑ์ต้องใช้threshold>=0.36666666666666675 แต่เพื่อรักษาTCPalertsตามguardเดิมต้องthreshold<=0.0033333333333332993 สองช่วงไม่ทับกัน การใช้target-gateoracleลดFPR6.09→0.81% แต่commonTCP84/87→78/87 และUDP100/103→81/103

จุดตัดtargetoracleใช้benigntargetชุดเดียวกับที่วัดผล เป็นขีดจำกัดเพื่อวินิจฉัย ห้ามนำค่าที่เห็นไปdeployหรืออ้างเป็นindependenttest Recallceilingยังใช้attacklabelsheldในการตรวจหลังผลถูกตรึง จึงไม่ใช่สูตรcalibrationที่นำไปเลือกจุดตัดใช้งานได้

## สรุปขอบเขต20คู่ของRF11mask

- **14คู่**: มีช่วงที่ผ่านsource1%/targetdevice1.2%/targetblock2%และRecallcountconstraintsที่ตรวจได้พร้อมกันในsampleนี้ ยังไม่รับรองglobalmacroRecallguardหรือqualityทุกข้อ
- **5คู่**: แม้อนุญาตoracleจากbenigntarget ก็ไม่มีthresholdบนคะแนนชุดนี้ที่ผ่านtargetFPcountsและรักษาRecallตามbaselineguardsพร้อมกัน ได้แก่ Danmini→Samsung,Danmini→SimpleHome1003,Ecobee→SimpleHome1003,Ecobee→Ennio,SimpleHome1003→Ecobee
- **1คู่**: SimpleHome1003→Danmini มีช่วงtarget-onlyแต่ขัดกับsourcebudgetเดิม

baselineก่อนmaskมีช่วงtarget-only/joint10/20คู่ ส่วนmaskเพิ่มเป็น15/20และ14/20ตามลำดับ จึงเป็นการปรับที่ช่วยrepresentationบางส่วน แต่ยังไม่ครบเกณฑ์

## เกณฑ์Recallมีความเข้มอย่างไร

ยึดbaselinealertsเดิมและยอมเสียfloor(1%×n)ตามprotocol ดังนั้นcommonTCPของSamsungn87ยอมเสีย0แถว และbaselineตรวจได้87/87 ตอนsourcecutoffเดิม รุ่นmaskปัจจุบันตรวจ84/87แล้วจึงไม่ผ่านการรักษาRecallรายคู่นี้ตั้งแต่ต้น การพิสูจน์ว่าไม่มีช่วงหมายถึงไม่ผ่านเงื่อนไขที่ตรึงไว้ในsampleนี้ ไม่ได้แปลว่าโมเดลแยกโจมตีไม่ได้เลยหรือไม่มีประโยชน์

บางคู่ทั้งsourceและheldจึงมีscore/thresholdtradeoffต่างกัน AUCสูงเฉลี่ยไม่รับประกันว่าจะรักษาการโจมตีทุกแถวใกล้ช่วงFPRต่ำได้ ตัวเลขthresholdในรายงานสรุปปัดเพื่ออ่าน แต่ผลbound/minimalityใช้float64เต็มรวมtiesด้วย>=

## สิ่งที่ควรทำต่อ

**คงRF11maskเป็นcandidateวิจัย แล้วทดลองปรับการฝึกหนึ่งปัจจัยเพื่อแก้การแยกคะแนน** การหาค่าcutoffใหม่เพียงอย่างเดียวบนscoresเดิมไม่สามารถผ่านcomponentguardsครบ20คู่ภายใต้เงื่อนไขปัจจุบันได้ จึงยังไม่ควรขยายfolds/seedsเป็นการยืนยันความเสถียร

เสนอการทดลองจำกัดถัดไป: ปรับmax_featuresของRF11maskจากsqrtเป็น0.30 โดยคงmask30columns/actualrows/115schema/depth/leaf/trees/seed/classweightsทั้งหมด ใช้10fitsets/20directionsเดิม และตรวจguardsV6/V10เทียบbaseline115เดิมครบ พร้อมรายงานเทียบRF11maskปัจจุบันด้วย สมมติฐานคือการให้แต่ละnodeพิจารณาfeaturesมากขึ้นอาจช่วยหาจุดแบ่งที่ใช้สัญญาณแยกกลุ่มที่ยังพลาด เป็นเพียงสมมติฐาน ไม่ได้พิสูจน์จากoracleและอาจทำให้overfitหรือFPสูงขึ้น จึงต้องตรึงprotocolก่อนfit

ยังไม่ได้เริ่มการฝึกmax_featuresรอบนี้ ไม่ใช้ผลtargetlabelsเลือกแถวฝึก/น้ำหนัก ไม่เปลี่ยนguardsให้ผ่านย้อนหลัง ไม่ใช้oraclecutoffจริง ไม่แทนbaselineอัตโนมัติ หากpilotใหม่ผ่านครบจึงยืนยันหลายfolds/seeds

**หัวข้อความเสถียรยังไม่ปิด** Dataset/labels/115features/AE/โมเดลและcutoffใช้งานเดิมไม่เปลี่ยน ไม่เปิดoutertest
