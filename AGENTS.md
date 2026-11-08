# กฎการทำงานของ ML1byPlanE

กฎนี้ใช้กับโฟลเดอร์ `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE` และโฟลเดอร์ย่อย

## กฎการทำงานเพิ่มเติม

- ห้ามอ้างว่างานเสร็จ ทดสอบผ่าน หรือบันทึกไฟล์แล้ว หากไม่มีผลตรวจยืนยัน แยก “แผน/ร่าง/ทำแล้ว/ตรวจแล้ว” ให้ชัด
- ห้ามเดาสถานะหรือเติมหลักฐานที่ขาด หากไม่ทราบให้ระบุ UNKNOWN และตรวจจากไฟล์ต้นทาง
- ห้ามลดเกณฑ์ตรวจรับ เปลี่ยนสูตร ขอบเขต หรือข้ามขั้นเพื่อให้ผลผ่าน ต้องเสนอเหตุผลก่อนเปลี่ยน
- ห้ามซ่อนผลไม่ผ่านหรือเลือกแสดงเฉพาะผลดี เก็บข้อผิดพลาด ข้อจำกัด และทุก attempt
- ห้ามตีความการอนุมัติขั้นหนึ่งเป็นการอนุมัติทุกขั้น แต่ไม่ต้องขอซ้ำสำหรับงานที่อนุมัติไว้ชัดเจนแล้ว
- ก่อนแก้ไฟล์ ให้ตรวจการเปลี่ยนแปลงล่าสุด ห้ามเขียนทับงานผู้ใช้หรือผลที่ตรึงแล้ว
- อ่านสรุปหลักก่อน แล้วเปิดเฉพาะเอกสารที่จำเป็น ไม่อ่านประวัติทั้งหมดซ้ำโดยไม่มีเหตุผล
- เมื่อจบรอบ ให้แจ้งสิ่งที่ทำ ผลตรวจ งานค้าง และขั้นถัดไป พร้อมอัปเดตสรุปให้ตรงหลักฐาน
- ห้ามแก้ไฟล์นอกโฟลเดอร์ `D:\ProjectFinal4Y1T\PlanForTestModel\ML1byPlanE` หากต้องทำงานนอกโฟลเดอร์นี้ ต้องแจ้งขอบเขตและเหตุผลให้ชัดเจน พร้อมขออนุมัติก่อนดำเนินการ
- ถ้าต้องมีการโหลดอะไรเพิ่มเติม หรือยุ่งอะไรเกี่ยวกับนอกโฟลเดอร์ให้แจ้งเตือนเป็น warning icon มากก่อน
- หากต้องการใช้Browser ต้องขอมาก่อนพร้อมบอกว่าจะทำอะไร ให้ใส่iconด้วยจะดีมากเพื่อจะได้รู้ว่าจะขออะไร
- หากต้องการใช้คอมพิวเตอร์นอกโฟลเดอร์งานแจ้งด้วยว่าจะทำอะไร

---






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
# HANDOFF_CURRENT — งาน ML–IoT

ปรับร่าง: 2026-11-06 | หลักฐานตรวจล่าสุด: 2026-11-06

## เป้าหมาย

สร้างเว็บตรวจทราฟฟิก IoT ต่อเนื่องอัตโนมัติ โดยพิสูจน์คุณภาพบนอุปกรณ์จริงที่ไม่เคยใช้ฝึกก่อน แล้วตรวจ raw→features→prediction และทดสอบ shadow ก่อนใช้งานจริง ใช้เพื่อการศึกษา ผู้ใช้ยังไม่มี IoT ในเครือข่ายตนเอง ไม่บังคับใช้ CIC

## Workspace

ข้อจำกัดruntime: .venvตรวจcoreML/metadata200กรณีแล้ว ยังไม่ได้ย้ายหรือตรวจpinnedwebworkers9bundles/XGBnative3.0.5ใหม่ ห้ามสลับservingregistryโดยอาศัยผลทดสอบนี้เพียงอย่างเดียว

