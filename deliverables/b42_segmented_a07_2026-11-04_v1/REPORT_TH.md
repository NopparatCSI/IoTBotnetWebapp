# ผล A07 — พัฒนาและทดสอบข้อมูลจำลองเท่านั้น

ผู้ใช้อนุมัติเฉพาะพัฒนาและทดสอบ ยืนยันยังไม่มีหลักฐานข้อมูลเพิ่ม รอบนี้ผ่าน software202/202กรณี เป็น40ใหม่+162เดิม ไม่ใช่ผล replayจริง/qualityโมเดล ไม่ได้รับอนุมัติใช้15GiBหรือเปิดเต็มcapture

## สิ่งที่พัฒนา

- ledgerแบ่งSQLiteเป็นส่วน บันทึกbatchในส่วนเดียวและACKหลังcommit ส่วนที่sealแล้วไม่เขียนอีก เชื่อมส่วนด้วยsequence/chain/SHAและbinding ไม่รีเซ็ตkernel/warmupเมื่อขึ้นส่วนใหม่
- ช่องทางอ่านผล iter_rows อ่าน prefix ที่commitแล้วครบทุกส่วนตามลำดับ เพิ่มการตรวจนี้ในรอบสุดท้ายหลังตรวจโค้ด ดู [บันทึกตรวจโค้ด](REVIEW_NOTES_TH.md)
- ค้นretryจากdisk indexesของทุกส่วนที่rawrangeครอบคลุม ไม่สะสมผลทั้งงานในRAM ใช้single-writer OSlock ตรวจrollback journalหลังprocessถูกปิดก่อนอ่านข้อมูลแบบimmutable เก็บไฟล์ชั่วคราวจากcrashและนับงบ
- ตัวตรวจอิสระไม่importcandidate engine/ledger/parser ใช้prefix arrays+bisectและlastdestinationtime เก็บเฉพาะhistoryใน60วินาทีและcompactarrays ไม่เก็บlist/setของทุกแถวในrun ตรวจrawซ้ำข้ามส่วนผ่านdiskindex ตรวจexpected event/label/contextเป็นstreamและเทียบทุก42ค่า
- runtimeใหม่รับSYNTHETIC_ONLY และเพดานรวม≤1GiBในรอบนี้ ปฏิเสธFIT/DEV/CAL/CONFIRM/feasibilityก่อนสร้างไฟล์ ส่วนactualsource admission/streaming raw-reader bridgeยังไม่เปิดจากผลsoftwareนี้

## หลักฐานสำคัญ

| กรณี | ผล |
|---|---|
| ledgerต่อเนื่อง150001แถว | 7ส่วน; checkpoint49999แล้วเดินผ่าน50000/100000/150001; stateหลังเปิดใหม่ตรงเดิม |
| numeric audit150001แถว | 6,300,042ค่า; maxerror0.0; peak history6,000แทน150001แถวทั้งงาน |
| 50001แถวที่ยังอยู่ใน60วินาที | เก็บactive history50,001ครบ; เทียบ2,100,042ค่า ไม่ล้างwindowเพื่อหลบเพดาน |
| oracleเทียบindexed100001แถว | 4,200,042ค่าตรงกัน; ท้ายrun retained6,000; allocated context entriesสูงสุด23,764 |
| ปิดโปรเซสจริง | 7จุด รวมก่อน/หลังcommit ระหว่างseal/header/publish และSQLitecache spill; เปิดใหม่ได้prefixที่commitแล้ว retryไม่เพิ่มแถวซ้ำ |
| faultและtamper | quota/SQLiteFULL/partlimit/recordlimit/chain/labels/checkpoint/duplicate raw/binding/lock ผ่านกรณีทดสอบ |

ประวัติattemptทั้งหมด: [{"attempt": "attempt_001", "status": "SYNTHETIC_SOFTWARE_PASS", "cases": 202, "failures": 0, "errors": 0}, {"attempt": "attempt_002", "status": "SYNTHETIC_SOFTWARE_PASS", "cases": 202, "failures": 0, "errors": 0}] รายละเอียด [RESULT.json](RESULT.json), [case_results.csv](case_results.csv), [logล่าสุด](test_evidence/attempt_002/unittest.txt)

ผลปิดโปรเซสทั้ง7จุดและจำนวนแถวก่อน/หลังretry: [PROCESS_EXIT_RESULTS.json](test_evidence/attempt_002/work/a07_test_L03_real_process_exit_recovery/PROCESS_EXIT_RESULTS.json)

## ขอบเขตที่ยังไม่ได้พิสูจน์

Checkpointยังเป็นexternal hash anchor กู้โดยreplayprefixทั้งหมด O(N) การลบtailล่าสุดทั้งส่วนอาจตรวจไม่ได้ถ้าไม่มีanchor/cursorภายนอกหรือexpected count จึงต้องเก็บanchorแยกและตรึงจำนวนจากsourceเมื่อรับข้อมูลจริง ตัวตรวจnumericอิสระยืนยันchain/valuesตามrepresentationของตน ไม่อ้างว่าคำนวณhashสถานะภายในcandidateแทนตัวcandidateเอง

การทดสอบเป็นprocess-crash ไม่ใช่ไฟดับ/เสียหายฮาร์ดแวร์ ไม่มีlatency/throughput/packet-loss/live-ACK SLA ขีดจำกัดactive1M/keys100kเดิมคงอยู่ ตัวตรวจdistinctdestinationอาจใช้เวลาตามจำนวนdestinationต่อsource แม้หน่วยความจำถูกจำกัดตามwindow จึงยังต้องวัดต้นทุนกับข้อมูลจริง

ยังไม่มีreplayเต็ม3captureในA07นี้ ไม่มีการถอดแพ็กเก็ตหรืออ่านแถวlabelsใหม่ การอ่านไบต์ไฟล์เดิมเพื่อเทียบSHAใช้ตรวจคงสภาพเท่านั้น ไม่มีดาวน์โหลด ฝึก ทำนาย ตั้งCAL เปิดCONFIRM เว็บหรือระบบจริง B42ยังเป็นextractor ไม่มีโมเดลB42 รุ่นฝึกล่าสุด53/Full-FIT44/diagnostic54/reference10คงเดิม RF36เป็นoffline prototype

## ลำดับต่อไป

ส่วนพัฒนาและทดสอบตามที่อนุมัติ A07 เสร็จแล้ว หากภายหลังอนุมัติreplayเต็มไฟล์ ต้องตรึงsource-bound admissionและตัวตรวจraw/header/order/labelsแบบstreaming ทดสอบก่อน แล้วใช้captureเดิม3ชุดจากraw1ถึงEOFภายใต้งบ/พื้นที่ที่อนุมัติ คงผลเก่าทั้งหมด การมีพื้นที่ว่างเพิ่มไม่ถือเป็นการอนุมัติรันเอง

ข้อมูลอิสระยังqualified0 ผู้ใช้ยืนยันว่ายังไม่มีหลักฐานเพิ่ม ข้อ2ยังรอสิทธิ์/release/physicaldevice-session/label mapping ข้อ3–6ไม่เริ่มจากsoftwarePASSนี้ ไม่บังคับใช้CIC ดู [สถานะ6ข้อ](STAGE_TRACKER.json)
