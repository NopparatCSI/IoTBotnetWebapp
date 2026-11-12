# บันทึกการพัฒนาโมเดล ML1 by Plan E ตั้งแต่เริ่มต้น

## เริ่มงาน B42 RF-only ตรวจข้อ 1 แล้วและซ้อมด้วยข้อมูลจำลองผ่าน — 10 พ.ย. 2026

ผู้ใช้ให้เริ่มตามลำดับ 1–7 และยืนยันว่า UNSW ยังไม่ตอบ ตรวจสถานะ E1–E6 แล้ว คง qualified0 / NO_GO และข้อ 2–7 ของงานจริงรอข้อ 1 ซ้อม RF-only ด้วยเวกเตอร์สมมติ 42 ช่อง แยก FIT/DEV/normal CAL/CONFIRM จำลองและตรึงแฮชกับจุดตัดก่อนสร้าง CONFIRM จำลอง ทำซ้ำสองรอบผลตรงกัน ตรวจปฏิเสธกลุ่มซ้ำ คอลัมน์ผิด และคลาสไม่ทราบใน CAL ไม่มีการเปิดข้อมูลจริง ส่งออกโมเดล เปลี่ยนเว็บ หรือเริ่ม shadow ขั้นถัดไปนำหลักฐานผู้เผยแพร่มาเทียบ E1–E6

[รายงานและสถานะรายขั้น](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_rf_only_readiness_2026-11-10_v1/REPORT_TH.md)

## ตรวจแหล่งเวลา N02 และเทียบลำดับรับกับ PCAP 60 วินาที — 10 พ.ย. 2026

Wi-Fi เดิมรายงานชนิดแหล่งเวลารองรับสี่แบบ แต่ชนิดที่ใช้จริงในไฟล์เดิมและค่าเริ่มต้นรอบนี้ยัง UNKNOWN บันทึก Windows ที่ตรวจไม่พบเหตุปรับเวลารอบจุดย้อนเดิมทั้งสี่จุด ±2 นาที ผู้ใช้ยืนยันภาพก่อนเก็บส่วนหัวเฉพาะคู่กล้อง–พีซี 60 วินาที เทียบรายการจาก Npcap กับ PCAP จากตัวรับเดียวกันตรง 4,602 รายการ และ TShark อ่านซ้ำตรง 27,612 ช่อง ไม่เกิดเวลาย้อนในรอบสั้น จึงยังไม่ทราบต้นเหตุเดิม ไม่มีการแก้ไฟล์ N02 หรือรัน B42 คง qualified0 / NO_GO

[รายงานแหล่งเวลาและผลทดสอบสั้น](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_clock_source_diagnostic_2026-11-10_v1/REPORT_TH.md)

## เทียบไฟล์ N02 ห้าไฟล์ พบเวลาย้อนสี่จุดตรงคู่แพ็กเก็ตสลับทิศทาง — 9 พ.ย. 2026

ตรวจส่วนหัว 75,404 แพ็กเก็ตตรง 980,252 ช่อง ไฟล์เวลาเรียงสองไฟล์และย้อนสามไฟล์ รวม 4 จุดขนาด 1–141 ไมโครวินาที ทั้งหมดเป็นคู่ TCP ที่สลับทิศทางและแพ็กเก็ตถัดไปกลับถึงค่าสูงสุดก่อนย้อน จุดที่เทียบเหตุได้เกิดทั้งก่อนหยุดและหลังภาพกลับมา ยังแยกต้นเหตุระหว่างนาฬิกาและลำดับรับแพ็กเก็ตไม่ได้ ขั้นถัดไปเสนอให้ตรวจแหล่งเวลา Npcap ที่ใช้จริง บันทึก Windows Time และหากอนุมัติให้เทียบเวลาและลำดับที่จุดรับกับไฟล์โดยใช้ monotonic เพิ่ม ไม่มีการเก็บใหม่ แก้ไฟล์เดิม หรือรัน B42 คง qualified0 / NO_GO

[รายงานเปรียบเทียบและสิ่งที่ต้องตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_clock_comparison_2026-11-09_v1/REPORT_TH.md)

## เก็บ N02 หลังยืนยันภาพสำเร็จ แต่เวลาแพ็กเก็ตย้อน 7 ไมโครวินาที — 9 พ.ย. 2026

ผู้ใช้อนุมัติหนึ่งครั้งและยืนยันภาพก่อนเริ่มเก็บ ยืนยันภาพหยุดและกลับมาครบ ส่งคำสั่งที่ 90.024 และ 120.100 วินาที ตัวเล่นใหม่รายงานภาพหลังสั่งเปิด 4.854 วินาที เก็บตามเพดานเดิมได้ 12,238 แพ็กเก็ต TCP ของคู่กล้อง–พีซี ตัวเก็บรายงานตก 0 เทียบส่วนหัวตรง 159,094 ช่อง พบเวลาย้อนที่แพ็กเก็ต 9,935 จำนวน 7 ไมโครวินาทีหลังภาพกลับมา จึงยังไม่จับคู่เพื่อรับรองหรือรัน B42 เก็บไฟล์เดิม คง UNKNOWN และ qualified0 / NO_GO ขั้นถัดไปเสนอให้ตรวจจุดเวลาย้อนจากไฟล์ที่มีอยู่

[รายงาน N02 และผลตรวจเวลา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_confirmed_capture_2026-11-09_v1/REPORT_TH.md)

## VLC เปิดภาพสดได้และผู้ใช้เห็นภาพค้างเล็กน้อย — 9 พ.ย. 2026

ทดสอบหนึ่งครั้งพร้อมบันทึกวินิจฉัย VLC เปิด RTP เริ่ม live555 และตัวถอดรหัส รายงานช่องภาพแรกหลังสั่งเปิด 6.817 วินาที ผู้ใช้กดยืนยันภาพและแจ้งว่าภาพค้างเล็กน้อยบางจังหวะ รอบนี้ไม่มีตัววัดช่วงค้างจึงยังไม่ทราบสาเหตุ ไม่บันทึกวิดีโอหรือแพ็กเก็ต ไม่มีไฟล์ N02 ใหม่ หากลองเก็บ N02 ให้ใช้การยืนยันภาพเป็นเงื่อนไขเริ่มและจดเวลาภาพค้างตามที่สังเกต การเก็บต้องอนุมัติแยก คง qualified0 / NO_GO

[รายงาน VLC และบันทึกวินิจฉัย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_vlc_live_check_2026-11-09_v1/REPORT_TH.md)

## กล้องจริงตอบ PLAY 200 และพบ RTP วิดีโอ — 9 พ.ย. 2026

ผู้ใช้อนุมัติหนึ่งรอบ กล้องตอบ SETUP และ PLAY 200 พบ RTP บนช่องวิดีโอหลังตรวจคำตอบ PLAY 45.558 มิลลิวินาที การเชื่อมต่อสิ้นสุดระหว่างอ่านส่วนหัว TEARDOWN จึงยังไม่ยืนยันการปิดเซสชันฝั่งกล้อง ผลบันทึกเวลาไทย 23:32:38 ตรวจจำลอง 34 ข้อผ่าน ไม่มีการถอดรหัสหรือเก็บภาพ แพ็กเก็ต หรือไฟล์ N02 ใหม่ ยังไม่ยืนยันสาเหตุที่ VLC เปิดภาพไม่ขึ้น ขั้นถัดไปเสนอให้ตรวจ VLC พร้อมบันทึกวินิจฉัยก่อนเก็บ N02 คง qualified0 / NO_GO

[รายงานและผลตรวจ PLAY กับกล้องจริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_play_probe_2026-11-09_v1/REPORT_TH.md)

## VLC ส่ง PLAY ได้ทั้งสองรูปแบบ Transport ในตัวจำลอง — 9 พ.ย. 2026

ผู้ใช้อนุมัติทดสอบในเครื่อง VLC 3.0.24 และ LIVE555 2026.06.24 ส่ง OPTIONS, DESCRIBE, SETUP, PLAY และ TEARDOWN ตรงกันทั้งเมื่อคำตอบ SETUP ใช้ RTP/AVP/TCP และ RTP/AVP พร้อมช่อง 0–1 ไม่มีการส่งภาพหรือเชื่อมกล้องจริง รอบเตรียมแรกหยุดเพราะตัวจำลองปิดการเชื่อมต่อเร็ว เก็บหลักฐานไว้และแก้ก่อนทดสอบครบทั้งสองแบบ ยังไม่ทราบสาเหตุของกล้องจริง ขั้นถัดไปที่เสนอคือตรวจ PLAY และการมาถึงของวิดีโอเมื่อได้รับอนุมัติ คง qualified0 / NO_GO

[รายงานและผลเปรียบเทียบ VLC](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_vlc_transport_mock_2026-11-09_v1/REPORT_TH.md)

## SETUP ตอบ RTP/AVP ช่อง 0–1 และ TCP ปิดระหว่างรอ TEARDOWN — 9 พ.ย. 2026

ผู้ใช้อนุมัติหนึ่งรอบ SETUP วิดีโอได้ 200 คำตอบมี Transport ชนิด RTP/AVP ไม่มี /TCP และมี interleaved 0–1 ตรงกับที่ขอ การเขียน TEARDOWN เสร็จ แต่การเชื่อมต่อสิ้นสุดขณะอ่านส่วนหัวจึงยังไม่ยืนยันสถานะเซสชันฝั่งกล้อง ผลบันทึกเวลาไทย 23:06:37 ตรวจจำลอง 34 ข้อผ่าน ไม่มี PLAY การรับภาพ เก็บแพ็กเก็ต หรือเปลี่ยนการตั้งค่า ยังไม่ยืนยันสาเหตุ VLC คง qualified0 / NO_GO

[รายงานและผลตรวจ Transport](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_transport_followup_2026-11-09_v1/REPORT_TH.md)

## ตรวจ SETUP วิดีโอได้ 200 แต่ยังไม่ยืนยันช่อง TCP และการปิดเซสชัน — 9 พ.ย. 2026

ผู้ใช้อนุมัติหนึ่งรอบ DESCRIBE ตอบ 401 แล้ว 200 หลังยืนยันบัญชี SETUP เฉพาะแทร็กวิดีโอตอบ 200 แต่ตัวตรวจยืนยัน Transport แบบ TCP ช่อง 0-1 ไม่ได้ ลอง TEARDOWN หนึ่งครั้งโดยไม่มีรหัสตอบกลับที่ตรวจสอบได้ แล้วปิด TCP โปรแกรมจบ exit 0 เวลาไทยที่บันทึก 23:01:02 ตรวจจำลอง 28 ข้อผ่าน ไม่มี PLAY การรับภาพ หรือการเก็บแพ็กเก็ต ยังไม่ทราบสาเหตุ VLC และ N02 ยังไม่ผ่าน คง qualified0 / NO_GO

[รายงานและรหัสตอบกลับ SETUP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_video_setup_2026-11-09_v1/REPORT_TH.md)

## ตรวจ RTSP โดยตรงและกล้องตอบ DESCRIBE 200 หลังยืนยันบัญชี — 9 พ.ย. 2026

ผู้ใช้อนุมัติหนึ่งรอบ คำขอแรกไป /onvif1 ตอบ 401 พร้อม Digest คำขอหลังยืนยันด้วยบัญชีที่กรอกในเครื่องตอบ 200 พร้อมรายละเอียด H.265/PCMA เวลา 22:36:37 ตามเวลาไทย ตรวจตัวช่วย 21 กรณีผ่าน ผลจริงจบ exit 0 ยังไม่ตรวจ SETUP/PLAY และยังไม่ทราบสาเหตุ VLC รอบก่อน ไม่มีการรับภาพ เก็บแพ็กเก็ต หรือเปลี่ยนการตั้งค่า คง qualified0 / NO_GO

[รายงานและรหัสตอบกลับ RTSP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_direct_status_2026-11-09_v1/REPORT_TH.md)

## จับอาการเปิด Yoosee ไม่ขึ้นจากบันทึกวินิจฉัย N02 — 9 พ.ย. 2026

ผู้ใช้อนุมัติเพิ่มบันทึกเฉพาะรอบและลอง N02 หนึ่งครั้ง ตัวอ่าน RTSP หลัก live555 ลอง HTTP tunneling และรายงานเชื่อมต่อผิดพลาด ต่อมามีข้อความ TCP สำเร็จ แต่ satip รายงานตั้งเซสชัน RTSP ไม่สำเร็จ ผู้ใช้ยืนยันว่าภาพไม่ขึ้น โปรแกรมหมดเวลารอ 25 วินาทีและจบก่อนเริ่มตัวเก็บ ไม่มีรหัสตอบกลับ RTSP ในบันทึกที่คัดเก็บ จึงยังไม่ทราบสาเหตุละเอียด ไม่มี PCAP ใหม่และไม่รัน B42 คง qualified0 / NO_GO

[รายงานและบันทึกวินิจฉัย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_diagnostic_capture_2026-11-09_v1/REPORT_TH.md)

## เปรียบเทียบ VLC ปกติกับหน้าต่างทดสอบและทั้งสองเปิดภาพได้ — 9 พ.ย. 2026

เปิดปลายทางเดิมทีละโปรแกรมอย่างละหนึ่งครั้ง บันทึกทั้งสองตัวเล่นพบ RTP ตัวอ่าน RTSP และการถอดรหัส VLC ปกติรายงานเปิดส่วนแสดงภาพ ส่วนหน้าต่างทดสอบที่บังคับ TCP รายงานช่องภาพหลัง 5.137 วินาทีโดยไม่มีการกดยืนยันภาพ รอบนี้ไม่เกิดอาการเดิม จึงยังไม่ยืนยันสาเหตุหรือวิธีขนส่งของ VLC ปกติ เก็บเฉพาะประเภทข้อความวินิจฉัย ไม่มีการเก็บแพ็กเก็ตหรือแก้ค่าถาวร คง qualified0 / NO_GO

[รายงานเปรียบเทียบและหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_vlc_comparison_2026-11-09_v1/REPORT_TH.md)

## ตรวจการตั้งค่าและบันทึก VLC เดิม — 9 พ.ย. 2026

ผู้ใช้อนุมัติอ่านการตั้งค่าและบันทึกเดิม ตรวจพบ VLC และไลบรารีติดตั้งเวอร์ชัน 3.0.24 เหมือนกัน หน้าต่างทดสอบข้ามค่าของ VLC และบังคับ RTSP ผ่าน TCP ส่วนค่าที่บันทึกไว้ไม่มีการบังคับ TCP และยังยืนยันวิธีขนส่งของเซสชันที่ผู้ใช้เปิดเองไม่ได้ ไม่พบไฟล์บันทึก VLC ในตำแหน่งที่ตรวจ จึงยังแยกขั้นที่เปิดไม่สำเร็จไม่ได้ ไม่เปิดสตรีมหรือเปลี่ยนการตั้งค่า คง qualified0 / NO_GO

[รายงานตรวจการตั้งค่าและบันทึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_vlc_settings_review_2026-11-09_v1/REPORT_TH.md)

## N02 ข้อ 2 จบก่อนเริ่มเก็บเพราะภาพเริ่มต้นไม่ขึ้น — 9 พ.ย. 2026

ผู้ใช้อนุมัติข้อ 2 หนึ่งครั้ง ผูกตัวควบคุมจากรอบซ้อมเข้ากับตัวเก็บเดิมแล้ว VLC หมดเวลารอภาพเริ่มต้น 25 วินาที (สถานะ 6) เวลา 22:02:08 โปรแกรมจบ exit 1 ก่อนเริ่มตัวเก็บ จึงไม่มี PCAP ใหม่ ไม่มีการตรวจพอร์ต เปิดตัวเล่นใหม่ จับคู่เหตุ หรือรัน B42 คง qualified0 / NO_GO เก็บหลักฐานความล้มเหลวและรออนุมัติสำหรับการเก็บรอบใหม่

[รายงานข้อ 2 และหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_fresh_capture_2026-11-09_v1/REPORT_TH.md)

## ซ้อม N02 ผูกตัวเล่นใหม่และการตรวจพอร์ตจำลองกับเวลาเริ่มเก็บ — 9 พ.ย. 2026

ข้อ 1 ผ่านด้วยคลิปในเครื่อง จากสัญญาณเริ่มเก็บจำลอง สั่งหยุดที่ 90.046 วินาที ตรวจพอร์ตจำลองแยกช่วง 120.021–120.093 วินาที สั่งเปิดตัวเล่นใหม่ที่ 120.139 วินาที VLC รายงานภาพที่ 120.302 วินาที ผู้ใช้กดยืนยันครบสองจุด ตรวจซ้ำผ่านและปฏิเสธหลักฐานผิดสี่กรณี ไม่มีการเชื่อมกล้อง ตรวจพอร์ตจริง หรือเก็บแพ็กเก็ต ข้อ 2 ยังรออนุมัติ คง qualified0 / NO_GO

[รายงานซ้อมและผลตรวจซ้ำ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_fresh_clock_rehearsal_2026-11-09_v1/REPORT_TH.md)

## ทดสอบหยุดแล้วเปิด Yoosee ด้วยตัวเล่นใหม่ผ่านหนึ่งครั้ง — 9 พ.ย. 2026

ส่งคำสั่งหยุดที่ 90.022 วินาทีจากตัวเล่นพร้อม พอร์ต 554 หลังหยุดเชื่อมได้ในประมาณ 44 มิลลิวินาที แล้วปล่อยตัวเล่นเดิมและสั่งเปิดตัวเล่นใหม่ที่ 120.095 วินาที VLC รายงานภาพที่ 125.085 วินาที ผู้ใช้กดยืนยันและยืนยันในแชต โปรแกรมจบ exit 0 รอบนี้ไม่มีการเก็บแพ็กเก็ต จึงยังไม่ตรวจเกณฑ์เวลา N02 และยังไม่ยืนยันสาเหตุของรอบก่อน คง qualified0 / NO_GO

[รายงานและบันทึกเวลา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_post_stop_2026-11-09_v1/REPORT_TH.md)

## เปิดภาพ Yoosee ในหน้าต่างทดสอบผ่านหนึ่งครั้ง — 9 พ.ย. 2026

ผู้ใช้รายงานว่าแอปและ VLC ที่เปิดแยกแสดงภาพได้ อนุมัติทดสอบเฉพาะการเปิดภาพหนึ่งครั้ง ตรวจไม่พบ VLC ที่เปิดแยกก่อนเริ่ม หน้าต่างทดสอบใช้ปลายทางเดิม ตัวเล่นรายงานช่องภาพหลังส่งคำสั่ง 5.057 วินาที ผู้ใช้กดยืนยันภาพ โปรแกรมจบ exit 0 สาเหตุที่สองรอบก่อนภาพไม่ขึ้นยังไม่ยืนยัน ยังไม่ได้ทดสอบหยุดแล้วเปิดใหม่ และไม่มีการเก็บแพ็กเก็ต คง qualified0 / NO_GO

[รายงานผลเปิดภาพในหน้าต่างทดสอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_window_only_2026-11-09_v1/REPORT_TH.md)

## เปิดภาพเริ่มต้นไม่ขึ้นสองรอบก่อนตรวจตัวเล่นใหม่ — 9 พ.ย. 2026

ผู้ใช้อนุมัติทดสอบหลังหยุดและขอลองอีกครั้ง VLC เปิดภาพเริ่มต้นไม่ขึ้นทั้งสองรอบภายในประมาณ 25 วินาที ผู้ใช้ยืนยันว่าไม่เห็นภาพในรอบซ้ำ ทั้งสองรอบจบก่อนสั่งหยุด จึงยังไม่มีผลตรวจพอร์ตหลังหยุดหรือผลเปิดจากตัวเล่นใหม่ ตรวจสถานะภาพในแอปและ IP ปัจจุบันเป็นขั้นถัดไป ไม่มีการเก็บแพ็กเก็ตหรือเปลี่ยนการตั้งค่า คง qualified0 / NO_GO

[รายงานทั้งสองรอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_fresh_player_2026-11-09_v1/REPORT_TH.md)

## ยืนยันภาพสด Yoosee หลังกล้องกลับมาออนไลน์ — 9 พ.ย. 2026

ผู้ใช้แจ้งว่ากล้องดับระหว่างการตรวจครั้งก่อนและกลับมาออนไลน์แล้ว อนุมัติให้ตรวจพอร์ตหนึ่งครั้งและเปิดภาพสดเมื่อเชื่อมต่อได้ พีซี 192.168.1.7 เชื่อม TCP ไปยัง IP เดิม 192.168.1.94:554 สำเร็จใน 97.522 มิลลิวินาที VLC รายงานช่องภาพหลังสั่งเปิด 5.216 วินาที ผู้ใช้กดยืนยันและแจ้งว่าเห็นภาพสด โปรแกรมจบ exit 0 รอบนี้ไม่มีการเก็บแพ็กเก็ตหรือเปลี่ยนการตั้งค่า การทดสอบหยุดและเปิดด้วยตัวเล่นใหม่ยังค้าง คง qualified0 / NO_GO

[รายงานยืนยันภาพสด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_recovery_2026-11-09_v1/REPORT_TH.md)

## ตรวจพอร์ต Yoosee หลังภาพเริ่มต้นไม่ขึ้น — 9 พ.ย. 2026

ผู้ใช้อนุมัติตรวจพอร์ตหลังหยุดและลองตัวเล่นใหม่ ภาพเริ่มต้นไม่ขึ้นภายใน 25 วินาทีและผู้ใช้ยืนยัน จึงไปไม่ถึงจุดสั่งหยุดและเปิดด้วยตัวเล่นใหม่ ตรวจ TCP จาก 192.168.1.7 ไป 192.168.1.94:554 โดยตรงหนึ่งครั้งแล้วหมดเวลารอ 3 วินาที อ่านรายการ ARP ในพีซีและไม่เห็นรายการตรง IP กล้อง ยังไม่ยืนยันสาเหตุ ขั้นถัดไปตรวจสถานะออนไลน์และ IP ในแอป รอบนี้ไม่มีการเก็บแพ็กเก็ตหรือเปลี่ยนการตั้งค่า คง qualified0 / NO_GO

[รายงานและผลตรวจพอร์ต](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_reachability_2026-11-09_v1/REPORT_TH.md)

## เก็บ N02 โดยอ้างอิงเวลาเริ่มเก็บ · ภาพไม่กลับและเวลาแพ็กเก็ตถอยหลัง — 9 พ.ย. 2026

ซ้อมด้วยคลิปและสัญญาณเริ่มจำลองผ่านโดยไม่เก็บแพ็กเก็ต เก็บ N02 จริงตามอนุมัติหนึ่งครั้ง ตัวเล่นส่งคำสั่งที่ 90.044 และ 120.043 วินาทีจากสัญญาณเปิดไฟล์พร้อม ยืนยันภาพหยุดแล้ว ภาพไม่กลับใน 25 วินาที จึงหยุดก่อนครบเวลา ตรวจส่วนหัวได้ 9,574 แพ็กเก็ต เทียบอิสระตรง 124,462 ช่อง พบเวลาถอยหลัง 1 และ 141 ไมโครวินาที หลังส่งคำสั่งเปิดใหม่พบ ARP จากพีซี 8 แพ็กเก็ตและไม่มี TCP ที่จุดเก็บของคู่นี้ จับคู่ได้ถึงคำสั่งและหมดเวลารอ เก็บต้นฉบับ งดรัน B42 คง UNKNOWN และ qualified0 / NO_GO การตรวจการเข้าถึงกล้องหลังหยุดเป็นข้อเสนอรออนุมัติ

[รายงานและหลักฐาน N02](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_capture_clock_2026-11-09_v1/REPORT_TH.md)

## ซ้อม N02 อัตโนมัติกับภาพสด Yoosee ผ่าน — 9 พ.ย. 2026

ผู้ใช้ให้ซ้อมภาพสดโดยยังไม่เก็บแพ็กเก็ต VLC ส่งคำสั่งหยุดที่ 90.021 วินาทีและเปิดใหม่ที่ 120.036 วินาทีจากตัวเล่นพร้อม พบสถานะหยุดหลังส่ง 381 ms และเล่นพร้อมช่องภาพหลังส่ง 5.005 วินาที รวมภาพกลับมาที่ 125.041 วินาที ตรงกับที่ผู้ใช้สังเกตราววินาที 125 เก็บเวลาที่ผู้ใช้กดยืนยันครบสองจุดแยกจากสถานะ VLC ปิดหน้าต่างอัตโนมัติและ exit 0 รอบนี้ยังไม่มี PCAP สำหรับจับคู่ คงสถานะ qualified0 / NO_GO

[ผลซ้อมภาพสดและบันทึกเวลา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_auto_rtsp_rehearsal_2026-11-09_v1/REPORT_TH.md)

## ซ้อม N02 ส่งคำสั่ง VLC ตามเวลาอัตโนมัติผ่าน — 9 พ.ย. 2026

ซ้อมด้วยคลิปในเครื่องผ่านทั้งรอบสั้น 2/5 วินาทีที่ไม่มีการยืนยันจากคน และรอบเต็ม 90/120 วินาทีที่ผู้ใช้ยืนยันครบสองจุด รอบเต็มส่งจริงที่ 90.065 และ 120.038 วินาทีจากตัวเล่นพร้อม บันทึกเวลาส่ง คำสั่งคืนค่า สถานะ VLC และเวลายืนยันภาพแยกกัน ตรวจกรณีผิดเงื่อนไข 4 กรณี รอบนี้ไม่มีการเชื่อมกล้องหรือเก็บแพ็กเก็ต ผล N02 จริงเดิมและสถานะ qualified0 / NO_GO คงตามหลักฐาน

[ผลซ้อมและบันทึกเวลาอัตโนมัติ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_auto_rehearsal_2026-11-09_v1/REPORT_TH.md)

## เก็บ N02 ด้วยหน้าต่างเดียวหนึ่งครั้ง ตรวจเวลาถอยหลังและไม่พบเวลายืนยันเหตุ — 8 พ.ย. 2026

ผู้ใช้อนุมัติ N02 หนึ่งครั้งด้วยหน้าต่างภาพสด เก็บคู่กล้อง–พีซีตั้ง 180 วินาที/48,000 kB ได้ 26,292 แพ็กเก็ต ทั้งหมด TCP ตัวตรวจเดิมหยุดเพราะเวลาแพ็กเก็ตลำดับ 20,839 ถอยหลัง 3 ไมโครวินาที เทียบซ้ำจากไฟล์เดิมได้ส่วนหัวตรง 341,796 ช่องและยืนยันจุดถอยหลัง ไฟล์เหตุว่าง จึงยังยืนยันการหยุดหรือเปิดใหม่ไม่ได้ คงผลไม่ผ่านเกณฑ์เวลา ป้ายกำกับ UNKNOWN และ qualified0 / NO_GO ไม่มีการสกัด B42 หรือฝึก

[ผลตรวจและไฟล์ N02](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_single_window_capture_2026-11-08_v1/REPORT_TH.md)

## ทดสอบหน้าต่างจดเวลา N02 กับภาพสด Yoosee ผ่าน — 8 พ.ย. 2026

ผู้ใช้อนุมัติทดสอบภาพสด ตัวเล่น VLC แบบฝังเปิด RTSP/TCP จาก Yoosee ผู้ใช้กรอกบัญชีในช่องปิดบังและยืนยันภาพหยุดกับกลับมา สถานะ VLC ตรงกัน จดเวลาส่งคำสั่งและเวลายืนยันครบสี่จุด ตรวจลำดับด้วยนาฬิกาความละเอียดสูง ปิดหน้าต่างแล้ว โปรเซส exit 0 รอบนี้ไม่มีการเก็บแพ็กเก็ตและยังไม่จับคู่ PCAP เหตุ N02 เดิมคง UNKNOWN และ qualified0 / NO_GO

[ผลทดสอบภาพสดและไฟล์บันทึกเวลา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_rtsp_control_2026-11-08_v1/REPORT_TH.md)

## ซ้อมสั่ง VLC และจดเวลา N02 ในหน้าต่างเดียวผ่าน — 8 พ.ย. 2026

ทดสอบตัวเล่น VLC แบบฝังกับคลิปที่สร้างในโครงการ แยกเวลาส่งคำสั่ง เวลาคืนค่า และเวลายืนยันภาพ รอบแรกตัวตรวจหยุดเพราะเวลาสองรายการเท่ากัน แก้ด้วยนาฬิกาความละเอียดสูงและเก็บผลเดิม รอบอัตโนมัติและรอบที่ผู้ใช้เห็นภาพหยุด/กลับมาผ่านครบสี่จุด ตัวตรวจปฏิเสธกรณีผิดเงื่อนไขหกกรณี ยังไม่มีการเปิดกล้องหรือเก็บแพ็กเก็ตสำหรับขั้นนี้ เหตุ N02 จริงเดิมคง UNKNOWN และ qualified0 / NO_GO

[ผลซ้อม VLC และไฟล์เวลารอบผู้ใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_local_control_2026-11-08_v1/REPORT_TH.md)

## เก็บ N02 ซ้ำหนึ่งครั้ง ส่วนหัวผ่าน แต่เวลายืนยันเหตุยังขาด — 8 พ.ย. 2026

ผู้ใช้อนุมัติ N02 ซ้ำหนึ่งครั้ง เก็บเฉพาะคู่กล้อง–พีซีตั้ง 180 วินาที/48,000 kB ได้ 15,277 แพ็กเก็ต เทียบส่วนหัวตรง 198,601 ช่อง หน้าต่างจดเวลาแจ้งหยุดที่ 90.015 วินาที แต่ไฟล์ไม่มีเวลายืนยันทั้งสี่จุดและยังจับคู่เหตุหยุดหรือเปิดใหม่ไม่ได้ ผลกิจกรรม PARTIAL_OPERATOR_MARKS_MISSING ป้ายกำกับ UNKNOWN คง qualified0 / NO_GO ตรวจเฉพาะส่วนหัวและบันทึกเวลา

[รายงานและไฟล์ N02 รอบเก็บซ้ำ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_repeat_2026-11-08_v1/REPORT_TH.md)

## ซ้อมจดเหตุ N02 ด้วยภาพจำลองครบสี่จุด — 8 พ.ย. 2026

หน้าต่างซ้อมแยกจากตัวเก็บจริง แสดงเวลาที่จดและจำนวนที่ครบ ทั้งรอบอัตโนมัติและรอบที่ผู้ใช้กดเองมีสี่รายการตามลำดับ ตรวจกรณีผิดเงื่อนไขผ่าน 5 รายการ ทุกเวลามาจากภาพจำลอง รอบนี้ไม่มีการเปิด VLC หรือเก็บแพ็กเก็ต เหตุในไฟล์ N02 เดิมยัง UNKNOWN การเก็บซ้ำต้องขอบเขตและอนุมัติแยก สถานะ qualified0 / NO_GO

[ผลซ้อมและไฟล์บันทึกสี่เวลา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n02_rehearsal_2026-11-08_v1/REPORT_TH.md)

## ตรวจ B42 แบบออฟไลน์กับไฟล์ N01 ผ่านช่วงหลังอุ่นเครื่อง — 8 พ.ย. 2026

ผู้ใช้อนุมัติทดสอบเฉพาะไฟล์ N01 ที่ตรึงไว้ ตรวจ SHA-256 และขอบเขตคู่กล้อง–พีซี ใช้สูตรและนโยบายเวลา A07 เดิม อ่าน 12,153 แพ็กเก็ตครบ ได้เวกเตอร์ 12,067 ชุด แบ่งเป็นช่วงอุ่นเครื่อง 3,993 และหลังอุ่นเครื่อง 8,074 อีก 86 แพ็กเก็ตไม่มีเวกเตอร์ ตัวตรวจอิสระเทียบ 506,814 ค่า ต่างสูงสุด 0.0 เปิด checkpoint แล้วแฮชสถานะตรง เวกเตอร์แรกหลังอุ่นเครื่องที่ 60.001887 วินาที ป้ายกำกับทุกแถวเป็น UNKNOWN ไม่มีโมเดล B42 เชื่อมต่อและสถานะ qualified0 / NO_GO

[รายงานผลตรวจ N01](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_n01_b42_offline_2026-11-08_v1/REPORT_TH.md)

## เก็บทราฟฟิก Yoosee สามครั้งและตรวจส่วนหัวแล้ว — 8 พ.ย. 2026

ผู้ใช้อนุมัติเก็บเฉพาะคู่กล้อง–พีซีตามแผน เปิดเก็บจริงสามครั้งตั้ง 180 วินาที/48,000 kB ต่อไฟล์ รวม 24,176 แพ็กเก็ต ตรวจส่วนหัวเทียบอิสระตรง 314,288 ช่อง N01 มีช่วงแพ็กเก็ตที่เข้าเกณฑ์ 179.883966 วินาทีและ 8,074 แพ็กเก็ตเข้าเกณฑ์ตามเวลาหลังอุ่นเครื่อง N02 ส่วนหัวผ่านแต่ไม่มีเวลายืนยันการหยุดและเปิดใหม่ N03 ปิด VLC ตรวจ 17 จุดและพบ 0 แพ็กเก็ตของคู่นี้ เก็บข้อผิดพลาดก่อนเริ่ม attempt_003 และรอบแก้ attempt_004 แยกไว้ ป้ายกำกับคง UNKNOWN, qualified0 / NO_GO รอบนี้ตรวจส่วนหัว ยังไม่ได้สกัด B42 หรือฝึก

[รายงานและไฟล์ PCAP ของรอบนี้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_lab_label_plan_2026-11-07_v1/CAPTURE_REPORT_TH.md)

## แผนเก็บข้อมูลและแบบบันทึกเหตุ Yoosee พร้อมตรวจ — 7 พ.ย. 2026

จัดทำแผนและแบบฟอร์มในโครงการตามที่ผู้ใช้ขอ เสนอเก็บเฉพาะคู่กล้อง–พีซีสูงสุด 3 ครั้ง ครั้งละ 180 วินาที/48,000 kB สำหรับดูภาพต่อเนื่อง หยุดและเปิดดูใหม่ และปล่อยกล้องทำงานโดยไม่เปิดดู แบบฟอร์มแยกเวลาสั่งกับเวลาที่เห็นผล ผูกช่วงเวลากับ SHA-256 และเก็บ UNKNOWN เมื่อหลักฐานไม่พอ เป้าหมาย N01 มีช่วงแพ็กเก็ตที่เข้าเกณฑ์หลังอุ่นเครื่องอย่างน้อย 60 วินาที รอบจริงยังรออนุมัติ ไม่มีการเก็บ สกัดฟีเจอร์ หรือฝึก สถานะ qualified0 / NO_GO

[แผนเก็บข้อมูล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_lab_label_plan_2026-11-07_v1/PLAN_TH.md) · [แบบบันทึกเหตุ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_lab_label_plan_2026-11-07_v1/EVENT_LOG_TEMPLATE_TH.md)

## เลือก B42 แบบ RF-only และตรวจแหล่งสำรอง UQ จากเอกสารแล้ว — 6 พ.ย. 2026

ผู้ใช้เลือก RF-only และอนุมัติ Browser เฉพาะเอกสารสาธารณะของ UQ ตรวจพบระเบียนจาก UQ สอง DOI ที่ระบุ PCAP และคำอธิบายรวมใกล้กัน หน้า eSpace ทั้งคู่ติดการตรวจสอบผู้ใช้ และลิงก์ข้อตกลงเดิมตอบ 404 สิทธิ์ระดับชุด รายการไฟล์ วิธีผูกป้ายกำกับ และความเป็นอิสระของอุปกรณ์ยังยืนยันไม่ได้ คง UQ เป็นแหล่งสำรองที่ต้องตรวจหลักฐานเพิ่ม และคง qualified0 / NO_GO ไม่มีการดาวน์โหลดข้อมูล ติดต่อเจ้าของ หรือฝึกโมเดล

[รายงานตรวจเอกสารและสถานะรายเกณฑ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/uq_b42_metadata_review_2026-11-06_v1/REPORT_TH.md)

## ทดสอบกติกาเปรียบเทียบ B42 แยกสองแบบผ่านในชุดจำลอง — 6 พ.ย. 2026

ผู้ใช้ให้จัดทำตามร่างและแยกการทดสอบเป็น A คงจุดตัด RF แล้วเพิ่ม AE กับ B เทียบสามวิธีภายใต้งบเตือนผิดเดียวกัน โปรแกรมใช้เฉพาะคะแนนจำลองในตัว ผ่าน 15 จุดตรวจ รวมจุดตัด คะแนนเสมอ การนับเหตุ การแยกแถวเตือนผิดจากเคส และสถานะเมื่อคะแนนไม่ครบ แยกบันทึก A และ B และตรวจว่าปฏิเสธอาร์กิวเมนต์ไฟล์ภายนอกกับการเขียนทับ attempt ตัวเลขงบชุดจำลองใช้ตรวจตรรกะ สถานะข้อมูลจริงยัง qualified0 / NO_GO ยังไม่มีการฝึก ทำนายด้วยโมเดล หรือเปิด CONFIRM

[รายงานผลการทดสอบทั้งสองแบบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_comparison_synthetic_2026-11-06_v1/REPORT_TH.md)

## ตรวจความพร้อมก่อนทดลอง B42 แล้ว ยังไม่ผ่านเงื่อนไขเริ่มฝึก — 6 พ.ย. 2026

ผู้ใช้ให้เริ่มทดสอบตามร่าง RF-only / AE-only / RF+AE ตรวจรหัสเอกสารแผนและเกณฑ์เดิมตรงกับหลักฐาน ตรวจสถานะข้อมูลยัง qualified0 / NO_GO ไม่มีการจัดกลุ่มข้อมูลที่รับรอง ค่าจุดตัดเชิงนโยบาย งบเตือนผิด ผลเพิ่มขั้นต่ำ และกติกาจับคู่เหตุยังต้องตรึงก่อนรันตามแผน หยุดที่การตรวจความพร้อมก่อน FIT การฝึก การทำนาย และการเปิด CONFIRM เป็นศูนย์ ทางเดินข้อมูลสำรองคือทบทวนเอกสารผู้เผยแพร่ UQ ตามขอบเขตการใช้ Browser ที่ผู้ใช้อนุมัติแยก

[ผลตรวจความพร้อม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_model_comparison_preflight_2026-11-06_v1/PREFLIGHT.json)

## ร่างแผนเปรียบเทียบโมเดล B42 สามวิธีพร้อมทบทวน — 6 พ.ย. 2026

ผู้ใช้อนุมัติจัดทำร่าง RF-only / AE-only / RF+AE และกำหนดให้ AE เป็นตัวเลือก ใช้ RF-only เป็นฐาน แยกการวัดผลเพิ่มของ AE ที่คงจุดตัด RF จากการเทียบทั้งสามวิธีภายใต้งบเตือนผิดเดียวกัน ใช้ FIT/DEV/normal CAL/CONFIRM แยกกลุ่ม คง no_target_CAL และตรึงก่อนเปิด CONFIRM เก็บ AE เมื่อผลเพิ่มถึงเกณฑ์และผ่านข้อจำกัดที่ตกลงล่วงหน้า ร่างระบุค่าที่ต้องตรึงและตรวจเทียบกับเกณฑ์เดิมแล้ว ยัง qualified0/data gate NO_GO และไม่มีการฝึกหรือเปิดชุดตรวจรับ

[ร่างแผนทดลองและเกณฑ์เลือก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_model_comparison_plan_2026-11-06_v1/EXPERIMENT_PLAN_TH.md)

## ตรวจหลักฐานรับรองข้อมูล B42 แล้ว ยังรอคำตอบเจ้าของ — 6 พ.ย. 2026

ทบทวนหลักฐานในโครงการตามเกณฑ์เดิมทั้งหกด้าน ผล E1/E2/E5 มีหลักฐานบางส่วน ส่วน E3/E4/E6 ยังยืนยันไม่ได้ ไม่พบคำตอบใหม่จากเจ้าของ UNSW ในเอกสารที่ตรวจ ผู้ใช้เคยแจ้งว่าส่งคำถามและกำลังรอคำตอบ ขอบเขตการตรวจอยู่ในโครงการ สถานะกล่องจดหมายยังไม่ทราบ HCRL คงบทบาทสำรวจความเป็นไปได้ และไฟล์ Yoosee คงบทบาทวิศวกรรมและยังไม่มีป้ายกำกับ สถานะ qualified0/data gate NO_GO ไม่มีการจัดบทบาทข้อมูลใหม่ ขั้นถัดไปคือผูกคำตอบเจ้าของเข้ากับหลักฐานรายข้อก่อนเสนอรับไฟล์ที่ระบุได้

[รายงานตรวจรับข้อมูลและหลักฐานที่ค้าง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_gate_review_2026-11-06_v1/REPORT_TH.md)

## B42 ตรวจไฟล์กล้อง Yoosee เต็มไฟล์ผ่านเชิงวิศวกรรม — 6 พ.ย. 2026

ผู้ใช้อนุมัติแยกให้ใช้ PCAP กล้อง Yoosee ที่บันทึกไว้หนึ่งไฟล์แบบออฟไลน์ เส้นทางรับเข้ารุ่นแยกตรวจ SHA-256 ขนาดและขอบเขตคู่กล้องกับพีซีครบ 6,105 แพ็กเก็ตก่อนประมวลผล ใช้สูตรและนโยบายเวลา A07 เดิม ได้ 6,076 เวกเตอร์ และ 29 แถวที่ไม่รองรับ (ICMP 25, ARP 4) ตัวตรวจอิสระเทียบครบ 6,105 แถวและ 255,192 ค่าฟีเจอร์ ความต่างสูงสุด 0.0 ตรวจสูตรตรงเพิ่ม 11 จุด ช่วง 59.831789 วินาทีทำให้ทุกเวกเตอร์ยังอยู่ในช่วงอุ่นเครื่อง เปิด ledger ใหม่ผ่านและตรวจยืนยัน 16 รายการ ไฟล์ต้นทางและหลักฐานเดิมยังตรงรหัสที่ตรึง ทุก label เป็น UNKNOWN และสถานะ qualified0/data gate NO_GO ยังไม่มีโมเดล B42 ขั้นหลักถัดไปคือรับรองข้อมูลและหลักฐานเจ้าของข้อมูลก่อนตรึงชุดฝึกและประเมิน

[รายงานผลเต็มไฟล์และหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_b42_actual_2026-11-06_v1/REPORT_TH.md)

## ตัวเชื่อมแพ็กเก็ตเข้า B42 ผ่านการทดสอบจำลอง — 6 พ.ย. 2026

ผู้ใช้อนุมัติสัญญารับข้อมูลและตัวเชื่อมรุ่นแยกสำหรับชุดจำลอง ใช้สูตรและนโยบายเวลา A07 เดิม ตัวตรวจอิสระเทียบ 16 records และ 420 ค่าฟีเจอร์ ต่างสูงสุด 0.0 พบ 2 เวกเตอร์พ้น warmup ในชุดขอบ 60 วินาที สถานะ NO_MODEL_CONNECTED กรณีแพ็กเก็ตมาช้าและไฟล์ขาดหยุดตามคาด เก็บรอบ 001–004 ที่หยุดเพราะคัดลอกแฮช manifest ผิด พร้อมผลหลังแก้และการปฏิเสธ path ภายนอกหรือ attempt ซ้ำ ตรวจเฉพาะเอกสารกำกับไฟล์กล้องจริง qualified0/data gate NO_GO และ B42 ยังไม่มีโมเดล ขั้นเพิ่มคือการรับไฟล์จริงหนึ่งไฟล์สำหรับตรวจ B42 เต็มไฟล์เชิงวิศวกรรม ต้องอนุมัติแยกจากรอบจำลอง

[รายงานผลและขอบเขตขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_b42_bridge_2026-11-06_v1/REPORT_TH.md)

## รอบแรกเก็บทราฟฟิกกล้องและตรวจheadersแล้ว — 6พ.ย.2026

ผู้ใช้อนุมัติแผนcaptureรอบแรกแล้ว เก็บจริง1ครั้งเฉพาะYoosee192.168.1.94↔คอม192.168.1.7ด้วยWi-Fi/EN10MB/non-promiscuous ตั้ง60s/48,000kB: ไฟล์6,519,209bytes/6,105packets ช่วงpacket59.831789s (processwall60.247s), exit0/ไม่forcedstop ตรวจส่วนหัว6,105rows/79,365cellsตรงกันทั้งสองวิธี คู่สื่อสารถูกscopeครบ ไดรเวอร์รายงานdrop0เฉพาะจุดเก็บ ไม่รับรองnetworkloss0 มีTCP/UDP6,076กับICMP25/ARP4นอกprofileคงบัญชีครบ ข้อมูลUNLABELED/engineeringonly ยังqualified0/data gateNO_GO/B42ไม่มีโมเดล ไม่สกัด42/ฝึก/CAL/CONFIRMหรือเปลี่ยนruntimeเว็บ เก็บprestartfailure2รอบและtestharnessfailureก่อนcaptureไว้ครบ ผ่านheader20checks+runner4checks ไม่ใช้ผลทดสอบเก่าที่supersede ขั้นเพิ่มที่จะทำbridge/admissionB42ต้องขออนุมัติใหม่ ยังไม่เริ่ม ไม่ใช้Browserรอบนี้

[รายงานรอบแรกและหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_lab_stream_capture_2026-11-06_v1/REPORT_TH.md)

## กล้องเปิดภาพได้แล้ว; เตรียมcaptureสั้น ยังรออนุมัติ — 6พ.ย.2026

Yoosee GW305P: privatehelper v2ผ่าน21testsและผลจริงattempt003เป็นauthenticatedDESCRIBE200/validSDP H265/PCMA; ผู้ใช้ยืนยันและส่งภาพว่าเปิดดูได้แล้ว เก็บCSEQ_MISMATCHเดิมโดยไม่อ้างสาเหตุหรือผ่อนguard ตัวช่วยไม่ได้PLAY/รับภาพ/เก็บรหัสผ่าน เครื่องมีdumpcap4.4.3/Npcap1.79 ตรวจrouteWi-Fi192.168.1.7↔กล้อง192.168.1.94และEN10MBcapabilityได้ แต่ยังไม่capture เสนอเก็บเฉพาะคู่สื่อสารไม่เกิน60s/ไฟล์ประมาณ50MiBเพื่อengineeringvisibilityและตรวจheaders รออนุมัติแยกก่อนเริ่ม ไม่ถือเป็นcleanNormal/ข้อมูลอิสระ/CONFIRMหรือคุณภาพB42 qualified0/NO_GO/B42ไม่มีโมเดล/runtimeเว็บเดิมคงไว้

[แผนขั้นถัดไปและขอบเขตcapture](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_capture_preparation_2026-11-06_v1/NEXT_STEP_TH.md) · [ผลปิดงานตรวจRTSP](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_private_check_2026-11-06_v1/FOLLOWUP_RESULT_TH.md)

## ตัวตรวจบัญชี RTSP แบบกรอกส่วนตัวพร้อม; รอผลจริง — 6พ.ย.2026

VLCยังรายงานlive555 HTTP fallback/-10057 เตรียมprivate-check.ps1ให้ผู้ใช้กรอกรหัสNVRในหน้าต่างบนเครื่อง ไม่รับรหัสเข้าแชต/commandline/ผลตรวจ ทดสอบจำลอง17/17ผ่าน เก็บattempt001ที่formatheaderผิดและsourceเดิม พร้อมattempt002/003ที่ผ่าน ตัวช่วยส่งDESCRIBEแบบDigestหนึ่งattemptไป192.168.1.94:554/onvif1เท่านั้น ไม่ส่งSETUP/PLAY ไม่รับภาพ/capture ไม่เปลี่ยนกล้อง/เว็บruntime เปิดprocessแบบprivateentryแล้ว ตรวจสิทธิ์ที่มองprocessได้พบว่ายังทำงาน แต่ยังไม่มีRESULT.json จึงยังไม่อ้างว่าบัญชี/pathหรือภาพผ่าน คงqualified0/NO_GO/B42ไม่มีโมเดล/AEoptional

[วิธีใช้และขอบเขตตัวตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_private_check_2026-11-06_v1/README_TH.md)

## RTSP ตอบแบบ VLC ได้; รอทดสอบ TCP ใน VLC — 6พ.ย.2026

ผู้ใช้ยังส่งlog fallbackที่เปิดภาพไม่สำเร็จ ยังไม่มีlive555ส่วนล่าสุดพอวินิจฉัยบัญชี ตรวจใหม่แบบไม่ใส่บัญชีบนTCPconnectionเดียวด้วยUser-AgentแบบVLC: OPTIONS200/CSeq2, DESCRIBE401Digest/CSeq3 จึงไม่สรุปว่ากล้องส่งCSeqผิดหรือรหัสผิด VLC3.0.23คงเดิม; curl8.21.0ในเครื่องไม่รองรับRTSPจึงไม่ใช้ แนะนำทดลองต่อinputด้วย:rtsp-tcpโดยคงลิงก์/บัญชีเดิม และขอเฉพาะlive555ที่ปิดข้อมูลลับถ้ายังล้มเหลว TCPmodeยังเป็นhypothesisไม่ใช่ผลผ่าน ไม่ส่งSETUP/PLAY/captureหรือรับรหัสผ่าน ไม่เปลี่ยนruntimeเว็บ/model/data gate qualified0/NO_GO/B42ไม่มีโมเดล

[หลักฐานและขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_tcp_followup_2026-11-06_v1/STATUS.json)

## ตรวจ RTSP ถึงกล้องแล้ว แต่ยังไม่ยืนยันบัญชี/ภาพ — 6พ.ย.2026

ผู้ใช้รายงานTCP554=TrueและVLCเปิด/onvif1ไม่สำเร็จ ตรวจจริงแบบไม่ใส่บัญชี: OPTIONS200, DESCRIBE401/Digest; CSeq2/3ตอบตรงกัน ตรวจVLCFileVersion3.0.23 เก็บattemptแรกที่socketถูกจำกัดและattemptที่ตรวจได้ครบ ไม่ถือ401ที่ยังไม่ส่งบัญชีว่ารหัสผิด และยังไม่ยืนยันpath/admin/ภาพ ไม่ส่งSETUP/PLAY ไม่รับframeหรือcapture ไม่แก้กล้อง/เว็บruntime/เกณฑ์/ผลโมเดล qualified0/NO_GO/B42ไม่มีโมเดลคงเดิม ขั้นต่อไปให้ผู้ใช้ลองcredentialในVLCบนเครื่องตนเองโดยไม่ส่งรหัสผ่าน

[ผลตรวจและทุกattempt](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_diagnostic_2026-11-06_v1/REPORT_TH.md)
## ผู้ใช้เปิด NVR Connection และได้ลิงก์ RTSP แล้ว — 6พ.ย.2026

กล้องYoosee GW305Pเครื่องที่ผู้ใช้มี: ผู้ใช้รายงานเปิดNVR Connectionและได้ลิงก์RTSPแล้ว ปิดคำถามว่ามีเมนู/ลิงก์หรือไม่สำหรับเครื่องนี้ แต่ยังไม่ยืนยันเปิดภาพบนคอมในLAN/ONVIF/capture/B42compatibility ทางทดลองหลักยังใช้กล้องเดิม+คอม/เครือข่ายเดิมก่อนซื้อเพิ่ม ไม่รับหรือบันทึกลิงก์เต็ม/รหัสผ่าน ไม่เชื่อมกล้องหรือติดตั้งโปรแกรมรอบนี้ คงqualified0/NO_GO/B42ไม่มีโมเดล/runtimeเว็บเดิม

[สถานะ RTSP และขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_rtsp_status_2026-11-06_v1/STATUS.json)

## ใช้กล้อง Yoosee GW305P ที่ผู้ใช้มี — 6พ.ย.2026

ผู้ใช้ยืนยันว่ามีกล้องYoosee GW305Pแล้วและต้องการประหยัด เปลี่ยนข้อเสนอเริ่มต้นเป็นกล้องเดิม+คอม/เครือข่ายเดิมก่อน ยังไม่พบคู่มือผู้ผลิตที่รับรองRTSP/ONVIFของรุ่นนี้โดยตรง ต้องตรวจเมนูจริง เสนอทางดูstreamในLANบนคอม หรือMobile hotspotบนคอมที่รองรับแบบมีเงื่อนไข ทั้งคู่ยังไม่ทดสอบcapture/B42 ไม่ซื้อ/ติดตั้ง/เปลี่ยนเครือข่ายหรือเชื่อมกล้องรอบนี้ คงNO_GO/qualified0/B42ไม่มีโมเดล/AEoptional/runtimeเว็บเดิม มีอุปกรณ์ไม่เท่ากับข้อมูลผ่านเกณฑ์

[แผนใช้กล้องเดิมและข้อจำกัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/yoosee_existing_camera_plan_2026-11-06_v1/REPORT_TH.md)

## ยืนยัน IoT ผ่าน Wi-Fi และคำแนะนำอุปกรณ์ — 6พ.ย.2026

ผู้ใช้ยืนยันว่าอ่านทราฟฟิกจากอุปกรณ์สมาร์ตโฮมผ่านWi-Fi เช่นกล้องวงจรปิด ไม่ใช่เพิ่มงานอ่านtelemetryโดยตรงในscopeนี้ อนุญาตค้นเฉพาะเอกสารสาธารณะเพื่อแนะนำอุปกรณ์แล้ว รุ่นเราเตอร์/งบยังไม่ทราบ จัดทางเลือกยืมกล้องใช้ของเดิม, กล้องWi-Fi+GL-MT3000+คอมเดิม และAPแยก+สวิตช์PortMirrorตามtopologyจริง เป็นข้อเสนอจากเอกสาร ยังไม่รับรองB42compatibilityหรืออนุมัติซื้อ/ติดตั้ง/capture คงCSVเดิม/AEoptional/รอคำตอบเจ้าของ/qualified0/NO_GO/B42ไม่มีโมเดล ไม่เปลี่ยนruntimeเว็บหรือผลเดิม คำถามnetwork-vs-telemetryและสิทธิ์ค้นเอกสารรอบนี้ปิดแล้ว ไม่ต้องถามซ้ำ

[ขอบเขตและอุปกรณ์ที่เสนอ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/iot_wifi_equipment_plan_2026-11-06_v1/REPORT_TH.md)

## รับช่วง B42 และคำยืนยันเพิ่มเติม — 6พ.ย.2026

ตรวจเอกสาร/sourceและจัดตารางหลักฐาน6ด้านกับแผนเชื่อมเว็บแล้ว เป็นงานวางแผน ไม่ใช่การทดลองหรือรับรองระบบ ผู้ใช้ยืนยันว่าส่งคำถามเจ้าของแล้วกำลังรอ; ต้องการCSVและทราฟฟิกจากอุปกรณ์; AEไม่บังคับ ถ้าไม่ช่วยหรือแย่ลงไม่ต้องใช้; ยังไม่มีอุปกรณ์ทดลอง ความหมายsensorแบบpacketหรือtelemetry/งานส่งreplay/วันส่งทีมเครื่องยังรอรายละเอียด ข้อมูลคงqualified0/NO_GO ยังไม่มีโมเดลB42 ไม่เปลี่ยนผลเดิม/runtimeเว็บ ตรวจSHA sourceเว็บ22ไฟล์และparity-reportตรงหลักฐาน4พ.ย. ไม่รันเว็บtestsหรือเปิดโมเดลซ้ำ

[สรุปรับช่วง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_takeover_review_2026-11-06_v1/UNDERSTANDING_TH.md) · [หลักฐาน6ด้าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_takeover_review_2026-11-06_v1/EVIDENCE_MATRIX_TH.md) · [แผนและช่องว่างเว็บ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_takeover_review_2026-11-06_v1/WORK_PLAN_TH.md)

## ชุดส่งต่องานปัจจุบัน — 6พ.ย.2026

จัดสรุปเริ่มงาน/สารบัญเอกสาร/ข้อความเปิดแชตใหม่ รวมA19, Pythonแยก, ช่องทางติดต่อและร่างอีเมลที่ยังไม่ได้ส่งโดยผู้ช่วย ผู้ใช้ส่งเองหรือไม่UNKNOWN ตารางตรวจรับหลักฐาน6ข้อ/protocolคำตอบเจ้าของยังเป็นข้อเสนอ qualified0/data gateNO_GO/รุ่นโมเดลเดิมคงไว้ เป็นงานเอกสาร ไม่ใช่การทดลองหรือการอนุมัติใหม่

[เริ่มอ่านสำหรับส่งต่อ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/handoff_current_2026-11-06_v1/START_HERE_TH.md) · [สารบัญเอกสาร](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/handoff_current_2026-11-06_v1/DOCUMENT_MAP_TH.md)

## Python ของโครงการแยกแล้ว — 6พ.ย.2026

สร้าง.venvแบบofflineแยกinterpreterและpackagesจากnongpla ใช้ml.cmdหรือml-python.cmd ไม่เปลี่ยนPython/PATHส่วนกลาง ทดสอบcoreimports/เลขคงที่/DLLoriginและA14–A19synthetic200กรณีผ่าน ไม่ฝึกหรืออ่านโมเดล/dataset/workbookจริง ไม่สลับเว็บสด สถานะdata gateA19ยังNO_GO/qualified0เหมือนเดิม เก็บทุกattemptการสร้างและข้อผิดพลาดในdeliverableแยก

[วิธีใช้ Python ของโครงการ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/getting_started/PYTHON_ENV_TH.md) · [หลักฐาน environment](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/python_env_2026-11-06_v1/REPORT_TH.md)

## A19 ตรวจmetadata A–L/บัญชีส่วนนอกตรงกัน; ยังรอหลักฐานเจ้าของ — 6พ.ย.2026

ทดสอบ39ใหม่+161เดิมผ่าน200/200ก่อนอ่านจริง ตรวจA–L121rawrows/1380cellsและบัญชีส่วนนอก40cellsตรงกันทั้งสองตัวอ่าน ไม่resolveค่าส่วนนอก ยังliteralunmatched115/blank6 มีrow53หัวตารางA–Fซ้ำ/G–Kต่างจึงไม่ส่งความหมายข้ามblock ไม่ตี121rawrowsเป็น121capture qualified0/data gateยังไม่ผ่าน แนะนำขอowner manifest/schema/สิทธิ์/unit-lineage/raw-labeljoin เตรียมคำถามแต่ไม่ส่ง ไม่เปิดPCAP/annotation/dataชีตอื่น/network ไม่ฝึก/CAL/CONFIRM/live ผลโมเดลเดิมคงไว้ เก็บanalysisattempt001ที่สรุปสะดุดและattemptแก้ครบ

[ผล A19](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_region_a19_2026-11-06_v1/REPORT_TH.md) · [ขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_region_a19_2026-11-06_v1/NEXT_STEP_TH.md)

## A18 โปรแกรมผ่าน161กรณี แต่ metadata จริงหยุดนอกA–L; รอA19 — 6พ.ย.2026

ทดสอบ33ใหม่+128เดิมผ่าน161/161ก่อนอ่านจริง ตัวหลักหยุดDATA_OUTSIDE_ALLOWED_COLUMNSที่N2 ตัวอิสระยืนยันชนิดการหยุด ไม่มีsnapshot Experimentsที่ตรวจรับ partial A–Lไม่ได้นับ/commit ไม่ถอดค่าN2 ไม่อ่านdataชีตอื่นหรือไฟล์อ้างอิง qualified0/HCRLfeasibility/model-referenceเดิม ไม่ฝึก/CAL/CONFIRM/live เสนอA19รับเฉพาะบริเวณA–Lพร้อมบัญชีพิกัดส่วนนอกโดยไม่อ่านค่า รออนุมัติก่อนเปลี่ยนpolicy คงwhole-workbookready=false

[ผล A18](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_exp_a18_2026-11-06_v1/REPORT_TH.md) · [คำขอ A19](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_exp_a18_2026-11-06_v1/APPROVAL_REQUEST_A19_TH.md)

## A17 metadataAttacks10แถวตรวจตรงกัน; รอ A18 — 6พ.ย.2026

ทดสอบ36ใหม่+92เดิมผ่าน128/128ในรอบรับรอง อ่านAttacks10แถว/50เซลล์ตรงกันทั้งสองตัวตรวจ เก็บrawstorage/style/identity ไม่แปลงIP/วันที่ ไม่สร้างunitIDs/labels Sheet5และExperimentsอ่านเฉพาะheader data0 เสนอA18Experiments metadataที่อาจมีPCAP↔annotation references รออนุมัติ qualified0/HCRLfeasibility/model-referenceเดิม ไม่ฝึก/CAL/CONFIRM/live รักษากฎAGENTSผู้ใช้เพิ่มเรื่องwarningและเก็บattemptเตรียม/พาธที่หยุดครบ

[ผล A17 และคำขอ A18](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_partial_metadata_a17_2026-11-06_v1/REPORT_TH.md)

## A16 extensionผ่าน แต่headerไม่ตรง; รอ A17 — 6พ.ย.2026

ทดสอบ29ใหม่+63เดิมผ่าน92/92ก่อนอ่านจริง adapterผ่านโครงสร้างเฉพาะ แต่ทั้งสองตัวตรวจหยุดก่อนrowsที่Attacks row1: MAC/IP/Start Date/End Data/Device Type ไม่เพิ่มaliasesหรือแก้คำสะกด metadata0/qualified0 เสนอA17literal metadataเฉพาะชีตพร้อมheader-only inventory รออนุมัติ ไม่รับraw ไม่ฝึก/CAL/CONFIRM/live ผลเก่าและreferenceคงไว้

[ผล A16 และคำขอ A17](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_adapter_a16_2026-11-05_v1/REPORT_TH.md)

## A15 วินิจฉัยextensionเสร็จ; รอ A16 — 5พ.ย.2026

ทดสอบ26ใหม่+37เดิมผ่าน63/63ก่อนตรวจworkbookเดิม ตัวหลัก/อิสระตรงกัน พบextLst3ตำแหน่ง/5URIในtheme/workbook/styles ZIP12parts relationship9/external0 ไม่อ่านค่าเซลล์และไม่เปลี่ยนA14profile จัดร่างกฎเฉพาะและA16รออนุมัติก่อนอ่านmetadataต่อ qualified0/HCRLfeasibility/model-referenceเดิมคงไว้ ไม่ฝึก/CAL/CONFIRM/live

[ผล A15 และคำขอ A16](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_extension_a15_2026-11-05_v1/REPORT_TH.md)

## A14 รับworkbookแล้วหยุดที่extLst; รอ A15 — 5พ.ย.2026

ทดสอบ37/37ก่อนรับจริง HEAD/GETตรงbinding รับmetadata workbook19858bytesและตรึงSHA ตัวตรวจทั้งสองหยุดextLstที่นอกโปรไฟล์ คงquarantine ไม่สกัดแถวmetadataและไม่ตีความว่าmalware qualified0 ข้อ1–2ยังไม่ปิด ข้อ3ยังไม่เริ่ม เสนอA15วินิจฉัยโครงสร้างไฟล์เดิมก่อนเปลี่ยนเกณฑ์ ไม่เปิดPCAP ฝึก/CAL/CONFIRM/live ผลโมเดล/referenceเดิมคงไว้

[ผล A14 และคำขอ A15](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/unsw_metadata_a14_2026-11-05_v1/REPORT_TH.md)

## ตรวจ metadata ต่อข้อ1–3; รอ A14 — 5พ.ย.2026

สกัดสารบัญUNSWได้44URL(benign27/mixed17) ไม่เปิดPCAP; บทความเดิมระบุ30ไฟล์จึงยังต้องbindrelease อ่านUQ DOImetadata2ระเบียนได้แต่สิทธิ์/unit/campaign/labelsยังไม่ครบ ข้อ1partial ข้อ2มีprotocolแต่ยังไม่ตรวจคู่จริง ข้อ3ยังไม่เริ่ม qualified0 คงHCRLfeasibility เสนอA14metadata workbook1ไฟล์หรือขอหลักฐานเจ้าของเอง รออนุมัติ ไม่ฝึก/CAL/CONFIRM/live ผลเดิมคงไว้

[ผลตรวจและคำขอ A14](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/data_gate_followup_2026-11-05_v1/REPORT_TH.md)

## เลือกเส้นทางข้อมูลอิสระเพิ่มเติม — 4พ.ย.2026

ผู้ใช้เลือกคงHCRLเป็นfeasibility ตรวจเอกสารต้นทางและวางแผนUNSW Attack Traces→UQ→MU-IoTแบบมีเงื่อนไข ยังไม่มีแหล่งใหม่ผ่านdata gate/qualified0 จัดข้อกำหนดสิทธิ์ หน่วยจริง/campaign raw-label mapping และร่างขอmetadataที่ยังไม่ส่ง คงunseen physical devices/no_target_CAL ไม่ดาวน์โหลด เปิดPCAP ฝึก ตั้งCAL หรือเปิดCONFIRM/live ยังอยู่ข้อ1เรื่องข้อมูล ผลโมเดล/referenceเดิมคงไว้

[แผนข้อมูลอิสระและหลักฐาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/independent_source_plan_2026-11-04_v1/PLAN_TH.md)

## A13 candidate labelsพร้อม แต่data split NO_GO — 4พ.ย.2026

ทดสอบ24/24 สร้างและตรวจอิสระcandidate207536แถวครบ Normal137396/positive20193/UNLABELED49947 คงoutscopepositive435และidentity/flags ไม่เปิดPCAP/engine/features/ฝึก/CAL/CONFIRM/live metadataunit/campaignproofยังขาดและ3captureไม่ใช่blindCONFIRM จึงqualified0/FITDEV CALCONFIRMยังไม่พร้อม จัดรายการหลักฐานและเส้นทางsourceเพิ่มเติมไว้ ผลโมเดล/referenceเก่าคงเดิม

[ผล A13 และหลักฐานที่ต้องปิด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_candidate_a13_2026-11-04_v1/REPORT_TH.md)


## A12 เทียบTShark3capture — 4พ.ย.2026

รอบรับรอง162/162แล้วทำ15enginejobsตามแผน2profile ผลSYN18703/Host434/Port1056ตรงเอกสารและIDsเหมือนกัน ระบุSYNต่าง3frameครบ อธิบายreader/dissectorsemanticsได้ ไม่ใช่modelprediction ไม่แก้labels/features/CAL/CONFIRM/live qualified0 ร่างpolicyและA13candidateจากsavedoutputs+metadata-sufficiencyauditรออนุมัติ ไม่มีPCAPหรือengineเพิ่มในขั้นถัดไปที่เสนอ

[ผล A12 และคำขอ A13](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_tshark_a12_2026-11-04_v1/REPORT_TH.md)


## A11 วินิจฉัย148ส่วนหัว — 4พ.ย.2026

ทดสอบ126/126แล้วตรวจ148recordตามmanifest ผล2implementationและstrictA10ตรงกัน SHA3ไฟล์คงเดิม อ่าน5860headerbytesต่อชุด ไม่มีpayload ผลdiagnostic80no-match-unverified/2observationalmatches/22unknownจากUNKNOWNเดิม104 แต่คงlabelsเดิมทั้งหมด พบIPtotal/TCPdataoffsetผิดใน2matches ไม่ฝึก/สร้างfeatures/CAL/CONFIRM/live qualified0 เสนอA12เทียบTSharkที่มีอยู่ รออนุมัติแยก

[ผล A11 และคำขอ A12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_header_a11_2026-11-04_v1/REPORT_TH.md)


## A10 feasibility3ไฟล์ HCRL — 4พ.ย.2026

software93/93ผ่านก่อนตรวจจริง207536rawrows จำนวนแถวตรงเอกสารและSHA/ตัวตรวจผ่านทุกไฟล์ แต่SYN18700/18703 UNKNOWN63 PortScanning1056ตรงยังUNKNOWN41 HostDiscovery434ตรงเป็นARPนอกB42 รวมUNKNOWN104 qualified0 ไม่ฝึก/สร้างfeatures/CAL/CONFIRM/live ผลเก่าคงเดิม เตรียมA11diagnostic148แถวและdraftmetadataquestions รออนุมัติแยก

[ผล A10 และคำขอ A11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_stream_a10_2026-11-04_v1/REPORT_TH.md)


## A09 โปรแกรมตรวจ labels/domain — 4พ.ย.2026

พัฒนาและทดสอบจำลองรอบรับรองผ่าน60/60 ครบ58กฎโจมตี+Normal marker1 เทียบdomainB42เดิม360กรณี แก้ความหมายcalculatedTCPwindowหลังreviewและเก็บทั้ง2attempt ไม่อ่านPCAPจริง/numericlabelsจริง/ฝึก/CAL/CONFIRM/live ยังqualified0และ42captureหนึ่งunresolvedfamily เสนอA10strictFEASIBILITYสามไฟล์เดิมก่อนแบ่งข้อมูล รออนุมัติแยก

[ผล A09 และคำขอ A10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_labels_a09_2026-11-04_v1/REPORT_TH.md)


## A08 รับ HCRL ครบ6รายการ — 4พ.ย.2026

รับ5PCAP+1ZIPรวม1,164,678,551bytes ตรวจSHA/ZIPpolicy/CRCผ่าน ทดสอบ36/36 ZIPมี42EthernetPCAP+workbook1 ส่วนEnvironment5เป็นRadiotap127ที่ตัวอ่านB42เดิมไม่รองรับ metadataตรงชื่อ42/42แต่59แถวNormal/rulesยังไม่ใช่labelsรายแพ็กเก็ตที่ตรวจแล้ว qualified0 ไม่มีฝึก/ทำนาย/CAL/CONFIRM/live คงผลเดิม เตรียมA09software/syntheticonlyรออนุมัติเพราะต้องพิสูจน์กฎหลายlabel/ARP/lineageก่อนเปิดPCAPจริง

[ผล A08 และคำขอ A09](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hcrl_quarantine_a08_2026-11-04_v1/REPORT_TH.md)


## คัดแหล่งข้อมูล B42 — 4พ.ย.2026

เลือกHCRLเป็นcandidateกักแยก ได้รายชื่อ5PCAP+1ZIPจากcatalogเจ้าของ ตัวรับ–ตัวตรวจผ่าน24/24กรณี ทะเบียน28รายการqualified0 ยังไม่รับpayload/ฝึก ขอA08รับ6ไฟล์งบ5GiB/attemptเพื่อยืนยันmetadata/labels ไม่ถือว่าพร้อมFITหรือผ่านunseen-deviceแล้ว

[ผลและคำขอรับข้อมูลใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_source_gate_refresh_2026-11-04_v1/REPORT_TH.md)


## A07 — อนุมัติเฉพาะพัฒนาและทดสอบ (4พ.ย.2026)

A07เฉพาะsoftwareผ่าน202/202 (40ใหม่+162เดิม); ledger150001แถว7ส่วนผ่านcheckpoint/retryและnumeric audit; oracleเก็บhistoryสูงสุด6000แถวในกรณีเวลาเดิน ไม่เก็บทั้งrun กรณีหนาแน่น50001แถวยังคงประวัติครบ ไม่มีreal/full replayหรือฝึกโมเดล ข้อมูลอิสระยังqualified0

[ผล A07 และขอบเขตที่ยังค้าง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_segmented_a07_2026-11-04_v1/REPORT_TH.md)



## อัปเดต4พ.ย.2026 — B42ต่อเนื่องแบบมีขอบเขต

ข้อ1 software162/162และreal bounded replay400,003แถวผ่าน เทียบ16,795,128ค่าตรงกัน แต่fullcapture/long-runยังค้าง ข้อ2metadata22รายการqualified0 ข้อ3–6รอdata gate ไม่มีฝึกโมเดลใหม่ RF36offlineเท่านั้น ผลเดิมเก็บครบ ขอA07เพิ่มขอบเขตfullcapture/งบตามขนาดที่วัด

[ผลและสถานะ6ข้อ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_continuous_2026-11-04_v1/REPORT_TH.md)



## แผนพัฒนาต่อ RF36/B42 — 3 พฤศจิกายน2026



ทบทวนสถานะ: RF36เป็นฐานเว็บoffline, RF44/XGBoost44ยังไม่production, รุ่นฝึกล่าสุด53ไม่ผ่านcandidate/fullFIT44/modeldiagnostic54/reference10เดิม B42คือ42featureextractorที่ตรวจค่าจริงตามA04/A05แล้ว ยังไม่มีtrainedB42modelและยังไม่ตรวจcontinuousfullcaptureเกินขอบเขต50000raw/ช่วง



แผนไม่กำหนดให้ต้องCIC: ทำprotocol B42ต่อเนื่อง+boundedstate/checkpointคู่ขนานกับปิดหลักฐานข้อมูลอิสระ จากนั้นqualifiedFIT/DEV/normalCAL/heldoutdeviceCONFIRM → RFbaselineB42 → DEVเลือกสูตร/CALตั้งcut → ตรวจคุณภาพอุปกรณ์ใหม่ → B42webadapter/replay/shadow/pilot ข้อมูลqualifiedrolesยัง0 คงunseen-devices/academic/no_target_CALและcapacity10cases/dayเป็นplanningassumption ไม่มีฝึก/predict/newCAL/download/liveactivationในรอบสรุปนี้



[แผนเต็ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/development_roadmap_2026-11-03_v1/ROADMAP_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/development_roadmap_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/development_roadmap_2026-11-03_v1/HISTORYCHAT_TH.md)



## บริบทก่อนทบทวนแผนพัฒนาต่อ





## A06 B42 data qualification — 3 พฤศจิกายน2026 v1



เริ่มยืนยันข้อมูลตามผู้ใช้สั่งและตรึงuserchoices: unseen-deviceevaluationสำหรับacademicresearch ผู้ใช้ยังไม่มีCICaccesslink/IoT23labauthorization ให้เตรียมขั้นตอนขอ ไม่ส่งแทน ตรวจ22metadatarecords/15conservativecomponents candidateUF/independentBFSตรงกันหลัง24synthetictestsผ่าน0fail/error/skip/guarddenial qualified0 actualFIT/DEV/CAL/CONFIRMยังว่าง ไม่ใช้เปอร์เซ็นต์rowแทนindependence



มีevidenceregistry/rightsreview/labelgrain/groupcontractและROLE_RESERVATION พร้อมACCESS_STEPS+CIC/IoT23Englishdrafts แนะนำติดต่อCICก่อนแบบconditional ไม่ประกาศว่าqualified ยังไม่payloaddownload/อ่านPCAPหรือlabelrowsใหม่/train/predict/CAL/CONFIRM/form/contact/live รอowneraccessและprovenanceก่อนexact-fileintakeproposal คงno_target_CAL/qualitygatesเดิมเป็นproposed



รักษาprotected16,307/app39/archive5shared docsและHistorychat/SummarySimpleทุกattempt โมเดล/ข้อมูล/reference/cut/webเดิมไม่เปลี่ยน ฝึก53/fullFIT44/modeldiagnostic54/reference10/RF36offline/active_modelnull ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_qualification_2026-11-03_v1/REPORT_TH.html) · [เริ่มขั้นตอนขอข้อมูล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_qualification_2026-11-03_v1/ACCESS_STEPS_TH.md) · [แผนแบ่งบทบาท](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_qualification_2026-11-03_v1/ROLE_RESERVATION_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_qualification_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/b42_data_qualification_2026-11-03_v1/HISTORYCHAT_TH.md)



## บริบทก่อน A06 data qualification v1





## A05 B42 ตรวจค่าช่วงโจมตี — 3 พฤศจิกายน2026 v1



ผู้ใช้อนุมัติA05แล้ว test001ผ่าน122กรณี (24ใหม่+98เดิม)0fail/error/skip/guarddenial actual001ตรวจสามfixedranges50000rawต่อชุดผ่าน รวม149,945vectors/6,297,690ค่า โดยlabelโจมตี65,712vectors/2,759,904ค่า indexed+brute777raw/checkpointretry/absolute label mappingผ่าน ไม่เลื่อนช่วง ไม่ใช้contextก่อนstart ไม่อ่านend+1



เป็นCOLD_START_PER_FIXED_WINDOW/DEVELOPMENT_FEASIBILITY_ONLY ไม่ใช่stateเต็มcapture/คุณภาพโมเดล คงสูตร42/schema/clockเดิม ไม่มีtrain/predict/CAL/download/CONFIRMeval/web/live สามชุดกันออกblindCONFIRM ข้อมูลอิสระ/สิทธิ์/labelsก่อนฝึกยังไม่พร้อม ขั้นถัดไปควรปิดdataqualificationก่อนprotocolฝึกB42 ไม่ต้องปรับสูตรอัตโนมัติ



คงRF36offline/active_modelnull/ฝึก53/fullFIT44/modeldiagnostic54/reference10 ไม่มีโมเดล55 เก็บprotected15,806/app39/archive5shared docs พร้อมHistorychat/SummarySimpleทุกattempt



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_attack_window_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_attack_window_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_attack_window_2026-11-03_v1/HISTORYCHAT_TH.md) · [ผล122กรณี](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_attack_window_2026-11-03_v1/case_results.csv) · [แผนข้อมูลก่อนฝึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_attack_window_2026-11-03_v1/NEXT_STEP_DATA_GATE_TH.md)



## บริบทก่อน A05 attack-window engineering v1





## A04 B42 ตรวจข้อมูลจริง — 3 พฤศจิกายน2026 v1



ผู้ใช้อนุมัติA04แล้ว finaltest002ผ่าน98กรณี (24ใหม่+32common+42order) 0fail/error/skip/guarddenial actual002ตรวจfullscope 8,546,393packets=labelsตรงสองimplementation แล้วเทียบ 149,912vectors/6,296,304ค่าในraw1..50000ต่อชุดผ่านindexed+brute oracle/checkpointretry/labelmapping เพิ่มเข้าscope3,335,109แถวจากB43เดิม แต่ไม่ใช่Recall Prefixเป็นnormalทั้งหมด ยังไม่ตรวจnumericโจมตีหรือmodelquality



actual001หยุดก่อนfeatureprefixเพื่อเพิ่มexplicitfragmentcounterbylabel เก็บpartial/source/Historychat/SummarySimpleครบ ไม่ให้PASS ไม่มีtrain/predict/CAL/download/CONFIRMeval/live/webactivation ทั้งสามชุดคงdevelopmentfeasibilityไม่blindCONFIRM ข้อมูลอิสระ/สิทธิ์ก่อนฝึกยังไม่พร้อม คงRF36offline/active_modelnull/ฝึก53/fullFIT44/modeldiagnostic54/reference10 ไม่มีโมเดล55



เก็บprotected15,231/app39/archive5shared docs เสนอA05ตรวจnumericช่วงโจมตีเดิมตามfixedranges/coldstartepoch ต้องอนุมัติแยก ยังไม่ทำ ดูรายงานและข้อเสนอ



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_real_feasibility_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_real_feasibility_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_real_feasibility_2026-11-03_v1/HISTORYCHAT_TH.md) · [ผล98กรณี](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_real_feasibility_2026-11-03_v1/case_results.csv) · [ขออนุมัติA05](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_real_feasibility_2026-11-03_v1/APPROVAL_REQUEST_A05_TH.md)



## บริบทก่อน A04 real feasibility v1





## A03 commonIPv4 features42 — 3 พฤศจิกายน2026 v1



พัฒนาตัวอ่านcommonIPv4/42features/incrementalstatsและindependentstruct+bruteforceoracleกับSQLitefeatureledgerแยกแล้ว finalattempt003ผ่าน74cases(32ใหม่+42orderingเดิม)0fail/error/skip/guarddenial ไม่มีPCAP/labelsจริง/download/train/predict/CAL/live/webactivate Feature42เป็นprofileแยกไม่ใช่modelversion ไม่แก้B43/RF36 สูตรตามschemaอนุมัติ คงrawordinalแยกemissionseq labelอยู่นอกfeatures warmup60sแรกunavailable หลังwarmupNO_MODEL_CONNECTED



เก็บattempt001สองfixture/assertfailures,attempt002ผ่านก่อนcanonicalEventreview และattempt003ผ่านหลังguardปิดfloatdataclassbypass ทุกattemptมีHistorychat/SummarySimple/log/sourceครบ Rootreport/schema/casecoverage/checkpoint/retry/resourceผลพร้อม ยังไม่วัดrealcoveragegainหรือmodelqualityและindependentFIT/DEV/CAL/CONFIRMยังไม่พร้อม



เสนอA04ขออนุมัติrealfeasibilityบนOSScan/SYNDoS/SSD PFloodเดิม:exactsourceSHA/roleเดิม/fullscopeauditก่อนrawprefix1..50000+indexedoracle/bruteprobes ไม่download/train/CAL/live ไม่blindCONFIRM Prefixnormallabelทั้งหมดตามA01 ข้อมูลอิสระ/สิทธิ์แหล่งใหม่ยังต้องปิดแยก เก็บprotected14,881/app39/archive5shared docs ฝึก53/fullFIT44/modeldiagnostic54/reference10/active nullเดิม ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_features_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_features_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_features_2026-11-03_v1/HISTORYCHAT_TH.md) · [ผล74cases](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_features_2026-11-03_v1/case_results.csv) · [ขออนุมัติA04](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/common_ipv4_features_2026-11-03_v1/APPROVAL_REQUEST_A04_TH.md)



## บริบทก่อน A03 commonIPv4 v1





## A02 แผน fragments/ข้อมูลอิสระ — 3 พฤศจิกายน 2026 v1



A02planning/metadataเสร็จตามอนุมัติ แนะนำB42commonIPv4packetdraftแยก(42features=header6+windows36 ไม่ใช่modelversion) คงB43/RF36เดิม มีschema/math/identity/warmup/limitsและ32newcaseplan+42orderingรวม74planned ยังไม่implement/testfeaturesใหม่ ไม่มีdatasetpayloaddownload/train/predict/CAL/live/webactivate



metadataพบCICofficialportalform/servererror ยังไม่มีverifiedexactcatalog;ownerpaperlabelทั้งscenarioต่างจากpackettruth IoT-23มี4exactURIsและHEADbytesรวม129,683,191แต่READMEต้องLabauthorization ยังUNRESOLVEDและflow→packetmapping/groupไม่qualified จึงยังไม่รับdataหรือassignFIT/DEV/CAL/CONFIRM มีprotocol/budgetdraftรับfuturefeasibility≤256MiBpayload/1GiBexpanded/4GiBoutputs/free≥16GiB แต่ไม่ใช่อนุมัติดาวน์โหลด



เสนอA03พัฒนาB42+independentoracleและsynthetictestsเท่านั้น≤1GiB/attempt ต้องขออนุมัติก่อน ไม่รวมรับPCAPจริง/ฝึก/เปลี่ยนB43หรือRF36 ข้อมูลอิสระและสิทธิ์ยังเป็นข้อค้างแยก เก็บprotected14,836/app39/archive5shared docs/Historychat/SummarySimpleครบ ฝึก53/fullFIT44/modeldiagnostic54/reference10/RF36offline/active_modelnullเดิม ไม่มีโมเดล55 ยังไม่พร้อมใช้งานจริง



[รายงานพร้อมแผน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/REPORT_TH.html) · [fragments](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/FRAGMENT_DECISION_TH.md) · [รายการไฟล์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/CANDIDATE_FILES_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/HISTORYCHAT_TH.md) · [ขออนุมัติ A03](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/fragment_scope_data_plan_2026-11-03_v1/APPROVAL_REQUEST_A03_TH.md)



## บริบทก่อน A02 planning v1





## A01 ตรวจรับหลาย capture — 3 พฤศจิกายน 2026 v1



ทำตามอนุมัติA01แล้ว: 42 ordering+40 qualification casesผ่านรวม82ก่อนactual002 ตรวจOSScan1,697,851/SYNDoS2,771,276/SSDPFlood4,077,266 รวม8,546,393packets=labels พร้อมindex1..N/EOF/candidate–independentทุกrecorddigest/segmentjournalตรง actual001เดิมหยุดLABEL_SCHEMAเพราะindexedlabels เก็บไว้ครบ แก้เป็นprofileที่ตรวจheader/indexทุกแถวก่อนtestและattemptใหม่ ไม่แก้sourceหรือshiftlabel



เป็นDEVELOPMENT_FEASIBILITY_ONLYไม่ใช่คุณภาพโมเดล ไม่มี43featurevaluesจริง/ฝึก/predict/CAL/download/live/webactivate ทั้งสามชุดไม่เป็นfirstblindCONFIRM MiraiENGINEERING_ONLYเดิม อีก5คู่ไม่เปิดnumeric ข้อ1วัดscopeแล้วข้อ2ยังขาดverifieddevice/campaign/episode/normalCAL/CONFIRM ข้อ3–4ยังไม่เริ่ม Normalเข้าscopeSYN40.46%/SSDP35.77%เพราะfragmentsจำนวนมาก จึงต้องตัดสินscopeและข้อมูลอิสระก่อนฝึก เสนอA02metadata/catalog+protocolและscopeoptionsเท่านั้น รออนุมัติตามคำสั่งผู้ใช้ ไม่รับข้อมูลจริงหรือแก้featureจนได้รับอนุมัติขั้นนั้น



เก็บprotected14,319/app39/archive5shared docsและHistorychat/SummarySimpleครบ รุ่นฝึก53/fullFIT44/วินิจฉัยโมเดล54/reference10/RF36offline/active nullเดิม ไม่มีโมเดล55



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/multi_capture_qualification_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/multi_capture_qualification_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/multi_capture_qualification_2026-11-03_v1/HISTORYCHAT_TH.md) · [คำขออนุมัติ A02](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/multi_capture_qualification_2026-11-03_v1/APPROVAL_REQUEST_A02_TH.md)



## บริบทก่อน A01 multi-capture v1





## ตรวจ feasibility ก่อนข้อ 3–4 — 3 พฤศจิกายน 2026 v1



ข้อ 1 ตรวจ scope และ metadata/identity เสร็จ คง Ethernet/IPv4/TCP/UDP/43 features ไม่เพิ่ม ARP ผลคือ training feasibility ยังไม่ established ข้อ 2 ตรึง PCAP–labels 9 คู่/18 SHA แต่ยังไม่มี device/campaign/episode ledger ที่ยืนยันอิสระหรือ verified normal CAL/CONFIRM; ชื่อไฟล์และ SHA ต่างกันไม่พิสูจน์ independent support Mirai เดิมคง ENGINEERING_ONLY อีก 8 คู่ยัง quarantine ไม่มี training role ไม่ parse numeric rows ข้อ 3 ฝึกและข้อ 4 shadow ยังไม่เริ่มเพราะ data/quality gates



เสนอขั้นเพิ่ม A01: ตรวจข้อมูลกำกับและพัฒนาตัวรับหลาย capture แบบ streaming/ตัวตรวจอิสระ พร้อม tests/role/SHA/resource limits หากต้องอ่านเพื่อ feasibility เลือก OS Scan/SYN DoS/SSDP Flood ตาม scope ล่วงหน้า ไม่เป็น blind CONFIRM ขออนุมัติผู้ใช้ก่อน A01 ตามคำสั่งล่าสุด ยังไม่มี download/เพิ่มฟีเจอร์/ฝึก/CAL/เว็บ activation คงผลเก่า 14,288/app39/archive shared docs5 และ Historychat/SummarySimple ครบ รุ่นฝึก53/fullFIT44/วินิจฉัยโมเดล54/reference10/RF36offline/active null เดิม ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_path_feasibility_2026-11-03_v1/REPORT_TH.md) · [คำขออนุมัติ A01](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_path_feasibility_2026-11-03_v1/APPROVAL_REQUEST_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_path_feasibility_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_path_feasibility_2026-11-03_v1/HISTORYCHAT_TH.md)



## บริบทก่อน feasibility v1





## โปรแกรมจัดลำดับแพ็กเก็ต — 3 พฤศจิกายน 2026 v1



พัฒนาและทดสอบ 42 กรณีใหม่ + 62 กรณีเดิม ผ่านครบ 104 กรณีก่อน replay Mirai ฉบับสุดท้าย test attempt_005 / replay attempt_002 ตรวจอิสระครบ 764,137 แพ็กเก็ต–labels ผ่าน ย้าย 382 ตำแหน่งโดยไม่แก้เวลา ไม่ทิ้งแพ็กเก็ต ไม่เลื่อน labels ตรวจ 43 ฟีเจอร์บน raw prefix 50,000 ได้ 34,904 แถว / 1,500,872 ค่า ผ่าน oracle และ checkpoint/retry คงขอบ 10ms และสูตรเดิม



ผล SOFTWARE_AND_OFFLINE_ENGINEERING_PASS ยังไม่วัดคุณภาพโมเดลหรือรับรองออนไลน์ Prefix เป็น label ปกติทั้งหมด ข้อมูล label โจมตีทั้งไฟล์เข้า scope IPv4 TCP/UDP เพียง 10.78%; ARP จำนวนมากยัง unsupported และเก็บใน ledger ครบ ขั้นถัดไปทบทวน scope/data feasibility ก่อน protocol ฝึก เก็บ old strict FAIL และทุกผลเดิม ไม่ฝึก/predict/new CAL/dataset/reference เปลี่ยน รุ่นฝึก 53 / full FIT 44 / วินิจฉัยโมเดล 54 / reference 10 / RF36 offline / active_model null เดิม



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_reorder_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_reorder_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_reorder_2026-11-03_v1/HISTORYCHAT_TH.md)



## บริบทก่อนโปรแกรมจัดลำดับ v1





## กำหนดclock policy — 3 พฤศจิกายน2026 v1



เลือกbounded event-timebuffer10msก่อนextractor รักษาrawtimestampและrawkey↔labelmapping ใช้openfrontierW=M−Lส่งt<W;liveoldesthold1sแล้วflushพร้อมinclusiveclosure/latefault แยกofflinefileกับrecordedlive-trace/EOF/prefix/clockguard/durableWAL/limits/recovery ออกpipelineprofileb_packet_context43_ordered_v1โดยคง43formulasเดิมและไม่แตะRF36 เตรียม42plannedcasesและ5handtraces ตรวจความสอดคล้องเอกสารแล้ว ยังไม่implement/replayจริง/ฝึก คงoldMiraiFAIL_TIME_ERRORและENGINEERING_ONLY ฝึก53/fullFIT44/diagnosticโมเดล54/reference10/active null ไม่มีโมเดล55



[เริ่มอ่าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/README_TH.md) · [เหตุผลเลือก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/DECISION_TH.md) · [protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/PROTOCOL_TH.md) · [42กรณีที่ต้องทดสอบ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/TEST_PLAN_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_clock_policy_2026-11-03_v1/HISTORYCHAT_TH.md)



## บริบทก่อนclock policy v1



## HH_jit / Mirai localpair — 3 พฤศจิกายน2026 v1



ตรวจsemanticHH_jitจากprimarysourcesและpinnedauthorcode ยืนยันchannelpacket-gapแต่exactNBaIoT115generatorยังไม่ทราบ แยกlowFITdiversity/float32collapse/classifierdifferenceโดยไม่เลือกสูตรฝึกใหม่ ผู้ใช้แจ้งsourceKaggle ตรวจlocalpairครบ764137packets=labels764137(normal121621/attack642516) แต่PCAPngtimeย้อน173ครั้งmax301µs strictpairหยุดordinal132026 จึงFAIL_TIME_ERROR/FEATURE_NOT_RUN/TRAINING_NOT_READY ไม่มีsort/drop/retime;ผ่าน62softwaretestsและ9forensicsyntheticcases เก็บold5585/app39/archive5shared docs ไม่มีtrain/predict/CAL/dataset/referenceเปลี่ยน ฝึก53/fullFIT44/diagnosticโมเดล54/reference10/RF36offline/active nullเดิม ไม่มีโมเดล55 เตรียมclockprotocolDRAFTยังไม่execute



[รายงานรวม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/REPORT_TH.md) · [HTMLพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/REPORT_TH.html) · [HH_jit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/HH_JIT_REPORT_TH.md) · [คู่Mirai](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/PAIR_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/HISTORYCHAT_TH.md) · [ร่างclockpolicy](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/hhjit_mirai_local_pair_2026-11-03_v1/NEXT_CLOCK_PROTOCOL_DRAFT_TH.md)



## บริบทก่อน HH_jit / localpair v1



## วินิจฉัยแถวผิด RF36 / RF44 / XGBoost44 — 3 พฤศจิกายน 2026 v1



ข้อ1เสร็จ: FN20แถวของRF36/RF44เป็น8globalinputgroupsและclosedbenignทุกแถว; EnnioFP226/223/271เป็น69/66/90groups; XGBSYNtypewrong16,315แถว กลุ่มหลัก16,237แถว RFทั้งสองถูก ตรวจต้นฉบับพบ7,328active85float64patternsถูกcastfloat32/maskเป็นinputเดียวใน5HH_jitmean ไม่สรุปcauseเดียว FITTCP/UDP20kมี74–83groups ตรวจ16CSV/17,127selectedrows×115ตรงcache ผ่าน12unitและ89scalar/NNchecks เก็บprotected5518/app39/shared docs5ฉบับ ไม่มีtrain/predict/newcut/preprocessing/label/dataset/referenceเปลี่ยน สถานะฝึก53/fullFIT44/diagnosticโมเดล54/reference10/RF36offline/active null ไม่มีโมเดล55 ขั้นถัดไปข้อ2ตรวจรับคู่MiraiในKitsunelocalตามprotocol



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/error_row_diagnosis_2026-11-03_v1/REPORT_TH.md) · [HTMLพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/error_row_diagnosis_2026-11-03_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/error_row_diagnosis_2026-11-03_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/error_row_diagnosis_2026-11-03_v1/HISTORYCHAT_TH.md) · [FN20](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/error_row_diagnosis_2026-11-03_v1/FN20.csv)



## บริบทก่อนวินิจฉัยแถวผิด v1



## RF36 / RF44 / XGBoost44 — วัดผลละเอียดจากคะแนนเดิม v1



2 พฤศจิกายน 2026 ตรวจ cached EVAL ครบ9route วิธีละ326,999แถว ผลเดิมและscikit-learnตรงกันทั้งrow/pattern ผ่าน8metric handcases RF36 FP337/FN20; RF44 FP334/FN20; XGB44 FP483/FN4 พบXGB SYN→UDPผิด16,246แถว โดย16,237มาจากinputgroupเดียว ต้องแยกbinary detectionจากtypeclassification ทุกวิธียังตกfalsealarmบางเครื่อง ไม่มีproductionpromotion ไม่ฝึก/predict/newCAL/dataset/referenceเปลี่ยน เก็บprotected5459/app39/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/RF36offline/active nullเดิม ไม่มีโมเดล55



[รายงานเต็ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_rf44_xgb44_detailed_review_2026-11-02_v1/REPORT_TH.md) · [รายงาน HTML พร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_rf44_xgb44_detailed_review_2026-11-02_v1/REPORT_TH.html) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_rf44_xgb44_detailed_review_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_rf44_xgb44_detailed_review_2026-11-02_v1/HISTORYCHAT_TH.md)



## บริบทก่อนวัดผล RF36 / RF44 / XGBoost44 v1



## ตรวจ N-BaIoT ZIP v1 — ยืนยันว่าเป็นคนละชุดกับคู่ Kitsune



2พฤศจิกายน2026 ตรวจarchiveที่ผู้ใช้ระบุ พบ9device/9benignCSV/16RARที่byteSHAตรงcatalogเดิมครบ รวม80CSVภายใน ไม่มีPCAPหรือMirai_labelsคู่ที่ต้องการ เอกสารภายในระบุN-BaIoT ส่วนคู่ใหม่เป็นKitsune516 ไม่extract/เปิดnumericrows/เปลี่ยนdataset/reference/train ZIPก่อนหลังSHAตรง ข้อค้างrealpairยังเปิด รุ่นฝึก53/fullFIT44/diagnostic54/reference10/RF36offline/active nullเดิม



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/nbaiot_archive_check_2026-11-02_v1/REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/nbaiot_archive_check_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/nbaiot_archive_check_2026-11-02_v1/HISTORYCHAT_TH.md)



## บริบทก่อนตรวจ N-BaIoT ZIP v1



## Extractor43 v1 — softwareครบ48case คู่จริงยังติดtransport



2พฤศจิกายน2026 พัฒนาcausal43features/retry/checkpoint/independentbrute+indexedoracleผ่าน52testsครบ48caseเดิม ตรวจ617rows/26531ค่าต่อreferenceและlabelinvariancepipeline เรียกรับUCIคู่จริงหลังsoftwareผ่าน:HEADtimeout,Rangeprobeตอบ200ไม่มีstrongETag/Content-Range,directcandidateHEAD404ทั้งสอง อ่านdatasetbody0bytes ไม่bulkfallback ข้อค้างข้อมูลยังเปิด ไม่train/predict/newCAL/dataset/referenceเปลี่ยน เก็บparent4204/app39/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/active null ไม่มีโมเดล55



[ผลพัฒนา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature43_realpair_2026-11-02_v1/IMPLEMENTATION_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature43_realpair_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature43_realpair_2026-11-02_v1/HISTORYCHAT_TH.md) · [หลักฐานรับคู่จริง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_acquisition_2026-11-02_v1/SUMMARY_SIMPLE_TH.md)



## บริบทก่อนextractor43/realpair v1



## Receiver/ตัวตรวจอิสระ v1 — syntheticผ่าน ยังไม่รับคู่จริง



2พฤศจิกายน2026 พัฒนาconditionalrangeZIP32/64+gzip/SHA/role/packetlabelledgerและindependentparserผ่าน34softwaretests/106fixtures/113notes รวมHTTP127.0.0.1และ2CLI เก็บattempt001ที่ติดlocalhostกับ002ที่ผ่านครบ เทียบ48caseเดิม31PASS/R02PARTIAL/16DEFERREDเพราะยังไม่มีextractor43 ไม่มีexternaldownload/train/predict/newCAL/dataset/referenceเปลี่ยน รักษาparent2038/app39/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/RF36offline/active null ไม่มีโมเดล55 ขั้นต่อไปextractor+featureoracle



[ผลพัฒนา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_receiver_2026-11-02_v1/IMPLEMENTATION_REPORT_TH.md) · [วิธีใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_receiver_2026-11-02_v1/USAGE_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_receiver_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_receiver_2026-11-02_v1/HISTORYCHAT_TH.md) · [coverage](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_pair_receiver_2026-11-02_v1/TEST_COVERAGE.json)



## บริบทก่อนreceiver/independentvalidator v1



## B packet-context43/pairprotocol v1 — เลือกแนวฟีเจอร์และตรึงprotocolแล้ว



2พฤศจิกายน2026 เลือกcausalpacket43features/history1-10-60s แยกจากRF36 ตรึงparser/key/state/SD/schema/handanchors3recordsและ48plannedcases ยังไม่execute เลือกUCI516Miraiคู่เล็กเป็นENGINEERING_ONLYไม่ใช่datasetฝึก กำหนดconditionalRange+strongETag/14MiBbudget/CRC-SHA/fullNjoin/prefix50k ไม่มีdownload/extractor/train/newCAL/referenceเปลี่ยน รักษาparent2002/app39/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/active null ไม่มีโมเดล55



[เหตุผลเลือก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature_pair_protocol_2026-11-02_v1/FEATURE_DECISION_TH.md) · [สูตร](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature_pair_protocol_2026-11-02_v1/FEATURE_SPEC_TH.md) · [protocolรับคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature_pair_protocol_2026-11-02_v1/PAIR_PROTOCOL_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature_pair_protocol_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/packet_feature_pair_protocol_2026-11-02_v1/HISTORYCHAT_TH.md)



## บริบทก่อนBpacketfeature/pairprotocol v1



## Quality-first ข้อ1–2 v1 — scopeเสร็จ ตรวจข้อมูลแล้ว ยังไม่พร้อมฝึก



2พฤศจิกายน2026 กำหนดbinarynetworkscope/qualitytargets แยกrecord-episode-caseและlab-target สำรวจสองworkspaceพบ8syntheticPCAPไม่มีqualifiedpairs ตรวจRARเพิ่ม16ไฟล์80CSVentriesจากcatalogเดิม32/160 อ่านprimarymetadataUCI516/IoT23/CIC เสนอUCI516firstpairauditcandidateแต่ไม่เลือกdatasetฝึก ไม่download/train/newCAL/referenceเปลี่ยน ผลgate DATA_NOT_READY ขั้นต่อไปT03featureprofile+pairprotocol รักษาparent1967/app39/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/RF36offline/active null ไม่มีโมเดล55



[ข้อ1scope](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_scope_data_readiness_2026-11-02_v1/SCOPE_AND_QUALITY_TH.md) · [ข้อ2ข้อมูล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_scope_data_readiness_2026-11-02_v1/DATA_READINESS_TH.md) · [ขั้นถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_scope_data_readiness_2026-11-02_v1/NEXT_STEP_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_scope_data_readiness_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_scope_data_readiness_2026-11-02_v1/HISTORYCHAT_TH.md)



## บริบทก่อนquality-firstข้อ1–2 v1



## แผน quality-first v1 — พิสูจน์คุณภาพก่อนระบบอัตโนมัติเต็มรูปแบบ



2 พฤศจิกายน2026 ทบทวน10ประเด็นและจัดลำดับQ0–Q6→A1–A2 แยกคุณภาพแล็บ/เป้าหมายจริง เสนอเตรียมBที่ตามรอยฟีเจอร์ได้โดยคงRF36เดิม ยังไม่เลือกdataset/featureprofile ไม่ฝึก/ตั้งcut/เปิดcaptureหรือservice ขั้นถัดไปT01–T03กำหนดscopeและตรวจความพร้อมข้อมูล protocolฝึกยังNOT_READY รักษาparent1938files/app39files/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/active null ไม่มีโมเดล55หรือproductionqualification



[แผนหลัก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_first_plan_2026-11-02_v1/PLAN_TH.md) · [ผลทบทวน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_first_plan_2026-11-02_v1/REVIEW_TH.md) · [ลำดับงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_first_plan_2026-11-02_v1/ROADMAP_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_first_plan_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/quality_first_plan_2026-11-02_v1/HISTORYCHAT_TH.md)



## บริบทก่อนแผน quality-first v1



## ค้นหลักฐาน extractor v1 — พบคำยืนยันผู้สร้าง แต่ original N-BaIoT provenance ยังไม่ครบ



2 พฤศจิกายน2026 ตรวจ40เอกสารmetadata/textจากprimarysources/ประวัติKitsune19commits/KitNET11trees/AfterImage1commit และRAR32ไฟล์160CSVentries พบownerยืนยันตัดredundantfeaturesและแก้radius/อัปเกรดcovariance พบKitsune516ประกาศpairedcaptureแต่คนละชุดกับN-BaIoT442 ไม่มีrowmappingหรือexpected115ของRF36 จึงคงpacketNOT_EVALUABLE ไม่downloaddataset/PCAP/executecode/train/newCAL/dataset/reference/webเปลี่ยน เก็บprotected1812files/app39/archive5shared docsและreviewrejectionDriveครบ รุ่นฝึก53/fullFIT44/diagnosticโมเดล54/reference10/active nullเดิม ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_evidence_search_2026-11-02_v1/EVIDENCE_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_evidence_search_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_evidence_search_2026-11-02_v1/HISTORYCHAT_TH.md) · [รายการที่ยังขาด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_evidence_search_2026-11-02_v1/MISSING_EVIDENCE_CHECKLIST_TH.md)



## บริบทก่อนค้นหลักฐาน extractor v1



## ขั้นที่ 3 extractor lab v1 — ทดลอง offline แล้ว แต่ packet→RF36 ยัง NOT_EVALUABLE



2 พฤศจิกายน 2026 ใช้8syntheticPCAP/20records metadataตรงTShark ผ่าน16softwaretests/20negativecontrols ทดลอง2pinnedPythoncandidatesรวม60vectors100ค่า/1320declaredscalarchecks ยืนยันvariance/std-label, radiusต่างrevisionและhostportkeycollision ไม่ได้พิสูจน์expected115หรือgeneratorของtrainingCSV ยังไม่มีpairedหลักฐานจริง จึงไม่เปิดpacket→RF36 ไม่จับtraffic/ฝึก/newCAL/ปรับpreprocessing/dataset/reference/เว็บเดิม รักษาprotected1702files/app39files/archive5shared docs รุ่นฝึก53/fullFIT44/diagnosticโมเดล54/reference10/RF36offline/active nullเดิม ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_candidate_lab_2026-11-02_v1/EXPERIMENT_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_candidate_lab_2026-11-02_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_candidate_lab_2026-11-02_v1/HISTORYCHAT_TH.md) · [ทางเลือกต่อ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_candidate_lab_2026-11-02_v1/NEXT_DECISION_TH.md)



## บริบทก่อน extractor lab ขั้นที่ 3 v1



## ขั้นที่ 2 sensor จำลอง v1 — ส่งฟีเจอร์ต่อเนื่องและตรวจแล้ว



31 ตุลาคม 2026 เพิ่มบริการ/หน้า sensor จำลอง localhost8017 แยกจากเว็บขั้น1 เลือกbundleเอง ตรึงsession+producer/fixture มีspool/queue/retry/pause/resume/stop/history แยกrawalertsกับsyntheticcases30วินาที ผ่าน42software tests และRF36จริง144integration+40browser syntheticrows/12QAchecks ไม่ใช่qualityบนIoTจริง เก็บprotected1216files/app26files/archive5shared docs รุ่นฝึก53/fullFIT44/diagnostic54/reference10/active nullเดิม ไม่ฝึก/newCAL/dataset/referenceเปลี่ยน ไม่มีpacket captureหรือโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/sensor_simulation_2026-10-31_v1/IMPLEMENTATION_REPORT_TH.md) · [วิธีใช้](D:/ProjectFinal4Y/docs/RF36_SENSOR_SIMULATION_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/sensor_simulation_2026-10-31_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/sensor_simulation_2026-10-31_v1/HISTORYCHAT_TH.md)



## บริบทก่อน sensor จำลองขั้นที่ 2 v1



## RF36 Web ขั้นที่ 1 v1 — เชื่อมเว็บกับโมเดล offline และตรวจแล้ว



31 ตุลาคม 2026 เพิ่มหน้า/API RF36 แยกจาก legacy ใน D:/ProjectFinal4Y เลือก bundle ชัดเจน ตรึง session รับ JSON/CSV 115 features มี durable queue/ประวัติ/ดาวน์โหลด ผ่าน 18 software tests; actual API 56 synthetic rows และ browser อีก 8 rows/12 QA checks ผลตรง RF36 เดิมทั้งหมดในชุดตรวจ ไม่มี sensor/live shadow หรือ production qualification รักษา protected parent 996 files/legacy source 13 files และ archive shared docs ก่อนแก้ รุ่นฝึก 53/full FIT 44/วินิจฉัย 54/reference 10/RF36 offline/active null เดิม ไม่ฝึกหรือเปลี่ยน CAL/dataset/reference ไม่มีโมเดล 55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/web_rf36_step1_2026-10-31_v1/IMPLEMENTATION_REPORT_TH.md) · [วิธีใช้](D:/ProjectFinal4Y/docs/RF36_WORKSPACE_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/web_rf36_step1_2026-10-31_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/web_rf36_step1_2026-10-31_v1/HISTORYCHAT_TH.md)



## บริบทก่อนเว็บ RF36 ขั้นที่ 1 v1



## แผนตรวจ IoT อัตโนมัติ v1 — ออกแบบแล้ว ยังไม่เริ่มเก็บtraffic



31ตุลาคม2026 ผู้ใช้ยืนยันยังไม่มีIoTในLAN จึงวางsimulation-firstบนPCก่อนโดยไม่ต้องซื้อhardware พร้อมแผนsensor/observationpoint→statefulfeatures→durableingest→pinnedworker→cases/web แยกAยืนยันRF36extractorกับBprotocolfeature/modelใหม่ที่ยังไม่รัน ใช้acceptanceเดิมและphaseP0–P5 พร้อมworksheet คงRF36offline/reference10/รุ่นฝึก53/fullFIT44/diagnostic54/active null ไม่capture/train/deploy



[แผนหลัก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/iot_automatic_monitoring_plan_2026-10-31_v1/AUTOMATIC_IOT_MONITORING_PLAN_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/iot_automatic_monitoring_plan_2026-10-31_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/iot_automatic_monitoring_plan_2026-10-31_v1/HISTORYCHAT_TH.md)



## บริบทก่อนแผน IoT automatic monitoring v1



## Extractor/golden readiness v1 — สำรวจและตัวตรวจเสร็จ แต่real goldenยัง NOT_EVALUABLE



30ตุลาคม2026 ใช้ไฟล์workspaceตามผู้ใช้ ต่อprovenance4snapshotsและmapping115ช่อง พบH15ที่ขาดอยู่ในmaskedแต่active85ยังต้องพิสูจน์semantics/order/radiusformula ไม่พบpairedPCAPในขอบเขตค้น ผ่าน26syntheticcomparator tests/4CLIcontrols โดยtemplateจริงไม่ถูกนับผ่าน ไม่รันextractor/modelหรือเปลี่ยนpreprocessing คงofflinefeaturepath/reference10/รุ่นฝึก53/fullFIT44/diagnostic54เดิม รักษา868protected/เว็บ7files ไม่มีโมเดล55



[รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_golden_readiness_2026-10-30_v1/EXTRACTOR_READINESS_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_golden_readiness_2026-10-30_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/extractor_golden_readiness_2026-10-30_v1/HISTORYCHAT_TH.md)



## บริบทก่อน extractor/golden readiness v1

+

## RF36 offline adapter v1เสร็จ — persistent session pin พร้อมทดสอบoffline



30ตุลาคม2026 สร้างclient/isolatedworker/CLI/SQLitesessionpin model-cut-schema-runtime-code immutable ผ่าน31unitก่อนmodels และintegration3RFbundles/scalar24แถว adapterfresh64syntheticrows/8negativecases/7CLIcommands Pythonเว็บเรียกworkerRFแยกได้จริง เก็บprotected700files/legacyเว็บ7filesและarchive5shared docs ไม่ฝึก/newcut/activate/เปิดshadow รุ่นฝึก53/fullFIT44 diagnostic54 reference10เดิม ไม่มีโมเดล55



[ผลพัฒนา](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_offline_adapter_2026-10-30_v1/IMPLEMENTATION_REPORT_TH.md) · [วิธีใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_offline_adapter_2026-10-30_v1/USAGE_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_offline_adapter_2026-10-30_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/rf36_offline_adapter_2026-10-30_v1/HISTORYCHAT_TH.md)



## บริบทก่อน RF36 offline adapter v1

+

## ข้อ2ตรวจความพร้อมก่อนshadow v1เสร็จ — ระบบรวมยัง NOT_READY



30ตุลาคม2026 RF36ทั้ง3bundlesจับคู่model/cut/schema/runtimeถูกต้อง ผ่าน28syntheticrouting+14contracttests และ24syntheticrows แต่เว็บD:/ProjectFinal4Yยังใช้DAE/IF/PCA+scaler/strict>และenvironmentต่าง ต้องRFadapterแยก/extractornumericgolden/targethosttests/exactbundleก่อนshadow ตรวจprotected543filesกับเว็บ7filesคงเดิม ไม่ฝึก/newcut/activate/referenceเปลี่ยน รุ่นฝึก53/fullFIT44 diagnostic54 ไม่มีโมเดล55



[ผลตรวจความพร้อม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/pre_shadow_readiness_2026-10-30_v1/READINESS_REPORT_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/pre_shadow_readiness_2026-10-30_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/pre_shadow_readiness_2026-10-30_v1/HISTORYCHAT_TH.md)



## บริบทก่อนตรวจความพร้อมก่อนshadow v1

+

## เกณฑ์ระบบแจ้งเตือน v1 หลังรุ่น54 — ข้อ1เสร็จเป็นเอกสาร



30ตุลาคม2026 ผู้ใช้เลือกสมมติฐาน10case/dayทั้งระบบ เสนอfalse cases≤5/dayและepisode Recallรวม≥99%/criticalFN0 พร้อมgateเวลา/coverage/labels/support แยกจากเกณฑ์วิจัยเดิม ข้อมูลขาดไม่ถือว่าผ่าน ไม่มีโมเดลใหม่หรือproduction qualification รุ่นฝึกล่าสุด53/fullFIT44 วินิจฉัย54 reference10/WebApp36เดิม



[เกณฑ์แจ้งเตือน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/alert_acceptance_2026-10-30_v1/ALERT_ACCEPTANCE_TH.md) · [SummarySimple](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/alert_acceptance_2026-10-30_v1/SUMMARY_SIMPLE_TH.md) · [Historychat](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/alert_acceptance_2026-10-30_v1/HISTORYCHAT_TH.md)



## บริบทก่อนเกณฑ์แจ้งเตือน v1

+

## รุ่น54 แก้coverage diagnosticแล้ว — modelpreprocessingเดิม



30ตุลาคม2026 ใช้INNERnormalmidranks0–1ทั้งrow/groupmaps ระยะสูงสุด0.331970 FP16/25เกินownp95เทียบTN130/2964และFPflagsrow/groupตรงกัน ผ่าน37tests/2.65ล้านrankchecks/232minimaprobes ไม่ฝึก/predict/newcutหรือเลือกสูตรใหม่ ฟีเจอร์โมเดล/weights/reference10/WebApp36คงเดิม เก็บaudit001/edition1และaudit002ครบ รุ่นฝึกล่าสุด53 วินิจฉัย54



[รายงาน54](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_rank_v54/COVERAGE_REPORT_TH.md) · [SummarySimple54](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_rank_v54/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน54



## รุ่น53 ข้อ3 benign×10เสร็จ — ไม่ผ่านcandidate



30ตุลาคม2026 FP25→30 FN11→6 meanFPR0.8442%→1.0235% ฝึก3innerdepth6modelsใหม่ ผ่าน16tests/independentaudits ไม่เปิดofficialCAL-EVAL/outer4 ไม่fullrefitหรือpromote รุ่นฝึกล่าสุด53/fullFIT44 วินิจฉัย52 reference10/WebApp36เดิม



[รายงาน53](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_benign_mass_v53/EXPERIMENT_REPORT_TH.md) · [SummarySimple53](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_benign_mass_v53/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน53



## รุ่น52 ข้อ2 FITauditเสร็จ — INNERattackmass/benign≈14.24–14.35



30ตุลาคม2026 ผ่าน27tests/57knowncases/12massproducts/normal15594แถว พบfullFIT10:1→INNER14.24–14.35:1และnear-zeroIQRจำกัดcoveragegeometry ไม่มีtraining/weightchange/officialCAL-EVAL/outer4 ต่อข้อ3โปรแกรม53benign×10จากclassmassเดิมก่อนfit reference10/WebApp36เดิม



[รายงาน52](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_normal_audit_v52/DIAGNOSTIC_REPORT_TH.md) · [SummarySimple52](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/fit_normal_audit_v52/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน52



## รุ่น51 ข้อ1 CALreplayเสร็จ — source-maxไม่ผ่านRecall



30ตุลาคม2026 FP25→5 แต่FN11→30 class/macroRecallตก จึงปิดcandidatepolicy ไม่เปลี่ยนofficialcuts ผ่าน30tests/10audits ใช้6cacheddepth6scores ไม่มีtraining/features/officialCAL-EVAL/outer4 ต่อข้อ2FITaudit52 รุ่นฝึกล่าสุด49/fullFIT44 reference10/WebApp36เดิม



[รายงาน51](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_proxy_cal_v51/EXPERIMENT_REPORT_TH.md) · [SummarySimple51](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_proxy_cal_v51/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน51



## รุ่น50 วินิจฉัยFPจากคะแนน49เสร็จ — ยังไม่กำหนดสูตรใหม่



30ตุลาคม2026 FP6→3ร่วม23/ใหม่19/แก้2; FPใหม่19closedbenignทั้งหมด,28/42FPdepth3ห่างcut>0.1 พบCALpooledbudgetกับsourceguardต่างเป้าหมาย,SimpleHome01tailshiftและEnnio00แถวซ้ำ5แถว กลุ่มFPunion44fold-rowsเป็น28rawrows/23groups block255ไม่ใช่เวลา ผ่าน30tests/153auditsจาก12cachedscores ไม่มีfit/predict/newcut/features/models/officialCAL-EVAL/outer4 รุ่นฝึกล่าสุด49/fullFIT44 วินิจฉัย50 reference10/WebApp36เดิม



[รายงาน50](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_proxy_fp_v50/DIAGNOSTIC_REPORT_TH.md) · [SummarySimple50](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_proxy_fp_v50/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน50 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น49 source-only pilot depth3/6 เสร็จ — หยุดdepth3



30ตุลาคม2026 depth3ไม่ผ่านเกณฑ์sourceproxyครบ หยุดcandidateนี้และคงdepth6เป็นฐานเดิม mean source FPR3/6=1.4210%/0.8442% ตรวจ6models/6proxycuts/6MODEL_DEVbundlesอิสระครบ ไม่เปิดofficialCAL/EVAL/outer4 ไม่fullrefitหรือpromote รุ่นฝึกpilotล่าสุด49/fullFITล่าสุด44 วินิจฉัย45 reference10/WebApp36เดิม



[รายงาน49](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v49/EXPERIMENT_REPORT_TH.md) · [SummarySimple49](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v49/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน49 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น48โปรแกรมdepth3/6ผ่าน75tests — ยังไม่ฝึกจริง



30ตุลาคม2026 พัฒนาsource-onlypilotrunner/roleSHAweights/nativeXGB/mixedmetrics/6cutproof/globalguardsครบ ผ่าน75synthetic testsและindependentaudits รวม3foldpipelineและnative300roundsทั้งdepth3/6 ไม่มีrealfeature/realarray/CAL/EVAL/outer4access ไม่เลือกdepth Templateยังrealtrainingfalse ขั้นถัดไปexecutionlock49และpilotเมื่อมีคำสั่งฝึก รุ่นฝึกโครงการล่าสุด44 วินิจฉัย45 reference10/WebApp36เดิม



[รายงาน48](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v48/READINESS_REPORT_TH.md) · [SummarySimple48](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v48/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน48 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น47เตรียมgroupstratificationผ่าน3/3 — ยังไม่ฝึก



29ตุลาคม2026 TCP/UDPdev20groups/classครบ คงrows/labels/weights44และnormalroles46เดิม เก็บmixedattackwholegroup/anchors53028,578924 ผ่าน17testsและindependentaudit515594rows/trace/weights ไม่แก้46failed ไม่เปิดfeatures/CAL/EVALscoresหรือเลือกdepth ขั้นต่อไปrunnerpilotdepth3/6ที่รองรับmixedlabelsและfrozenweights รุ่นฝึกล่าสุด44 วินิจฉัย45 งานเตรียม47 reference10/WebApp36เดิม



[รายงาน47](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_group_stratified_v47/READINESS_REPORT_TH.md) · [SummarySimple47](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_group_stratified_v47/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน47 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น46เตรียมFITdepthproxyเสร็จ — readinessไม่ผ่าน ยังไม่ฝึก



29ตุลาคม2026 ผ่าน19testsและindependentmetadataaudit515594rows แต่MODEL_DEV TCP17/UDP16groupsต่ำกว่า20 และ3mixedTCP/UDPgroupsเดิมทุกfold ไม่มีbenignปะปน คงผลinfeasible0/3 ไม่reroll/drop/relabelหรือปรับmask ขั้นถัดไปออกแบบgroup-awarestratification/mixedgroupcontractจากFITmetadataก่อนpilot รุ่นฝึกล่าสุด44 วินิจฉัยล่าสุด45 งานเตรียม46 reference10/WebApp36เดิม



[รายงาน46](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v46/READINESS_REPORT_TH.md) · [SummarySimple46](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_depth_proxy_v46/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน46 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น45วินิจฉัยXGB CAL→heldเสร็จ — ไม่เปลี่ยนโมเดล/cut



29ตุลาคม2026 cut6/120constraintsตรง44 XGB CAL→heldFPR: Eco0.3271→0.6585%,Ennio0.3605→1.7605%,Simple0.3793→2.2264%;FP483มี4ใกล้cut≤0.01 ไม่มีFPเกินCALmax แต่หางคะแนนheldหนา/รูปแบบซ้ำและclosedheadผิดยังอยู่ PairedRFmatched→XGB FPshared281/new202/resolved53;FNshared4/new0/recovered16 ผ่าน26testsและaudits30scores/372profiles/556cases รุ่นฝึกล่าสุด44 วินิจฉัยล่าสุด45 reference10/WebApp36เดิม ยังไม่ฝึกสูตรใหม่



[รายงาน45](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_cal_transfer_v45/DIAGNOSTIC_REPORT_TH.md) · [SummarySimple45](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/xgb_cal_transfer_v45/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน45 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น44ฝึก/ประเมิน/ตรวจรับเสร็จ: ไม่ผ่านเกณฑ์ครบทั้ง4การเทียบ ไม่promote



29ตุลาคม2026 ข้อ1รุ่น43เสร็จ ข้อ2ทดลองRFfixed/XGB6models/6CALcuts/4comparisonsเสร็จ XGB FP483/FN4, RFfixed FP334/FN20, รุ่น36 FP337/FN20 ทุกค่าบนdevelopmentEVAL3เครื่องเดียวกัน ผ่านP0/P1/P3tests10/24/10 และauditครบ ไม่เปลี่ยนreference10/WebApp36 ไม่เปิดouter4 รุ่นฝึกล่าสุด44 งานวินิจฉัยเฉพาะล่าสุด43 งานประเมินล่าสุด44



[รายงาน44](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_xgb_v44/EXPERIMENT_REPORT_TH.md) · [SummarySimple44](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_xgb_v44/SUMMARY_SIMPLE_TH.md)



## บริบทก่อน44 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น43 — ข้อ1ตรวจ paired errors36→42 เสร็จแล้ว



29ตุลาคม2026: FPคง324/ใหม่155/แก้13; FNคง14/ใหม่1/กลับตรวจ6 ตรวจ6cachedscores/326999แถวและ20testsผ่าน ไม่ฝึกหรือปรับcut คงรุ่นฝึกล่าสุด42/reference10/WebApp36เดิม ขั้นถัดไปข้อ2ตรวจFIT36metadataและเตรียมRF/XGBoost รุ่น44



[รายงาน43](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/paired_errors_v43/DIAGNOSTIC_REPORT_TH.md) · [SummarySimple43](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/paired_errors_v43/SUMMARY_SIMPLE_TH.md)



## บริบทก่อนรุ่น43 — เก็บฉบับเดิมไว้ด้านล่าง



## รุ่น42ฝึกและประเมินเสร็จ — ไม่ผ่านทั้ง3การเทียบ ไม่promote



29ตุลาคม2026: ฝึกRF11ใหม่3foldจากP2FITเดิม ตรึง12CALscoresและ3CALcutsก่อนEVAL3bundles ตรวจรับprogram/model/calibration/metrics/guards/bootstrapครบ ผล42 FP479/FN15 เทียบ36 337/20 และ37 513/12 Ennio FPR1.8775%/worstblock3.1829%; SimpleHome FPR2.0377%/worstblock4.8428%เกินเกณฑ์1.2%/2% พร้อมclassRecallguardsตก primaryEcobeeUDP27→26/27 และpracticalSimpleHomeTCP23→22/23 จึงไม่ผ่านprimary/anchor/practical คงreference10 ไม่ขยายseeds/foldsหรือเปิดouter4 รุ่นฝึกล่าสุด42และงานประเมินล่าสุด42 ชุดWebAppRF36เดิมไม่เปลี่ยน



[รายงาน42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/revisions/P3_P5_001/EXPERIMENT_REPORT_TH.md) · [SummarySimple42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/SUMMARY_SIMPLE_TH.md)



## บริบทก่อนฝึก42 — เก็บข้อมูลเดิมไว้ด้านล่าง





## รุ่น42ขั้นP2 — เลือกและตรึง FITจริงครบแล้ว ยังไม่ฝึก



29ตุลาคม2026: P2ผ่านloader/auditor syntheticเพิ่ม12กรณี ตรวจSHA282inputfiles เลือก5sourcepools/6quota casesและตรึง3FITsamples155198/205198/155198แถว แต่ละfoldมีbenign5198 คงattackslots/targetvectorเดิม ไม่มีhelddeviceในFIT Rebuildgeometry/fullrankingตรง37ทั้ง5source ผูก11inputunitsแล้ว CAL/EVALfeature rowsที่ตีความ0 พร้อมเตรียมP3ฝึกในstageแยก ยังไม่มีโมเดล42 รุ่นฝึกล่าสุด37/งานวินิจฉัยเสร็จล่าสุด41/reference10เดิม



[รายงานP2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/revisions/P2_selection_001/READINESS_REPORT_TH.md) · [SummarySimple42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/SUMMARY_SIMPLE_TH.md)



## บริบทก่อนP2 — เก็บข้อความเดิมด้านล่าง





## รุ่น42ขั้นP1 — พัฒนาโปรแกรมและทดสอบสังเคราะห์ผ่านแล้ว



29ตุลาคม2026: selector/ตัวตรวจอิสระและcontracthelpersผ่านT01–T42ครบ42กรณี failures0/errors0/skipped0 ตรึงsource/tests/runtimeก่อนrealFIT ใช้source-only CALและสูตร20/80เดิม อัปเดตHistorychat/HistoryและSummarySimple42พร้อมเก็บฉบับก่อน ไม่เปิดnumericalFIT/CAL/EVALจริง ไม่ฝึก/ทำนาย/ตั้งcutจริง/เปิดouter4 รุ่นฝึกล่าสุด37 งานวินิจฉัยเสร็จล่าสุด41 reference10เดิม การผ่านtestsไม่ใช่ผลว่าคุณภาพโมเดลดีขึ้น



[รายงานตรวจโปรแกรม42 P1](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/revisions/P1_implementation_001/READINESS_REPORT_TH.md) · [SummarySimple42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/SUMMARY_SIMPLE_TH.md)



## บริบทก่อนP1 — เก็บข้อมูลเดิมด้านล่าง





## งานเตรียมล่าสุด — รุ่น42



อัปเดต29ตุลาคม2026 — **เตรียมprotocol42 density + coverageแล้ว ยังไม่เลือกแถวจริงหรือฝึก**: ใช้source-only CALตามข้อ1 กำหนดcoverageanchors259/260จากโควตา1299/1300และfrequencyallocation1040แถว คงbenign5198/attackslots/RF/guardsเดิม Candidateเดียว สัดส่วน20/80เป็นสมมติฐาน ไม่ใช่ผลว่าดีกว่าเดิม มีแผนsynthetictests42กรณีที่ยังpendingทั้งหมด P1implementationยังไม่เริ่ม รุ่นฝึกล่าสุด37 งานวินิจฉัยเสร็จล่าสุด41 reference10เดิม



[Protocol42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_DENSITY_COVERAGE_V42_PROTOCOL_TH.md) · [SummarySimple42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/SUMMARY_SIMPLE_TH.md) · [Historychat42](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_density_coverage_v42/HISTORYCHAT_TH.md)



## บริบทก่อนเตรียม42 — เก็บข้อความเดิมไว้ด้านล่าง





จัดทำครั้งแรกวันที่ 26 ตุลาคม 2026 · อัปเดตสรุปทั้งแชทวันที่ **29 ตุลาคม 2026 ครอบคลุมถึงรุ่น41ข้อ2ตรวจCALและauditเสร็จ ไม่มีcandidateใหม่ (รุ่นฝึกล่าสุด37)** โดยตรวจเทียบกับรายงานที่บันทึกในโครงการ



โครงการ: `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE`



## อ่านภาพรวมก่อน



**อัปเดต41ข้อ2เสร็จ:** ข้อ2เสร็จแล้ว: พัฒนาโปรแกรม ผ่าน28synthetic testsก่อนfreeze และรัน CAL-only พร้อมauditอิสระครบ รุ่นวินิจฉัยล่าสุด41 รุ่นฝึกล่าสุด37 และ reference10เดิม ไม่มีcandidateใหม่ ส่วนเพิ่มพบกลุ่มinputซ้ำกับCALอีก3sourcesใน5จาก12source-fold settings (10จาก24กรณีเมื่อแยกสองโมเดล) มีเพียง4–8แถว/1–3กลุ่มในกรณีที่ไม่ว่าง อีก7settingsไม่มี sharedgroup ทุกsharedstratumมีsupportต่ำกว่า1000 เก็บemptyเป็นnull ไม่แทนด้วยอัตราศูนย์ กรณีเดิมที่ไม่ผ่าน (V37/inner_00/กันSimpleHomeออกจากCAL) ที่diagnostic cut=0.3666710635120975: FP217/7703แถว, FPR2.8171%, worstblock3.3095% แยกเป็น source-specific FP215/7699แถว (2.7926%; 184/7098patterns) และ shared FP2/4แถว (1/2patterns; low support) FP215จาก217แถวหรือ99.08%อยู่ในsource-specific แต่แถวส่วนนี้ก็มี99.948%ของข้อมูลกรณีนั้นอยู่แล้ว จึงเป็นคำอธิบายองค์ประกอบ ไม่พิสูจน์ว่ากลุ่มเฉพาะsourceมีความเสี่ยงสูงกว่า/เป็นสาเหตุของFP หรือการลบกลุ่มซ้ำจะช่วยได้ sharedมีข้อมูลน้อยเกินไปสำหรับข้อสรุปเปรียบเทียบความเสี่ยง [รายงานรุ่น41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/revisions/analysis_001/DIAGNOSTIC_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/analysis_001/independent_audit.json) · [protocolเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [ผล38ที่นำมาใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)



**อัปเดต41ข้อ1 — เตรียมเท่านั้น:** ข้อ1เสร็จแล้ว: เตรียมและตรึง protocol41 สำหรับตรวจรับการถ่ายโอน CAL ระหว่าง source ยังไม่รันข้อ2 รุ่นฝึกล่าสุด37 ผลวินิจฉัย/ประเมินที่เสร็จล่าสุด40 และ reference10เดิม พบว่าการกันCALsourceออกทีละเครื่องทำครบ24กรณีในรุ่น38แล้ว จึงแก้ข้อเสนอเดิมให้ตรวจรับและใช้ผลเก่า ไม่รันซ้ำอ้างเป็นผลใหม่ ส่วนเพิ่มที่กำหนดไว้คือแยกกลุ่ม input ของsourceที่กันออกว่าซ้ำกับ CAL3sourcesที่เหลือหรือไม่ โดยใช้ diagnostic cutsเดิม ไม่ตั้งcutแยกกลุ่ม [protocol41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [แผนที่ตรึง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/protocol_plan.json) · [ขอบเขตที่แก้จากข้อเสนอเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/scope_review.json) · [ผล38เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)



**อัปเดต29ตุลาคม2026 — candidate40 EVAL:** ประเมิน candidate40 ด้วยจุดตัด CAL ที่ตรึงแล้วครบ3fold และตรวจอิสระเสร็จ: ไม่ผ่าน primary/anchor/practical ทั้งสาม จึงไม่ผ่านเกณฑ์ไปตรวจหลาย seeds/folds และไม่ promote รุ่นฝึกล่าสุดยัง37 รุ่นอ้างอิง10เดิม บน EVAL เดิม FP ลดจาก513เป็น479แถว (ลด34 หรือ6.63%) และ FN คง12แถว เทียบโมเดล37ที่ใช้ official cut เดิม ทั้ง34แถวที่เปลี่ยนเป็น benign เดิม ไม่มี TP สูญเสียเพิ่ม closed-head F1 คงเดิมทุกfold แต่ไม่ได้หมายความว่า Recall ผ่านทุก control Ennio FPR=1.7411% และ SimpleHome1003=2.2893% เกินเพดาน1.2%; normalblock ที่เกิน2% คือ Ennio blocks1/3/4 และ SimpleHome blocks2/3 (นับblockจาก0) Mean-device FPR=1.5253% ยังสูงกว่า primary36=1.0089% และ anchor=0.6680%; ต่ำกว่า practical30=3.7630% เพียงคู่เดียว [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_EVAL_001/EVAL_REPORT_TH.md)



**บริบทก่อนประเมินEVAL — CAL40ขั้นBข้อ2:** รุ่น40ขั้นBข้อ2คำนวณcandidateCALcutsและauditเสร็จแล้ว ใช้12cachedsourceCALbundlesของโมเดล37เดิม ตรึง3foldcuts/60robustblockcutsก่อนEVAL ตรวจnominal60blocksและ3,219,820globalgroupstress/blockconstraintsผ่าน binaryminimum-feasibilityทวนกับindependentdescendingrankทุกblock โดยไม่ปรับprotocol/controls/guards cut37เดิม→candidateตามfoldกันเครื่อง: Ecobee 0.496667→0.510000; Ennio 0.420000→0.426667; SimpleHome1003 0.420000→0.436675 ตัวเลขในเอกสารปัดเพื่ออ่าน ค่าจริงใช้float64ในcandidate_CAL_cutoffs.jsonทุกบิต ทั้ง3foldcutเปลี่ยนจึงไม่ใช่degeneratecase แต่ยังไม่มีcandidateEVALmetricsหรือFPR/Recall/F1qualification ไม่มีfit/predict/drawใหม่ คงโมเดล37/reference10/dataset/AE/selector/officialcuts/outer4เดิม ไม่promote [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md)



**บริบทตรวจรับโปรแกรม40ขั้นBก่อนคำนวณCAL:** รุ่น40ขั้นBข้อ1พัฒนาและตรวจรับโปรแกรมเสร็จแล้ว ผ่าน33deterministictests ตรวจbinaryfeasibilityเทียบexpandedrowsและindependentdescendingrank ครอบคลุมglobalgroupsซ้ำข้ามsource/block/หลายแถว/nominal+ทุกgroupstress/nextafter/ties/budget/support999–1000/degenerate/ปฏิเสธEVALและการเขียนทับ พร้อมทำข้อ2เฉพาะคำนวณ3candidatefoldcuts/60robustblockcutsจากCALเดิมและaudit/freezeก่อนEVAL แต่ยังไม่เริ่มข้อ2 รุ่นฝึกล่าสุด37 reference10และdataset/AE/selector/โมเดล/officialcutsเดิม ไม่สุ่ม/fit/predictใหม่ การผ่านตรวจโปรแกรมไม่ใช่candidateผ่านFPR/Recall/F1หรือproduction [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_implementation_001/READINESS_REPORT_TH.md)



**บริบทรุ่น40ขั้นAก่อนพัฒนาโปรแกรมB:** รุ่น40ข้อ1–2เสร็จแล้ว: ขั้นAแยกsupport/tail/bindingจาก24cachedCALscoresและ15,000draws/600,000blockrecords39เดิม ไม่มีการสุ่มเพิ่ม/fit/predict/หาcandidatecutหรือใช้EVALเลือกวิธี supportinvalidเดิม0/2122/2151เกิดจากsourceEcobeeCALในสองfoldหลัง ไม่ใช่heldEVAL cut37within-exact-binding-setvariance40.77%/91.52%/39.18%และbetween59.23%/8.48%/60.82%ตามfoldกันEcobee/Ennio/SimpleHome เป็นvarianceidentityตามpartition ไม่ใช่สัดส่วนสาเหตุเชิงcausal รุ่นฝึกล่าสุดยัง37 งานวินิจฉัยล่าสุด40ขั้นA reference10เดิม คงdataset/AE/selector/โมเดล/officialcuts/outer4 ไม่คำนวณcandidateEVALmetrics ไม่promote [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md)



**อัปเดตรุ่น39:** ตรวจCAL-only global-input-group bootstrap รุ่น39เสร็จและauditผ่านแล้ว ใช้24cachedCALscoresของรุ่น36/37 สุ่ม5,000attempts/fold รวม15,000pairedattempts ตรึงdrawsครบก่อนderivedcuts validของfoldกันEcobee/Ennio/SimpleHome1003=5000/2878/2849จาก5,000ต่อfold ธงsupportunstable=ไม่มี/มี/มี เก็บinvalidทุกรอบ ไม่สุ่มทดแทนหรือผ่อนขั้นต่ำ1,000แถว/20blocks รุ่นฝึกล่าสุดยังเป็น37 งานวินิจฉัยที่เสร็จล่าสุดเป็น39 referenceยังเป็น10 ไม่ฝึกหรือpredictใหม่ ไม่เปลี่ยนselector/dataset/AE/โมเดล/officialcuts ไม่ใช้EVALเลือกcutหรือpolicy ไม่เปิดouter4validation/test ไม่promote และไม่คำนวณFP/FN/Recall/F1ใหม่จากderivedcuts [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/SUMMARY_SIMPLE_TH.md)



**อัปเดตรุ่น38:** ตรวจCAL→held transferรุ่น38เสร็จแล้ว โดยใช้คะแนนรุ่น36/37เดิม30ชุด ไม่ฝึกหรือเลือกจุดตัดใหม่ สูตรจุดตัด/nextafter/กฎคะแนน>=cutถูกต้อง แต่CALต้นทางถ่ายโอนไปheldได้ไม่ดี โดยเฉพาะEnnioและSimpleHome คงreferenceรุ่น10และcoverageรุ่น24ตามเดิม รุ่นฝึกล่าสุดยังเป็น37 ไม่promoteรุ่น37หรือcounterfactualcutเดิม ไม่เปลี่ยนdataset/AE/sampler/outer4validation-test [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md)



**อัปเดตรุ่น37:** รุ่น37เลือกbenignFITด้วยsource-only85featuremidrank+farthest-first คง5198benign/โควตา1299–1300ต่อsourceและattacksource2ทุกslot ผลinnerEVAL3เครื่อง FP/FN: รุ่น30/CAL2=1142/17, A/source2CAL4=252/53, B36=337/20, C34=332/27, D37=513/12. FITmaxradiusลด63.7–85.1%ทุกsource/quotaและq95ลด แต่meanแย่ลง4/6ชุด ไม่เท่ากับคุณภาพโมเดลดีขึ้นทุกด้าน ไม่ผ่านprimary/anchor/practicalครบ จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds อ่าน [ผลรุ่น37](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md)



**อัปเดตรุ่น36:** ผลinnerEVAL3เครื่องเดิม FP/FN: รุ่น30/CAL2=1142/17, A(source2/CAL4)=252/53, B(benign4+attack2/CAL4)=337/20, C(source4เต็ม/CAL4)=332/27. Bคงattackslots source2เดิมทุกแถว เปลี่ยนเฉพาะbenign5198เป็นsource4จากV33 ไม่เลือกแถวจากEnnio226FP ไม่เปลี่ยนจำนวนclass/targetvector/85features/RFparams Bยังไม่ผ่านเกณฑ์ครบทั้งprimary/practical จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds อ่าน [ผลรุ่น36](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md)



**อัปเดตรุ่น35:** วินิจฉัยEnnio226FP/69patternsและโจมตีหลุดใหม่13แถว กลับตรวจได้3(สุทธิFN+10)แล้ว ไม่มีfit/cutใหม่ อ่าน [สรุปวินิจฉัย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/SUMMARY_SIMPLE_TH.md) ข้อเสนอนี้ดำเนินการแล้วในรุ่น36



**อัปเดตรุ่น34:** ฝึกRF11source4ใหม่3โมเดลและตรวจซ้ำเสร็จแล้ว ผลบนinnerEVAL3เครื่องเดิม FP/FN: RF11รุ่น30/CAL2=1142/17, source2/CAL4=252/53, source4/CAL4=332/27 ค่าเฉลี่ยdeviceFPR 3.763%→0.668%→0.982%ตามลำดับ ไม่เทียบยอดกับDanmini/Samsung442/16คนละcohort ยังไม่ผ่านprimary/practical คงรุ่นอ้างอิงเดิม อ่าน [ผลรุ่น34](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/SUMMARY_SIMPLE_TH.md)



เราเริ่มจากแผน **Random Forest (RF) + Autoencoder (AE)** สำหรับตรวจจับการโจมตี IoT ต่อมาจึงเพิ่ม RF แบบ11คลาส ตรวจเรื่องข้อมูลซ้ำและความละเอียดตัวเลข ปรับวิธีเลือกจุดตัดหลายอุปกรณ์ เพิ่มวิธีตรวจความเสถียร และทดลองปรับ RF หลายแบบ



การเปลี่ยนในช่วงแรกที่เก็บไว้เป็นฐานวิจัยคือ **ปิดอิทธิพลกลุ่ม features MI_dir/H ภายใน pipeline ของ RF11** โดยยังรับ115คอลัมน์เดิม ต่อมาทดลอง coverage, ปริมาณข้อมูล, CAL หลายอุปกรณ์, วิธีให้คะแนน และ binary detector เพิ่มเติม แต่ยังไม่มี candidate ที่ผ่านเกณฑ์ครบจนแทนรุ่นอ้างอิงได้



**รุ่นอ้างอิงหลักยังเป็น RF11mask/sqrt รุ่น10 ไม่เพิ่ม pattern sample weights** ส่วน coverage RF11 รุ่น24 เป็นโมเดลทดลองที่เก็บไว้พัฒนาคะแนนและการตั้งจุดตัด รุ่น32ฝึกโมเดลทดลองใหม่โดยให้น้ำหนักแถวตรงกัน แต่ binary ยังไม่ผ่านทั้งการเทียบกับ RF11 น้ำหนักเดียวกันและ RF11 เดิม จึงไม่เปลี่ยนรุ่นอ้างอิง อ่าน [ผลรุ่น32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md)



เลขรุ่นในบันทึกนี้เป็นชื่อขั้นงาน/การทดลอง บางรุ่นมีการฝึกใหม่ บางรุ่นวิเคราะห์คะแนนเดิม จึงไม่ใช่การเปลี่ยนสถาปัตยกรรม34ครั้ง และผลจากคนละ split/จำนวนอุปกรณ์/วิธีประเมินไม่ควรนำมาเรียงเป็นคะแนนแข่งขันตรง ๆ



<a id="chat-summary-20261028"></a>



## สรุปบทสนทนาตั้งแต่เริ่มโครงการถึงปัจจุบัน



ส่วนนี้เป็นสรุปที่อัปเดตแล้วสำหรับอ่านต่อเนื่อง ส่วนรายละเอียดรายรุ่นด้านล่างยังเก็บลำดับเดิมไว้ **คำว่า “ยังไม่เริ่ม” หรือ “ขั้นถัดไป” ในหัวข้อย้อนหลังหมายถึงสถานะ ณ เวลานั้น** ให้ยึดสรุปรุ่น40ขั้นA/ขั้นBและสถานะล่าสุดก่อน



### เราเริ่มจากอะไร และเพิ่มอะไรเข้ามา



1. **เริ่มจากแผน RF + AE และตรวจ dataset ก่อนฝึก** อ่านแผนหลัก/แผน11คลาส/checklist/แผนเว็บ ตรวจ9อุปกรณ์ 89CSV 115features และตัวอย่าง65แถวที่ค่าตรงกัน ไม่ลบแถวซ้ำอัตโนมัติ แต่เพิ่มการวัด overlap และการตรวจข้อมูลรั่วไหล

2. **สร้าง binary baseline และ AE แล้วเพิ่ม RF11** Binary ตอบว่าปกติหรือโจมตี; RF11 ตอบชื่อคลาสปกติ/โจมตีรวม11คลาส; AE ให้คะแนนความผิดปกติจากข้อมูลปกติ ตรวจ RF-only/AE-only/OR/AND และกราฟ train/validation ก่อนเปลี่ยนโมเดล

3. **ปรับวิธีประเมินข้ามอุปกรณ์** แยก FIT/CAL/EVAL ตั้งจุดตัดจากต้นทาง ตรวจคะแนน normal shift, ความละเอียด float32 และการถ่ายโอนจุดตัด เพิ่มการเลือกจากอุปกรณ์ภายใน train และรายงานหลาย folds/seeds ในงานที่เกี่ยวข้อง

4. **ได้ฐาน RF11mask รุ่น10** ตั้ง MI_dir/H30คอลัมน์เป็นศูนย์ใน pipeline เหลือ85คอลัมน์ที่ให้ข้อมูล แต่ยังรับ115คอลัมน์เดิม จากนั้นทดลอง leaf, max_features, pattern weights และการเลือกแถว โดยไม่รับวิธีที่ลด FP แล้วทำ Recall เสียเกินเกณฑ์

5. **แยกผลจำนวนแถวออกจากความครอบคลุมรูปแบบ** ทดลอง2k/5k/10kต่อไฟล์โจมตี ตรวจ benign ที่เตือนผิด เพิ่ม benign weight2เท่า และทดลอง mask HH_jit เพิ่ม แต่ยังไม่ผ่าน จึงเก็บผลเป็นการทดลองและกลับ configuration เดิม

6. **กันรูปแบบ input ทั้งกลุ่มก่อนแบ่งข้อมูลในรุ่น23** ใช้ active85 ของ input ที่โมเดลเห็น แบ่ง global groups เป็น FIT/CAL/EVAL แล้วจึงฝึก uniform10k เทียบ coverage10k ในรุ่น24 วิธี coverage ช่วยบางค่าแต่ยังไม่ผ่าน FPR ครบ

7. **เก็บ coverage model แล้วทดลอง CAL หลายต้นทาง** รุ่น25ลด FP ได้โดย FN ไม่เพิ่ม จากนั้นตรวจ397ปกติของ Samsung และทดลองคะแนนเตือน/ความมั่นใจรายคลาส รุ่น27–29 แต่ยังไม่มีคะแนนใหม่ที่ผ่านครบ

8. **ทดลอง binary ใหม่โดยคุมการเปรียบเทียบให้ยุติธรรม** รุ่น30ฝึก RF11/binary จาก source2ชุดเดียวกันใน3innerfolds ตรวจ413ปกติที่ binary เพิ่มคำเตือนในรุ่น31 แล้วฝึกทั้งสองแบบด้วยน้ำหนักต่อแถวและ bootstrap เดียวกันในรุ่น32 Binary ยังเตือนผิดมากเกินเกณฑ์

9. **จัดเอกสารและโครงสร้างโครงการให้ทีมอ่านต่อได้** รวมเอกสารใน `docs/` และแยกโค้ด/การทดลอง/diagnostics/tests/configs/metadata โดยเก็บ dataset และผลที่ตรึงไว้ พร้อมทางเข้าจาก README และ `project.py`



### ลำดับช่วงหลังที่เคยเป็นข้อเสนอและทำเสร็จแล้ว



| รุ่น/ช่วง | สิ่งที่ทำ | ผลต่อการตัดสินใจ |

|---|---|---|

| 15 | เลือกแถว TCP/UDP ให้ครอบคลุมรูปแบบในงบ2k | ดีขึ้นบางค่า แต่ไม่ผ่านครบ จึงไม่แทนรุ่น10 |

| 16–18 | Learning curve2k/5k/10k, ตรวจ benign shift และ benign weight2เท่า | 10kเก็บเป็นฐานทดลอง; เพิ่มข้อมูล/น้ำหนักไม่แก้ FPR ครบ |

| 19–21 | ตรวจขอบเขตคะแนน/features และทดลองปิด HH_jit_L0.01_mean | จุดตัดอย่างเดียวมีข้อจำกัด; mask เพิ่มไม่ผ่าน จึงเก็บ feature เดิม |

| 22–23 | เตรียม coverage10k แล้วออกแบบ global pattern holdout | เปลี่ยนวิธีแบ่งข้อมูลและต้องฝึกใหม่ตามบทบาทกลุ่มที่ตรึง |

| 24–26 | ฝึก uniform/coverage, CAL หลายsource และตรวจ397FP Samsung | เก็บ coverage เป็นตัวทดลอง คงคะแนนรวมเป็นฐานพัฒนาต่อ |

| 27–29 | คะแนนรายคลาส, ตรวจ6โจมตีที่หลุด และ signed margin | ไม่มีวิธีใหม่ผ่านครบ จึงไม่เปลี่ยนคะแนนเตือนหลัก |

| 30–31 | Binary vs RF11 บน3innerheld devices และวินิจฉัย413newFP | Binaryช่วยโจมตีบางแถว แต่ FP เพิ่ม จึงไม่ขยาย confirmation |

| 32 | RF11/binary ใช้ FIT row weights และ bootstrap ตรงกัน | Binaryยัง fail FPR; ไม่ promote และคงฐานเดิม |

| 33 | ตรวจความพร้อม source2เทียบ4 และตรึงแถวฝึกภายใต้งบเดิม | ผ่านข้อ1ทุกfold แต่ยังไม่มีfit/predict/คะแนนโมเดลใหม่ |

| 34 | ฝึกRF11source4ใหม่3 เทียบsource2ด้วยCAL4ร่วมและฐานรุ่น30/CAL2 | ยังไม่ผ่านprimary/practical คงรุ่นอ้างอิงเดิม |

| 35 | วิเคราะห์EnnioFP/โจมตีหลุด/score-cut/coverageและclassconfusion | ไม่มีfit/cutใหม่ เสนอแยกbenignsourceออกจากattackcomposition ยังไม่รัน |

| 36 | ฝึกB: benign4+attack2คงslotsเดิม เทียบA/Cและฐานรุ่น30 | Bยังไม่ผ่านเกณฑ์ครบทั้งprimary/practical จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds |

| 37 | FIT-onlybenigngeometriccoverage คงattack2/sourcequotas เปรียบ3controls | ไม่ผ่านprimary/anchor/practicalครบ จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds |

| 38 | วินิจฉัยCAL→heldของรุ่น37เทียบ36 ใช้30cachedscores | cutถูกต้องแต่transferยังมีปัญหา ไม่ฝึกหรือเลือกcutใหม่ |

| 39 | CAL-only paired global-input-group bootstrap5,000attempts/fold | valid=5000/2878/2849; รายงานconditionaluncertainty ไม่ฝึก/เปลี่ยนofficialcutหรือreference |

| 40 | ขั้นAวินิจฉัย;ขั้นBตรึง3CALcutsและประเมินcandidate EVAL | FP479/FN12; ไม่ผ่านprimary/anchor/practical;ไม่promote |

| 41 | โปรแกรม28tests; ทวน120blockcuts/24cases38 และแยก432partitions/216paired deltas | auditผ่าน; sharedน้อย ไม่มีcandidateใหม่; โมเดล37/reference10 |



รายละเอียดและหลักฐานแต่ละรุ่นอยู่ในหัวข้อเพิ่มเติมตามวันที่ด้านล่าง และ [ดัชนีผลทดลอง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/INDEX_TH.md)



<a id="latest-results-20261028"></a>



### ผลล่าสุดที่ต้องแยกตามชุดประเมิน



**ตาราง A — Danmini/Samsung บน global EVAL รุ่น23 ชุดเดิม** แต่ละวิธีมีแถวประเมินชุดเดียวกัน จึงเปรียบเทียบในตารางนี้ได้:



| การทดลอง | FP: ปกติเตือนผิด | FN: โจมตีพลาด | ข้อสรุป |

|---|---:|---:|---|

| Uniform10k รุ่น24 | 1,087 | 22 | ตัวเทียบก่อนเพิ่ม coverage |

| Coverage10k รุ่น24 / CALเดิม | 764 | 16 | ดีขึ้นบางค่า แต่ FPR ยังไม่ผ่าน |

| Coverage + CALหลายsource รุ่น25 / คะแนนโจมตีรวม | 442 | 16 | เก็บเป็นฐานวิจัยรอบคะแนน ไม่ใช่ production |

| คะแนนคลาสโจมตีสูงสุด รุ่น27 | 359 | 59 | Recall เสียเกินเกณฑ์ |

| ส่วนต่างตัดค่าลบเป็น0 รุ่น27 | 102 | 22 | FPลดมาก แต่โจมตีหลุดเพิ่ม6แถว |

| ความมั่นใจระหว่างคลาสโจมตี รุ่น27 | 165 | 123 | ไม่ผ่านการรักษา Recall |

| Signed margin รุ่น29 | 697 | 21 | ช่วย6แถวเดิมกลับมา1 แต่ FPมากกว่าฐานเดิม |



**ตาราง B — inner EVAL ของ Ecobee/Ennio/SimpleHome1003** รุ่น30/32ฝึกจากอีก2เครื่อง ส่วนรุ่น34เปรียบ2กับ4เครื่องด้วยงบ155,198หรือ205,198แถวต่อโมเดลเท่ากัน ตัวเลขนี้ **คนละ cohort กับตาราง A** ห้ามนำยอด FP/FN ข้ามตารางมาเรียงว่ารุ่นใดดีกว่า:



| การทดลอง | FP | FN | ข้อสรุป |

|---|---:|---:|---|

| RF11 เดิมรุ่น30 | 1,142 | 17 | ตัวเทียบของ inner3folds |

| Binary เดิมรุ่น30 | 1,493 | 15 | FPเพิ่มสุทธิ351แถว ไม่ผ่าน |

| RF11 fixed weights รุ่น32 | 1,107 | 17 | FPรวมลด35 แต่ยังไม่ผ่าน FPR ข้ามอุปกรณ์ |

| Binary fixed weights รุ่น32 | 5,191 | 13 | SimpleHome FPR55.836%; ไม่ผ่านทั้ง primary/practical |

| RF11source2 / CAL4 รุ่น34 | 252 | 53 | ผลเปลี่ยนCALของโมเดลเดิม ไม่ใช่ผลเพิ่มsource |

| RF11source4 / CAL4 รุ่น34 | 332 | 27 | ยังไม่ผ่านprimary/practical คงรุ่นอ้างอิงเดิม |

| RF11benign4+attack2 / CAL4 รุ่น36 | 337 | 20 | Bยังไม่ผ่านเกณฑ์ครบทั้งprimary/practical จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds |

| RF11benignFITcoverage / CAL4 รุ่น37 | 513 | 12 | ไม่ผ่านprimary/anchor/practicalครบ จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds |

| candidate40 / CAL group-stress cuts | 479 | 12 | โมเดล37เดิม; FPลด34แต่ไม่ผ่านprimary/anchor/practical จึงคงreference10 |



รุ่น32ยืนยันว่า **แถวเดียวกันได้รับน้ำหนักเท่ากันระหว่างสองโมเดล** ตาม `N/(11*N_class)` จาก FIT ก่อนรวม label เป็น binary ไม่ใช่ทุกแถวมี weight1 เหมือนกันทั้งหมด และทั้งคู่ใช้ `class_weight=None` ตรวจน้ำหนัก/seed/bootstrap ตรงกันพร้อมทำนายซ้ำ18ชุดแล้ว ผลจำกัดเฉพาะวิธีให้น้ำหนักและ split นี้ ไม่ได้พิสูจน์ว่า binary ทุกแบบด้อยกว่า RF11 เสมอ



กรณีที่ช่วยทำความเข้าใจผล:



- Samsung397FP รุ่น26:322แถวมี benign เป็นคลาสเดี่ยวที่คะแนนสูงสุด แต่ผลรวมคะแนนโจมตียังผ่าน cut จึงเกิดคำเตือนตามนิยามคะแนน ไม่ใช่ข้อพิสูจน์ว่าโค้ดรวมคะแนนผิด

- โจมตี6แถวที่ margin ทำหลุด รุ่น28: คะแนนโจมตีรวม61–72%ยังผ่านเกณฑ์เดิม แต่แต่ละ attack class ต่ำกว่า benign การบังคับความมั่นใจของชื่อคลาสจึงทำโจมตีหลุดได้

- Binary413newFP รุ่น31: มี348รูปแบบ input; Ennio234แถวอยู่ใน CAL min–max ทั้งหมด, SimpleHome128แถวสัมพันธ์กับ HH_jit ระยะยาว, Ecobee49/51แถวเกินช่วง CAL บาง feature จึงไม่ได้มีสาเหตุแบบเดียวทั้งกลุ่ม

- Full FIT benign ใกล้413FPขึ้น63แถว เทียบ controls108แถว เป็นหลักฐานด้านความคล้ายเท่านั้น ยังไม่ยืนยันว่าการเพิ่ม pool เดิมจะช่วยผลโมเดลเป็นพิเศษ



หลักฐานล่าสุด: [รุ่น25](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/SUMMARY_SIMPLE_TH.md) · [รุ่น27](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/SUMMARY_SIMPLE_TH.md) · [รุ่น29](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/SUMMARY_SIMPLE_TH.md) · [รุ่น30](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/SUMMARY_SIMPLE_TH.md) · [ตรวจ413แถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/SUMMARY_SIMPLE_TH.md) · [รุ่น32พร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/EXPERIMENT_REPORT_TH.md)



<a id="retained-state-20261028"></a>



### ตอนนี้เก็บอะไรไว้ และอะไรไม่ได้เลือกใช้



| ระดับ | สิ่งที่เก็บ | ความหมาย |

|---|---|---|

| รุ่นอ้างอิงหลัก | RF11mask/sqrt รุ่น10 / งบ2kต่อไฟล์โจมตี | pointer ใน CURRENT_RESEARCH_REFERENCE ยังเดิม ไม่ได้ประกาศ production |

| ฐานทดลอง coverage | RF11coverage รุ่น24 + คะแนนรวมและ cut รุ่น25 | โมเดลฝึกด้วย257,797แถว รวม benign7,797; เก็บไว้ศึกษาต่อ ไม่แทน pointer รุ่น10 |

| Inner controls | RF11รุ่น30จากsource2ต่อfold | เป็นตัวเทียบของชุดประเมินในตาราง B ไม่ใช่ตัวเดียวกับ coverage3source ในตาราง A |

| รุ่นทดลองใหม่ | Binary30, RF11/binary fixed32 และผลคะแนน27/29 | เก็บโมเดล/ผลแยกเพื่อทำซ้ำ ไม่ promote หรือเขียนทับรุ่นเดิม |

| AE | คง baseline และหลักฐานเดิม | รอบล่าสุดไม่ได้ฝึก AE ใหม่หรือรับรองการใช้ร่วมกับ RF11 เป็น production |



สิ่งที่ลองแล้วไม่รับเป็นค่าอ้างอิง ได้แก่ scaler ของ RF ที่ทำชื่อคลาสสับสน, การปิด HH_jit, leaf5/20, max_features0.30, pattern weights, benign weight2เท่า, คะแนน max-attack/margin/confidence/signed margin และ binary รุ่น30/32 การไม่เลือกใช้ **ไม่ได้หมายถึงลบผลหรือโมเดลทดลองทิ้ง**



Dataset ต้นฉบับยังเดิม:ไม่ลบ duplicate อัตโนมัติ ไม่แก้ label หรือค่าตัวเลขเพื่อให้ผลดีขึ้น การเลือกแถว/แบ่งกลุ่ม/สร้าง weight vector เป็นขั้นทดลองแยกจากการแก้ CSV ส่วนการ mask ทำใน pipeline ไม่ได้ลบ30คอลัมน์จาก dataset



<a id="next-step-20261028"></a>



### งานถัดไปหลังตรวจCAL41เสร็จ



ปิดงาน41ตามขอบเขตและคงreference10 ข้อมูลที่เพิ่มช่วยอธิบายpartition แต่ยังไม่รองรับcalibrationcandidateใหม่ ไม่ยกcut/ลบกลุ่ม/ผ่อนguardsหรือขยายseeds/folds/เปิดouter4อัตโนมัติ หากพัฒนาต่อ ต้องกำหนดสมมติฐานและprotocolใหม่ให้ตรงเป้าหมายใช้งาน รวมถึงจะมีCALปกติอิสระของเครื่องใหม่ได้หรือไม่ ห้ามย้ายheldEVALเดิมมาเป็นCAL งานใหม่ดังกล่าวยังไม่เริ่ม



FP215จาก217แถวหรือ99.08%อยู่ในsource-specific แต่แถวส่วนนี้ก็มี99.948%ของข้อมูลกรณีนั้นอยู่แล้ว จึงเป็นคำอธิบายองค์ประกอบ ไม่พิสูจน์ว่ากลุ่มเฉพาะsourceมีความเสี่ยงสูงกว่า/เป็นสาเหตุของFP หรือการลบกลุ่มซ้ำจะช่วยได้ sharedมีข้อมูลน้อยเกินไปสำหรับข้อสรุปเปรียบเทียบความเสี่ยง



[รายงานรุ่น41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/revisions/analysis_001/DIAGNOSTIC_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/analysis_001/independent_audit.json) · [protocolเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [ผล38ที่นำมาใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)



### คำศัพท์ที่ใช้ในช่วงล่าสุด



| คำ | ความหมายแบบเข้าใจง่าย |

|---|---|

| Binary / RF11 | เรียน2คลาสปกติ–โจมตี / เรียนชื่อ11คลาสรวมปกติ |

| FIT / CAL / EVAL | แถวฝึก / แถวตั้ง cut / แถวตรวจผลที่แยกบทบาทกัน |

| Source / held device | เครื่องต้นทางที่ให้ข้อมูลฝึกหรือ CAL / เครื่องที่กันออกมาตรวจการถ่ายโอน |

| FP / FN | ปกติที่เตือนผิด / โจมตีที่พลาด ยิ่งน้อยยิ่งดี |

| FPR / Recall | สัดส่วนปกติที่เตือนผิด / สัดส่วนโจมตีที่ตรวจพบ ต้องดู support และรายอุปกรณ์ประกอบ |

| Cutoff / margin | จุดตัดแจ้งเตือน / ส่วนต่างคะแนน; signed margin เก็บค่าติดลบไว้ |

| Sample weight / class weight | ความสำคัญต่อแถวที่ส่งให้โมเดล / นโยบายสมดุลตามคลาส ซึ่งอาจคำนวณใหม่ต่อ bootstrap |

| Primary / practical | คู่ทดลองเพื่อแยกปัจจัยภายใต้เงื่อนไขเดียวกัน / การเทียบกับฐานเดิมเพื่อไม่เลือกเพราะ control ใหม่อ่อนลง |

| Tree bootstrap / group bootstrap | สุ่มแถวเพื่อฝึกแต่ละต้นไม้ / สุ่มกลุ่ม input เพื่อประมาณช่วงความไม่แน่นอนของผล ไม่ใช่สิ่งเดียวกัน |

| Pattern / pp | ค่า input active85 ที่ตรงกัน ไม่ใช่เหตุการณ์อิสระ / จุดเปอร์เซ็นต์ |

| Posthoc development | การพัฒนาที่รู้ผลประเมินจากรอบก่อนแล้ว ไม่ใช่ final test อิสระ |



---



## 1. จุดเริ่มต้น: วางแผนก่อนสร้างโมเดล



เอกสารตั้งต้นที่ผู้ใช้ให้เริ่มอ่านประกอบด้วย:



| เอกสาร | หน้าที่ |

|---|---|

| [PLAN_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/PLAN_TH.md) | แผนหลัก วิธีทดลอง และการป้องกันข้อมูลรั่วไหล |

| [MULTICLASS_PLAN_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTICLASS_PLAN_TH.md) | ส่วนขยายจำแนกปกติและการโจมตีรวม11คลาส |

| [IMPLEMENTATION_CHECKLIST.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/status/IMPLEMENTATION_CHECKLIST.md) | ลำดับพัฒนาและเกณฑ์ตรวจรับ |

| [WEBAPP_PLAN_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/WEBAPP_PLAN_TH.md) | แผนนำโมเดลไปตรวจไฟล์และทราฟฟิกจริงผ่านเว็บ |



บทบาทของโมเดลที่แยกกันตั้งแต่ต้น:



- **RF binary:** จำแนกปกติ/โจมตี2คลาส

- **RF11:** จำแนก benign + Gafgyt5ชนิด + Mirai5ชนิด รวม11คลาส พร้อมใช้คะแนนรวมโจมตีเพื่อแจ้งเตือน

- **AE:** เรียนรู้จากข้อมูลปกติ แล้วให้คะแนนความผิดปกติจากความคลาดเคลื่อนในการสร้างข้อมูลกลับ

- RF และ AE ตรวจข้อมูลแถวเดียวกันแบบขนาน ไม่ได้นำ latent vector ของ AE ต่อเข้า RF ในการทดลองหลัก

- ทดลอง RF-only, AE-only, OR และ AND โดยการตั้งจุดตัดต้องนับภาระเตือนผิดจริงของกฎร่วมด้วย



มีการกันอุปกรณ์ตามบทบาท แยกข้อมูลเลือกโมเดลออกจากข้อมูลเลือกจุดตัด ใช้แถวฝึกตาม manifest และไม่ใช้ test เพื่อเลือกรุ่นหรือปรับค่าตั้ง การสุ่มข้อมูลมีเพดานเพื่อควบคุมต้นทุนช่วงพัฒนา



## 2. ลำดับการพัฒนาและสิ่งที่เรียนรู้



### ช่วง A — ตรวจ dataset และข้อมูลซ้ำก่อนฝึก



**A1. ตรวจโครงสร้างและตัวเลขของ N-BaIoT**



พบ9อุปกรณ์,89 CSV ข้อมูล,115features และ7,062,606แถวที่ใช้ได้ โดยบางอุปกรณ์ไม่มี Mirai ครบ5ชนิด จึงต้องรายงาน support จริง ไม่แทนคลาสที่ไม่มีด้วยคะแนนศูนย์



**A2. ดึงตัวอย่าง65แถวที่ตรงกันข้ามอุปกรณ์**



ผู้ใช้ขอตัวอย่างเพื่อทำความเข้าใจว่า “ซ้ำ” คืออะไร จึงส่งออกช่วง Mirai SYN ของ3อุปกรณ์ที่ค่าทั้ง115คอลัมน์ตรงกัน ตัวเลข65เป็นขนาดหน้าต่างตัวอย่าง ไม่ใช่จำนวนซ้ำทั้งหมด และมี65เวกเตอร์ที่แตกต่างกันตามลำดับ จึงไม่ได้หมายถึงแถวค่าคงที่แถวเดียวซ้ำ65ครั้ง



ขยายการตรวจจนได้รายงานช่วงซ้ำและจำนวนที่เหลือรายคลาส พบแถวที่แชร์ค่าข้ามอุปกรณ์6,408,420จาก7,062,606แถว หรือ90.74% ที่ float64 ถ้าสมมติกันทุก occurrence ที่แชร์ออกจะเหลือ654,186แถว แต่ **เป็นการคำนวณสมมติ ไม่ได้ลบจริง**



**A3. ตรวจชุดข้อมูลที่ผู้ใช้นำมาลงใหม่**



วันที่22ตุลาคม2026 ตรวจ benign CSV และคลายสำเนา attack archives เพื่อเทียบ พบว่า89/89 CSV มี SHA-256 ตรงกับข้อมูลเดิม จึงยืนยันว่าการนำชุดใหม่มาลงไม่ได้เปลี่ยนเนื้อหาที่กำลังวิเคราะห์ ผู้ใช้เป็นผู้แทนชุดข้อมูลเดิม ส่วนงานตรวจของเราเก็บสำเนาที่คลายไว้โดยไม่แก้ต้นฉบับ



**ข้อสรุปที่เก็บไว้:** ค่า features ตรงกันอาจสะท้อนพฤติกรรมหรือรูปแบบโจมตีที่เหมือนกันได้ การตรงทุกค่าเพียงอย่างเดียวยังไม่พิสูจน์ว่าเป็น recording เดียวกันหรือมี leakage จึงไม่ลบข้อมูลซ้ำอัตโนมัติ แต่เพิ่มข้อกำหนดวัด overlap และรายงานกลุ่มที่ตรง/ไม่ตรงกับแถวฝึกจริง



หลักฐาน: [ตัวอย่าง65แถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/duplicate_example_v1/EXAMPLE_TH.md) · [ขอบเขตข้อมูลซ้ำ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/duplicate_extent_v1/DUPLICATE_EXTENT_TH.md) · [ตรวจ dataset ใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/new_dataset_recheck_v1/RECHECK_TH.md) · [ข้อกำหนด overlap](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/PILOT_OVERLAP_ADDENDUM_TH.md)



### ช่วง B — สร้าง baseline แบบ binary และ AE



**B1. พัฒนาโปรแกรมเตรียมข้อมูลและทดลอง Pilot แรก**



เริ่ม RF binary + pooled AE บน fold01/seed42 ตามการแบ่ง6อุปกรณ์ฝึก/1เลือกโมเดล/1เลือกจุดตัด/1test มี row manifest, checksum, schema และตรวจโหลดโมเดลกลับเพื่อให้ผลทำซ้ำได้



RF ที่เลือกใน Pilot ใช้300ต้น, max_depth20, leaf1, max_features=sqrt และ class_weight=balanced_subsample ส่วน AE ใช้115→64→16→64→115 ฝึกจาก benign เท่านั้น มี signed-log และ StandardScaler ของ AE ที่ fit เฉพาะ benign-fit ใช้ early stopping และโหลด best weights กลับ แบบ latent16ถูกเลือกเทียบกับ candidate32จากผลบนข้อมูลเลือกโมเดล



Pilot แรกใช้ RF train227,168แถว, AE fit87,732แถว และ AE stop23,436แถว แถวของแต่ละโมเดลอาจทับกันได้ จึงไม่บวกเป็นจำนวนตัวอย่างอิสระทั้งหมด



ที่จุดทำงานหลักใน Pilot นี้ OR ให้คำตัดสินเหมือน RF เดี่ยวทุกแถว AE ยังไม่ช่วยตรวจพบเพิ่มสุทธิ ผลเป็น development/calibration result



**B2. รัน binary benchmark 9folds × 3seeds ครบ27งาน**



รายงานวันที่24ตุลาคม2026 ระบุ RF Recall เฉลี่ยอุปกรณ์99.989560%, FPR1.855715%; OR Recall99.989574%, FPR2.138609% ภายใต้งบ validation1% แม้ Recall สูง แต่การเพิ่ม AE ทำให้ภาระเตือนผิดสูงขึ้นในภาพรวมนี้



**ข้อจำกัดสำคัญ:** binary benchmark เดิมเคยเปิดผล test แล้ว การออกแบบที่ทำหลังจากนั้นต้องถือเป็น exploratory development ไม่ทำให้ test เดิมกลับเป็นข้อมูลที่ไม่เคยเห็น และไม่ใช้ผลนี้อ้างความพร้อมใช้งานจริงของรุ่นล่าสุด



**B3. วิเคราะห์ train/validation ก่อนเปลี่ยนโมเดล**



ตรวจกราฟฝึก AE54 candidates และ selected27โมเดล พบ AE เรียนรู้ reconstruction ได้ แต่ Gafgyt TCP/UDP บางส่วนมี error ต่ำจนไม่ถูกเตือน ส่วน RF มีการกระจายคะแนน benign ต่างกันระหว่างอุปกรณ์ ทำให้จุดตัดถ่ายโอนได้ไม่สม่ำเสมอ ขั้นนี้วิเคราะห์ด้วยโมเดลเดิม ไม่แก้ dataset หรือสถาปัตยกรรม



หลักฐาน: [Pilot binary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_binary_v1/PILOT_REPORT_TH.md) · [binary27งาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/benchmark_binary_v1/RUN_STATUS_TH.md) · [วิเคราะห์ AE/RF](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/development_diagnostics_v1/DIAGNOSTIC_REPORT_TH.md)



### ช่วง C — เพิ่ม RF11 และตรวจความละเอียดตัวเลข



**C1. เพิ่ม RF11 เพื่อบอกชนิดโจมตี**



ฝึก binary และ RF11 ด้วยแถวชุดเดียวกัน และใช้ AE ที่ตรงกับ split นั้นร่วมกัน เพื่อแยกคำถาม “ตรวจว่าโจมตีหรือไม่” ออกจาก “ทายชื่อคลาสอะไร”



ใน Pilot บน Philips/Ecobee RF11 ทายชื่อแบบเลือกคะแนนสูงสุดถูก99.666872%/99.761089% แต่ FPR ยังต่างกัน2.428099%/0.663464% แสดงว่าคะแนนชื่อสูงยังไม่ได้ยืนยันการถ่ายโอนจุดตัด



พบว่าบางแถว TCP/UDP ต่างกันในตัวเลขต้นฉบับ แต่เมื่อแปลงเป็น float32 จะได้ input เหมือนกันทั้งแถวทั้งที่ชื่อคลาสต่างกัน นี่เป็นข้อจำกัดของ representation ในบริบทที่ตรวจ ไม่ใช่หลักฐานว่า labels ผิด



**C2. ทดลองสองวิธีที่ภายหลังไม่เลือกใช้**



| วิธี | ทายชื่อถูก Philips | ทายชื่อถูก Ecobee | การตัดสินใจ |

|---|---:|---:|---|

| RF11 เดิม | 99.666872% | 99.761089% | คงเป็น reference ของรอบนั้น |

| Scale float64 ก่อน cast | 91.500869% | 88.604889% | ไม่ใช้แทนวิธีเดิม |

| ปิด HH_jit15คอลัมน์ | 80.369117% | 88.591729% | ไม่เลือกปิด HH_jit |



การทดลอง scaler ของ RF ไม่ได้หมายถึงเลิกใช้ StandardScaler ของ AE และการปิด HH_jit ครั้งนี้เป็น sensitivity diagnosis ไม่ได้ลบคอลัมน์จาก CSV



**C3. ตรวจที่มาของ HH_jit**



เอกสารระบุว่าเป็นสถิติช่วงเวลาระหว่างแพ็กเก็ตใน channel และอ้างอิงตัวสกัดจากงาน Kitsune แต่ยังไม่ยืนยันโค้ดรุ่นที่สร้าง CSV115คอลัมน์นี้จริง จึงยังไม่ตัดสินว่าค่าขนาดใหญ่เป็นข้อมูลเสีย และยังต้องพิสูจน์ feature compatibility ก่อนรับทราฟฟิกจริง



หลักฐาน: [Pilot RF11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multiclass_v1/SUMMARY_SIMPLE_TH.md) · [precision/HH_jit sensitivity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/development_precision_threshold_v1/SUMMARY_SIMPLE_TH.md) · [ที่มา HH_jit](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/hhjit_provenance_multidevice_v1/SUMMARY_SIMPLE_TH.md)



### ช่วง D — เพิ่มการเลือกจุดตัดหลายอุปกรณ์และตรวจความเสถียร



**D1. เปลี่ยนกรอบ outer split จาก6/1/1/1เป็น5/1/2/1**



เพิ่มอุปกรณ์เลือกจุดตัดเป็น2ตัว โดยคงอุปกรณ์เลือกโมเดลและtestแยกกัน จึงเหลือ5อุปกรณ์ฝึก ไม่ได้ลบอุปกรณ์ออกจาก dataset9ตัว



เพิ่มนโยบาย C1เลือกจากตัวเดียว, C2รวมข้อมูลสองตัว, C3คุมทุกอุปกรณ์ และ C4คุมทุกอุปกรณ์/ทุกช่วงแถว กำหนด C4เป็นนโยบายหลักล่วงหน้าเพื่อไม่ให้ค่าเฉลี่ยกลบช่วงที่เตือนผิดสูง ช่วงเหล่านี้อิงลำดับแถว ไม่ใช่เวลาที่พิสูจน์แล้ว



**D2. พัฒนาโปรแกรม ตรวจด้วยข้อมูลจำลอง แล้ว Pilot ใหม่**



เพิ่มการบังคับตรึงโมเดลก่อนอ่านข้อมูล calibration และตรึง control จากอุปกรณ์แรกก่อนเปิดตัวที่สอง Pilot ใหม่ผ่าน gate ที่กำหนดในขอบเขตนั้น แต่ยังพบอุปกรณ์เลือกโมเดลบางตัวมี FPR สูง จึงไม่ถือว่าผ่านทุกอุปกรณ์



**D3. เตรียม runner27งานและจัดพื้นที่เก็บผล**



เพิ่มคิว9folds×3seeds, รันต่อหลังหยุดได้, ตรวจ artifact/checksum และเก็บแคชเก่าแบบบีบอัดที่คืนกลับได้ตรงทุกไบต์ พื้นที่ว่าง D เพิ่มจาก1.31GBเป็น17.24GBในขั้นเตรียม ไม่ใช่การลบ dataset หรือโมเดลผลทดลองทิ้ง



**D4. รัน multi-device development ครบ27งานและวิเคราะห์ข้อผิดพลาด**



| ตัววัด C4/RF-only/งบ1% บน held blocks | Binary | RF11 |

|---|---:|---:|

| FPRเฉลี่ยให้อุปกรณ์น้ำหนักเท่ากัน | 0.4040% | 0.3566% |

| FPRช่วงที่แย่สุด | 7.1447% | 4.6394% |



ผ่าน development gate ทั้งสองแขนพร้อมกัน10/27งาน ยังไม่เสถียรครบ แม้ FPRเฉลี่ยต่ำ รอบ27งานนี้เป็น train/validation และไม่ประเมิน outer test ใหม่



**D5. วัดเพิ่มเติมข้อ1–6 ก่อนปรับรุ่น**



- แยกผล AE ที่ช่วยจริงเมื่อคง RF cutoff ออกจากผลที่เกิดจากการเลื่อน cutoff: binary เพิ่ม TP24แต่เพิ่ม FP795; RF11เพิ่ม TP18,729และ FP605 ณคู่ cutoff ที่วัด ประโยชน์ AE จึงไม่สม่ำเสมอทุกงาน

- ตรวจ sensitivity รอบจุดตัด และแยก matched/unmatched ทั้ง float64/float32 พบกลุ่ม TCP/UDP ไม่ตรงแถวฝึกมี Recall ต่ำกว่าภาพรวมมาก

- เพิ่ม ROC/PR/AP, ตรวจ actual training inference ใน5กรณีปัญหา และ uncertainty แบบจัดกลุ่มอุปกรณ์/fold/seed ไม่ถือแถวซ้ำเป็นตัวอย่างอิสระ



**ผลที่เก็บต่อ:** เก็บ AE ไว้ในกรอบเปรียบเทียบ แต่ยังไม่มีหลักฐานให้บังคับใช้ OR เป็นรุ่นหลักทุกบริบท ต่อมาจึงเน้นแก้ปัญหา RF และการถ่ายโอนคะแนนก่อน



หลักฐาน: [แผนหลายอุปกรณ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/plans/MULTIDEVICE_CALIBRATION_PLAN_TH.md) · [พัฒนา runner](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_implementation_v1/SUMMARY_SIMPLE_TH.md) · [Pilotใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/pilot_multidevice_v1/SUMMARY_SIMPLE_TH.md) · [จัดคิวและพื้นที่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_batch_checks_v1/SUMMARY_SIMPLE_TH.md) · [ผล27งาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_development_analysis_v1/SUMMARY_SIMPLE_TH.md) · [วัดข้อ1–3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_measurements_v1/SUMMARY_SIMPLE_TH.md) · [วัดข้อ4–6](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/multidevice_measurements_4_6_v1/SUMMARY_SIMPLE_TH.md)



### ช่วง E — ปรับวิธีเลือกโมเดล/จุดตัดภายใน train



| ขั้น | สิ่งที่เพิ่มหรือเปลี่ยน | ผลและการตัดสินใจ |

|---|---|---|

| threshold-transfer รุ่น2 | เลือกกฎ calibration ใหม่จากคะแนนเดิมครบ27งาน ไม่ฝึก RF ใหม่ | gateเดิม10/27→18/27 แต่ RF11 unmatched TCP Recall38.70→17.17% และUDP31.36→12.62% จึงไม่เลือกแทน baseline |

| RF pattern weighting รุ่น3 | ฝึก18RFใหม่ใน9งาน เพิ่มน้ำหนักรูปแบบที่พบน้อยใน actual train เดิม | Binary บางตัววัดดีขึ้น แต่ RF11 ที่เลือกจาก validation ไม่ถ่ายโอนสม่ำเสมอ ไม่ใช้แทน baseline |

| inner-device รุ่น4 | เปลี่ยนการเลือก baseline/weighted ไปตรวจข้ามอุปกรณ์ภายใน train: fit3/cal1/held1 | นำร่อง3folds/seed44/60โมเดล เลือกกลับ baseline ทั้ง6การตัดสินใจ ไม่ได้หมายความว่า baseline ผ่านคุณภาพครบ |

| ตรวจ threshold transfer | ตรวจ15ทิศทาง×2แขน×2family รวม60กรณีจากคะแนนเดิม | sourceคุมงบ1%ครบ300/300blocks แต่ย้ายอุปกรณ์แล้ว FPRสูงบางคู่ ยก cutoffลด FPแต่เสีย Recall |

| multi-calibration รุ่น5 | ภายใน train5แบ่งfit2/cal2/held1 เทียบจุดตัดจาก1กับ2อุปกรณ์บนโมเดลเดียวกัน | ฝึก60RFใน3folds/seed44 ลด FPRได้บางคู่ แต่ยังไม่มีcandidateผ่าน0/3ทั้งBinary/RF11 จึงไม่ขยายseeds |

| เปรียบเทียบfit2กับfit3 | จับคู่60คู่/120โมเดลเดิม ใช้แถวและcalibrationเดียวกัน | AUCของcommon TCP/UDPเฉลี่ยดีขึ้นเมื่อมีอุปกรณ์ฝึกตัวที่3 แต่ไม่ทุกคู่ จึงรักษาfit3เป็นกรอบเทียบ |

| rotation รุ่น6 | รักษาfit3/cal1/held1 แล้วหมุนcalครบ20ทิศทาง | fold04/seed44,40โมเดลไม่ซ้ำ/80evaluations เป็นกรอบตรวจหลักของการทดลองถัดมา แต่ยังไม่มีcandidateผ่านคุณภาพครบ |



สิ่งที่เปลี่ยนในรุ่น4คือวิธีเลือก family baseline/weighted ค่าตั้ง RF ยังใช้ค่าที่เคยเลือกจาก validation_model มาก่อน จึงยังไม่ได้ย้ายการค้นค่าตั้งทั้งหมดเข้า inner-train อย่างสมบูรณ์



การใช้ target-benign oracle ในงานวินิจฉัยมีไว้ดูข้อจำกัดของคะแนน ใช้ข้อมูลปลายทางซ้ำ จึงไม่รับเป็น cutoff ใช้งานจริงหรือผลทดสอบอิสระ



หลักฐาน: [thresholdรุ่น2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/threshold_transfer_v2/SUMMARY_SIMPLE_TH.md) · [weightingรุ่น3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_pattern_v3/SUMMARY_SIMPLE_TH.md) · [innerรุ่น4](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_inner_device_v4/SUMMARY_SIMPLE_TH.md) · [ตรวจtransfer](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/threshold_transfer_diagnostics_v1/SUMMARY_SIMPLE_TH.md) · [calibrationรุ่น5](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_multical_v5/SUMMARY_SIMPLE_TH.md) · [จับคู่fit2/fit3](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/fit_device_comparison_v1/SUMMARY_SIMPLE_TH.md) · [rotationรุ่น6](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_rotation_v6/SUMMARY_SIMPLE_TH.md)



### ช่วง F — ทดลอง RF และตรวจ features จนได้รุ่นอ้างอิงปัจจุบัน



**F1. รุ่น7: เพิ่ม min_samples_leaf จาก1เป็น5และ20**



คงข้อมูล/พารามิเตอร์อื่นและกรอบfit3เดิม ฝึก40โมเดลใหม่ ทั้งสองระดับทำ FP/FNรวมสูงขึ้น จึงไม่เลือกใช้และคงleaf1



**F2. รุ่น8: ตรวจคะแนนหลังเพิ่มleafไม่ช่วย**



วิเคราะห์16กรณี Danmini/Ecobee→Ennio จาก32ชุดคะแนนเดิม พบ benign score shift และคะแนน TCP/UDPไม่ซ้ำทับกับ benign การเพิ่ม cutoffอย่างเดียวทำให้พลาดโจมตีมากขึ้น จึงไม่ตั้ง cutoffใหม่ไปใช้งาน



**F3. รุ่น9: ตรวจ115featuresของ FP/TN และ TCP/UDPที่พลาด**



พบความต่างของ MI_dir/H สัมพันธ์กับแถวปกติที่เตือนผิด และ HH_jitบางคอลัมน์เด่นในแถวโจมตีที่พลาด ตรวจตัวอย่างกับ CSV จริงและดูผลเมื่อให้แต่ละpatternน้ำหนักเท่ากัน แต่ยังไม่สรุปเหตุและผล จึงตั้งสมมติฐานทดลองปิด MI_dir/Hหนึ่งปัจจัย



**F4. รุ่น10: ทดลอง mask กลุ่ม MI_dir/H รวม30คอลัมน์**



กำหนดค่า30คอลัมน์นี้เป็นศูนย์ใน persisted pipeline ทั้งตอนฝึกและทำนาย คง115คอลัมน์ inputเดิม มี85คอลัมน์ที่ยังให้ข้อมูล ไม่ลบคอลัมน์จาก CSV ไม่ปิด HH_jit และไม่เปลี่ยนแถวฝึก



ฝึก20RFใหม่ทั้งBinary/RF11 บน10fitsets ผล RF11ดีขึ้นเด่นเมื่อเทียบ RF11เดิมบน20ทิศทางเดียวกัน จึงถูกเก็บเป็นฐานวิจัยหลักภายหลัง ส่วน Binary maskยังมีworst FPRสูง จึงไม่ได้สรุปให้ทั้งสองแขนใช้maskโดยอัตโนมัติ



**F5. รุ่น11: ตรวจช่วงจุดตัดที่เป็นไปได้ของ RF11mask**



ใช้40score casesเดิม พบ maskมีช่วงผ่าน component-count constraints ร่วมsource/target/Recallได้14/20คู่ อีก5คู่ไม่มีช่วงที่ผ่าน target FP+Recallพร้อมกัน และ1คู่ติดsourcebudget ตัวเลขนี้เป็นการวินิจฉัยด้วยข้อมูลที่เห็นแล้ว ไม่ใช่การอนุมัติใช้งาน70%หรือการเลือก oracle cutoffจริง



**F6. รุ่น12: เปลี่ยน max_features จากsqrtเป็น0.30**



ฝึก10RF11ใหม่ ค่าFPRเฉลี่ยลดเพียง1.295→1.281% แต่ FNรวมเพิ่ม4,947→56,728 และF1จำแนกชนิดลด98.250→97.694% จึงไม่เลือก0.30 และกลับไปใช้sqrt



**F7. รุ่น13: เพิ่มน้ำหนักตามรูปแบบ input หลังmask**



ตรึง sample weights จากข้อมูลfit3เท่านั้นก่อนฝึก10โมเดลใหม่ ใช้น้ำหนักตาม1/sqrt(frequency),จำกัด0.25–4และเฉลี่ย1ต่อsourcefile คงclass_weightbalanced_subsampleและแถวฝึกเดิม



FPRเฉลี่ย1.295→1.939%, worst device6.088→15.710%, FN4,947→5,737 และcommonTCP/UDP Recallลด จึงไม่เลือกweightedและยืนยันใช้RF11mask/sqrtรุ่น10 โดยไม่เพิ่มpattern sample weights การคงclass weightsเดิมยังทำต่อ ไม่ได้เลิกถ่วงสมดุลคลาสทั้งหมด



หลักฐาน: [leafรุ่น7](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_leaf_v7/SUMMARY_SIMPLE_TH.md) · [scoresรุ่น8](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/score_shift_v8/SUMMARY_SIMPLE_TH.md) · [featuresรุ่น9](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/feature_diagnostics_v9/SUMMARY_SIMPLE_TH.md) · [maskรุ่น10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_group_mask_v10/SUMMARY_SIMPLE_TH.md) · [cutoffรุ่น11](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf11_transfer_v11/SUMMARY_SIMPLE_TH.md) · [max_featuresรุ่น12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_max_features_v12/INTERPRETATION_TH.md) · [weightsรุ่น13](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/rf_masked_weights_v13/INTERPRETATION_TH.md)



### ช่วง G — ตรวจ coverage รุ่น14 ก่อนทดลองปรับวิธีเลือกแถว



**รุ่น14เป็นงานตรวจข้อมูล ไม่ได้ฝึกหรือทำนายใหม่** เปรียบเทียบ actual RF train เดิมกับ valid rows ส่วนที่เหลือของ45ไฟล์ฝั่งouter-train ทั้งก่อน/หลังmask แล้วรวมreferenceเฉพาะ3fit devicesในแต่ละ10fitsets



| คลาส | แถวฝึก รวมแยก5อุปกรณ์ | รูปแบบที่มีในsample / ทั้งหมด หลังmask | ครอบคลุมรูปแบบ | ครอบคลุมแถวส่วนที่เหลือ |

|---|---:|---:|---:|---:|

| Gafgyt TCP | 10,000 | 22/477 | 4.61% | 99.903% |

| Gafgyt UDP | 10,000 | 15/536 | 2.80% | 99.898% |



จำนวนรูปแบบนับแยกแต่ละsourcefileก่อนรวม จึงไม่ใช่จำนวนuniqueทั่วdataset ตัวเลขนี้ไม่ใช่Recallหรือaccuracy



พบช่องว่างTCP455รูปแบบใน460แถว และUDP521รูปแบบใน526แถวของข้อมูลส่วนที่เหลือ รูปแบบที่ตกหล่นทั้งหมดพบเพียง1–2ครั้งต่อไฟล์ หลังmaskแต่ละไฟล์TCP/UDPมี93–110รูปแบบ จึงเป็นไปได้ในเชิงจำนวนที่จะมีตัวแทนครบภายในงบ2,000แถวเดิม ตัวอย่างEnnioUDPมี103,933แถว แต่sample2,000แถวแทนเพียง2จาก107รูปแบบ



ข้อมูลปกติหลังmaskมีexact-pattern coverage40.14% และremaining-row coverage8.47% แต่มีเพียง214จาก107,874แถวที่อยู่นอกช่วงmin/maxของ85active featuresอย่างน้อย1คอลัมน์ จึงไม่ใช้exact matchต่ำเพียงอย่างเดียวสรุปว่าข้อมูลฝึกไม่พอ การอยู่ในช่วงทุกคอลัมน์ก็ยังไม่รับรองjoint support



ตรวจซ้ำ90file-space cases,220fit-class records,ช่วงfeature5,175รายการ และตัวอย่าง264รายการกลับCSVต้นฉบับผ่าน **ยังไม่ได้ปรับวิธีเลือกแถวหรือเพิ่มจำนวนแถวฝึก**



หลักฐาน: [สรุปcoverageรุ่น14](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/SUMMARY_SIMPLE_TH.md) · [ผลครบ11คลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/coverage_diagnostics_v14/COVERAGE_REPORT_TH.md) · [ตัวอย่างพร้อมเลขบรรทัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/coverage_diagnostics_v14/missing_examples.csv)



## 3. บัญชีสรุป: อะไรเก็บ อะไรปรับกลับ และอะไรยังไม่ได้ทำ



| ส่วนที่พูดถึง/ทดลอง | สถานะล่าสุด | ความหมายที่ควรจำ |

|---|---|---|

| Dataset9อุปกรณ์/89CSV/115features | เก็บต้นฉบับตามเดิม | ไม่ลบแถวซ้ำ ไม่แก้labelsเพื่อให้คะแนนดีขึ้น |

| แยกบทบาทและผูกrow manifest/checksum | เก็บและเพิ่มความเข้มงวด | ตรวจได้ว่าแต่ละโมเดลได้เห็นแถวไหน |

| วัดoverlapทั้งfloat64/float32 | เก็บเป็นข้อกำหนดรายงาน | ตรงทุกค่าไม่เท่ากับเหตุการณ์เดียวกัน |

| RF binary | เก็บเป็นตัวเทียบ | ไม่ได้ลบออกจากโครงการ |

| RF11 | เก็บและเป็นแขนหลักของการปรับปรุงล่าสุด | ชื่อประเภทกับการตัดสินใจแจ้งเตือนเป็นคนละกฎ |

| AE และการเปรียบเทียบOR/AND | เก็บไว้ในกรอบทดลอง | ไม่ได้ถอดออก แต่ยังไม่บังคับใช้ร่วมกับRF11maskล่าสุดเป็นรุ่นproduction |

| AE signed-log/StandardScaler | เก็บตามbaselineของAE | แยกจากscalerที่ทดลองกับRFแล้วไม่เลือก |

| Scale float64ก่อนcastของRF | ไม่เลือกใช้แทนreference | ชื่อTCP/UDPสับสนมากขึ้นในpilotที่ตรวจ |

| ปิดHH_jit15คอลัมน์ | ไม่เลือกใช้ | HH_jitยังอยู่ ต้องยืนยันextractor/provenanceต่อ |

| จุดตัดเข้มขึ้น/กฎthresholdรุ่น2 | ไม่เลือกแทนbaselineจากค่าเฉลี่ยอย่างเดียว | FPลดแต่Recallกลุ่มไม่ซ้ำเสียมาก |

| Pattern weightingก่อนmaskรุ่น3/6 | เก็บผลทดลอง ยังไม่เลือกเป็นรุ่นหลัก | ดีขึ้นบางตัววัดแต่ไม่ผ่านความเสถียรครบ |

| fit2เพื่อเพิ่มcalibrationเป็น2อุปกรณ์รุ่น5 | ไม่ใช้เป็นกรอบเทียบหลักล่าสุด | การลดความหลากหลายฝึกมีข้อแลกเปลี่ยน จึงกลับมารักษาfit3 |

| min_samples_leaf5/20 | ปรับกลับ1 | FP/FNรวมไม่ดีขึ้น |

| MaskMI_dir/H30คอลัมน์ | เก็บในRF11maskรุ่น10ที่ใช้อ้างอิง | ทำในpipeline รับ115คอลัมน์เดิม ไม่ลบdataset |

| max_features0.30 | ปรับกลับsqrt | FNเพิ่มมาก |

| Masked-pattern sample weightsรุ่น13 | ไม่ใช้ในreferenceปัจจุบัน | แถวฝึกเดิม+weightsไม่ได้เพิ่มรูปแบบที่ตกหล่น และผลคุณภาพแย่ลง |

| class_weightbalanced_subsample | เก็บ | ไม่ใช่น้ำหนักpatternที่เพิ่งทดลองยกเลิก |

| เลือกแถวTCP/UDPให้ครอบคลุมรูปแบบหายาก | ทดลองแล้วรุ่น15 และต่อยอด coverage รุ่น22–24 | ดีขึ้นบางค่าแต่ยังไม่แทน reference; รุ่น23เพิ่ม global group holdout ก่อนฝึกใหม่ |

| เพิ่มเพดาน5,000/10,000แถวต่อไฟล์ | ทดลอง learning curve แล้วรุ่น16 | 10kเก็บเป็นฐานพัฒนา ไม่ได้ยืนยันว่าเพิ่มปริมาณอย่างเดียวแก้ FPR ได้ |

| Coverage model + CALหลายsource | เก็บเป็นฐานทดลองรุ่น24–25 | คง attack_sum; ไม่เปลี่ยน pointer หลักรุ่น10 |

| Max-attack / clipped margin / confidence / signed margin | ทดลองแล้วรุ่น27–29 ไม่เลือกแทนคะแนนรวม | ลด FP บางวิธีแต่ไม่ผ่าน Recall/FPR ครบ |

| Binary source-heldout / fixed row weights | ทดลองแล้วรุ่น30/32 ไม่ promote | มีผลต่างรายเครื่องและยัง fail FPR; ผล413newFPตรวจแล้วรุ่น31 |

| เพิ่มความหลากหลายต้นทาง2เทียบ4 | รุ่น33ตรวจพร้อมและรุ่น34ฝึกเปรียบเทียบแล้ว | ยังไม่ผ่านprimary/practical คงรุ่นอ้างอิงเดิม |

| ทดสอบหลายfolds/seedsของRF11maskล่าสุด | ยังไม่ยืนยันครบ | ผล27งานเก่าไม่ใช่การยืนยันmaskรุ่น10ครบ27งาน |

| เว็บ/PCAP replay/live/การบล็อกอัตโนมัติ | ยังไม่ได้รับรองจากงานโมเดลรอบนี้ | ยังต้องพัฒนาและตรวจระบบจริงตามแผนเว็บ |



คำว่า“ไม่เลือกใช้/ปรับกลับ”หมายถึงไม่รับเป็นรุ่นอ้างอิง ไม่ได้ลบผลทดลองหรือเขียนทับโมเดลเก่า ส่วนการบีบอัดแคชเป็นการจัดพื้นที่ที่ตรวจการกู้คืนได้ แยกจากการเปลี่ยนข้อมูลต้นฉบับ



## 4. รุ่นอ้างอิงหลักและผลประเมินในบริบทเดิม



ส่วนนี้อธิบาย pointer รุ่น10และผล20ทิศทางในช่วงก่อน global holdout รุ่น23 **ไม่ใช่ค่าประเมินล่าสุดของทุกการทดลอง** ดู [ตารางผลล่าสุดแยก cohort](#latest-results-20261028) สำหรับรุ่น24–32



### 4.1 การตั้งค่าของฐานวิจัยปัจจุบัน



| รายการ | ค่า |

|---|---|

| รุ่นอ้างอิง | RF11mask/sqrt รุ่น10 หรือ family mask_mih |

| Input | 115featuresเรียงตามschemaเดิม แปลงfloat32 |

| Mask | MI_dir/H30คอลัมน์เป็น0 เหลือ85คอลัมน์ที่ให้ข้อมูล |

| RF | 300ต้น, max_depth20, min_samples_leaf1, max_features=sqrt, bootstrap=True |

| น้ำหนักคลาส | balanced_subsample |

| น้ำหนักpatternเพิ่มเติม | ไม่มี |

| บริบทของตัวเลขรุ่น10ในส่วนนี้ | fold04/seed44,10fitsets,20ทิศทาง |

| การเลือกจุดตัดในผลรุ่น10ชุดนี้ | benignของsource calibrationเท่านั้น คุมงบ1%ใน5rank blocks ไม่ยืมtarget oracle |

| ความหมายของ10fitsets | โมเดลย่อยสำหรับตรวจข้ามอุปกรณ์ ยังไม่ใช่โมเดลproductionตัวเดียวที่รับรองแล้ว |



รายการโมเดลอ้างอิงจริงอยู่ใน [CURRENT_RESEARCH_REFERENCE.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/models/research_reference/CURRENT_RESEARCH_REFERENCE.json)



### 4.2 เทียบการทดลองที่ใช้20ทิศทางเดียวกัน



| วิธี | FPRเฉลี่ยheld | FPRอุปกรณ์แย่สุด | F1จำแนกชนิดเฉลี่ย* | FNรวมการประเมินซ้ำ | การเลือก |

|---|---:|---:|---:|---:|---|

| RF11เดิม115features | 8.518% | 64.578% | 94.656% | 2,209 | ตัวเทียบเดิม |

| RF11mask/sqrt รุ่น10 | **1.295%** | **6.088%** | **98.250%** | 4,947 | **คงเป็นฐานวิจัย** |

| Mask + max_features0.30 รุ่น12 | 1.281% | 5.494% | 97.694% | 56,728 | ไม่เลือก |

| Mask + pattern weights รุ่น13 | 1.939% | 15.710% | 98.241% | 5,737 | ไม่เลือก |



*F1เฉลี่ยเฉพาะคลาสที่มีsupportจริงในแต่ละบริบท ไม่ใช่F1ของกฎแจ้งเตือนและไม่ใช่ความพร้อมproduction จำนวนFNรวมมีแถวเดิมถูกประเมินซ้ำตามcalibration rotations ไม่ใช่จำนวนเหตุการณ์อิสระ



Maskช่วยลดFPและเพิ่มcommon TCP/UDP RecallเทียบRF11เดิม แต่FNรวมสูงขึ้นจาก2,209เป็น4,947 จึงไม่ใช่การดีขึ้นทุกตัววัดและยังไม่ผ่านguardsครบ



### 4.3 ค่าสำคัญของRF11mask/sqrt รุ่น10



| ตัววัด | ผล |

|---|---:|

| FPRเฉลี่ยheld | 1.294955% |

| FPRอุปกรณ์แย่สุด | 6.088207% |

| FPRrank blockแย่สุด | 12.195590% |

| Common TCP Recallตาม115featuresเดิม | 87.4201% |

| Common UDP Recallตาม115featuresเดิม | 76.7317% |

| Common TCP Recallเมื่อใช้referenceหลังmask | 87.3293% |

| Common UDP Recallเมื่อใช้referenceหลังmask | 76.2635% |

| Present-class macroF1ของชื่อคลาส | 98.2500% |

| ผ่านเกณฑ์FPRทั้งdevice/block | 13จาก20คู่ =65% |



เกณฑ์เดิมคือFPRรายอุปกรณ์ไม่เกิน1.2%และทุกblockไม่เกิน2% พร้อมเกณฑ์รักษาRecall/F1/coverage รุ่นนี้ยังไม่ผ่านทั้งหมด **65%เป็นสัดส่วนคู่ที่ผ่านข้อจำกัดFPR ไม่ใช่ความพร้อมใช้งานจริง65%**



กลุ่มcommon-unmatchedหมายถึงinputไม่ตรงกับtraining referencesที่ตรึงสำหรับการเปรียบเทียบ ไม่ได้ยืนยันว่าเป็นชนิดโจมตีใหม่หรือข้อมูลอิสระ จำนวนsupportของTCP/UDPกลุ่มเดิมรวมแถวต้นทางแบบไม่นับrotationซ้ำมี432/507แถว และกลุ่มหลังmaskมี429/497แถว จึงต้องระวังการสรุปจากกลุ่มเล็กด้วย



หลักฐานตัวเลข: [aggregateรุ่น13พร้อมcontrolเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/aggregate_summary.json) · [common-cohort metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_masked_weights_v13/common_summary.csv) · [ผลรุ่น12](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_max_features_v12/aggregate_summary.json) · [ผลการเลือกจริงรุ่น10](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_mask_v10/decisions.json)



## 5. ทำไมเหลือ5อุปกรณ์ และทำไมฝึกเพียง2,000แถว



**9อุปกรณ์ยังอยู่ครบ** จำนวน5เป็นบทบาทouter-trainหลังเพิ่มอุปกรณ์calibration ไม่ใช่จำนวนdatasetที่เหลือ ส่วนการฝึก3อุปกรณ์ในรอบล่าสุดเป็นinner diagnosticภายใน5ตัวนั้น โดยกันอีก1calibrationและ1heldออกจากfitแต่ละรอบ



เพดาน2,000แถวโจมตีต่อไฟล์เป็นค่าตั้งต้นจากPilotเพื่อควบคุมเวลา/RAMและคงการเปรียบเทียบ ไม่ใช่จำนวนที่พิสูจน์แล้วว่าเพียงพอ ข้อมูลปกติRFมีเพดาน20,000ต่ออุปกรณ์ แต่ในfold04/seed44ปรับให้สมดุลเหลือ13,113ต่ออุปกรณ์ตามตัวที่มีน้อยสุด



| ขอบเขตfold04/seed44 | จำนวนแถว |

|---|---:|

| valid rowsทั้งหมดของ5outer-train devices | 3,435,722 |

| actual RF trainที่เตรียมไว้รวม5อุปกรณ์ | 145,565 หรือ4.24% |

| actual RF trainที่แต่ละinner modelใช้จาก3อุปกรณ์ | 79,339–99,339 |



ข้อมูลส่วนที่เหลือไม่ได้หาย และถูกอ่านเพื่อตรวจcoverageในรุ่น14 แต่ไม่ได้ถูกนำไปfitทั้งหมด ข้อมูลที่มีบทบาทvalidation/testก็ไม่ถูกนำมาปะปนเพื่อเพิ่มจำนวนแถวฝึก



คำตอบเรื่อง“2,000แถวเพียงพอไหม” ณปัจจุบันคือ **ยังยืนยันไม่ได้สำหรับรุ่นสุดท้าย** ต้องแยกตรวจวิธีเลือกแถวกับปริมาณข้อมูล การเพิ่มsample weightsบนแถวเดิมไม่ทำให้โมเดลเห็นรูปแบบที่ไม่เคยถูกเลือกเข้าฝึก



## 6. อะไรยังคงเดิม และข้อจำกัดที่ต้องส่งต่อ



- งานของเราไม่ได้ลบแถวซ้ำหรือแก้labelในdatasetเพื่อปรับคะแนน การนำdatasetใหม่มาลงโดยผู้ใช้ได้รับการตรวจว่าเนื้อหาCSVตรงเดิม

- การmaskเป็นการเปลี่ยนinputภายในpipelineของcandidate ไม่ใช่การลบคอลัมน์จากCSV การเลือกแถวฝึกกับการแก้datasetต้นฉบับเป็นคนละเรื่อง

- ผล/โมเดลเก่าถูกเก็บแยก ไม่เขียนทับเมื่อทดลองรุ่นใหม่ การคงรุ่น10หมายถึงใช้เป็นcontrolต่อ

- ผล27fold/seedของbaselineเก่ากับpilot1foldของรุ่นใหม่มีขอบเขตต่างกัน ไม่ใช้ผลเก่ารับรองความเสถียรของmaskหรือweightsที่เพิ่งเพิ่ม

- เคยเห็นbinary testเก่าแล้ว รอบพัฒนาหลังจากนั้นไม่ใช่การยืนยันอิสระบนข้อมูลใหม่ ส่วนRF11maskล่าสุดยังไม่ได้ประเมินouter testเพิ่ม

- ที่มาของHH_jit/ตัวสกัดตรงรุ่น, feature compatibilityกับทราฟฟิกจริง, warm-up/reset, false alertsต่อเวลา, latency/throughputและshadow deploymentยังต้องมีหลักฐานสำหรับรุ่นที่จะใช้งานจริง

- การเลือกค่าตั้งRFทั้งหมดภายในinner-trainยังไม่เสร็จ ค่าตั้งที่ใช้มีประวัติการเลือกจากvalidationมาก่อน ต้องเปิดเผยข้อจำกัดนี้



## 7. งานที่ควรทำต่อจากจุดนี้



อัปเดต28ตุลาคม2026: ข้อเสนอเดิมเรื่อง coverage2k และ learning curve ทำแล้วในรุ่น15–16 ไม่ใช่งานที่ยังไม่เริ่ม



1. **เตรียม RF11 source diversity2เทียบ4เครื่อง** ตามแผนหลังรุ่น32 คุมแถวต่อคลาส/จำนวนรวม/feature/RF settings และให้ทั้งคู่มี CAL4source เหมือนกัน ตรึงวิธีเลือกแถวก่อนฝึก

2. ขั้นคำนวณCALข้อ2เสร็จแล้ว ขั้นประเมินEVALเป็นงานแยกหลังcutfreeze ต้องใช้cachedscores/rowsเดิมและcandidatecutsที่ตรึง คงprimary36/anchorA-source2CAL4/practical30CAL2พร้อมFPR/Recall/F1/supportguardsเดิมครบ ไม่ย้อนปรับcut/stress/control/selectorจากผล EVAL การผ่านCALไม่รับรองheldFPR/Recallหรือproduction [cutfreeze](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json)

3. ถ้า candidate ผ่านทั้งคู่เปรียบเทียบกับ control ที่กำหนดและฐานเดิม พร้อม FPR/Recall/F1 ครบ จึงตรวจหลาย folds/seeds โดยไม่ผ่อน guards ย้อนหลัง

4. ก่อนอ้างใช้งานจริง ต้องมีการทดสอบที่เปิดเผยประวัติการใช้ข้อมูลเดิม และหา recording/dataset อิสระเพิ่มเติม พร้อมยืนยัน extractor และ replay/shadow/latency/throughput/ภาระคำเตือน



สถานะปัจจุบันคือ **ต้นแบบวิจัยที่ผ่านการพัฒนาและวินิจฉัยหลายรอบ แต่หัวข้อความเสถียรและการรับรองใช้งานจริงยังไม่เสร็จ** ยังไม่มีเปอร์เซ็นต์ความพร้อมproductionที่คำนวณอย่างน่าเชื่อถือจากผลเหล่านี้



ข้อเสนอเดิมที่ทดลองแล้วรุ่น34: [RF11 source diversity หลังรุ่น32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/NEXT_EXPERIMENT_PLAN_TH.md) · สถานะปัจจุบัน: [LATEST_STATUS_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/status/LATEST_STATUS_TH.md) ส่วนข้อเสนอหลังรุ่น14และ TOPIC1 ฉบับเดิมเก็บไว้เป็นบริบทย้อนหลัง



## 8. วิธีใช้บันทึกนี้เมื่อกลับมาทำต่อ



เริ่มจาก [สรุปทั้งแชท](#chat-summary-20261028) และ [ตารางผลล่าสุด](#latest-results-20261028) อ่านส่วน3เพื่อดูสิ่งที่เก็บ/ไม่เลือก ส่วน4เป็นตัวเลขของรุ่น10ในบริบทเดิม และส่วน7คือข้อเสนอล่าสุด เอกสารรายงานเก่าบางไฟล์มีคำว่า “ยังไม่เริ่ม” ตามสถานะเมื่อจัดทำ ให้ใช้ลำดับเหตุการณ์และสรุปปัจจุบันประกอบ



ศัพท์ที่ใช้บ่อย: FP=ปกติที่เตือนผิด, FN=โจมตีที่พลาด, FPR=สัดส่วนปกติที่เตือนผิด, Recall=สัดส่วนโจมตีที่ตรวจพบ, cutoff=จุดตัดแจ้งเตือน, mask=ตั้งfeatureบางคอลัมน์เป็น0ในpipeline, seed=ค่าควบคุมการสุ่ม, fit/cal/held=ข้อมูลฝึก/เลือกจุดตัด/ตรวจผลที่แยกอุปกรณ์กัน



การจัดทำและอัปเดตบันทึกเป็นงานเอกสาร ไม่เริ่มการฝึกใหม่หรือเปลี่ยน dataset/โมเดล/จุดตัดจากการแก้ History



## 9. การจัดโครงสร้างเอกสารหลังสรุปประวัติ



ย้ายเอกสารจากrootเพิ่ม32ไฟล์เข้าdocs/plans,protocols,status,history และนำไฟล์ทางเข้าเดิม3ไฟล์ออก คู่มือ/คำศัพท์/ประวัติอยู่ในdocsแล้ว ระดับrootเหลือMarkdownเพียงREADME เพิ่มproject.pyเพื่อรองรับโปรแกรมเก่าที่ผูกpathเอกสารไว้ ไม่ฝึกใหม่หรือแก้โมเดล/dataset ส่วนรายงานที่ตรึงในresultsยังอยู่เดิมและเผยแพร่ฉบับอ่านพร้อมลิงก์ใหม่ในdocs/reports



[รายละเอียดการย้ายจริงและวิธีรันใหม่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v2/REPORT_TH.md)



## 10. รวมหมวดโค้ด ชุดทดสอบ และmetadata



ย้ายโค้ด20กลุ่มและtests21กลุ่มพร้อมtoolingเข้าsrc/testsตามหน้าที่ ย้ายentry scripts7ไฟล์และmetadata/config/reference4ไฟล์ เก็บraw datasetและartifactของผลเดิมที่เดิม รักษาsourcebytesและชื่อmoduleของโมเดลเก่าผ่านproject.py ไม่มีการฝึกหรือทำนายใหม่จากdatasetในงานจัดโครงสร้าง



[รายละเอียดโครงสร้างและผลตรวจ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/organization/migration_v3/REPORT_TH.md)





## เพิ่มเติม27ตุลาคม2026 — ขั้น1เลือกแถวTCP/UDP รุ่น15



เปลี่ยนเฉพาะตัวอย่างฝึกTCP/UDP โดยสลับ976แถวรวม10sourcefilesให้ครอบคลุมรูปแบบหลังmask ทุกไฟล์ยัง2,000แถวและใช้ค่าตั้งRFเดิม ฝึก10RF11/20device scores/20ทิศทางภายในouter-train5อุปกรณ์ ไม่เปลี่ยนCSV/labels/AE/โมเดลเก่า



FPRเฉลี่ย1.295→1.069%,worstdevice6.088→5.223%,worstblock12.196→11.400%,FP9,091→7,267,FN4,947→4,018,typeF198.250→98.302% ผลรวมFP/FNนับแถวเดิมซ้ำข้ามroutes



คงรุ่น10เพราะabsoluteFPRยังไม่ผ่าน จำนวนทิศทางผ่านFPRทั้งสองเงื่อนไข13→12/20 กลุ่มTCP/UDPที่ยังไม่ตรงactualtrainทั้งสองรุ่นหลังmaskเหลือ2/1แถว และMirai scanบางกลุ่มเสียRecallเกินmargin เก็บcandidateรุ่น15เป็นผลทดลอง ไม่แทนรุ่นอ้างอิง ไม่ขยายfolds/seedsหรือเริ่มข้อ2อัตโนมัติ



ตรวจรับคะแนนเต็มซ้ำ20ชุด/270fit-source groups/3,000trees/100calibration blocksผ่าน ซ่อมเฉพาะlocal variableในสำเนาauditที่เก็บdiff/SHAโดยคงsourceที่ตรึงไว้ และเลื่อนlegendกราฟโดยเก็บรูปเดิม ไม่มีการฝึกซ้ำจากการซ่อมตัวตรวจ



ข้อ2ที่แนะนำคือlearning curveของรุ่น10/วิธีสุ่มเดิม เทียบ2,000/5,000/10,000แถวต่อไฟล์โจมตี คงbenignและค่าตั้งอื่น เพื่อแยกผลจำนวนจากผลวิธีเลือก ยังไม่เริ่มฝึก



[ผลและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15/EXPERIMENT_REPORT_TH.md) · [ความพร้อมข้อ2](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15/STEP2_READINESS_TH.md)





## เพิ่มเติม27ตุลาคม2026 — ข้อ2learning curveรุ่น16





**เพิ่มข้อมูลช่วยให้ตรวจพบโจมตีได้มากขึ้น แต่การเตือนผิดข้ามอุปกรณ์เพิ่ม จึงคงรุ่น10/2,000แถวเป็นฐานอ้างอิง และเก็บรุ่น10,000แถวเป็นตัวทดลองเพื่อวิเคราะห์ต่อ**



#### ทดลองอะไร



เทียบ2,000/5,000/10,000แถวต่อไฟล์โจมตี ด้วยการสุ่มเพิ่มจากแถวที่ยังไม่ถูกเลือก ชุดใหญ่เก็บชุดเล็กไว้ครบ คงแถวปกติ/ค่าตั้งRF/mask/วิธีcalibrationเดิม ไม่ใช้coverage samplingรุ่น15 ฝึกใหม่20โมเดลและคะแนนใหม่40ชุด ใช้control10โมเดลเดิม พร้อมวัดscorecontrolใหม่20ชุด ภายในouter-train5อุปกรณ์ ไม่เปิดouter validation/test ไม่แก้CSV/labels/AEหรือโมเดลเก่า



#### ผลที่ได้



| Capต่อไฟล์โจมตี | FPRเฉลี่ย | FPRdeviceแย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | F1ชื่อคลาส | ผ่านFPRทั้งคู่ |

|---|---:|---:|---:|---:|---:|---:|---:|

| 2,000 | 1.295% | 6.088% | 12.196% | 9,091 | 4,947 | 98.250% | 13/20 |

| 5,000 | 1.788% | 10.738% | 15.072% | 11,853 | 4,069 | 98.303% | 13/20 |

| 10,000 | 1.401% | 8.539% | 14.314% | 10,443 | 2,720 | 98.352% | 12/20 |



*FP/FNรวมข้ามทิศทางนับแถวเดิมซ้ำ ไม่ใช่จำนวนเหตุการณ์อิสระ F1ชื่อคลาสไม่ใช่เปอร์เซ็นต์พร้อมใช้งานจริง



#### แปลผลแบบมือใหม่



10,000แถวลดโจมตีที่พลาดจาก4,947เหลือ2,720ครั้งประมาณ45.0% และFNลดครบ20/20ทิศทาง แต่ปกติที่เตือนผิดเพิ่ม9,091เป็น10,443ครั้งประมาณ14.9% FPRแย่สุดเพิ่ม6.088เป็น8.539% เกินเกณฑ์1.2% ส่วนblockแย่สุด14.314%ยังเกิน2% จึงแลกข้อผิดพลาดชนิดหนึ่งกับอีกชนิดหนึ่ง



ผลดีไม่ได้เกิดเฉพาะแถวที่ตรงtrainใหม่: บนแถวที่ยังไม่ตรงtrainทุกขนาดหลังmaskชุดเดียวกัน TCP308แถว Recallเฉลี่ย89.788เป็น91.913% และUDP346แถว77.678เป็น87.563% มีsupportถึง20ใน5อุปกรณ์ทั้งสองคลาส จึงมีหลักฐานนำร่องว่าการเพิ่มข้อมูลช่วยบางด้านจริง แต่บางคู่ยังเสียRecallเกินเกณฑ์เดิม



5,000แถวมีFP11,853และFN4,069;FPRเฉลี่ย1.788% ส่วน10,000FPRเฉลี่ย1.401%ยังสูงกว่า2,000ที่1.295% จำนวนแถวมากขึ้นจึงไม่ได้ทำให้ทุกค่าดีขึ้นตามลำดับ ขนาด2,000ยังเป็นbaselineนำร่อง ไม่ใช่ข้อพิสูจน์ว่าเพียงพอต่อproduction



#### ต้นทุนที่ต้องแลก



| Cap | แถวฝึกจริงต่อโมเดล | เวลาฝึกมัธยฐานวินาที | RAMfitworkerมัธยฐานMiB | โมเดลมัธยฐานMiB | scoreวินาทีต่อ100kแถว |

|---|---:|---:|---:|---:|---:|

| 2,000 | 79,339–99,339 | 19.14 (วัดในรุ่น10) | N/A | 5.348 | 1.030 |

| 5,000 | 139,339–189,339 | 35.09 | 757.8 | 7.230 | 1.044 |

| 10,000 | 239,339–339,339 | 62.70 | 1095.9 | 9.103 | 1.060 |



2kไม่ฝึกซ้ำ เวลาfitเป็นhistoricalจึงเทียบต้นทุนแบบควบคุมเวลาเดียวกันไม่ได้ RAMfitเดิมไม่มีค่าจึงN/A ส่วนscoreทุกขนาดวัดใหม่ในworkerแยกเหมือนกัน RAMคือworking setรวมimports/model/input รายละเอียดนิยามอยู่ในรายงาน ไม่รวมpacket extraction



#### ควรทำอะไรต่อและเพราะอะไร



แนะนำตรวจแถวปกติที่กลายเป็นเตือนผิดเพิ่มเมื่อเปลี่ยนจาก2,000เป็น10,000 โดยเริ่มคู่Danminiตั้งจุดตัด→Samsungประเมิน และคู่ที่FPRยังสูง เปรียบเทียบคะแนนbenign,จุดตัดที่calibrationเลือก และความครอบคลุมbenignในfit ใช้คะแนนและโมเดลที่บันทึกไว้ได้ทันที

เพราะ10,000ช่วยลดFNแล้ว แต่คอขวดที่ขัดขวางการเลือกคือFPและการถ่ายโอนคะแนนปกติ การตรวจนี้จะแยกว่าควรเพิ่มตัวแทนbenignหรือปรับวิธีcalibration/คะแนนในรอบถัดไป จึงค่อยตรึงการเปลี่ยนหนึ่งปัจจัยก่อนฝึกใหม่ ยังไม่ขยายfolds/seedsจนpilotผ่านเกณฑ์เดิม



ขั้น2ไม่ต้องเริ่มใหม่ ไม่มีการเริ่มทดลองขั้นถัดไปหรือเปลี่ยนรุ่นอ้างอิงอัตโนมัติ



ตรวจรับผ่าน: 20โมเดลใหม่/6,000ต้นไม้/60คะแนนเต็มที่ทำซ้ำ/200calibration blocks และ6,160class counts



[รายละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/EXPERIMENT_REPORT_TH.md) · [การตีความและงานต่อ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/INTERPRETATION_TH.md) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/integrity.json) · [ปิดงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/completion.json)





[รายงานต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/EXPERIMENT_REPORT_TH.md)





## เพิ่มเติม27ตุลาคม2026 — วินิจฉัยbenignรุ่น17





27ตุลาคม2026 · ตรวจครบ20ทิศทางและตรวจรับผ่าน · ใช้ผลเดิมจากรุ่น16 ไม่มีการฝึกโมเดล/ทำนายโมเดล/เลือกจุดตัดใช้งานใหม่



**ปัญหาหลักที่พบคือรุ่น10,000ให้คะแนนโจมตีสูงขึ้นกับข้อมูลปกติบางรูปแบบ และจุดตัดจากอุปกรณ์หนึ่งควบคุมการเตือนผิดของอีกอุปกรณ์ไม่ได้ดีพอ ยังไม่มีหลักฐานว่าการเพิ่มจำนวนbenignแบบเดิมอย่างเดียวจะแก้ได้**



#### เกิดอะไรขึ้นกับแถวปกติ



| เมื่อเปลี่ยนรุ่น2,000→10,000 | รวม20ทิศทาง* | คู่Danminiตั้งจุดตัด→Samsungประเมิน |

|---|---:|---:|

| เดิมทายถูก แต่ใหม่เตือนผิด | 2,619 | 1,615 |

| เดิมเตือนผิด แต่ใหม่ทายถูก | 1,267 | 337 |

| ทั้งสองรุ่นยังเตือนผิด | 7,824 | 2,838 |

| เตือนผิดเพิ่มสุทธิ | **1,352** | **1,278** |



*รวมข้ามทิศทางมีแถวเดิมถูกใช้ซ้ำ ไม่ใช่จำนวนเหตุการณ์อิสระ คู่หลักมีข้อมูลปกติ52,150แถว



#### สาเหตุที่หลักฐานรองรับ



1. **คะแนนปกติข้ามอุปกรณ์ต่างกันมาก:** ที่จุดตัดรุ่น10k=0.163333 ข้อมูลปกติDanminiเตือนผิด0.450% แต่Samsung8.539% แถวที่เพิ่งเตือนผิด1,615แถวมีคะแนนมัธยฐาน0.036667→0.213333 ส่วนจุดตัดเองก็สูงขึ้น0.083333→0.163333 จึงไม่ใช่การลดตัวเลขจุดตัดจนเตือนง่ายขึ้น

2. **กลุ่มFPใหม่ไม่ได้พ้นช่วงค่าฝึก:** ทั้ง1,615แถวมีactivefeatures85คอลัมน์อยู่ในmin–maxของbenignที่ใช้ฝึก และของfullbenignpoolfit3ทั้งหมด อย่างไรก็ตามไม่มีแถวใดตรงรูปแบบinputbenignฝึกทั้งเวกเตอร์พอดี ข้อนี้ชี้ให้ตรวจการเรียนรู้รูปแบบร่วม/ขอบเขตตัดสินใจ ไม่ได้พิสูจน์ว่าโมเดลเห็นแถวเหล่านี้แล้วหรือว่าฝึกbenignเพิ่มจะไม่มีประโยชน์

3. **Featuresบางค่าเป็นศูนย์บ่อยในFPใหม่:** HH_jit_L5_varianceเป็นศูนย์98.51%ในFPใหม่ เทียบ47.96%ในกลุ่มที่ยังทายถูก แต่fitbenignเองก็มีศูนย์74.51%แล้ว ความต่างนี้เป็นassociation ไม่ใช่ข้อพิสูจน์ว่าfeatureนี้ทำให้ผิดหรือควรถอดออก อันดับgap/IQRบางตัวใหญ่มากเพราะIQRเกือบศูนย์

4. **เพิ่มcapbenignเฉย ๆ มีข้อจำกัด:** โปรแกรมเดิมเลือกbenignเท่ากัน13,113แถวต่ออุปกรณ์ตามแหล่งที่มีน้อยสุด การเพิ่มตัวเลขcapอย่างเดียวภายใต้กฎเดิมจึงยังได้13,113เท่าเดิม ส่วนclass_weight=balanced_subsampleยังให้น้ำหนักbenignประมาณ9.09%ในทั้งรุ่น2kและ10k ไม่ได้เกิดbugสัดส่วนน้ำหนักเมื่อเพิ่มแถวโจมตี



#### ควรทำอะไรต่อ



**แนะนำการทดลองหนึ่งปัจจัย: เพิ่มน้ำหนักbenignเป็น2เท่าบนแถวฝึก10kชุดเดิม** เทียบกับ10kเดิมและฐานรุ่น10/2k โดยคงRF parameters,mask,labels,row IDsและกฎเลือกจุดตัดเดิม เพื่อทดสอบว่าลดFPได้โดยยังรักษาประโยชน์การลดFNของ10kหรือไม่



นี่เป็นสมมติฐานให้ทดลอง ไม่ใช่ผลว่าดีขึ้นแล้ว ต้องตรวจRecallของTCP/UDP/Mirai,FNและFPRทุกคู่ตามเกณฑ์เดิม น้ำหนักbenignเพิ่มอาจทำให้พลาดโจมตีเพิ่มหรือถูกชดเชยเมื่อcalibrateใหม่ได้ อ่าน [กรอบทดลองถัดไปและเหตุผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/NEXT_EXPERIMENT_PROPOSAL_TH.md)



ยังคงรุ่น10เป็นฐานวิจัย ไม่ได้เริ่มทดลอง2เท่า ไม่เปลี่ยนโมเดลหรือdataset และยังไม่ขยายหลายfolds/seedsจนpilotผ่าน



#### ดูแถวตัวอย่างได้ที่ไหน



- [ตัวอย่าง48แถว พร้อมคะแนน จุดตัด และ115features](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/examples_primary.csv)

- [ค่าข้อความตัวเลขจากCSVต้นฉบับ พร้อมชื่อไฟล์และเลขบรรทัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/examples_primary_raw_strings.csv)

- [รายงานละเอียดและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/DIAGNOSTIC_REPORT_TH.md)

- [การตีความและข้อจำกัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/INTERPRETATION_TH.md)

- [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/integrity.json)



ตรวจรับ60ชุดคะแนนปกติเดิม/300calibration blocks/160coverage vectors/48แถวCSVตรงต้นฉบับ Source/dataset/โมเดลและผลรุ่น16เดิมคงเดิม





## เพิ่มเติม27ตุลาคม2026 — benignweight2รุ่น18





**ทดลอง benign น้ำหนัก 2 บนแถว 10k เดิมเสร็จแล้ว: ผลโดยรวมแย่กว่า 10k เดิม จึงไม่รับรุ่นนี้และคงรุ่นอ้างอิง 2k เดิมไว้**



#### ทดลองอะไร



คงแถวฝึก10kของรุ่น16ทุกแถว รวมbenign39,339แถวต่อfitset เปลี่ยนเฉพาะsample_weightเป็นbenign2/attack1 ไม่คัดแถวใหม่หรือทำสำเนา คงRF parameters/mask/สูตรclass_weightbalanced_subsampleและกฎcalibrationเดิม ตรวจผลกับทั้ง10kcontrolและฐาน2k ภายในoriginal-train5อุปกรณ์



#### ผลที่ได้



| รุ่น | FPRเฉลี่ย | FPRdeviceแย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | F1ชื่อคลาส | ผ่านFPRทั้งคู่ |

|---|---:|---:|---:|---:|---:|---:|---:|

| 2kฐานรุ่น10 | 1.295% | 6.088% | 12.196% | 9,091 | 4,947 | 98.250% | 13/20 |

| 10kเดิม | 1.401% | 8.539% | 14.314% | 10,443 | 2,720 | 98.352% | 12/20 |

| 10k benign×2 | 3.968% | 55.669% | 63.380% | 20,814 | 3,132 | 98.330% | 14/20 |



*FP/FNรวมข้ามroutesนับแถวเดิมซ้ำ ไม่ใช่เหตุการณ์อิสระ FPR/Recallเฉลี่ยตามอุปกรณ์ F1นี้เป็นคะแนนตั้งชื่อคลาส ไม่ใช่เปอร์เซ็นต์พร้อมใช้งานจริง



#### แปลผลแบบมือใหม่



Benign คือทราฟฟิกปกติ การเพิ่มน้ำหนักเป็น 2 หมายถึงให้ความสำคัญกับแถวปกติระหว่างฝึกมากขึ้น โดยจำนวนแถว ลำดับแถว และป้ายกำกับเดิมไม่เปลี่ยน ไม่ได้ทำสำเนาแถวหรือแก้ dataset



เทียบกับ 10k เดิม: FPR เฉลี่ยเพิ่มจาก 1.401% เป็น 3.968%; FP หรือแถวปกติที่เตือนผิดเพิ่มจาก 10,443 เป็น 20,814; FN หรือแถวโจมตีที่ไม่ถูกเตือนเพิ่มจาก 2,720 เป็น 3,132 การเพิ่มน้ำหนักครั้งนี้จึงเสียทั้งการเตือนผิดและการตรวจจับโดยรวม



แม้คู่ที่ผ่านข้อจำกัด FPR ทั้งสองข้อเพิ่มจาก 12/20 เป็น 14/20 แต่คู่ Danmini→SimpleHome แย่ลงมาก: FPR 4.337%→55.669% ตัวเลขผ่าน 14/20 จึงใช้สรุปว่ารุ่นใหม่ดีกว่าหรือพร้อมใช้งาน 70% ไม่ได้



น้ำหนักถูกส่งถึงโมเดลจริง แต่การฝึกใหม่เปลี่ยนการแบ่งกิ่งและคะแนนไม่เหมือนกันระหว่างอุปกรณ์ จากนั้นจุดตัดยังถูกเลือกใหม่บนอุปกรณ์ต้นทางตามกฎเดิม จึงไม่รับประกันว่าคะแนนปกติของอุปกรณ์ปลายทางจะต่ำลง ผลตรวจน้ำหนักแยกจากผลตรวจคุณภาพ



เทียบกับรุ่นอ้างอิง 2k รุ่นทดลองตรวจพบโจมตีมากขึ้นทุกคู่ แต่เตือนผิดมากขึ้น 13 จาก 20 คู่และไม่ผ่านเกณฑ์รักษาคุณภาพโดยรวม จึงยังใช้ 2k เป็นฐานวิจัย ทั้งสามรุ่นยังไม่ใช่โมเดลที่ยืนยันพร้อมใช้งานจริง



#### น้ำหนักถูกใช้จริงหรือไม่



ตรวจrootmassครบ3,000ต้นไม้และคำนวณbootstrapcounts×sampleweight×classweightอิสระ30ต้นผ่าน Benignมีnormalizedeffectiveclassmass≈16.67%ตาม2/(2+10) เทียบcontrolเดิม≈9.09%ตาม1/11 เป็นน้ำหนักสัมพัทธ์ในการฝึก ไม่ใช่จำนวนแถวเพิ่มและไม่ใช่ความน่าจะเป็นbenignในทราฟฟิกจริง



#### ต้นทุน



| รุ่น | เวลาfitมัธยฐานวินาที | peakfitworkerMiB | โมเดลMiB | scoreวินาทีต่อ100kแถว |

|---|---:|---:|---:|---:|

| 2kฐานรุ่น10 | 19.14 | N/A | 5.348 | 1.030 |

| 10kเดิม | 62.70 | 1095.9 | 9.103 | 1.060 |

| 10k benign×2 | 62.31 | 1100.1 | 9.065 | 1.046 |



Controlsใช้ค่าประวัติรุ่น10/16 ไม่ได้fitใหม่พร้อมกัน RAMfit2kไม่มีค่าจึงN/A Candidateใช้freshworkersนิยามเดียวกับรุ่น16 PeakRSSรวมimports/input/model/การตรวจตามขั้นงาน ไม่รวมpacketextractionหรือweb



#### การเลือกและขั้นถัดไป



ตัวเลือกตามกฎที่ตรึงไว้ยังเป็น mask_mih (2k รุ่น10); ไม่มี qualified candidate รุ่น benign×2 ไม่ผ่านข้อจำกัด FPR และรักษา Recall ของกลุ่มที่ไม่ซ้ำแถวฝึกเทียบ 10k ไม่ครบ รวมถึง TCP/UDP และ mirai_scan ในบางคู่ ไม่เปลี่ยน CURRENT_RESEARCH_REFERENCE และไม่ลดเกณฑ์เพื่อให้ผลผ่าน



ขั้นถัดไปที่แนะนำ: ตรวจการกระจายคะแนนและการถ่ายโอนจุดตัดของคู่ Danmini→SimpleHome (fit_06) เป็นอันดับแรก โดยใช้โมเดลและคะแนนที่มีอยู่ เทียบกับคู่ Danmini→Samsung ก่อนกำหนดการทดลองใหม่



เหตุผล: fit_06 มี FP เพิ่มจาก 847 เป็น 10,871 แถว คิดเป็น 10,024 จาก FP สุทธิที่เพิ่ม 10,371 แถวเมื่อเทียบ 10k (96.65%) มัธยฐานคะแนนปกติของ SimpleHome สูงกว่าจุดตัดใหม่ แต่คะแนนต้นทางยังผ่านงบ FPR จึงควรแยกผลการเปลี่ยนคะแนนออกจากผลจุดตัดและตรวจกลุ่มแถวที่ได้รับผล ก่อนเลือกว่าจะปรับ calibration หรือวิธีฝึก ไม่ควรเพิ่มน้ำหนักต่อหรือขยาย folds/seeds จากรุ่นที่ยังไม่ผ่านนำร่อง การวิเคราะห์จุดตัดทางเลือกต้องเป็นเชิงวินิจฉัย ห้ามนำ held labels ไปเลือกจุดตัดใช้งาน



ยังไม่เริ่มทดลองขั้นถัดไป ไม่ขยายfolds/seedsหรือเปลี่ยนCURRENT_RESEARCH_REFERENCEอัตโนมัติ Dataset/labels/AEและโมเดลเก่าคงเดิม



ตรวจรับผ่าน10โมเดลใหม่/20fullscoresที่ทำซ้ำ/3,000ต้นไม้/100calibrationblocks/6,160classcounts



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/EXPERIMENT_REPORT_TH.md) · [การตีความ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/INTERPRETATION_TH.md) · [รายคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/paired_route_checks.csv) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/integrity.json) · [สถานะปิดงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/completion.json)





## เพิ่มเติม27ตุลาคม2026 — ตรวจคะแนนและจุดตัดรุ่น19



### สรุปตรวจคะแนนและจุดตัด — รุ่น19



**ข้อ1เสร็จแล้ว: ปัญหามีทั้งคะแนนปกติเปลี่ยนเมื่อข้ามอุปกรณ์ และคะแนนโจมตีบางกลุ่มทับซ้อนกับข้อมูลปกติ ปรับจุดตัดอย่างเดียวบนคะแนนเดิมยังผ่านเงื่อนไขทั้งหมดที่ตรวจไม่ได้**



ตรวจ2คู่ × 3รุ่น จาก12ชุดคะแนนเดิม ไม่มีการฝึกใหม่ คงรุ่นอ้างอิง2kและใช้10kเดิมเป็นฐานพัฒนาต่อ



#### ถ้ายกจุดตัดเพื่อลดการเตือนผิดจะเกิดอะไรขึ้น



ตารางนี้ใช้10kเดิม จุดตัดใหม่มาจากข้อมูลปลายทางเพื่อวินิจฉัยขีดจำกัดเท่านั้น ไม่ได้นำไปตั้งใช้งาน



| คู่จากDanmini | อัตราเตือนผิดเดิม→เชิงวินิจฉัย | FPเดิม→เชิงวินิจฉัย | FNเดิม→เชิงวินิจฉัย |

|---|---:|---:|---:|

| Samsung | 8.539%→0.884% | 4,453→461 | 5→8 |

| SimpleHome | 4.337%→0.722% | 847→141 | 7→78 |



FP คือแถวปกติที่เตือนผิด; FN คือแถวโจมตีที่ไม่ถูกเตือน การยกจุดตัดทำให้เตือนยากขึ้นจึงลดFPได้ แต่โจมตีบางส่วนก็หลุดไปด้วย



ตัวอย่างกลุ่มที่ไม่ตรงแถวฝึกหลังmask: Samsung TCPตรวจพบ64/66→62/66; SimpleHome TCP58/60→52/60, UDP65/68→57/68 และmirai_scan192/192→177/192 จึงไม่ควรดูเฉพาะคะแนนรวมที่สูง



ตรวจขอบเขตทางตัวเลขแล้ว 10kทั้งสองคู่ไม่มีช่วงจุดตัดที่คุมFPตามเกณฑ์เดิมและรักษาจำนวนตรวจจับรายกลุ่มเทียบ2kหรือ10kได้ตามmarginที่ตรวจ ไม่ได้หมายความว่าทุกโมเดลทำไม่ได้ แต่หมายความว่าควรพัฒนาคะแนนเพิ่มก่อนคาดหวังให้thresholdอย่างเดียวแก้ครบ



ข้อจำกัดFPRคือรายอุปกรณ์<=1.2%และทุกrank block<=2% กลุ่มใหม่TCP/UDPมีจำนวน60–72แถวต่อคู่ การเสีย1แถวมีผลราว1.4–1.7จุดเปอร์เซ็นต์ ข้อสรุปจำกัดที่สองคู่/fold04/seed44 ไม่ใช่การรับรองผลทุกอุปกรณ์



#### ขั้นถัดไปที่แนะนำ



ตรวจลักษณะและความครอบคลุมข้อมูลฝึกของกลุ่มปกติที่FPกับโจมตีTCP/UDPและmirai_scanที่คะแนนต่ำ เพื่อออกแบบการปรับคะแนนบน10kเพียงปัจจัยเดียว เช่นนโยบายเลือกbenignให้หลากหลายขึ้นจากสามอุปกรณ์ฝึก ยังไม่ไล่น้ำหนักหรือเปลี่ยนจุดตัดจากข้อมูลปลายทาง



งานนี้ยังไม่ได้เริ่มfitขั้นต่อไป Dataset/labels/AE/โมเดลเก่า/currentreferenceและthresholdใช้งานคงเดิม



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/DIAGNOSTIC_REPORT_TH.md) · [ตัวอย่างแถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/examples.csv) · [กลุ่มที่เปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/transitions.csv) · [ขอบเขตจุดตัด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/threshold_bounds.json) · [ตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/integrity.json)





## เพิ่มเติม27ตุลาคม2026 — ตรวจfeatures/coverageรุ่น20



### สรุปตรวจ features และข้อมูลฝึก — รุ่น20



**ตรวจเสร็จแล้ว พบว่าตัวอย่างโจมตีบางรูปแบบยังไม่ถูกเลือกเข้าฝึก และข้อมูลปกติที่เตือนผิดมีfeaturesต่างจากข้อมูลปกติที่โมเดลเห็น**



ใช้10kเดิมตรวจSamsungและSimpleHome ไม่ฝึกโมเดลใหม่ ไม่แก้dataset คง2kเป็นรุ่นอ้างอิง



#### สิ่งที่พบ



1. **แถวเยอะยังไม่แปลว่ารูปแบบครบ:** โจมตีที่พลาดหรือเสี่ยงหลุด40แถว มี39แถวที่มี115ค่าตรงกับsame-classข้อมูลเต็มจากสามอุปกรณ์ฝึก แต่รูปแบบเหล่านี้ยังไม่ได้ถูกเลือกเข้า10k ตัวอย่างTCP30,000แถวรวม3อุปกรณ์มีเพียง25–31รูปแบบหลังmask เทียบ98–100รูปแบบที่มีอยู่จริงในfit3



40แถวนี้มีFNจริง9แถวและTPที่หลุดเมื่อยกจุดตัดเชิงวินิจฉัย31แถว ไม่ใช่40แถวที่โมเดลพลาดอยู่แล้ว กลุ่มย่อยมี2–15แถวจึงยังเล็ก



2. **ข้อมูลปกติที่เตือนผิดไม่ได้ขาดแค่จำนวน:** SamsungมีFP4,453แถว ไม่มีแถวใดตรงfullbenignpattern; SimpleHome847แถวตรงเพียง2แถว บางFPพ้นช่วงค่าที่benignฝึกเต็มเคยมี และบางFPอยู่ในช่วงทุกfeatureแต่เป็นการจับคู่ค่าที่ไม่เคยเห็น เพิ่มbenignจากpoolเดิมอย่างเดียวจึงยังไม่รับประกันว่าจะแก้ได้



3. **HH_jit_L0.01_meanควรทดสอบอิทธิพลอย่างจำกัด:** กลุ่มbenignที่เตือนผิดมีค่ามัธยฐานประมาณ391,083บนSamsungและ90,645บนSimpleHome เทียบประมาณ15และ25ในกลุ่มทายถูก Featureนี้ต่างเด่นทั้งสองคู่และRFใช้จริงมาก แต่ความสัมพันธ์ยังไม่พิสูจน์ว่าเป็นสาเหตุหรือควรลบถาวร



#### ควรทำอะไรต่อ



เสนอทดลอง ablation เฉพาะ HH_jit_L0.01_mean บนแถว10kเดิมหนึ่งปัจจัย โดยmaskคอลัมน์นี้เพิ่มในpipelineทดลองทั้งfit/score คง115input columns/แถว/ค่าตั้ง/weights/กฎcalibrationเดิม ไม่ลบคอลัมน์จากCSV และยังไม่เริ่มfitในงานนี้



เพราะfeatureนี้ต่างระหว่างbenign FPกับTNเด่นสอดคล้องทั้งสองคู่และRFใช้จริงมาก ขณะขยายfullbenignpoolไม่ได้ทำให้กลุ่มFPใกล้benignขึ้นมากในระยะทางที่ตรวจ แต่associationยังไม่พิสูจน์ว่าเป็นสาเหตุ การmaskอาจทำRecallเสีย จึงต้องวัดเทียบทั้ง2kและ10kด้วยเกณฑ์เดิมก่อนรับหรือปฏิเสธ



การเพิ่มความครอบคลุมรูปแบบโจมตีเป็นอีกการทดลองที่ต้องแยกกัน รุ่น15เคยทดลองแล้วและพบว่าคะแนนดีขึ้นส่วนหนึ่งเพราะแถวประเมินกลายเป็นรูปแบบที่ตรงtrain จึงต้องตรวจกลุ่มที่ยังใหม่จริงและจำนวนแถวให้พอก่อนอ้างว่าดีขึ้น ไม่รวมสองการปรับพร้อมกัน



ขั้นตรวจครั้งนี้เสร็จแล้ว แต่โมเดลยังไม่ได้ดีขึ้นจากการฝึกใหม่ Currentreference2k, dataset,AEและthresholdใช้งานยังเหมือนเดิม



[รายงานละเอียดและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/DIAGNOSTIC_REPORT_TH.md) · [ตัวอย่างfeatures](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/examples_float32_features.csv) · [39matchesพร้อมตำแหน่งข้อมูลฝึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/exact_attack_examples.csv) · [รายคลาส/ไฟล์ฝึก](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/training_inventory.csv) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/integrity.json)





## เพิ่มเติม27ตุลาคม2026 — ปิดHH_jit_L0.01_meanรุ่น21





**ทดลองปิด HH_jit_L0.01_mean บนแถว10kเดิมเสร็จแล้ว: ผลโดยรวมแย่กว่า10kเดิม จึงไม่รับรุ่นนี้ เก็บfeatureนี้ไว้ในโมเดลเดิมและคง2kรุ่น10เป็นรุ่นอ้างอิง**



#### ทดลองอะไร



คงแถว10kรุ่น16ทุกแถว/labels/order/RFparameters/seed/class_weightbalanced_subsampleเดิม ไม่เพิ่มsampleweight เปลี่ยนเฉพาะmaskfeatureindex78 HH_jit_L0.01_meanเพิ่มจากMI_dir/H30คอลัมน์เป็น31คอลัมน์ ทั้งfit/scoreในpipeline คง115inputcolumns ข้อมูลRFเห็นจริง84มิติ ไม่แก้CSV



#### ผลที่ได้



| รุ่น | FPRเฉลี่ย | FPRdeviceแย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | F1ชื่อคลาส | ผ่านFPRทั้งคู่ |

|---|---:|---:|---:|---:|---:|---:|---:|

| 2kรุ่นอ้างอิง | 1.295% | 6.088% | 12.196% | 9,091 | 4,947 | 98.250% | 13/20 |

| 10kเดิม | 1.401% | 8.539% | 14.314% | 10,443 | 2,720 | 98.352% | 12/20 |

| 10kปิดjittermean | 3.894% | 56.334% | 63.431% | 19,488 | 3,262 | 98.343% | 12/20 |



*FP/FNนับแถวเดิมซ้ำข้ามทิศทาง ไม่ใช่เหตุการณ์อิสระ FPR/Recallเฉลี่ยตามอุปกรณ์ F1นี้วัดการตั้งชื่อคลาส ไม่ใช่เปอร์เซ็นต์พร้อมใช้งานจริง



#### แปลผลแบบมือใหม่



Ablation คือการปิดfeatureเพื่อทดลองวัดผล ครั้งนี้ปิดเฉพาะHH_jit_L0.01_meanเพิ่มในpipelineทดลอง คงแถว10kเดิมทุกแถว ไม่แก้CSVและไม่เพิ่มน้ำหนักbenign



เทียบ10kเดิม FPRเฉลี่ยเพิ่ม1.401%→3.894%, FPหรือแถวปกติที่เตือนผิดเพิ่ม10,443→19,488 และFNหรือแถวโจมตีที่พลาดเพิ่ม2,720→3,262 จึงเสียทั้งการเตือนผิดและการตรวจจับโดยรวม



คู่Danmini→SimpleHomeรุนแรงที่สุด FPR4.337%→56.334%, FP847→11,001 ขณะที่Danmini→Samsungเพิ่ม8.539%→8.788%, FP4,453→4,583 แม้FNของสองคู่นี้ลด7→5และ5→3 แต่FNรวมข้าม20คู่กลับเพิ่ม เพราะคู่และคลาสอื่นเสียการตรวจจับ



การที่featureนี้ต่างเด่นระหว่างข้อมูลที่ทายถูกกับผิด ไม่ได้แปลว่าปิดแล้วดีขึ้น โมเดลใช้หลายfeaturesร่วมกัน และเมื่อฝึกใหม่คะแนนกับจุดตัดจากsourcebenignเปลี่ยนได้ ผลครั้งนี้สนับสนุนให้คงfeatureเดิมไว้ภายใต้configurationที่ทดลอง ไม่ได้พิสูจน์ว่าfeatureนี้เป็นสาเหตุเดียวหรือดีที่สุดทุกกรณี



บนกลุ่มที่ยังไม่ตรงข้อมูลฝึกจริงหลังmask84มิติ TCPRecallลด91.913%→91.661% และUDP87.563%→85.375% ไม่ได้เกิดจากจำนวนแถววัดผลน้อยลง เพราะตรวจ84cohortsและsupportไว้ก่อนfit และใช้แถวเดียวกันเทียบทุกโมเดล



#### ตรวจว่าปิดfeatureจริงหรือไม่



Pipelineที่บันทึกไว้zero-mask31คอลัมน์และโหลดกลับทำนายตรงกัน ตรวจ3,000ต้นไม้ไม่splitคอลัมน์ที่mask และbootstrapseeds/RFparametersตรง10kcontrol Rootclassmassทุกคลาส≈1/11ตามbalanced_subsampleเดิม ไม่มีbenign×2



#### ตรวจความใหม่ของข้อมูลอย่างถูกต้อง



คำนวณ84dimhashes45ไฟล์/10fitreferences/20cohortsก่อนfitแรกและใช้84cohortsเดียวกันทุกfamily ยืนยันnovel84เป็นsubsetของnovel85/rawของcontrols สำหรับcommonTCP308แถว/5อุปกรณ์,UDP346แถว/5อุปกรณ์,UDPplain153,679แถว/3อุปกรณ์ (ไม่นับซ้ำrotation) ไม่เรียก85cohortsเดิมว่าunseenหลังmaskเพิ่ม



#### การเลือกและขั้นถัดไป



ตามกฎที่ตรึงไว้ preferredยังเป็นmask_mih (2kรุ่น10) และไม่มีqualifiedcandidate รุ่นทดลองไม่ผ่านข้อจำกัดFPRและการรักษาRecallรายกลุ่มเทียบ10kในทุกviewที่กำหนด ไม่เปลี่ยนCURRENT_RESEARCH_REFERENCEหรือthresholdของโมเดลเก่า 10kเดิมยังเป็นฐานสำหรับทดลองต่อ



ขั้นถัดไปที่แนะนำ: เตรียมแผนทดลองเลือกแถวฝึกให้ครอบคลุมรูปแบบโจมตีที่ขาดบนงบ10kเดิม รวมTCP/UDP/mirai_scan โดยคงfeaturesและweightsเดิม และตรวจจำนวนกลุ่มโจมตีที่ยังใหม่จริงหลังเลือกแถวก่อนตัดสินใจfit



เหตุผล: รุ่น20พบ39/40แถวโจมตีที่พลาดหรือเสี่ยงหลุดมีรูปแบบอยู่ในfullfit3แต่ไม่ถูกเลือกเข้าtrain อย่างไรก็ตามรุ่น15เคยทำcoverageที่2kแล้วทำให้กลุ่มTCP/UDPที่ยังใหม่จริงเหลือเพียง2/1แถว จึงต้องแก้กรอบการประเมินหรือมีข้อมูลใหม่ที่พอก่อนอ้างgeneralization ถ้าsupportไม่พอให้รายงานข้อจำกัดและหยุดที่แผน ไม่ฝึกเพื่อไล่คะแนนบนรูปแบบที่ตรงtrainแล้ว การเลือกแถวต้องใช้fit3เท่านั้น ไม่ใช้heldFP/FNมาเลือกโดยตรง



ยังไม่เริ่มทดลองขั้นถัดไปหรือขยายfolds/seeds ไม่เปลี่ยนCURRENT_RESEARCH_REFERENCEอัตโนมัติ Dataset/labels/AEและโมเดลเก่าคงเดิม Candidateนี้เลือกจากposthocdevelopmentfeatures ไม่เรียกผลบนคู่ที่เคยตรวจซ้ำว่าทดสอบอิสระ



ตรวจรับผ่าน10โมเดลใหม่/20fullscore bundlesที่ทำซ้ำ/3,000ต้นไม้/45ไฟล์hash84/100calibrationblocks/6,160classcounts



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/EXPERIMENT_REPORT_TH.md) · [การตีความ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/INTERPRETATION_TH.md) · [รายคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/paired_changes.csv) · [รายคลาสสำคัญ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/primary_novel_classes.csv) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/integrity.json) · [สถานะปิดงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/completion.json)





## เพิ่มเติม27ตุลาคม2026 — กลับconfigurationเดิมและเตรียมcoverage10kรุ่น22



### สรุปกลับรุ่นเดิมและเตรียมเลือกแถว10k — รุ่น22



**ยืนยันใช้แบบเดิมแล้ว และเตรียมวิธีเลือกแถว10kครบ10ชุด แต่ยังไม่ฝึกใหม่ เพราะข้อมูลโจมตีที่ยังใหม่จริงเหลือน้อยเกินเกณฑ์**



#### กลับไปใช้แบบเดิม



2kรุ่น10เป็นรุ่นอ้างอิง และ10kรุ่น16เดิมเป็นฐานพัฒนาต่อ ใช้HH_jit_L0.01_meanตามเดิม/85activefeatures/ไม่เพิ่มน้ำหนักbenign ตรวจ20โมเดลเดิมแล้ว ตัวชี้และไฟล์โมเดลเดิมคงเดิม รุ่น21เก็บเป็นผลทดลองที่ไม่ผ่าน



#### เตรียมอะไรไว้แล้ว



- เลือกตัวแทนรูปแบบTCP/UDP/mirai_scanที่ขาดจากสามอุปกรณ์ฝึก คง10kแถวต่อไฟล์เดิมและคงbenign/คลาสอื่นไว้

- แทนแถวเดิม1,407แถวด้วยตัวแทนใหม่จำนวนเท่ากันใน13ไฟล์ เมื่อใช้ซ้ำตาม10fitsetsเป็น8,442replacementรวม คงตำแหน่งทุกแถวที่ไม่ถูกแทน

- บันทึกรายการแถวและsourcehash/seedแยกในresults ไม่แก้CSVต้นฉบับ และยังไม่มีโมเดลหรือผลความแม่นยำใหม่



#### ทำไมยังไม่ควรฝึกเพื่อยืนยันรูปแบบใหม่



หลังเลือกแถวให้ครอบคลุมมากขึ้น แถวทดสอบส่วนใหญ่กลายเป็นรูปแบบที่ตรงกับข้อมูลฝึกจากอุปกรณ์อื่นแล้ว



| คลาส | แถวที่ยังใหม่จริงเดิม→หลังเตรียม | อุปกรณ์ที่มีอย่างน้อย20แถวหลังเตรียม |

|---|---:|---:|

| gafgyt_tcp | 308→2 | 0 |

| gafgyt_udp | 346→1 | 0 |

| mirai_scan | 102,376→101,990 | 1 |

| mirai_udpplain | 153,679→153,679 | 3 |



จำนวนไม่นับซ้ำrotation; ใช้85featuresที่โมเดลเห็นจริง เกณฑ์เดิมต้องมีTCP/UDP/UDPplainอย่างน้อย20แถวในอย่างน้อย2อุปกรณ์ จึงยังไม่ผ่าน ไม่ใช่ปัญหาโปรแกรมเลือกแถว แต่เป็นข้อจำกัดของข้อมูลที่ใช้วัดความสามารถต่อรูปแบบใหม่



Mirai_scanแม้รวม101,990แถว แต่ส่วนใหญ่อยู่Danminiเพียงอุปกรณ์เดียว จึงไม่ควรดูแต่ผลรวมแถว



#### ขั้นต่อไปที่แนะนำ



ขั้นต่อไปที่แนะนำคือออกแบบและตรวจความเป็นไปได้ของการประเมินที่กันทั้งกลุ่มรูปแบบinputออกจากการฝึก (pattern/group holdout) ภายในoriginaltrainเดิมก่อนfit โดยคงoutervalidation/testไว้ หรือใช้ข้อมูลอุปกรณ์/ช่วงการเก็บใหม่ที่แยกอิสระ หากใช้แผนsplitใหม่ต้องฝึกbaselineใหม่ในsplitเดียวกัน ผลจะไม่เทียบตรงกับคะแนนเดิม



ขั้นเตรียมวิธีเลือกแถวนี้เสร็จแล้ว Dataset/labels/AE/โมเดลเก่าคงเดิม ไม่มีการฝึกใหม่และไม่มีการเปิดoutervalidation/test



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/PREPARATION_REPORT_TH.md) · [แผนประเมินถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/EVALUATION_NEXT_STEP_TH.md) · [จำนวนแถวรายอุปกรณ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/novel_support_by_device.csv) · [รายการแถวที่เตรียม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/samples) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/integrity.json)





## เพิ่มเติม 27 ตุลาคม 2026 — ออกแบบและตรวจรับ global pattern holdout รุ่น23



### สรุปกันรูปแบบทดสอบทั้งกลุ่ม — รุ่น23



**ขั้นออกแบบและตรวจความเป็นไปได้เสร็จแล้ว สามารถเตรียมการทดลองใหม่บนชุดแบ่งนี้ต่อได้**



นำ3,435,722แถวจาก5อุปกรณ์ฝึกเดิมมาแยกเป็น988,308กลุ่มรูปแบบ ถ้าค่า85featuresเหมือนกันจะอยู่กลุ่มเดียวและอยู่ส่วนเดียวกันตลอดทุกอุปกรณ์ จึงกันรูปแบบประเมินออกจากส่วนฝึกและตั้งจุดตัดทั้งกลุ่ม



| ส่วน | แถว | รูปแบบไม่ซ้ำทั่ว5อุปกรณ์ |

|---|---|---|

| ส่วนฝึก FIT | 2,810,524 | 655,268 |

| ตั้งจุดตัด CAL | 69,397 | 62,524 |

| ประเมิน EVAL | 555,801 | 270,516 |



ตรวจแล้วรูปแบบซ้ำข้ามสามส่วน = **0กลุ่ม** ส่วนฝึกข้างต้นเป็นpool ยังไม่ได้ใช้ฝึกทั้งหมด



ข้อมูลประเมินTCP115แถว/24กลุ่ม และUDP129แถว/27กลุ่ม มีอย่างน้อย20แถวครบ5อุปกรณ์ ผ่านเกณฑ์จำนวนขั้นต่ำเดิม แต่จำนวนรูปแบบยังเล็ก จึงยังสรุปความเสถียรไม่ได้; UDPplain42,966แถว/27,353กลุ่มอยู่3อุปกรณ์



ทุกชุดยังมีข้อมูลฝึกครบ 11 คลาส และคลาสโจมตีทั้ง 10 คลาสยังจัดงบ 10,000 แถวต่อไฟล์ที่มีคลาสนั้นได้ ส่วน benign ต้องแบ่งไปตั้งจุดตัดและประเมินด้วย จึงเหลืองบรวม 7,797–23,547 แถวต่อชุด แทน 39,339 เดิม ต้องวัดผลกับ baseline ใหม่ที่ใช้จำนวนเดียวกัน



ชุดนี้วัดการเจอรูปแบบinputใหม่ภายในคลาสเดิม โดยคงรูปแบบที่พบบ่อยที่สุดไว้ฝึก ไม่ใช่การทดสอบชนิดโจมตีใหม่หรือทราฟฟิกธรรมชาติทั้งหมด ยังใช้ข้อมูลพัฒนาเดิมและไม่เปิดชุดทดสอบสุดท้าย



ขั้นต่อไปที่แนะนำ: เตรียมpilotเพื่อฝึกRF11สองแบบใหม่ คือสุ่ม10kตามปกติเทียบเลือก10kให้ครอบคลุม โดยเลือกจากFITเท่านั้นและใช้งบเท่ากัน ตั้งจุดตัดจากCALแล้วประเมินEVALที่ตรึงไว้ โมเดลเก่าใช้เทียบตรงบนชุดนี้ไม่ได้เพราะอาจเคยเห็นรูปแบบเหล่านี้



งานนี้ยังไม่ฝึก/ทำนายใหม่ จึงยังไม่มีค่าFPRหรือRecallใหม่ Datasetต้นฉบับและโมเดลอ้างอิง2kคงเดิม



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/DESIGN_REPORT_TH.md) · [ตัวอย่างกลุ่ม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/PARTITION_EXAMPLES_TH.md) · [แผนขั้นต่อไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/NEXT_EXPERIMENT_TH.md) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/integrity.json)







## เพิ่มเติม 27 ตุลาคม 2026 — RF11 สองแบบบน V23 global holdout รุ่น24



### สรุปทดลอง RF11 สองแบบ — Pilot รุ่น24



**แบบครอบคลุมดีขึ้นหลายด้านและผ่านเกณฑ์รักษา Recall/การจำแนกชนิด แต่ทั้งสองแบบยังเตือนผิดเกินเกณฑ์บน Samsung จึงยังไม่ผ่านการรับรองให้นำ candidate ไปใช้หรือขยายครบทุก fitset และคงรุ่นอ้างอิง 2k เดิม**



ฝึกใหม่2โมเดลบนชุดแบ่งรุ่น23: แบบสุ่ม10kกับแบบเลือก10kให้ครอบคลุม ใช้257,797แถวเท่ากัน แบบครอบคลุมแทนเพียง693แถวใน8ไฟล์เพื่อเติมรูปแบบที่ขาด ข้อมูลปกติและค่าตั้งโมเดลตรงกันทั้งหมด ไม่ใช้กลุ่มประเมินกลับไปฝึก



| อุปกรณ์ประเมิน | FPRสุ่ม | FPRครอบคลุม | FPสุ่ม→ครอบคลุม | FNสุ่ม→ครอบคลุม |

|---|---|---|---|---|

| Danmini | 0.111% | 0.228% | 22 → 45 | 19 → 12 |

| Samsung | 5.121% | 3.457% | 1,065 → 719 | 3 → 4 |



FPRคือเปอร์เซ็นต์ข้อมูลปกติที่ถูกเตือนผิด; FPคือจำนวนแถวเตือนผิด; FNคือจำนวนแถวโจมตีที่ตรวจไม่พบ เกณฑ์คือFPRไม่เกิน1.2%ต่อdeviceและ2%ทุกblock พร้อมรักษาRecall/การจำแนกชนิดตามกติกาเดิม



รวมFP 1,087→764 และFN 22→16 แต่ต้องดูรายคลาสและทุกเกณฑ์ร่วมกัน ไม่ตัดสินจากจำนวนผิดรวมอย่างเดียว



การประเมินครั้งนี้กันรูปแบบinputออกจากส่วนฝึกทั้งกลุ่มแล้ว แต่ยังเป็นข้อมูลพัฒนาเดิมและมีTCP/UDPรูปแบบไม่ซ้ำจำนวนน้อย ผลจึงยังไม่รับรองการใช้งานจริงหรือการโจมตีชนิดใหม่ และไม่เทียบเปอร์เซ็นต์ตรงกับคะแนนรุ่นเก่าที่ใช้splitต่างกัน



**ขั้นต่อไปที่แนะนำ:** เก็บโมเดล coverage รุ่นนี้ไว้พัฒนาต่อ แล้วตรวจการถ่ายโอนจุดตัดกับแถว benign ที่เตือนผิดบน split ใหม่นี้ก่อนขยายการฝึก ขั้นทดลองถัดไปที่เหมาะคือเตรียม protocol ตั้งจุดตัดจาก CAL benign ของหลายอุปกรณ์ต้นทางที่กัน global groups จาก FIT/EVAL แล้ว โดยไม่รวมอุปกรณ์ประเมิน และยังต้องรักษา Recall เดิม ห้ามเลือกจุดตัดจาก EVAL หรือปรับ seed/split/gates เพื่อให้ผ่าน



Datasetต้นฉบับ/AE/โมเดลอ้างอิง2kคงเดิม โมเดลทดลองใหม่เก็บแยกไว้ ตรวจซ้ำทั้งคะแนนและการแบ่งกลุ่มผ่านแล้ว



[รายงานละเอียดและกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/EXPERIMENT_REPORT_TH.md) · [ผลรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/per_class_results.csv) · [เกณฑ์ผ่าน/ไม่ผ่าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/decision.json) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/integrity.json)







## เพิ่มเติม 27 ตุลาคม 2026 — เก็บ coverage และทดลอง CAL หลายsource รุ่น25



### สรุปทดลอง CAL หลายอุปกรณ์ — รุ่น25



**โมเดลcoverageถูกเก็บไว้เหมือนเดิม และทดลองจุดตัดจาก4อุปกรณ์ต้นทางเสร็จแล้ว ไม่มีการฝึกใหม่**



วิธีหลักคุมข้อมูลปกติในทุกช่วงย่อยของทั้ง4อุปกรณ์ โดยไม่ใช้อุปกรณ์ที่กำลังประเมินมาตั้งจุดตัด ผลเทียบกับcoverageรุ่น24ที่ใช้แหล่งเดียว:



| อุปกรณ์ | FPRเดิม→หลายCAL | เตือนผิดเดิม→ใหม่ | พลาดโจมตีเดิม→ใหม่ |

|---|---|---|---|

| Danmini | 0.228% → 0.228% | 45 → 45 | 12 → 12 |

| Samsung | 3.457% → 1.909% | 719 → 397 | 4 → 4 |



เตือนผิดรวม **764→442แถว ลด42.15%** ขณะที่พลาดโจมตียัง16แถวเท่าเดิม แต่SamsungยังFPR1.909%เกินเกณฑ์1.2% และช่วงที่เตือนผิดสูงสุด3.967%เกินเกณฑ์2% จึงยังไม่ผ่านสำหรับใช้งานจริงหรือขยายการฝึกครบชุด



การรวมCALทุกแถวเข้าด้วยกันเฉยๆให้ผลแย่ลงบนSamsung วิธีหลักที่คุมทุกช่วงย่อยจึงมีประโยชน์กว่าในpilotนี้ แต่ยังแก้ปัญหาได้ไม่หมด ไม่มีการเลือกวิธีย้อนหลังจากผลประเมิน



**แนะนำขั้นต่อไป:** ตรวจ397แถวbenignของSamsungที่ยังถูกเตือนผิด เทียบกับCALของ4อุปกรณ์ต้นทางและแถวSamsungที่ทายถูก เพื่อดูความต่างของscore/featuresและความครอบคลุมbenignในFIT ก่อนออกแบบการปรับรอบใหม่ ไม่เลือกจุดตัดจากEVALและไม่ผ่อนเกณฑ์1.2%/2% ส่วนโมเดลcoverageและผลmultisourceรอบนี้เก็บไว้เป็นcandidate



โมเดลcoverage/ข้อมูลต้นฉบับ/AE/รุ่นอ้างอิง2kคงเดิม ผลนี้เป็นการพัฒนาบนข้อมูลเดิม ไม่ใช่ผลทดสอบสุดท้าย



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/EXPERIMENT_REPORT_TH.md) · [จุดตัดและแหล่งข้อมูล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/cutoffs.json) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/integrity.json)







## เพิ่มเติม28ตุลาคม2026 — วินิจฉัย397FPSamsungรุ่น26



### สรุปสาเหตุ397แถวปกติSamsungที่ยังเตือนผิด — รุ่น26



**ตรวจเสร็จแล้ว พบกลไกคะแนนที่ทำให้ถูกเตือนและรูปแบบข้อมูลปกติที่ต่างจากต้นทาง ยังไม่มีการปรับโมเดลหรือจุดตัด**



1. **322จาก397แถว(81.11%)ยังมีคลาสเดี่ยวที่ได้คะแนนสูงสุดเป็น“ปกติ”** แต่ความน่าจะเป็นของการโจมตีรวมทั้ง10คลาสเกินจุดตัด จึงเตือนโจมตี อีก75แถวมีattackclassเป็นอันดับสูงสุดจริง สูตรรวมคำนวณถูกต้องและตอบคนละคำถามกับargmax จึงต้องทดลองtradeoffก่อนเปลี่ยนกติกา

2. **273จาก397แถว(68.77%)มีfeatureนอกช่วงCALต้นทาง** ขณะที่แถวที่ทายถูกมีเพียง3.11% ลักษณะปกติของSamsungส่วนนี้จึงครอบคลุมในข้อมูลต้นทางไม่พอ ตัวอย่างกลุ่มweightช่วงL0.01เกินCALmaxใน226แถว

3. **HH_jit_L0.01_meanต่างเด่นมาก:** FPmedianประมาณ1.27ล้าน เทียบกับ14.97ในแถวที่ทายถูก แต่CALที่คะแนนสูงบางส่วนก็มีค่านี้สูงกว่าFPอีก จึงยังไม่ควรสรุปว่าปิดfeatureนี้แล้วจะดีขึ้น

4. **397แถวเป็น227รูปแบบ:** มี170คู่ซ้ำครบ115ค่าจากCSVจริง จึงไม่ใช่397กรณีอิสระ การขยายข้อมูลbenignจากpoolเดิม7797เป็น14323แถวในเชิงตรวจcoverage ยังไม่ครอบคลุมFP293แถวเช่นเดิม จึงยังไม่ใช่หลักฐานว่าฝึกเพิ่มแถวอย่างเดียวจะแก้ได้



การเตือนผิดแบบนับแถวยังคง1.909% ไม่ผ่านเกณฑ์1.2% แม้นับรูปแบบละครั้งจะเป็น1.149% เราคงเกณฑ์เดิม ไม่เปลี่ยนวิธีนับเพื่อให้ผ่าน



**ขั้นต่อไปที่แนะนำ:** ทดลองกติกาคะแนนเตือน/ความมั่นใจระดับคลาส โดยคงcoverage modelและsplitเดิม ตรึงวิธีและตั้งเกณฑ์จากFIT/CALต้นทาง พร้อมตรวจRecallรายคลาส ไม่ใช้397แถวที่ตรวจนี้เป็นข้อมูลฝึกหรือเลือกจุดตัดโดยตรง



รอบนี้เป็นการตรวจหาหลักฐานและสมมติฐาน ยังไม่พิสูจน์เหตุเชิงสาเหตุของfeatureใด Dataset/โมเดลcoverage/จุดตัด/AE/รุ่นอ้างอิง2kคงเดิม



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/DIAGNOSTIC_REPORT_TH.md) · [397แถวจากCSVต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/FP397_original_CSV_values.csv) · [ตัวอย่างพร้อมคะแนน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/case_examples.json) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/integrity.json)







## เพิ่มเติม28ตุลาคม2026 — ทดลองclass-evidence scoresรุ่น27



### สรุปทดลองคะแนนเตือนและความมั่นใจระดับคลาส — รุ่น27



**ทดลองครบ4วิธีแล้ว คะแนนใหม่ลดเตือนผิดได้ แต่ยังไม่มีวิธีผ่านเกณฑ์รักษาการตรวจจับโจมตี จึงยังคงวิธีเดิมเป็นฐานวิจัย**



ใช้coverage modelเดิม ไม่ฝึกหรือpredictใหม่ ทุกวิธีตั้งจุดตัดจากCALของ4อุปกรณ์ต้นทาง ไม่รวมอุปกรณ์ประเมิน ผลรวมDanminiและSamsung:



| วิธี | เตือนผิดFP | พลาดโจมตีFN |

|---|---|---|

| คะแนนโจมตีรวมเดิม | 442 | 16 |

| คลาสโจมตีสูงสุด (หลัก) | 359 | 59 |

| ส่วนต่างโจมตีกับปกติ | 102 | 22 |

| ความมั่นใจระหว่างคลาสโจมตี | 165 | 123 |



วิธีส่วนต่างโจมตีกับปกติลดFPได้มากที่สุด แต่FN16→22 และTCPของSamsungตรวจพบ21/23→20/23 เกินเกณฑ์ที่กำหนดไว้ แม้FPRSamsungลด1.909%→0.375%ก็ยังไม่ผ่าน ส่วนวิธีหลักmaxattackทำMirai_scanของDanminiลด43/45→36/45 จึงไม่ควรเปลี่ยนไปใช้เพราะเห็นว่าเตือนผิดลดลงอย่างเดียว



ผลนี้ยืนยันข้อแลกเปลี่ยน: การโจมตีบางแถวมีคะแนนกระจายหลายattackclasses หากบังคับให้คลาสใดคลาสหนึ่งมั่นใจมากจะลดการเตือนผิด แต่ทำให้โจมตีบางส่วนหลุดด้วย



**ขั้นต่อไปที่แนะนำ:** คงattack_sumเป็นฐานสำหรับเตือนโจมตี และแยกความมั่นใจของชื่อคลาสเป็นข้อมูลประกอบ ก่อนปรับรอบใหม่ให้ตรวจ6แถวโจมตีที่benign_marginทำหลุดเพิ่ม โดยเน้นTCPของSamsung21/23→20/23 แล้วออกแบบการปรับการเรียนรู้/คะแนนด้วยFITและinner-train/CALต้นทาง ความมั่นใจของชื่อคลาสเพียงอย่างเดียวยังแก้FPRไม่ครบโดยรักษาRecallไม่ได้ ไม่ลดเกณฑ์Recallหรือใช้EVALเลือกthresholdย้อนหลัง



Modelcoverage/คะแนนรวมและจุดตัดรุ่น25/ข้อมูลต้นฉบับ/AE/รุ่นอ้างอิง2kคงเดิม ไม่มีวิธีใหม่ถูกpromote ผลยังเป็นการพัฒนาบนข้อมูลเดิม ไม่ใช่ผลทดสอบสุดท้าย



[รายงานละเอียดพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/EXPERIMENT_REPORT_TH.md) · [แถวที่คำเตือนเปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/alert_change_rows.csv) · [เกณฑ์ผ่าน/ไม่ผ่าน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/decision.json) · [ผลตรวจรับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/integrity.json)







## เพิ่มเติม28ตุลาคม2026 — วินิจฉัยlost attacksรุ่น28



### สรุปตรวจโจมตี6แถวที่คะแนนส่วนต่างทำหลุด — รุ่น28



**ตรวจครบแล้ว สาเหตุโดยตรงคือกติกาคะแนนใหม่หยุดเตือนเมื่อคะแนนปกติสูงกว่าคะแนนโจมตีทุกคลาส แม้คะแนนโจมตีรวมยังผ่านเกณฑ์เดิม**



ทั้ง6แถวเป็น6รูปแบบ input ที่ต่างกัน: Danmini4แถว (Mirai SYN1, UDP1, UDPplain2) และ Samsung2แถว (Gafgyt junk1, TCP1) โมเดลเดิมให้คะแนนโจมตีรวม61–72% แต่คะแนนคลาสปกติ28–39%สูงกว่าแต่ละคลาสโจมตี ทำให้ส่วนต่างติดลบแล้วถูกตัดเป็น0 ทั้งหมด วิธีเดิมยังเตือนโจมตี แต่ระบุชื่อคลาสผิดทั้ง6แถวอยู่แล้ว



| อุปกรณ์ / คลาสจริง | บรรทัด CSV | คะแนนโจมตีรวม | คะแนนปกติ | คลาสโจมตีสูงสุด | คะแนนคลาสจริง |

|---|---:|---:|---:|---|---:|

| Danmini / mirai_syn | 58398 | 72.00% | 28.00% | mirai_scan 25.33% | 11.00% |

| Danmini / mirai_udp | 33867 | 67.33% | 32.67% | mirai_scan 24.33% | 6.00% |

| Danmini / mirai_udpplain | 52601 | 69.00% | 31.00% | mirai_scan 26.33% | 6.67% |

| Danmini / mirai_udpplain | 70091 | 70.33% | 29.67% | mirai_scan 27.33% | 9.33% |

| Samsung / gafgyt_junk | 195 | 61.00% | 39.00% | mirai_scan 15.00% | 11.00% |

| Samsung / gafgyt_tcp | 20706 | 62.33% | 37.67% | gafgyt_junk 35.33% | 1.00% |



กรณีที่ต้องระวังคือ TCPของSamsung: คะแนนโจมตีรวม62.33% ผ่านเกณฑ์เดิม56.33% แต่คะแนนปกติ37.67%, คลาส junk35.33%, คลาส TCPจริงเพียง1% ปัญหาจึงมีทั้งการแยกปกติกับโจมตีและการระบุชนิดโจมตี



การเพิ่มข้อมูลฝึกจำนวนมากอย่างเดียวยังไม่มีหลักฐานว่าจะช่วยครบ: 5/6แถวมีรูปแบบคลาสเดียวกันที่ใกล้ที่สุดอยู่ในชุดที่ใช้ฝึกแล้ว แถวTCPมีเพียง76รูปแบบ active85 ทั้งใน selected FIT30,000แถวและ full FIT294,562แถว ระยะใกล้สุดจึงเท่าเดิม ส่วนUDPของDanmini1แถวได้ตัวอย่างใกล้ขึ้นจาก full FIT แต่ยังไม่ได้ทดลองฝึกใหม่ จึงยังสรุปว่าช่วยผลทำนายไม่ได้



**ขั้นต่อไปที่แนะนำ:** ทดลองส่วนต่างแบบเก็บค่าติดลบ (signed margin = คะแนนคลาสโจมตีสูงสุด − คะแนนปกติ) เพราะรุ่น27ตัดข้อมูลลำดับคะแนนฝั่งติดลบทั้งหมดทิ้ง ขั้นแรกใช้CALของ4อุปกรณ์ต้นทางตั้งจุดตัดและตรึงไว้ก่อนประเมิน ห้ามเลือกจุดตัดจาก6แถวนี้ และต้องผ่านเกณฑ์Recall/FPRเดิม ยังไม่ทราบว่าจะดีขึ้นหรือไม่



ระหว่างนี้คงคะแนนโจมตีรวมและโมเดลเดิมเป็นฐานวิจัย พร้อมแยกคะแนนความมั่นใจของชื่อคลาสเป็นข้อมูลประกอบ ไม่มีการแก้dataset ฝึกโมเดล หรือเปลี่ยนจุดตัดในรอบตรวจนี้



[รายงานละเอียด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/DIAGNOSTIC_REPORT_TH.md) · [ตัวอย่าง6แถวจากCSVต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/lost6_original_CSV_values.csv) · [คะแนนทั้ง11คลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/probability_rows.csv) · [แผนรอบถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/NEXT_EXPERIMENT_PLAN_TH.md)





## เพิ่มเติม28ตุลาคม2026 — ทดลองsigned marginรุ่น29



### สรุปทดลอง signed margin — รุ่น29



**Signed marginยังไม่ผ่านเกณฑ์pilotที่ตรึงไว้ จึงคงคะแนนโจมตีรวมและจุดตัดเดิมเป็นฐานวิจัย**



เก็บส่วนต่างคะแนนติดลบไว้ตามสูตร A−(1−S) ใช้coverageRF11เดิม ตั้งcutจากCALปกติ4อุปกรณ์ต้นทาง/20blocks ไม่ใช้อุปกรณ์EVALนั้นเลือกcut ไม่fit/predictใหม่ ผลทุกแถวDanmini+Samsungชุดเดิม:



| วิธี | เตือนปกติผิด FP | พลาดโจมตี FN |

|---|---|---|

| คะแนนโจมตีรวมเดิม | 442 | 16 |

| ส่วนต่างตัดค่าลบเป็น0 (รุ่น27) | 102 | 22 |

| Signed margin (เก็บค่าลบ) | 697 | 21 |



จากโจมตี6แถวที่clipped marginทำหลุด signedช่วยกลับมาได้ **1/6แถว** แต่เทียบคะแนนรวมเดิมมีoldTPหลุด5แถวและช่วยoldFNกลับมา0แถว ต้องตัดสินจากทุกแถว/รายคลาส/อุปกรณ์ มิใช่เฉพาะ6แถว



| อุปกรณ์ / วิธี | จุดตัด | FP | FN | FPR | worst block FPR |

|---|---|---|---|---|---|

| Danmini / attack_sum | 0.64666666666666683 | 45 | 12 | 0.228% | 0.455% |

| Danmini / benign_margin | 4.9406564584124654e-324 | 24 | 16 | 0.121% | 0.303% |

| Danmini / signed_margin | -0.023333333333333314 | 28 | 16 | 0.142% | 0.329% |

| Samsung / attack_sum | 0.56333333333333346 | 397 | 4 | 1.909% | 3.967% |

| Samsung / benign_margin | 4.9406564584124654e-324 | 78 | 6 | 0.375% | 0.601% |

| Samsung / signed_margin | -0.19736983108611131 | 669 | 5 | 3.217% | 6.756% |



| เกณฑ์ | ผ่านหรือไม่ |

|---|---|

| absolute_device_FPR | ไม่ผ่าน |

| absolute_block_FPR | ไม่ผ่าน |

| per_class_attack_recall | ผ่าน |

| macro_attack_recall | ผ่าน |

| present_type_macro_F1 | ผ่าน |

| useful | ผ่าน |



**ขั้นต่อไป:** เตรียมการทดลองbinary detectorที่เรียนแยกbenign-vs-attackโดยตรง คงRF11สำหรับระบุชื่อคลาส ใช้FITเดียวกันและตรวจข้ามอุปกรณ์ภายในtrainก่อน โดยยังไม่ฝึกรุ่นใหม่ในรอบนี้ คงเกณฑ์Recall/FPRเดิมและไม่เลือกจุดตัดย้อนหลังจากEVAL



Dataset/model/AE/currentreference2kเดิม ไม่promote ผลเป็นposthoc development ไม่ใช่finaltestหรือการรับรองใช้งานจริง



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/EXPERIMENT_REPORT_TH.md) · [ผล6แถวเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/previous_six_lost_cases.csv) · [แถวที่คำเตือนเปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/alert_change_rows.csv) · [เกณฑ์ตัดสิน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/decision.json)





## เพิ่มเติม28ตุลาคม2026 — ทดลองbinary inner-deviceรุ่น30



### สรุปทดลอง binary detector ข้ามอุปกรณ์ภายในtrain — รุ่น30



**Binaryยังไม่ผ่านเกณฑ์เลือกข้ามอุปกรณ์ภายในtrain จึงไม่ขยายไปฝึกหรือทำนายDanmini/Samsung และคงRF11coverageกับคะแนนรวมเดิม**



ฝึกใหม่6โมเดล เริ่มจาก3รอบ: กันEcobee,Ennio,SimpleHome1003ทีละเครื่อง แต่ละรอบRF11และbinaryฝึกจากอีก2เครื่องด้วยแถว/85featuresเดียวกัน ตั้งcutจากCALของ2เครื่องต้นทาง ไม่ใช้อุปกรณ์ที่กันออกตั้งcut



| เครื่องที่กันออก | แบบ | แถวฝึก | FP | FN | FPR | worst block FPR |

|---|---|---|---|---|---|---|

| Ecobee | rf11 | 155198 | 52 | 4 | 0.978% | 2.540% |

| Ecobee | binary | 155198 | 101 | 4 | 1.900% | 3.104% |

| Ennio | rf11 | 205198 | 559 | 4 | 3.632% | 4.579% |

| Ennio | binary | 205198 | 733 | 2 | 4.762% | 7.308% |

| SimpleHome1003 | rf11 | 155198 | 531 | 9 | 6.679% | 8.428% |

| SimpleHome1003 | binary | 155198 | 659 | 9 | 8.289% | 12.516% |



| ผลรวมinner3เครื่อง | FP | FN |

|---|---|---|

| rf11 | 1142 | 17 |

| binary | 1493 | 15 |



ตัวเลขนี้เป็นinnerEVALของ3เครื่องต้นทาง **คนละชุดกับผล442/16ของDanmini/Samsungเดิม จึงห้ามเทียบตัวเลขรวมตรง ๆ** RF11กับbinaryในตารางนี้จึงเป็นคู่เปรียบเทียบที่ถูกต้อง



| เกณฑ์ | ผล |

|---|---|

| absolute_device_FPR | ไม่ผ่าน |

| absolute_block_FPR | ไม่ผ่าน |

| per_class_attack_recall | ผ่าน |

| macro_attack_recall | ผ่าน |

| present_type_macro_F1 | ผ่าน |

| useful | ผ่าน |

| mean_FPR_reduced | ไม่ผ่าน |

| target_support | ผ่าน |



เทียบRF11เดิมในinnerรอบนี้ binaryเสียโจมตีที่เคยตรวจพบ1แถว และช่วยโจมตีที่RF11เคยพลาดกลับมา3แถว เพิ่มFPใหม่413แถวพร้อมแก้FPเดิมได้62แถว จึงเพิ่มสุทธิ351แถว ดูทุกคลาสและnormalblocks ไม่ดูเฉพาะFPรวม



**ขั้นต่อไป:** ตรวจข้อมูลปกติ413แถวที่binaryเพิ่มคำเตือน เทียบกับCALและFITของแต่ละsourcefold โดยเริ่มEnnio/SimpleHomeที่FPRสูง พร้อมตรวจMirai ACKของEcobee1แถวที่เสียไป ก่อนออกแบบปรับการเรียนรู้รอบใหม่ คงเกณฑ์เดิมและยังไม่ขยายconfirmation



Binaryเรียนปกติ/โจมตีโดยตรง RF11ยังให้ชื่อชนิดโจมตี Classweightbalanced_subsampleของ2คลาสต่างจาก11คลาสด้วย จึงยังสรุปสาเหตุของผลต่างว่าเกิดจากการเปลี่ยนเป้าหมายเพียงอย่างเดียวไม่ได้ Dataset/AE/currentreference2k/coverageRF11เดิมคงไว้ ไม่มีpromote ผลยังเป็นdevelopment



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/EXPERIMENT_REPORT_TH.md) · [ผลรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/per_class_results.csv) · [เกณฑ์ตัดสินinner](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/inner_decision.json) · [แถวที่เตือนเปลี่ยน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/alert_change_rows.csv)





## เพิ่มเติม28ตุลาคม2026 — วินิจฉัย413newFPรุ่น31



### สรุปตรวจ413แถวปกติที่binaryเพิ่มคำเตือน — รุ่น31



**ตรวจครบแล้ว: 413แถวเป็น348รูปแบบ input ปัญหาต่างกันรายอุปกรณ์ ไม่ได้เกิดจากค่าเกินช่วงแบบเดียวกันทั้งหมด**



| อุปกรณ์ | FPใหม่ / รูปแบบ | เกินช่วงCALรายfeature | ลักษณะที่พบ |

|---|---|---|---|

| Ennio | 234 / 179 | 0/234 | อยู่ในmin–maxทั้งหมด แต่HpHp magnitudeต่ำและHH_jit varianceสูงกว่าcontrols |

| SimpleHome1003 | 128 / 118 | 20/128 | HH_jit_L0.01_mean/varianceสูงกว่าcontrols;109/128ใกล้FITattackกว่าfullFITbenign |

| Ecobee | 51 / 51 | 49/51 | 49/51เกินCAL/FITbenignบางfeature;กลุ่มHH/HpHp meanต่างชัด |



เทียบกับปกติที่ทั้งสองโมเดลทายถูก413แถวซึ่งสุ่มให้มีจำนวนเท่ากันในแต่ละblock พบFPใหม่เกินช่วงCAL69/413แถว ส่วนcontrols9/413แถว แต่ความต่างนี้กระจุกที่Ecobee;Ennio0/234จึงแก้ด้วยการเช็คmin/maxอย่างเดียวไม่ได้



**จุดตัดทำตามกติกาCALถูกต้อง แต่ถ่ายโอนข้ามเครื่องยังไม่ดี:** บนsourceCALปกติbinaryเตือนผิดเพียง0.302–0.408% แต่บนเครื่องที่ไม่ใช้ฝึกเพิ่มเป็น1.900–8.289% ตัวเลขCALต่ำจึงยังไม่รับประกันเครื่องใหม่



fullFITbenignทำให้ตัวอย่างใกล้FPมากขึ้นเพียง63/413แถว ขณะที่controlsใกล้ขึ้น108/413แถว จึงยังไม่มีหลักฐานว่าการเพิ่มbenignจากpoolเดิมอย่างเดียวจะช่วยFPกลุ่มนี้เป็นพิเศษ



แถวMiraiACKของEcobeeที่พลาดเพิ่มมีคะแนนbinary0.520000 ต่ำกว่าcut0.536883 ส่วนRF11คะแนน0.546667ผ่านcut0.530000 จึงต้องระวังการยกcutเพื่อลดFP เพราะอาจพลาดโจมตีเพิ่ม



**ขั้นต่อไปที่เสนอ:** เตรียมcontrolled ablationให้RF11กับbinaryใช้sample weightsจากcanonical11labelsเดียวกัน เพื่อแยกผลของเป้าหมายออกจากการเปลี่ยนน้ำหนักคลาสในรุ่น30 ใช้source-only inner foldsเดิมและเกณฑ์เดิม ยังไม่รันทดลองใหม่หรือmaskHH_jitจากcorrelationนี้ รายละเอียดอยู่ในแผนที่แยกไว้



รอบนี้ตรวจและส่งออกตัวอย่างเท่านั้น ไม่ฝึก/predict/เปลี่ยนcut/dataset/AE/reference และไม่ขยายconfirmation Modelbinaryยังไม่ผ่านตามผลรุ่น30 คงRF11เดิมเป็นฐานวิจัย



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/DIAGNOSTIC_REPORT_TH.md) · [413แถวCSVต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/new_FP413_original_CSV_values.csv) · [featuresและคะแนน413แถว](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/new_FP413_features.csv) · [แผนรอบถัดไปที่ยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/NEXT_EXPERIMENT_PLAN_TH.md)





## เพิ่มเติม28ตุลาคม2026 — controlled task/fixedweightsรุ่น32



### สรุปทดลองRF11และbinaryด้วยน้ำหนักแถวเดียวกัน — รุ่น32



**Binaryน้ำหนักแถวเดียวกันยังไม่ผ่านเงื่อนไขทั้งprimaryและpractical จึงคงRF11รุ่นอ้างอิงเดิมและไม่ขยายconfirmation**



ฝึกใหม่6โมเดลใน3sourceheldoutเดิม แต่ละคู่ใช้แถวเดียวกัน155198/205198แถว และแถวเดียวกันมีน้ำหนักเท่ากันระหว่างRF11กับbinary ไม่ได้หมายความว่าทุกแถวในdatasetมีน้ำหนัก1เหมือนกันทั้งหมด น้ำหนักคำนวณจาก11คลาสในFITก่อนรวมเป็นbinary และทั้งคู่ปิดclass_weightอัตโนมัติ



| วิธี / น้ำหนัก | FP | FN |

|---|---|---|

| RF11 เดิมรุ่น30 | 1142 | 17 |

| Binary เดิมรุ่น30 | 1493 | 15 |

| RF11 น้ำหนักแถวเดียวกัน | 1107 | 17 |

| Binary น้ำหนักแถวเดียวกัน | 5191 | 13 |



ตารางนี้วัดบนinnerEVAL3เครื่องชุดเดียวกันทั้ง4วิธี จึงเทียบกันได้ แต่คนละcohortกับDanmini/Samsung442/16เดิม



| เครื่องที่กันออก | แบบใหม่ | FP | FN | FPR | worst block FPR |

|---|---|---|---|---|---|

| Ecobee | rf11_fixed | 52 | 4 | 0.978% | 2.540% |

| Ecobee | binary_fixed | 29 | 2 | 0.546% | 1.411% |

| Ennio | rf11_fixed | 486 | 4 | 3.157% | 4.190% |

| Ennio | binary_fixed | 723 | 3 | 4.697% | 6.788% |

| SimpleHome1003 | rf11_fixed | 569 | 9 | 7.157% | 9.811% |

| SimpleHome1003 | binary_fixed | 4439 | 8 | 55.836% | 63.711% |



| เกณฑ์ | เทียบRF11fixed (primary) | เทียบRF11เดิม (practical) |

|---|---|---|

| absolute_device_FPR | ไม่ผ่าน | ไม่ผ่าน |

| absolute_block_FPR | ไม่ผ่าน | ไม่ผ่าน |

| per_class_attack_recall | ผ่าน | ผ่าน |

| macro_attack_recall | ผ่าน | ผ่าน |

| present_type_macro_F1 | ผ่าน | ผ่าน |

| useful | ผ่าน | ผ่าน |

| mean_FPR_reduced | ไม่ผ่าน | ไม่ผ่าน |

| target_support | ผ่าน | ผ่าน |



BinaryfixedของEcobeeดีขึ้นจากRF11fixedทั้งFP52→29และFN4→2 แต่EnnioFP486→723และSimpleHomeFP569→4439 ทำSimpleHomeFPR55.836% จึงไม่ผ่านข้ามอุปกรณ์ ข้อนี้จำกัดเฉพาะweights/parameters/splitที่ทดลอง ไม่ใช่ข้อสรุปว่าbinaryทุกแบบแย่กว่าเสมอ



413FPเดิมที่ตรวจในรุ่น31: binaryfixedหยุดเตือนได้139แถว ยังเตือน274แถว และACKเดิมกลับมาเตือน=ได้ ต้องดูFP/FNทุกแถวด้วย ไม่เลือกจาก413กรณีนี้อย่างเดียว



**ขั้นต่อไป:** กลับไปเน้นRF11และเตรียมทดสอบความหลากหลายsource2เทียบ4เครื่องภายในoriginal train5 โดยคงจำนวนแถวต่อcanonicalclassเท่ากันและให้ทั้งคู่ใช้CAL4sourceเหมือนกัน เพื่อแยกdiversityจากปริมาณข้อมูล ยังไม่รันทดลองนี้



ตรวจน้ำหนักvector/300treeseeds/bootstrapdrawsตรงกันทั้งคู่ และตรวจคะแนนซ้ำ18ชุดแล้ว Dataset/85features/AE/referenceเดิมคงไว้ ไม่มีconfirmationหรือpromote ผลยังเป็นposthocdevelopment



[รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/EXPERIMENT_REPORT_TH.md) · [น้ำหนักรายคลาส](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/class_weight_table.csv) · [decision](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/decision.json) · [413FPและACKเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/previous_413_FP_and_ACK_cases.csv)



## เพิ่มเติม28ตุลาคม2026 — ตรวจความพร้อม source diversity รุ่น33



ผู้ใช้ให้เริ่มข้อ1ตรวจความพร้อมก่อนฝึก เสร็จแล้วและauditผ่าน ไม่มีfit/predict/cut/metricsใหม่ ตรวจ45CSV/135cachefilesของoriginaltrain5และselectedfeaturefingerprintsตรงเดิม ตรึงsource2/source4 metadata6ชุด/107โควตา งบ155198/205198/155198แถวต่อแบบ benign5198ทุกfold ครบ11คลาส labelvectorตรงทุกslot CAL4source60blocksรวมผ่านขั้นต่ำ1000(ต่ำสุด1039) กลุ่มFIT/CAL/EVALซ้ำ0 ไม่มีhelddeviceในFIT/CAL



Source4มีuniqueFITgroups72015/98804/72203 น้อยกว่าsource2เดิม76461/102406/76788 จึงไม่สรุปว่าsourceมากขึ้นเพิ่มpatternหรือช่วยโมเดลแล้ว ไม่เปลี่ยนseedเพื่อให้สวยขึ้น Ennio/Samsungไม่มีMirai แบ่งเฉพาะเครื่องที่มีจริง EVAL Gafgyt TCP70/UDP77แถวรวม3เครื่องยังมีข้อจำกัดsupport ผลนี้เป็นความพร้อมด้านข้อมูล ไม่ใช่ผลคุณภาพโมเดล



ขั้นต่อไปคือข้อ2พัฒนาโปรแกรมฝึกRF11source4ใหม่3โมเดล เทียบsource2ด้วยCAL4เดียวกันและpracticalกับรุ่น30/CAL2เดิม ทั้งคู่ผ่านguardsจึงขยายseeds/folds Danmini/Samsungเปลี่ยนจากpilotconfirmationมาเป็นdevelopmentsourceอย่างเปิดเผย ไม่อ้างconfirmationอิสระ ไม่เปิด4outervalidation/test Dataset/AE/referenceเดิมคงไว้



[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v33/SUMMARY_SIMPLE_TH.md) · [รายละเอียด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v33/READINESS_REPORT_TH.md) · [ข้อกำหนด](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SOURCE_DIVERSITY_V33_READINESS_TH.md)



## เพิ่มเติม28ตุลาคม2026 — ฝึกRF11 source2เทียบ4 รุ่น34



ผลบนinnerEVAL3เครื่องเดิม FP/FN: RF11รุ่น30/CAL2=1142/17, source2/CAL4=252/53, source4/CAL4=332/27 ค่าเฉลี่ยdeviceFPR 3.763%→0.668%→0.982%ตามลำดับ ไม่เทียบยอดกับDanmini/Samsung442/16คนละcohort



Source4ลดFPจากฐานเดิมแต่พลาดโจมตีเพิ่ม PrimaryเทียบCAL4ร่วมFPเพิ่มและmeanFPRไม่ลด EnnioFPR1.468%/worstblock2.371%เกิน1.2%/2%; practicalRecallguardเสียEcobeeMiraiScan64→56/64,SimpleHomeGafgytTCP23→22/23และUDP25→24/25 และSimpleHomeclosedtypeF1ลด1.253ppเกิน1pp ไม่เลือกรุ่นใหม่จากFPรวมที่ลดอย่างเดียว



ยังไม่ผ่านprimary/practical คงรุ่นอ้างอิงเดิม ฝึกใหม่3โมเดล/21newscoresและreuse9scores ตรวจซ้ำเต็ม30bundles/paired300tree-seeds-bootstrap/6CAL4cuts120constraints/independentguards/2groupbootstrap2000ผ่าน ไม่แก้V33sampling ไม่เปลี่ยนdataset/AE/reference ไม่เปิด4outervalidation/test



ขั้นถัดไปอ่าน [NEXT_STEP_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/NEXT_STEP_TH.md) วินิจฉัยEnniobenignFP/โจมตีที่หลุดและSimpleHomeclosedconfusionจากscores/featuresเดิมก่อนออกแบบรอบใหม่ ยังไม่ขยายหลายseeds/folds ไม่ตั้งcutจากEVAL



[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/SUMMARY_SIMPLE_TH.md) · [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/EXPERIMENT_REPORT_TH.md)



## เพิ่มเติม28ตุลาคม2026 — วินิจฉัยsource diversity รุ่น35



Ennio226FPมี69patterns;225เคยFPกับรุ่น30/CAL2แล้ว;153closedMiraiScan/33closedbenign ค่ากลุ่มHH_jitต่างมากจากTN/CALแบบpatternweighted แต่เป็นassociation ไม่ใช่causalproof มี30/226FPพ้นCALminmax เทียบcontrols0/226;196FPยังอยู่ในrangeทุกfeature FullFITbenignใกล้กว่าselectedใน219/226FP(67/69patterns) เทียบcontrols176/226 จึงมีสัญญาณbenignselectiongapแต่ยังไม่รับประกันผลฝึก



โจมตีหลุดใหม่จริง13แถว/7patterns กลับตรวจได้3 สุทธิFN+10 11แถวคะแนนต่ำกว่าcutเดิมแล้ว อีก2SimpleHomeJunk/UDPผ่านcutเดิมแต่ไม่ผ่านcutใหม่ ทุก13closedbenign EcobeeMiraiScan8แถว/2patterns S0.253333/Pbenign0.746667 ทั้งที่source4selectedMiraiScan10000แถวครอบคลุม302/302FITpatterns(เต็มpool151251แถว) จึงไม่ใช่หลักฐานว่าเพิ่มแถวอย่างเดียวเติมpatternที่ขาดได้ SimpleHomeมีMiraiชนิดอื่นเปลี่ยนไปMiraiScanจนclosedF1เสีย ซึ่งcutไม่แก้



ข้อเสนอถัดไปที่ยังไม่รัน: คงattackslotsจากsource2เดิมทุกแถว เปลี่ยนเฉพาะbenignslotsเป็นsource4ที่ตรึงรุ่น33 คงงบ5198/จำนวนclass/targetvector/85features/RFparams/CAL4 เทียบprimaryกับsource2/CAL4และpracticalกับรุ่น30/CAL2ตามguardsเดิม เพื่อแยกbenigncoverageจากattackcomposition ไม่ใช้226FPเลือกแถว ไม่maskHHjit/ลดcutจากEVAL ไม่ขยายseeds/foldsจนผ่าน



7tests/680rankeffects/2189NNpairs/182bruteforce/58probabilitypairs+300treemeans/239CSVstringsตรวจผ่าน Dataset/AE/model/cuts/referenceไม่เปลี่ยน ไม่มีfit/newscorebundle ไม่เปิด4outervalidation/test



[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/DIAGNOSTIC_REPORT_TH.md) · [ข้อเสนอ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/NEXT_EXPERIMENT_PROPOSAL_TH.md)



## เพิ่มเติม28ตุลาคม2026 — ทดลองเพิ่มเฉพาะbenignsource รุ่น36



ผลinnerEVAL3เครื่องเดิม FP/FN: รุ่น30/CAL2=1142/17, A(source2/CAL4)=252/53, B(benign4+attack2/CAL4)=337/20, C(source4เต็ม/CAL4)=332/27. Bคงattackslots source2เดิมทุกแถว เปลี่ยนเฉพาะbenign5198เป็นsource4จากV33 ไม่เลือกแถวจากEnnio226FP ไม่เปลี่ยนจำนวนclass/targetvector/85features/RFparams



Bยังไม่ผ่านเกณฑ์ครบทั้งprimary/practical จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds Ennio226FPเดิมหยุด1/ยังเตือน225;13lostเดิมกลับตรวจได้9/ยังพลาด4 เป็นsecondaryไม่ใช้เลือกโมเดล ต้องดูทุกแถวและclassguard



ขั้นถัดไปอ่าน [NEXT_STEP_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/NEXT_STEP_TH.md) ตรวจscore/cut/classconfusionของBเทียบA/Cในguardsที่ยังไม่ผ่านก่อนออกแบบรอบใหม่ ไม่ผ่อนเกณฑ์หรือเลือกcutจากEVAL



8tests/11inputs/15Bfullprediction/30reuseSHA/pairedbootstrap300/3cuts60constraints/independentguards/2bootstrap2000ผ่าน ไม่มีauto-promote ไม่แก้dataset/AE/reference ไม่เปิดouter4



[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/EXPERIMENT_REPORT_TH.md)



## เพิ่มเติม28ตุลาคม2026 — ทดลองbenign FIT coverage รุ่น37



รุ่น37เลือกbenignFITด้วยsource-only85featuremidrank+farthest-first คง5198benign/โควตา1299–1300ต่อsourceและattacksource2ทุกslot ผลinnerEVAL3เครื่อง FP/FN: รุ่น30/CAL2=1142/17, A/source2CAL4=252/53, B36=337/20, C34=332/27, D37=513/12. FITmaxradiusลด63.7–85.1%ทุกsource/quotaและq95ลด แต่meanแย่ลง4/6ชุด ไม่เท่ากับคุณภาพโมเดลดีขึ้นทุกด้าน



ไม่ผ่านprimary/anchor/practicalครบ จึงคงreferenceเดิมและยังไม่ขยายหลายseeds/folds Ennio D37FPR1.741%/worstblock2.663%;SimpleHomeFPR2.579%/worstblock5.535%เกินguards EcoGafgytUDP27→26/27เมื่อเทียบB36 และSimpleHomeTCP23→22/23,UDP25→24/25เมื่อเทียบฐานรุ่น30 แม้FNรวม20→12จากรุ่น36 แต่FP337→513



CALcutSimpleHome .656667→.420 ส่งผลFP85→205 Counterfactualใช้D37scoreที่cutB36เดิมให้รวม292FP/18FNและSimpleHome69FP/9FN แต่เป็นposthocวินิจฉัย ไม่เลือกเป็นcandidateเพิ่ม ยังมีguardsไม่ผ่าน ไม่เปลี่ยนdecisionหรือค้นcutจากEVAL



ขั้นถัดไปควรตรวจscore/cuttransferของรุ่น37ระหว่างCALต้นทางกับheldเทียบรุ่น36ก่อนเปลี่ยนsamplerอีกครั้ง ดูsourceblocksที่กำหนดcutและscoretailภายใต้CALrowsเดิม แล้วตรึงวิธีจากsource-onlyข้อมูล ไม่เลือกcutจากEVAL ไม่ลดguards รายละเอียด [NEXT_STEP_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/NEXT_STEP_TH.md)



ก่อนfitแก้เฉพาะชื่อคอลัมน์pairedCSVและimportstatuslogging เก็บinitiallocks/source/partialrankingไว้และตรวจDanminiinitialrankingตรงทุกarrayหลังแก้ ไม่มีการเปลี่ยนselectorจากผลหรือfitก่อนแก้ Dataset/AE/referenceเดิมคงไว้ ไม่เปิดouter4



[สรุป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/EXPERIMENT_REPORT_TH.md)



## เพิ่มเติม28ตุลาคม2026 — ตรวจCAL transfer รุ่น38



ตรวจCAL→held transferรุ่น38เสร็จแล้ว โดยใช้คะแนนรุ่น36/37เดิม30ชุด ไม่ฝึกหรือเลือกจุดตัดใหม่ สูตรจุดตัด/nextafter/กฎคะแนน>=cutถูกต้อง แต่CALต้นทางถ่ายโอนไปheldได้ไม่ดี โดยเฉพาะEnnioและSimpleHome



แยกผลบนEVALชุดเดิม: รุ่น36@cut36=337FP/20FN → รุ่น37@cut36=292FP/18FN (วินิจฉัยเท่านั้น) → รุ่น37@cut37=513FP/12FN การเปลี่ยนคะแนนที่cutเดิมลด45FP/2FN ส่วนการลดcutบนคะแนนรุ่น37เดียวกันเพิ่ม221FPและตรวจโจมตีเพิ่ม6แถว ทั้ง6อยู่SimpleHome เป็นการแยกเชิงคำนวณตามเส้นทาง ไม่ใช่ข้อพิสูจน์เหตุเชิงสาเหตุ



รุ่น37CALFPR→heldFPR: Ecobee0.246%→0.753%, Ennio0.263%→1.741%, SimpleHome0.292%→2.579%; worstheldblock1.317%/2.663%/5.535%ตามลำดับ เกณฑ์device1.2%/block2%จึงยังไม่ผ่านสองเครื่องหลัง แม้ทุกsourceCALblockผ่าน1%



คงreferenceรุ่น10และcoverageรุ่น24ตามเดิม รุ่นฝึกล่าสุดยังเป็น37 ไม่promoteรุ่น37หรือcounterfactualcutเดิม ไม่เปลี่ยนdataset/AE/sampler/outer4validation-test



ขั้นถัดไปที่เสนอแต่ยังไม่รัน: ตรวจความไม่แน่นอนของcutด้วยCAL-only global-input-group bootstrap และstressการกันCALsource ก่อนตรึงprotocolcalibrationรอบใหม่โดยคงโมเดลก่อน ไม่ใช้EVALเลือกcutหรือpolicy ไม่ลดguards การbootstrapในCALเองไม่รับประกันแก้device shift และsourceที่กันCALยังอยู่ในmodelFIT จึงไม่ใช่การตรวจโมเดลกับเครื่องใหม่ อ่าน [งานถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/NEXT_STEP_TH.md)



[สรุปอ่านง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md) · [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/DIAGNOSTIC_REPORT_TH.md)



CALleave-sourceรุ่น37ผิดเกณฑ์1/12กรณี เทียบรุ่น36ที่0/12 แต่เครื่องที่กันCALยังอยู่ในFIT การทดสอบนี้จึงเป็นความไวของcalibrationเท่านั้น ไม่ใช่unseen-devicevalidation และไม่ได้สร้างcutที่เลือกใช้ใหม่ ผลรุ่น37@cut36ยังมีguardsไม่ผ่าน จึงไม่ใช้cutเดิมเป็นคำตอบอัตโนมัติ



## เพิ่มเติม28ตุลาคม2026 — Historychat หลัง CAL bootstrap รุ่น39



ตรวจCAL-only global-input-group bootstrap รุ่น39เสร็จและauditผ่านแล้ว ใช้24cachedCALscoresของรุ่น36/37 สุ่ม5,000attempts/fold รวม15,000pairedattempts ตรึงdrawsครบก่อนderivedcuts validของfoldกันEcobee/Ennio/SimpleHome1003=5000/2878/2849จาก5,000ต่อfold ธงsupportunstable=ไม่มี/มี/มี เก็บinvalidทุกรอบ ไม่สุ่มทดแทนหรือผ่อนขั้นต่ำ1,000แถว/20blocks



ช่วงvalid-only percentile95%ของcutรุ่น37: Ecobee 0.456667–0.583333; Ennio 0.326667–0.606667; SimpleHome1003 0.380188–0.670000 เป็นconditionalต่อโมเดลและempiricalsourceCAL ไม่ใช่ขอบเขตFPR/coverage95%ของเครื่องใหม่ รอบvalidต่ำกว่า80%ต้องอ่านธงsupportunstableคู่กับช่วง ไม่สรุปว่าเสถียรจากช่วงแคบอย่างเดียว



รุ่นฝึกล่าสุดยังเป็น37 งานวินิจฉัยที่เสร็จล่าสุดเป็น39 referenceยังเป็น10 ไม่ฝึกหรือpredictใหม่ ไม่เปลี่ยนselector/dataset/AE/โมเดล/officialcuts ไม่ใช้EVALเลือกcutหรือpolicy ไม่เปิดouter4validation/test ไม่promote และไม่คำนวณFP/FN/Recall/F1ใหม่จากderivedcuts



ขั้นถัดไปคือออกแบบcalibrationcandidateจากsource-onlyหลักฐานเป็นprotocolแยกก่อนทดลอง คงprimary36/anchorA-source2CAL4/practical30CAL2และFPR/Recall/F1guardsเดิมทั้งหมด bootstrapไม่แก้device shiftเอง และsourceที่กันจากCALในstressรุ่น38ยังอยู่ในFIT ไม่ใช่unseen-model-devicevalidation



[สรุปอ่านง่าย](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/SUMMARY_SIMPLE_TH.md) · [รายงานพร้อมกราฟ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/DIAGNOSTIC_REPORT_TH.md) · [งานถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/NEXT_STEP_TH.md)



ลำดับในแชท: อ่านhandoffรุ่น38และตรึงprotocol39 → พัฒนา/ตรวจรับ42testsและ9regression พร้อมbaseline6cuts/120blocks → ผู้ใช้อนุญาตรันจริง → ตรึง15,000drawsก่อนหาcut → analyze → independentaudit600,000blockrecords → อัปเดตHistorychatและSummarySimpleรุ่น39พร้อมเก็บฉบับก่อนหน้า ไม่เปลี่ยนผลเก่าหรือเลือกcutใหม่



ข้อกำหนดผู้ใช้สำหรับงานถัดไป: ทุกครั้งที่ทดลองต้องอัปเดตHistorychatในบันทึกนี้และSUMMARY_SIMPLE_TH.mdของรุ่นนั้น เก็บpreviouseditionsและrevisionbindings ผล/โมเดล/SummarySimpleรุ่นเก่าต้องยังตรวจย้อนหลังได้



## เพิ่มเติม28ตุลาคม2026 — Historychat รุ่น40 ข้อ1–2



รุ่น40ข้อ1–2เสร็จแล้ว: ขั้นAแยกsupport/tail/bindingจาก24cachedCALscoresและ15,000draws/600,000blockrecords39เดิม ไม่มีการสุ่มเพิ่ม/fit/predict/หาcandidatecutหรือใช้EVALเลือกวิธี supportinvalidเดิม0/2122/2151เกิดจากsourceEcobeeCALในสองfoldหลัง ไม่ใช่heldEVAL cut37within-exact-binding-setvariance40.77%/91.52%/39.18%และbetween59.23%/8.48%/60.82%ตามfoldกันEcobee/Ennio/SimpleHome เป็นvarianceidentityตามpartition ไม่ใช่สัดส่วนสาเหตุเชิงcausal



ที่officialcut37เดิมพบ1/2/10globalgroupsตามสามfoldที่เพิ่มcopyหนึ่งชุดแล้วเกินCALbudget1แถว Ecobee/EnniofoldมีSimpleHomeblock3 N1541/FP14/budget15→N1543/FP16/budget15 ส่วนSimpleHomefoldมีEcobeeblock2 N1040/FP10/budget10→N1041/FP11/budget10 เป็นlocalstressที่cutเดิม ไม่ใช่budgetbugหรือหลักฐานว่าcandidateจะลดheldFP



รุ่นฝึกล่าสุดยัง37 งานวินิจฉัยล่าสุด40ขั้นA reference10เดิม คงdataset/AE/selector/โมเดล/officialcuts/outer4 ไม่คำนวณcandidateEVALmetrics ไม่promote



ขั้นBตรึงprotocolcandidateเพียงหนึ่งวิธี: one-extra-global-input-groupfeasibilityguard ผ่านnominalและทุกกลุ่มที่เพิ่มcopyหนึ่งชุดร่วมข้ามsource/blocks คงbudget1%/min1000/max20blocks/nextafter/>= ไม่ใช้bootstrapendpoint/medianหรือcut36floor ยังไม่รันcandidate ขั้นถัดไปพัฒนาและตรวจimplementationแยกก่อนหาcut แล้วตรึงcutsก่อนEVAL คงprimary36/anchorA-source2CAL4/practical30CAL2และguardsเดิมครบ



[SummarySimpleรุ่น40](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) · [รายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/DIAGNOSTIC_REPORT_TH.md) · [protocolขั้นB](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md)



ลำดับในแชท: ผู้ใช้อนุญาตข้อ1–2 → ตรึงdiagnosticplan/source/tests/354inputs →13testsผ่าน → reuse15,000draws39และ600,000blockrecordsโดยไม่มีRNG → แยกsupport/tail/margin/bindingvariance → เลือกcandidateเดียวจากCALและตรึงprotocolขั้นBโดยยังไม่หาcut/เปิดEVAL → อัปเดตHistorychat/SummarySimpleพร้อมเก็บpreviouseditions ไม่เปลี่ยนSummarySimple39หรือผลเก่า



## เพิ่มเติม28ตุลาคม2026 — Historychat ตรวจรับโปรแกรม40ขั้นBข้อ1



รุ่น40ขั้นBข้อ1พัฒนาและตรวจรับโปรแกรมเสร็จแล้ว ผ่าน33deterministictests ตรวจbinaryfeasibilityเทียบexpandedrowsและindependentdescendingrank ครอบคลุมglobalgroupsซ้ำข้ามsource/block/หลายแถว/nominal+ทุกgroupstress/nextafter/ties/budget/support999–1000/degenerate/ปฏิเสธEVALและการเขียนทับ



อ่านเฉพาะCALรุ่น37จริง12scorebundlesและmetadataเพื่อยืนยันroles/sourceexclusion/groups/originalsupport/60FPbudgetsที่officialcut37เดิม Real-dataexecutiongateปิดทั้งsolverและauditระหว่างcheck; realCALcutsearch/candidatecut/EVALmetricsยังเป็น0 source/tests/protocol/inputs/runtimeตรึงSHAและsource_snapshotแล้ว ไม่มีโฟลเดอร์ผลstage_B_candidate_001



พร้อมทำข้อ2เฉพาะคำนวณ3candidatefoldcuts/60robustblockcutsจากCALเดิมและaudit/freezeก่อนEVAL แต่ยังไม่เริ่มข้อ2 รุ่นฝึกล่าสุด37 reference10และdataset/AE/selector/โมเดล/officialcutsเดิม ไม่สุ่ม/fit/predictใหม่ การผ่านตรวจโปรแกรมไม่ใช่candidateผ่านFPR/Recall/F1หรือproduction



เมื่อเริ่มข้อ2 ให้ตรวจacceptededitionSHAก่อน แล้วใช้คำสั่งcalibrateที่เปิดgateอย่างชัดเจน คงnominal+one-extra-global-groupconstraintsร่วมทุกsource/blocks ไม่ใช้bootstrapendpoint/medianหรือcut36floor ตรึงCAL_CUTOFF_MANIFESTหลังauditก่อนEVAL ขั้นประเมินEVALยังเป็นงานแยกและต้องคงprimary36/anchorA-source2CAL4/practical30CAL2พร้อมguardsเดิมทั้งหมด



[SummarySimpleรุ่น40ปัจจุบัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) · [รายงานตรวจรับโปรแกรม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_implementation_001/READINESS_REPORT_TH.md) · [คู่มือ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/src/diagnostics/cal_group_stress_v40/README.md)



คำสั่งผู้ใช้รอบนี้ให้ทำเฉพาะข้อ1และแจ้งเมื่อพร้อมข้อ2 จึงทดสอบsolverด้วยข้อมูลจำลอง/ตรวจCALmetadataและfixedoldcutsเท่านั้น ไม่มีrealcandidatecut/EVALmetricใหม่ SummarySimple40ฉบับขั้นAและเอกสารก่อนแก้12ไฟล์ถูกเก็บในrevisionarchive ไม่แก้source/manifest/ผลเก่าที่ล็อกแล้ว อัปเดตHistorychatและSummarySimpleตามข้อกำหนดผู้ใช้



## เพิ่มเติม28ตุลาคม2026 — Historychat คำนวณCALรุ่น40ขั้นBข้อ2



รุ่น40ขั้นBข้อ2คำนวณcandidateCALcutsและauditเสร็จแล้ว ใช้12cachedsourceCALbundlesของโมเดล37เดิม ตรึง3foldcuts/60robustblockcutsก่อนEVAL ตรวจnominal60blocksและ3,219,820globalgroupstress/blockconstraintsผ่าน binaryminimum-feasibilityทวนกับindependentdescendingrankทุกblock โดยไม่ปรับprotocol/controls/guards



cut37เดิม→candidateตามfoldกันเครื่อง: Ecobee 0.496667→0.510000; Ennio 0.420000→0.426667; SimpleHome1003 0.420000→0.436675 ตัวเลขในเอกสารปัดเพื่ออ่าน ค่าจริงใช้float64ในcandidate_CAL_cutoffs.jsonทุกบิต



ทั้ง3foldcutเปลี่ยนจึงไม่ใช่degeneratecase แต่ยังไม่มีcandidateEVALmetricsหรือFPR/Recall/F1qualification ไม่มีfit/predict/drawใหม่ คงโมเดล37/reference10/dataset/AE/selector/officialcuts/outer4เดิม ไม่promote



ขั้นคำนวณCALข้อ2เสร็จแล้ว ขั้นประเมินEVALเป็นงานแยกหลังcutfreeze ต้องใช้cachedscores/rowsเดิมและcandidatecutsที่ตรึง คงprimary36/anchorA-source2CAL4/practical30CAL2พร้อมFPR/Recall/F1/supportguardsเดิมครบ ไม่ย้อนปรับcut/stress/control/selectorจากผล EVAL การผ่านCALไม่รับรองheldFPR/Recallหรือproduction



[SummarySimple40ปัจจุบัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md) · [รายงานCAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/CAL_REPORT_TH.md) · [cutmanifest](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json)



ผู้ใช้อนุญาตข้อ2แล้วให้แจ้งเมื่อเสร็จ จึงตรวจSHAacceptededition/ผลเดิมก่อนเปิดreal-dataexecutiongate คำนวณCALและaudit/freezeผลเท่านั้น ไม่เริ่มEVAL 120realCALsearchfunctioncallsคือ60solver+60rankaudit ไม่ใช่ฝึก120models เก็บofficialcutsเดิมและpreviousdocumenteditionsครบ



## เพิ่มเติม29ตุลาคม2026 — Historychat ประเมิน candidate40 ตามแผน



ผู้ใช้อนุญาต “ต่อไปประเมิน candidate ตามแผน” หลังCALcutfreeze งานรอบนี้พัฒนาโปรแกรมประเมินและตรวจ18testsก่อนfreeze แล้วคำนวณEVALหนึ่งครั้งด้วยcutsเดิมและauditอิสระ ไม่ปรับmethod/thresholdจากผล



ประเมิน candidate40 ด้วยจุดตัด CAL ที่ตรึงแล้วครบ3fold และตรวจอิสระเสร็จ: ไม่ผ่าน primary/anchor/practical ทั้งสาม จึงไม่ผ่านเกณฑ์ไปตรวจหลาย seeds/folds และไม่ promote รุ่นฝึกล่าสุดยัง37 รุ่นอ้างอิง10เดิม



| Held device | cut CAL candidate | FP37→candidate | FN37→candidate | FPR candidate | worst block FPR |

|---|---:|---:|---:|---:|---:|

| Ecobee | 0.510000000 | 40→29 | 6→6 | 0.5456% | 1.1289% |

| Ennio | 0.426666667 | 268→268 | 3→3 | 1.7411% | 2.6632% |

| SimpleHome1003 | 0.436674960 | 205→182 | 3→3 | 2.2893% | 5.0943% |



บน EVAL เดิม FP ลดจาก513เป็น479แถว (ลด34 หรือ6.63%) และ FN คง12แถว เทียบโมเดล37ที่ใช้ official cut เดิม ทั้ง34แถวที่เปลี่ยนเป็น benign เดิม ไม่มี TP สูญเสียเพิ่ม closed-head F1 คงเดิมทุกfold แต่ไม่ได้หมายความว่า Recall ผ่านทุก control



Ennio FPR=1.7411% และ SimpleHome1003=2.2893% เกินเพดาน1.2%; normalblock ที่เกิน2% คือ Ennio blocks1/3/4 และ SimpleHome blocks2/3 (นับblockจาก0) Mean-device FPR=1.5253% ยังสูงกว่า primary36=1.0089% และ anchor=0.6680%; ต่ำกว่า practical30=3.7630% เพียงคู่เดียว



Recall guard ไม่ผ่าน primary ที่ Ecobee/gafgyt_udp:27→26จากsupport27 และไม่ผ่าน practical ที่ SimpleHome/gafgyt_tcp:23→22จาก23 กับ gafgyt_udp:25→24จาก25 งบ floor(1%×support)=0 ทุกกรณี เหล่านี้เป็นข้อด้อยเมื่อเทียบ control ไม่ใช่ TP ที่สูญเสียเพิ่มจากการยกcut37ในรอบนี้ Macro recall/closed-head F1/usefulness/targetsupport ผ่านทั้งสาม แต่ชดเชย guard ที่ตกไม่ได้



ใช้9 cached EVAL scorebundlesเดิมเท่านั้น ตรึง source/tests/runtime/inputSHA และสำเนา3CALcutsก่อนเปิด EVAL arrays; คืน12control/context routes ตรงผล37ทุกตัว แล้ว audit15routes/30row-pattern confusion pairs/75normalblockrates/3comparison decisions ผ่าน ไม่มี fit/predict/สุ่มใหม่/ปรับcutจากEVAL/เปลี่ยนdataset/selector/AE/reference/เปิดouter4



ผลเป็น development/posthoc เพราะเห็น EVAL หลายรอบแล้ว ไม่ใช่ independent confirmation การผ่าน CAL group-stress ไม่รับรอง held-device FPR และไม่แก้ support instability ที่พบใน39 รอบนี้รายงาน pointmetrics และ exact guards ไม่มี bootstrap/CI ใหม่



หยุด candidate นี้ตามเกณฑ์เดิมและคง reference10 ไม่ขยายหลาย seeds/folds หรือเปิด outer4 ด้วย candidate ที่ไม่ผ่าน หากจะพัฒนาต่อ ให้จัดทำ protocol ใหม่สำหรับวิเคราะห์ช่องว่างการถ่ายโอน CAL→held โดยใช้หลักฐานที่มีแล้วกำหนดสมมติฐาน/ข้อมูลที่อนุญาต/เกณฑ์หยุดก่อนทดลองรอบใหม่ ไม่ไล่ปรับ cut/stress/control/guards ให้ผ่าน EVAL ที่เห็นแล้ว งานใหม่นี้ยังไม่เริ่มและไม่มีการฝึกหรือเปลี่ยน dataset ในรอบนี้



[รายงาน EVAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_EVAL_001/EVAL_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_EVAL_001/completion.json) · [CAL cut manifest เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_candidate_001/CAL_CUTOFF_MANIFEST.json)



## เพิ่มเติม29ตุลาคม2026 — Historychat เตรียม protocol41 ข้อ1



ผู้ใช้ให้เริ่มจากข้อ1และแจ้งเมื่อเสร็จ จึงหยุดที่การเตรียมprotocol ไม่รันข้อ2



ข้อ1เสร็จแล้ว: เตรียมและตรึง protocol41 สำหรับตรวจรับการถ่ายโอน CAL ระหว่าง source ยังไม่รันข้อ2 รุ่นฝึกล่าสุด37 ผลวินิจฉัย/ประเมินที่เสร็จล่าสุด40 และ reference10เดิม



พบว่าการกันCALsourceออกทีละเครื่องทำครบ24กรณีในรุ่น38แล้ว จึงแก้ข้อเสนอเดิมให้ตรวจรับและใช้ผลเก่า ไม่รันซ้ำอ้างเป็นผลใหม่ ส่วนเพิ่มที่กำหนดไว้คือแยกกลุ่ม input ของsourceที่กันออกว่าซ้ำกับ CAL3sourcesที่เหลือหรือไม่ โดยใช้ diagnostic cutsเดิม ไม่ตั้งcutแยกกลุ่ม



เตรียมรายการ24cachedCALscorebundlesของ36/37และmetadata11ไฟล์พร้อมSHAเท่านั้น ยังไม่เปิด numerical arrays ไม่คำนวณcut/FPR/Recall/F1/partitionใหม่ ไม่สร้างrunner/analysis_001 ไม่สุ่ม/fit/predict ไม่เปลี่ยนdataset/AE/selector/officialcuts/reference และไม่อ่านEVALเพื่อเลือกวิธี



sourceที่กันออกจาก CALยังอยู่ใน FIT ของโมเดลเดิม จึงไม่ใช่การรับรองเครื่องที่โมเดลไม่เคยเห็น กลุ่มsource-specificหมายถึงไม่อยู่ในCAL3sourcesที่เหลือเท่านั้น ผลCALbenignไม่วัดattackRecall/F1 และไม่ทำให้candidate40ที่ไม่ผ่านกลายเป็นผ่าน



ข้อ2ต้องตรวจโปรแกรมก่อนรัน ทวน120originalblockcuts/24leave-sourcecasesให้ตรง38ก่อนรับตารางpartition ตรวจroles/metadata/groupidentityและcountsอิสระ หากไม่ตรงให้หยุดและเก็บข้อผิดพลาด หากไม่มีหลักฐานเพิ่มให้สรุปว่าไม่มีcandidateใหม่รองรับ ไม่เปิดEVAL/ฝึก/เปลี่ยนข้อมูลอัตโนมัติ



รอขั้นพัฒนาและตรวจโปรแกรมข้อ2ตามprotocolที่ตรึงก่อน จึงค่อยตรวจรับผล38เดิมและคำนวณคำอธิบายgroup-overlapในCAL การทำข้อ1เสร็จไม่ใช่การอนุญาตให้รันข้อ2ต่อในรอบนี้



[protocol41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [แผนที่ตรึง](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/protocol_plan.json) · [ขอบเขตที่แก้จากข้อเสนอเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/preparation/scope_review.json) · [ผล38เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)



## เพิ่มเติม29ตุลาคม2026 — Historychat รุ่น41ข้อ2 ตรวจรับและแยกกลุ่มCAL



ผู้ใช้อนุญาต “เริ่มทำข้อ2ได้เลย” จึงพัฒนาและตรวจโปรแกรมก่อนfreezeแล้วรันตามprotocol41เดิม ไม่เปลี่ยนคำถาม/จุดตัดตามผล



ข้อ2เสร็จแล้ว: พัฒนาโปรแกรม ผ่าน28synthetic testsก่อนfreeze และรัน CAL-only พร้อมauditอิสระครบ รุ่นวินิจฉัยล่าสุด41 รุ่นฝึกล่าสุด37 และ reference10เดิม ไม่มีcandidateใหม่



ทวน120originalblockcutsและ24leave-CAL-sourceกรณีตรงรุ่น38ทุกค่า ผลส่วนนี้เป็นการตรวจรับหลักฐานเก่า ไม่ใช่การค้นพบใหม่ รุ่น36ยัง0/12กรณีเกินเพดาน1.2%/2%; รุ่น37ยัง1/12กรณีเดิม คือ inner_00/กันSimpleHome1003ออกจากCAL



ส่วนเพิ่มพบกลุ่มinputซ้ำกับCALอีก3sourcesใน5จาก12source-fold settings (10จาก24กรณีเมื่อแยกสองโมเดล) มีเพียง4–8แถว/1–3กลุ่มในกรณีที่ไม่ว่าง อีก7settingsไม่มี sharedgroup ทุกsharedstratumมีsupportต่ำกว่า1000 เก็บemptyเป็นnull ไม่แทนด้วยอัตราศูนย์



| ส่วนของSimpleHomeกรณีเดิม | จำนวนแถว | กลุ่มinput | FPแถว | FPR | FPpatterns | pattern FPR |

|---|---:|---:|---:|---:|---:|---:|

| all | 7703 | 7100 | 217 | 2.8171% | 185 | 2.6056% |

| shared | 4 | 2 | 2 | 50.0000% | 1 | 50.0000% |

| source_specific | 7699 | 7098 | 215 | 2.7926% | 184 | 2.5923% |



FP215จาก217แถวหรือ99.08%อยู่ในsource-specific แต่แถวส่วนนี้ก็มี99.948%ของข้อมูลกรณีนั้นอยู่แล้ว จึงเป็นคำอธิบายองค์ประกอบ ไม่พิสูจน์ว่ากลุ่มเฉพาะsourceมีความเสี่ยงสูงกว่า/เป็นสาเหตุของFP หรือการลบกลุ่มซ้ำจะช่วยได้ sharedมีข้อมูลน้อยเกินไปสำหรับข้อสรุปเปรียบเทียบความเสี่ยง



อ่าน24cachedsourceCALscoresของ36/37และmetadataเดิมเท่านั้น ตรวจ432partition rows/216paired deltas พร้อมJSON–CSV/empty/low-support/row-patternidentities ใช้cut38เดิมทุกstratum ไม่มี EVAL/FIT/outer4/model/rawfeature loader ไม่fit/predict/สุ่ม/เปลี่ยนdataset/selector/AE/officialcuts/reference ไม่ลบsharedgroupsออกจากCAL



Sourceที่กันออกจากCALยังอยู่ในFIT จึงไม่ใช่unseen-model-devicevalidation และ source-specificหมายถึงไม่อยู่ในCAL3sourcesที่เหลือเท่านั้น ไม่วัดattackRecall/F1หรือยืนยันheldFPRใหม่ กรณีต่างๆซ้ำ/สัมพันธ์กัน ห้ามรวมFPของ24casesเป็นbenchmarkอิสระหรือทำCI/p-valueจากจำนวนcase ผล paired36→37รวมทั้งความต่างคะแนนและdiagnosticcutของแต่ละโมเดล ไม่ใช่ผลselectorล้วน



ปิดงาน41ตามขอบเขตและคงreference10 ข้อมูลที่เพิ่มช่วยอธิบายpartition แต่ยังไม่รองรับcalibrationcandidateใหม่ ไม่ยกcut/ลบกลุ่ม/ผ่อนguardsหรือขยายseeds/folds/เปิดouter4อัตโนมัติ หากพัฒนาต่อ ต้องกำหนดสมมติฐานและprotocolใหม่ให้ตรงเป้าหมายใช้งาน รวมถึงจะมีCALปกติอิสระของเครื่องใหม่ได้หรือไม่ ห้ามย้ายheldEVALเดิมมาเป็นCAL งานใหม่ดังกล่าวยังไม่เริ่ม



[รายงานรุ่น41](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/revisions/analysis_001/DIAGNOSTIC_REPORT_TH.md) · [ผลตรวจอิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/analysis_001/independent_audit.json) · [protocolเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [ผล38ที่นำมาใช้](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/CAL_leave_source_sensitivity.json)