PythonงานML: `D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/.venv/python.exe` ใช้ `ml.cmd`/`ml-python.cmd` เป็นหลัก; environmentแยกและผ่านcore/DLL/200syntheticแล้ว ดู `docs/getting_started/PYTHON_ENV_TH.md` กับ `deliverables/python_env_2026-11-06_v1/REPORT_TH.md` ไม่ใช้nongplaเป็นค่าเริ่มต้นของงานMLใหม่ ไม่แก้Python/PATHส่วนกลาง

ML: `D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE`\
เว็บ: `D:/ProjectFinal4Y`\
Skill: `C:/Users/noppa/.codex/skills/mle-workflow/SKILL.md`

อ่าน AGENTS.md ที่เกี่ยวข้องและรายงานเฉพาะงานก่อนดำเนินการ หากสรุปขัดกับหลักฐาน ให้ตรวจรายงานและ manifest/completion

## สถานะ

- อยู่ขั้น1: data gate ยังไม่ผ่าน
- RF36 เป็นต้นแบบ offline ยังไม่รับรอง production
- ล่าสุด: ฝึก53 / full FIT44 / วินิจฉัย54 / reference10
- ยังไม่มีโมเดล B42; `active_model=null`
- พัฒนาตัวจัดลำดับแพ็กเก็ต/B42/ตัวตรวจอิสระแล้วในขอบเขตที่ทดสอบ ยังไม่ปิด full-file validation บนข้อมูลอิสระ
- HCRL A13 ตรวจ candidate207,536แถวแล้ว แต่ยังขาดหลักฐานหน่วยอุปกรณ์/แคมเปญอิสระ จึง qualified0 และยังแบ่ง FIT/DEV/CAL/CONFIRM ไม่ได้
- ผู้ใช้เลือกคง HCRL เป็น feasibility; สาม capture ที่เปิดแล้วห้ามใช้ blind CONFIRM

- รอบA19(6พ.ย.): ทดสอบ200/200 ตรวจA–L121rawrows/1380cells+บัญชีส่วนนอก40cellsตรงกัน ไม่resolveค่าM/N literalunmatched115/blank6 พบrow53หัวตารางA–Fซ้ำ/G–Kต่าง ไม่ส่งความหมายข้ามblock qualified0 รอowner manifest/schema/สิทธิ์/unit-lineage/raw-labeljoin

## การตัดสินใจและงานถัดไป

ตรวจ metadata เพิ่มตามลำดับ:\
**UNSW Attack Traces → UQ-IoT-IDS2021 → MU-IoT**\
ยังไม่มีแหล่งใหม่ผ่านการรับรอง

ต้องได้สิทธิ์ใช้ไฟล์, inventory, physical-unit/session/campaign/lineage, raw↔label mapping, normal/attack coverage และกลุ่ม fresh CONFIRM ก่อนรับข้อมูลและแบ่งชุด

A19อนุมัติและทำครบmetadataเฉพาะบริเวณพร้อมบัญชีส่วนนอกแล้ว ยังwhole-workbookready=false/data gateNO_GO ไม่เดาวันที่/ชื่อไฟล์ ไม่ตีtested/G–Kเป็นlabels เตรียมPUBLISHER_QUESTIONS_EN.mdแต่ยังไม่ส่ง ขั้นถัดไปขอหลักฐานเจ้าของก่อนmapper/แบ่งชุด/ฝึก ถ้าค้นออนไลน์หรือรับไฟล์เพิ่มต้องเสนอขอบเขตขออนุมัติใหม่

ฉบับแปลไทยของคำถามเจ้าของข้อมูล (แปลเท่านั้น ยังไม่ส่ง): `deliverables/unsw_publisher_questions_th_2026-11-06_v1/PUBLISHER_QUESTIONS_TH.md`

ข้อระวัง: interval labels ไม่ใช่ packet labels อัตโนมัติ; UNSW-IoTraffic ไม่มี event ground truth; dataset/DOI/ชื่อไฟล์ต่างกันไม่ยืนยันความอิสระ

## ขอบเขตที่ต้องรักษา

