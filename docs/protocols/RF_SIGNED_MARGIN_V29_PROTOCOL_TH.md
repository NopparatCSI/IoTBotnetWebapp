# ทดลอง signed margin รุ่น29 — ตรึงก่อนคำนวณผล

28 ตุลาคม2026 ทำตามแผนหลังวินิจฉัยรุ่น28 สมมติฐานคือเก็บลำดับคะแนนติดลบที่clipped marginรุ่น27ยุบเป็น0 โดยไม่รับประกันว่าจะรักษาRecallและลดFPพร้อมกันได้ ทราบEVALจากรอบก่อนแล้ว จึงเป็นposthoc development ไม่ใช่final test

- โมเดลcoverageRF11รุ่น24เดิม/85features/V23globalroles/fit07เดิม ไม่fit/predictใหม่ ใช้cachedfloat64 S=attack_sumและA=candidate_scoreจากรุ่น27
- candidateหลักเพียงวิธีเดียว signed_margin=A−(1−S) ช่วง[-1,1] ไม่มีmax0/epsilon/เปลี่ยนtiepolicyหลังเห็นEVAL Controlคือattack_sum+จุดตัดรุ่น25 และอ้างอิงclippedmarginรุ่น27เพื่ออธิบายผลเท่านั้น ไม่เลือกcandidateย้อนหลัง
- ตรึง7derivedbundlesก่อนCALcut จากนั้นตรึงcutทั้งหมด4ค่า (2methods×2helddevices) ก่อนmetrics/bootstrapEVAL
- แต่ละheldใช้CALbenign4อุปกรณ์อื่น ทุกdevice×5rankblocksรวม20constraints แต่ละblock>=1000แถว งบFP=floor(.01*n+1e−12) จุดตัดย่อย=nextafter(sorted[n−budget−1],+inf), ใช้max20จุดตัดและเตือนเมื่อscore>=cut การตั้งcutต้องยอมรับค่าลบ ตรวจจำนวนFPจริง/ties/negative-zero-positive/nearzeroในCAL
- ประเมินทุกแถวEVALเดิม Danmini/Samsung ไม่กรองเฉพาะ6แถวหรือ397FP รายงานrow/pattern metrics, closed/gatedtypeF1, perclass support/recall, worstnormalblockFPR, FPremoved/newFP/oldTPremoved/recoveredFN และการเปลี่ยนของ6lost attacksรุ่น28
- เกณฑ์เดิม deviceFPR<=1.2%,blockFPR<=2%,perclassintegerrecallloss<=1pp, class/devicebalanced macroattackrecallloss<=0.1pp, closed presentclassmacroF1loss<=1pp ต้องผ่านทุกข้อและmeanFPRลดจึงถือว่าผ่านpilotเท่านั้น ไม่มีauto-promote
- pairedgroupbootstrap2000ครั้ง seed[44,24,2400,class_index] เหมือนเดิม targetsbenign/TCP/UDP/Mirai_scan/UDPplain แยกrow/patternและconditional uncertainty ไม่อ้างว่ารวมtraining/foldvariabilityแล้ว
- ถ้าผ่านpilotจึงเสนอหลายfitsets/seeds หากไม่ผ่านคงbaseline ไม่ลดเกณฑ์หรือไล่แก้สูตรรอบนี้ ไม่เปิดoutervalidation/test/modelreference/AE/dataset
- ตรวจสูตรอิสระ/metadata/globalroles/4sourceexclusion/20integerconstraints/parentcontrolreproduction/metrics/transitions/bootstrap/model-cache-CSVhashesก่อนรายงาน พร้อมเปิดเผยnear-zeroที่เกิดจากPbenignreconstructionเดิม
