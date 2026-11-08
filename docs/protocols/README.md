# กติกาทดลอง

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





ล่าสุด29ตุลาคม2026: [protocol41เดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [ข้อ2เสร็จแล้ว CAL-only ไม่สร้างcandidate](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/revisions/analysis_001/DIAGNOSTIC_REPORT_TH.md)



ก่อนหน้า29ตุลาคม2026: [protocol41 — ตรวจรับผลsourceCAL38เดิมและวางแผนแยกกลุ่มinput](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SOURCE_TRANSFER_V41_PROTOCOL_TH.md) · [เตรียมเท่านั้น ยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_source_transfer_v41/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า29ตุลาคม2026: [กติกาประเมิน candidate40 ที่ตรึงก่อนEVAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_CANDIDATE_EVAL_V40_PROTOCOL_TH.md) · [ผลไม่ผ่านทั้งสามคู่](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_EVAL_001/EVAL_REPORT_TH.md)



ก่อนหน้า28ตุลาคม2026: [protocol40ขั้นBเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) · [คำนวณCALcutsตามprotocolแล้ว ยังไม่ประเมินEVAL](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/revisions/stage_B_CAL_001/CAL_REPORT_TH.md)



ก่อนหน้า28ตุลาคม2026: [protocol40ขั้นBเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) · [โปรแกรมตรวจรับแล้ว ยังไม่คำนวณcandidatecut](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/stage_B_implementation_001/READINESS_REPORT_TH.md)



ก่อนหน้า28ตุลาคม2026: [วินิจฉัยtail40ขั้นA](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_TAIL_INFLUENCE_V40_DIAGNOSTIC_TH.md) · [protocolcandidate40ขั้นBยังไม่รัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_tail_protocol_v40/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [CAL group bootstrapรุ่น39](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_GROUP_BOOTSTRAP_V39_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_group_bootstrap_v39/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [CAL transfer diagnosticรุ่น38](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/CAL_TRANSFER_V38_DIAGNOSTIC_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [benignFITcoverageรุ่น37](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_COVERAGE_V37_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [RF11benign-onlyรุ่น36](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_DIVERSITY_V36_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [วินิจฉัยsource diversityรุ่น35](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SOURCE_DIVERSITY_V35_DIAGNOSTIC_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/source_diversity_v35/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [RF11source2เทียบ4รุ่น34](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SOURCE_DIVERSITY_V34_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v34/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า28ตุลาคม2026: [ตรวจความพร้อม source diversity รุ่น33](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SOURCE_DIVERSITY_V33_READINESS_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_source_diversity_v33/SUMMARY_SIMPLE_TH.md) — ยังไม่ฝึก



ก่อนหน้า28ตุลาคม2026: [fixed row weightsรุ่น32](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_EQUAL_WEIGHTS_V32_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_equal_weights_v32/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [วินิจฉัย413newFPรุ่น31](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/BINARY_NEW_FP_V31_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/binary_new_fp_v31/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [binary inner-deviceรุ่น30](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BINARY_INNER_V30_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_binary_inner_v30/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [signed marginรุ่น29](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_SIGNED_MARGIN_V29_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_signed_margin_v29/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [ตรวจ6lost attacksรุ่น28](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MARGIN_LOST_ATTACKS_V28_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/margin_lost_attacks_v28/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [ทดลองclassconfidenceรุ่น27](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_CLASS_CONFIDENCE_V27_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_class_confidence_v27/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [วินิจฉัยSamsung FPรุ่น26](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SAMSUNG_FP_V26_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/samsung_fp_v26/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [CAL หลายอุปกรณ์รุ่น25](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_MULTISOURCE_CAL_V25_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_multisource_cal_v25/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [RF11 สองแบบบน global holdout รุ่น24](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_GROUP_HOLDOUT_V24_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_group_holdout_v24/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [กันรูปแบบทั้งกลุ่มรุ่น23](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/PATTERN_HOLDOUT_V23_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/pattern_holdout_v23/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [เตรียมcoverage10kรุ่น22](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_COVERAGE10K_V22_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage10k_v22/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [ทดลองปิดjittermeanรุ่น21](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_JITTER_ABLATION_V21_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_jitter_ablation_v21/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [ตรวจfeatures/coverageรุ่น20](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/FEATURE_COVERAGE_V20_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_coverage_v20/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [ตรวจคะแนนและจุดตัดรุ่น19](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SCORE_THRESHOLD_V19_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/score_threshold_v19/SUMMARY_SIMPLE_TH.md)



ก่อนหน้า: [benignweight2รุ่น18](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_BENIGN_WEIGHT_V18_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_weight_v18/SUMMARY_SIMPLE_TH.md)



ใหม่: [ตรวจbenign score shiftรุ่น17](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/BENIGN_SHIFT_V17_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benign_shift_v17/SUMMARY_SIMPLE_TH.md)



ใหม่: [กติกาจำนวนแถวฝึกรุ่น16](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_LEARNING_CURVE_V16_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_learning_curve_v16/SUMMARY_SIMPLE_TH.md)



ใหม่: [กติกาเลือกแถวTCP/UDPรุ่น15](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_COVERAGE_V15_PROTOCOL_TH.md) · [ผล](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_coverage_v15/SUMMARY_SIMPLE_TH.md)



ไฟล์เอกสารจริงอยู่ในโฟลเดอร์นี้แล้ว อ่านฉบับปรับลิงก์ได้จากคอลัมน์แรก ส่วนต้นฉบับคงbytesเพื่อให้ตรวจหลักฐานเดิมได้



| ฉบับอ่านตามโครงสร้างใหม่ | ต้นฉบับที่ใช้ตรวจผล |

|---|---|

| [BENCHMARK_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/BENCHMARK_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/BENCHMARK_PROTOCOL_TH.md) |

| [COVERAGE_DIAGNOSTICS_V14_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/COVERAGE_DIAGNOSTICS_V14_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/COVERAGE_DIAGNOSTICS_V14_PROTOCOL_TH.md) |

| [DEVELOPMENT_PRECISION_THRESHOLD_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/DEVELOPMENT_PRECISION_THRESHOLD_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/DEVELOPMENT_PRECISION_THRESHOLD_PROTOCOL_TH.md) |

| [FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md) |

| [FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/FIT_DEVICE_COMPARISON_V1_PROTOCOL_TH.md) |

| [MEASUREMENTS_1_3_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MEASUREMENTS_1_3_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MEASUREMENTS_1_3_PROTOCOL_TH.md) |

| [MEASUREMENTS_4_6_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MEASUREMENTS_4_6_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MEASUREMENTS_4_6_PROTOCOL_TH.md) |

| [MULTICLASS_PILOT_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MULTICLASS_PILOT_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MULTICLASS_PILOT_PROTOCOL_TH.md) |

| [MULTIDEVICE_BATCH_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MULTIDEVICE_BATCH_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MULTIDEVICE_BATCH_PROTOCOL_TH.md) |

| [MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/MULTIDEVICE_IMPLEMENTATION_PROTOCOL_TH.md) |

| [RF11_TRANSFER_V11_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF11_TRANSFER_V11_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF11_TRANSFER_V11_PROTOCOL_TH.md) |

| [RF_GROUP_MASK_V10_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_GROUP_MASK_V10_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_GROUP_MASK_V10_PROTOCOL_TH.md) |

| [RF_INNER_DEVICE_V4_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_INNER_DEVICE_V4_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_INNER_DEVICE_V4_PROTOCOL_TH.md) |

| [RF_LEAF_V7_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_LEAF_V7_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_LEAF_V7_PROTOCOL_TH.md) |

| [RF_MASKED_WEIGHTS_V13_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_MASKED_WEIGHTS_V13_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_MASKED_WEIGHTS_V13_PROTOCOL_TH.md) |

| [RF_MAX_FEATURES_V12_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_MAX_FEATURES_V12_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_MAX_FEATURES_V12_PROTOCOL_TH.md) |

| [RF_MULTICAL_V5_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_MULTICAL_V5_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_MULTICAL_V5_PROTOCOL_TH.md) |

| [RF_PATTERN_V3_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_PATTERN_V3_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_PATTERN_V3_PROTOCOL_TH.md) |

| [RF_ROTATION_V6_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/RF_ROTATION_V6_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/RF_ROTATION_V6_PROTOCOL_TH.md) |

| [SCORE_SHIFT_V8_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/SCORE_SHIFT_V8_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/SCORE_SHIFT_V8_PROTOCOL_TH.md) |

| [THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/THRESHOLD_TRANSFER_DIAGNOSTIC_PROTOCOL_TH.md) |

| [THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md) | [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/protocols/THRESHOLD_TRANSFER_V2_PROTOCOL_TH.md) |



[สารบัญเอกสาร](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/README.md)