- เก็บผลเก่าและทุก attempt; อัปเดต Historychat/SummarySimple ทุกการทดลอง
- คง dataset/reference/B42 จนมีการอนุมัติเปลี่ยนชัดเจน
- คง unseen physical devices และ no_target_CAL
- ไม่ใช้ EVAL/CONFIRM เลือกสูตรหรือจุดตัด; ไม่ random-row split แทนกลุ่มอิสระ
- ไม่ตี UNLABELED เป็น normal หรืออนุมานหน่วยจริงจาก IP/MAC/ชื่อรุ่น
- การอนุมัติวางแผนไม่ครอบคลุมดาวน์โหลด เปิด packet/labels ใหม่ ซื้อ ส่งข้อความ ฝึก หรือเปิดระบบจริง
- งานเพิ่มนอกขอบเขตต้องเสนอเหตุผล ผลปัจจุบัน และขอ Approve ก่อน
- 10แจ้งเตือน/วันเป็นสมมติฐานกำลังตรวจรวม ไม่ใช่ผลวัด FP/day
- งานข้อมูลรอบล่าสุดไม่ได้เพิ่มคุณภาพโมเดล เพราะไม่มีการฝึกหรือคะแนนใหม่

## ลำดับหลักที่เหลือ

1. รับรองข้อมูลอิสระ ← ปัจจุบัน
2. ตรวจ B42 ต่อเนื่องเต็มไฟล์
3. ตรึง FIT/DEV/normal CAL/CONFIRM
4. ฝึก baseline และตั้งจุดตัดจาก CAL
5. วิเคราะห์ผิดพลาดและตรวจรับ CONFIRM หลัง freeze
6. เชื่อมเว็บ ทดสอบ replay/shadow และตรวจรับระบบ

## เอกสารอ้างอิง

ร่างส่งต่อรวมคำยืนยัน B42 จากแชทกับหลักฐานล่าสุด: `deliverables/handoff_b42_developer_2026-11-06_v1/DRAFT_HANDOFF_TH.md` และ `NEXT_DEVELOPER_PROMPT_TH.md` ในโฟลเดอร์เดียวกัน ผู้ใช้เลือกทิศทาง B42 แล้ว แต่ network traffic vs telemetry/บทบาท AE/วันส่งยังต้องยืนยัน ร่างนี้ไม่อนุมัติทดลองใหม่หรือเปลี่ยน data gate; เว็บใต้ MLroot/webapp มีสามตระกูล9bundlesและ auth/review/reports ตามหลักฐานเดิมแล้ว อย่าใช้ข้อสรุปจากเว็บ D:/ProjectFinal4Y ว่ายังไม่มีฟังก์ชันเหล่านี้

ส่งต่องานล่าสุด: `deliverables/handoff_current_2026-11-06_v1/START_HERE_TH.md` และ `DOCUMENT_MAP_TH.md`; มีร่างอีเมล/ช่องทางผู้เผยแพร่ ผู้ช่วยยังไม่ส่ง ผู้ใช้ส่งเองหรือไม่UNKNOWN ตารางตรวจรับและprotocolคำตอบยังเป็นข้อเสนอ

รอบล่าสุด: `deliverables/unsw_region_a19_2026-11-06_v1/` อ่าน `REPORT_TH.md`, `NEXT_STEP_TH.md`, `READINESS.json` ก่อนทำต่อ

พาธต่อไปนี้อยู่ใต้ workspace ML:

แผน/ร่างขอหลักฐาน/สถานะ:\
`deliverables/independent_source_plan_2026-11-04_v1/`\
อ่าน `PLAN_TH.md`, `METADATA_REQUESTS_EN.md`, `READINESS.json` ตามงาน

ผล A13:\
`deliverables/hcrl_candidate_a13_2026-11-04_v1/REPORT_TH.md`

สถานะรวม:\
`docs/status/LATEST_STATUS_TH.md`

หลังจบรอบ ให้อัปเดตสรุปนี้เฉพาะสถานะ การอนุมัติ งานถัดไป และพาธหลักฐาน รายละเอียดเก็บในรายงานแยก
