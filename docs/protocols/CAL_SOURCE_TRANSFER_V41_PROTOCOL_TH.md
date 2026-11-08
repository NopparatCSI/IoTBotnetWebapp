# Protocol รุ่น41 — ตรวจรับการถ่ายโอน CAL ระหว่าง source และแยกกลุ่ม input ที่ซ้ำกัน

วันที่29ตุลาคม2026 · ข้อ1: เตรียมและตรึง protocol เท่านั้น · ยังไม่พัฒนา runner หรือรันข้อ2

## 1. วัตถุประสงค์และสถานะ

ผู้ใช้ให้เริ่มตามลำดับจากข้อ1 และแจ้งเมื่อเสร็จ จึงจัดทำข้อกำหนด ขอบเขตข้อมูล เกณฑ์ตรวจรับ และเกณฑ์หยุดก่อนทดลอง รุ่นฝึกล่าสุดยัง37 งานวินิจฉัย/ประเมินที่เสร็จล่าสุด40 รุ่น41เป็นแผนที่เตรียมแล้ว ไม่ใช่ผลทดลองหรือโมเดลที่ฝึกใหม่ คง reference10

รุ่น40 group-stress candidate ไม่ผ่าน primary/anchor/practical แม้ FP513→479 และ FNคง12 การผ่านความทนต่อหนึ่งกลุ่มใน CAL ไม่รับรองการถ่ายโอนไปเครื่องที่กันออก ข้อ1นี้ไม่คำนวณจุดตัด/คะแนน/FPR/Recall/F1 ใหม่ ไม่เปิด NPZ arrays ไม่สุ่ม ไม่ fit/predict ไม่เปลี่ยน dataset/AE/selector/โมเดล/reference/officialcuts และไม่เปิด outer4

## 2. แก้ข้อเสนอที่ซ้ำกับหลักฐานเดิม

เมื่อตรวจ source และรายงาน พบว่าข้อเสนอ “กัน CAL source ออกทีละเครื่อง ตั้ง cut จากอีก3เครื่อง แล้ววัด source ที่กันออก” ทำเสร็จแล้วในรุ่น38 ครบ24กรณี (2โมเดล×3fold×4sources) และ audit แล้ว ห้ามรันซ้ำแล้วนับเป็นการค้นพบใหม่

ตามรายงาน38เดิม V36มี0/12กรณีเกินเพดาน device1.2% หรือ block2%; V37มี1/12กรณีเกินทั้งสอง คือ foldกันEcobee/เอาSimpleHomeออกจากCAL รายงานเดิมให้ cutประมาณ0.366671, excluded-source FPR2.817% และ worstblock3.310% ตัวเลขนี้อ้างผลเก่า ไม่ใช่ผล41 ข้อมูลที่ใช้จริงต้องอ่าน float64 เดิมโดยไม่ปัด

ข้อ2ในอนาคตจึงมีสองส่วนที่แยกสถานะชัดเจน:

1. ตรวจรับและนำผล leave-source-out24กรณีเดิมกลับมาใช้ ทวนตัวเลขเพื่อยืนยันความถูกต้อง ไม่ค้น policy ใหม่
2. เพิ่มคำอธิบายที่ยังไม่อยู่ในตาราง38: แยกแถวของ excluded source ตาม global input group ว่าเคยปรากฏใน CAL ของอีก3sourcesหรือไม่ แล้วตรวจว่า FP กระจุกในส่วนใด โดยใช้ diagnostic cut เดิมของกรณีนั้นเท่านั้น

การแยกกลุ่มเป็นคำถามเชิงพรรณนาที่กำหนดก่อนคำนวณ ไม่เลือกแถวฝึก ไม่ลบกลุ่มที่ซ้ำ ไม่ใช้ผลเลือกจุดตัดหรือ candidate ถ้าไม่มีส่วนเพิ่มที่ตอบคำถามได้ ให้ปิดงานว่า “หลักฐานเดิมเพียงพอ/ส่วนเพิ่มไม่ให้ข้อสรุป” ไม่สร้างการทดลองทดแทน

## 3. หน่วยวิเคราะห์และข้อมูลที่คงเดิม

| Foldเดิม | เครื่องที่กันจากการฝึก/ประเมินเดิม — ไม่อ่านคะแนนใน41 | CAL sources4เครื่องที่ใช้ใน41 |
|---|---|---|
| inner_00 | Ecobee_Thermostat | Danmini_Doorbell, Ennio_Doorbell, Samsung_SNH_1011_N_Webcam, SimpleHome_XCS7_1003_WHT_Security_Camera |
| inner_01 | Ennio_Doorbell | Danmini_Doorbell, Ecobee_Thermostat, Samsung_SNH_1011_N_Webcam, SimpleHome_XCS7_1003_WHT_Security_Camera |
| inner_02 | SimpleHome_XCS7_1003_WHT_Security_Camera | Danmini_Doorbell, Ecobee_Thermostat, Ennio_Doorbell, Samsung_SNH_1011_N_Webcam |

ใช้ V36/hybrid และ V37/coverage เดิมแบบจับคู่ 12กรณีต่อโมเดล รวม24กรณี ทุก sourceถูกกันออกจาก CALทีละเครื่องเท่านั้น sourceนั้นยังอยู่ใน FIT ของโมเดลเดิม ห้ามเรียกเป็น unseen-model-device validation หรือการฝึก leave-one-device-out ใหม่

CAL4sources×5blocksเดิมต่อfold; labels benign=0, global V23 group role CAL=1, group_id/row_index/file_id/devices/classes/blocks และลำดับแถวตรงเดิมทุกบิต คง input85ที่ใช้จัดกลุ่ม/115featureต้นทางและ maskเดิม ไม่คำนวณ grouping หรือแบ่ง blockใหม่ ไม่เปลี่ยนแถว/น้ำหนัก/โควตาเพื่อให้ผลดีขึ้น

## 4. Allowlist และการตรึงก่อนข้อ2

รายการไฟล์และ SHA ที่เจาะจงอยู่ใน `results/cal_source_transfer_v41/preparation/input_inventory.json` ซึ่งอ้าง inventory39 และตรวจ SHA ของไฟล์จริงในข้อ1โดยไม่เปิด numerical arrays:

- CAL score NPZ เดิม24ไฟล์เท่านั้น: รุ่น36 `results/rf_benign_diversity_v36/scores/<fold>/hybrid/<source>/CAL/scores.npz` และรุ่น37 `results/rf_benign_coverage_v37/scores/<fold>/coverage/<source>/CAL/scores.npz`
- Metadata11ไฟล์เดิม: V23 groups/roles หนึ่งไฟล์ และ CAL cohort rows/identityของ5sourcesรวม10ไฟล์
- หลักฐาน CAL เดิมของ38: source_CAL_block_summary, CAL_leave_source_sensitivity, CAL_leave_block_sensitivity และ input_score_bindings; cutoffs36/37, protocol_plan/input_inventory39 ใช้เป็น provenance และตรวจรับ

Runnerข้อ2ต้องใช้ path allowlist ที่ตรึง ห้ามใช้ wildcardเปิดคะแนนทั้งโฟลเดอร์ ห้ามโหลด EVAL/FIT/held CAL/outer4 scores, raw CSV, feature matrices หรือ model files แม้อยู่ใต้rootที่อนุญาต ไฟล์ประเมิน40ใช้ได้เฉพาะอ้างสถานะ/ตรวจ hash ไม่โหลด EVAL arrays หรือคำนวณ held metrics เพิ่ม

ตรึง protocol/plan/inventory ก่อนพัฒนา ก่อนรันข้อ2ต้องตรึง source/tests/runtime/source snapshot ของ runner เพิ่ม ตรวจ parent SHA และ CAL metadata แล้วจึงรัน ไม่มี RNG/seed grid/threshold sweep การคำนวณเพื่อทวน cut24กรณีเดิมต้องระบุว่าเป็น audit ไม่ใช่การตั้ง cut ใหม่ใช้งาน

## 5. นิยามการตรวจรับ leave-source-out เดิม

สำหรับ model v, fold f และ sourceที่กันออก e ให้ Sเป็น4CALsourcesเดิม และ B(s,b)เป็นแถว benign ของsource s ในblock b=0..4

ทุก original blockต้องมี N≥1000 และ budget K=`int(floor(0.01*N + 1e-12))` ตามกฎเดิม เรียงคะแนน float64 จากน้อยไปมาก ใช้ boundaryที่index `N-K-1` (นับจาก0) แล้ว `c(v,f,s,b)=nextafter(boundary,+inf)` แจ้งเตือนเมื่อ score>=cut ไม่ interpolate/clip/ปัดหรือใส่ epsilon ใหม่ ต้องทวน FP≤K พร้อมความเป็นค่าต่ำสุดในชุด nextafter ของระดับคะแนนที่สังเกต กรณี score=1 อาจได้ cut>1 ตามเดิม

Full cutเป็น maxของ20blockcuts ต้องตรง official cut36/37 ทุกบิต Diagnostic leave-source cutเป็น `t(v,f,e)=max(c(v,f,s,b): s≠e, b=0..4)` จาก15blocksเดิม ต้องตรงตาราง38 และไม่สูงกว่า full cut ห้ามใช้ excluded sourceช่วยตั้ง t; ใช้ excluded sourceเพื่อวัดผลเท่านั้น ไม่เอา cut40 หรือ cutoff floor เข้ามาผสม

ทวน120original blockcuts (2×3×4×5) และ24leave-sourceกรณี รายงาน FP/FPRรวม, pattern FP/FPR และ worstblock FPR ของ excluded source พร้อม flagsเกิน1.2%/2%ให้ตรง38 จำนวน source/blockcasesสัมพันธ์กัน ไม่ถือเป็น24การทดลองอิสระ ไม่สร้าง CI/p-value จากจำนวนcasesนี้

## 6. ส่วนเพิ่ม: แยกกลุ่ม input ที่ซ้ำกับ CAL ที่เหลือ

สำหรับกรณี (v,f,e) ใช้ Rเป็น unionของ global group_id ใน CAL ของ3sourcesที่เหลือเท่านั้น แถว i ของ excluded sourceจัดเป็น sharedถ้า group_id_i อยู่ใน R มิฉะนั้น source-specific กลุ่มเดียวกันต้องอยู่ฝั่งเดียวกันเสมอ รุ่น36/37ต้องได้ partition/groupIDs/metadataเหมือนกัน

วัดที่ diagnostic tเดิมเพียงค่าเดียว ห้าม derive cutแยกstratum ห้ามกรอง sharedออกจาก15blocksที่ตั้งcut เพราะจะเปลี่ยนการทดลอง38 และต้องเป็นprotocolใหม่หากจะทำแบบนั้น

รายงานต่อกรณีและต่อoriginal block: N_rows, N_groups, FP, FPR สำหรับ all/shared/source-specific ใช้ row weightingเป็นหลัก; pattern weightingให้นับแต่ละgroupครั้งเดียวต่อsourceสำหรับผลรวม และครั้งเดียวภายในblockสำหรับตารางblock กลุ่มเดียวอาจอยู่หลายblock จึงห้ามบวก block groupcountsแล้วเท่ากับunique sourcegroupsโดยไม่ตรวจซ้ำ

ต้องตรวจ identities: N_all=N_shared+N_specific และ FP_all=FP_shared+FP_specific ทุกกรณี/ทุกblock; FPR_allเป็นค่าเฉลี่ยถ่วงด้วยsupportของstrata ไม่ใช่เฉลี่ยสองค่าเท่ากัน Whole-source pattern countsต้องแยกสองส่วนได้ตรงเดิม คะแนนภายในmodel/fold/groupเดียวกันต้องเท่ากันแม้ข้ามsource/block

Stratumว่างให้ rate=null และสถานะ empty ไม่แทนด้วย0 Stratumที่มีแถวน้อยกว่า1000ให้ low_support=true รายงานจำนวนจริง ไม่ซ่อน/รวม/เติมแถวเพื่อทำsupportผ่าน ข้อกำหนด1000ของoriginal calibrationblockยังคงเดิม ส่วน strataเป็นคำอธิบาย ไม่เป็นconstraintsเพิ่มและไม่ใช้FPRของกลุ่มเล็กตัดสินcandidate

แสดง paired V37−V36 ของ FP/FPR ด้วยpartitionเดียวกันทุก24กรณี ห้ามเลือกเฉพาะcaseดีหรือเลือก “เครื่องที่ยาก” เพิ่มหลังเห็นผล ความสัมพันธ์ของ FP กับ inputที่ซ้ำ/ไม่ซ้ำไม่พิสูจน์สาเหตุ และ source-specificหมายถึงไม่อยู่ใน CAL3sourcesที่เหลือเท่านั้น ไม่ใช่อุปกรณ์ที่โมเดลไม่เคยฝึก

## 7. คำถามและเกณฑ์สรุปที่ตรึงไว้

| คำถาม | หลักฐานที่ต้องรายงาน | ข้อสรุปที่อนุญาต |
|---|---|---|
| ตัวเลข leave-source เดิมถูกต้องและใช้ซ้ำได้หรือไม่ | 120blockcuts/24casesตรง38 พร้อมcountsและhash | auditผ่าน/ไม่ผ่าน ไม่ใช่discoveryใหม่ |
| กรณีที่เคยล้มเหลวมี FP ใน shared/source-specificเท่าใด | counts/rates/supportทั้งสองstrataทุกcaseและblock | อธิบายการกระจุกตามpartition พร้อมระบุ low support/empty |
| ทั้งสองโมเดลต่างกันตรงไหนภายใต้partitionเดียวกัน | paired deltas V37−V36 ครบทุกcase ไม่เลือกรายงาน | ความแตกต่างเชิงพรรณนาใน CAL ไม่ใช่ผลเชิงcausalหรือการรับรองheld device |

ไม่กำหนดให้ผล41ต้องสนับสนุนcandidateใหม่ หากไม่มีความแตกต่างหรือหลักฐานไม่พอให้สรุปตามจริง จุดประสงค์คือจำกัดข้อสรุปและลดงานซ้ำ ไม่ใช่สร้างเหตุผลเพื่อยกcut

แม้ source CALผ่านทุกcase ก็ไม่รับรอง original held device เพราะ sourceยังอยู่ในFIT และรุ่น38มีหลักฐานว่า source-CAL stressไม่เตือนปัญหา Ennio/SimpleHomeจริงได้ครบ ข้อ2จะไม่วัด Recall/F1ใหม่ เพราะข้อมูลอนุญาตเป็นbenignCALเท่านั้น จึงห้ามอ้างว่ารักษา attack Recall/closed F1ได้จากผลนี้

## 8. เกณฑ์หยุดและการแก้ข้อผิดพลาด

หยุดก่อนรายงานผลเมื่อ SHA/roles/metadata/roworder/score dtype/finite range/support/blockครบไม่ตรง, group scoresไม่คงที่, full/leave-sourcecutไม่ตรงเดิม, independent countsไม่ตรง, inputอยู่นอกallowlist หรือพบ outputที่มีอยู่ ห้ามเขียนทับ ทิ้งcase/เปลี่ยนminimum/blocks/controls หรือรันseedใหม่ทดแทน

ถ้า auditไม่ผ่าน เก็บผลค้างและ error receipt ระบุว่าเป็นimplementation/input discrepancy ไม่แปลเป็นmodel failure ไม่แก้protocolที่ตรึงเงียบๆ การแก้ต้องเป็นrevisionใหม่พร้อมpreserveฉบับเดิม

หลัง auditผ่าน ให้ปิดงาน41และสรุปเพียงสิ่งที่ข้อมูลตอบได้ หากไม่เกิดข้อมูลใหม่ที่พอออกแบบสมมติฐาน ให้หยุดที่ “ยังไม่มีcandidateใหม่รองรับ” ไม่เปิด EVAL/ฝึก/เปลี่ยน dataset/CALsource/referenceหรือรันวิธีสำรองอัตโนมัติ งานเก็บtarget-benignCALต้องใช้ข้อมูลอิสระใหม่ตามprotocolแยก ไม่ย้าย heldEVALเดิมไปเป็นCAL

## 9. การตรวจโปรแกรมก่อนข้อ2

เมื่อผู้ใช้ให้ดำเนินข้อ2 จึงพัฒนา checker/runner ก่อนคำนวณจริง Testsต้องครอบคลุม4sourcesครบ, ตัดsourceออกจากcutแต่ยังวัดsourceนั้น, ties/nextafter/>=, budgetsและsupport999/1000, fullcut/LOCOcutตรง, groupซ้ำข้ามsource/block/หลายแถว, partitionว่าง/low support, row/patternidentity, pairedmetadata, group score mismatch, ปฏิเสธ EVAL/FIT/outer/path traversal และexistingoutput

Independent auditต้องทวนorder-statกับexpanded/sortedrowsในsyntheticdata และนับจริงจากcachedCAL โดยไม่reuse routineที่สร้างtableสำหรับขั้นนับเดียวกัน ผลเดิม38ต้องเท่ากันก่อนยอมรับตารางpartitionใหม่ ทวน SHA ก่อนและหลังรัน จัดเก็บ source snapshot/test receipt/plan digest/runtime/source-only input access log ครบ

## 10. Guardsสำหรับcandidateจริงในอนาคต — ยังไม่ใช่งาน41

ไม่ลดหรือเปลี่ยนเงื่อนไขที่ candidate40ไม่ผ่าน: primaryB36/CAL4, anchorA-source2/CAL4, practicalRF11รุ่น30/CAL2 ต้องผ่านครบ FPR≤1.2%ทุกhelddevice/≤2%ทุกbenignblock; perclass attackRecallสูญเสีย≤floor(1%×support)แถว; class-balanced/device-balanced macroattackRecallลด≤0.1pp; present-classclosed-headmacroF1ลด≤1pp; mean-deviceFPRลดจริง; targetTCP/UDP/MiraiScan/MiraiUDPplainมีsupport≥20ใน≥2devices

ผล CALของ41ไม่ใช่qualification, ไม่promote, ไม่เปิดหลายseeds/folds/outer4 หลังข้อ2หากจะเสนอวิธีใหม่ต้องตรึงcandidateและcutsจากข้อมูลที่อนุญาตก่อนการประเมินตามprotocolแยก และระบุ development/posthoc เพราะโครงการเห็นEVALเดิมหลายรอบแล้ว

## 11. ผลส่งมอบและจุดพัก

ข้อ1ส่งมอบ protocolนี้ พร้อม `results/cal_source_transfer_v41/preparation/protocol_plan.json`, `input_inventory.json`, `scope_review.json`, preserved document editions, current bindings และ preparationmanifest/completion; SummarySimple41/Historychatระบุว่าเตรียมแล้วแต่ยังไม่รัน ไม่มี experimental results41

ข้อ2ที่วางแผนไว้ใช้ outputใหม่ `results/cal_source_transfer_v41/analysis_001/` และ source `src/diagnostics/cal_source_transfer_v41/` ซึ่งข้อ1ยังไม่สร้าง ผลควรมี audit_existing_v38, partition_metrics, paired_model_deltas, support_flags, input_access และcompletionเฉพาะหลังauditผ่าน ห้ามแก้ผล38–40/manifestเก่า

ทุกขั้นอัปเดต Historychat/SummarySimpleของversionนั้น พร้อมเก็บbytesฉบับก่อนแก้และrevisionbindings รุ่น41ไม่เปลี่ยนLATEST_DOCUMENT_REVISIONของ40เพราะเป็นหลักฐานฉบับเก่า เมื่อข้อ1ตรวจครบ ให้แจ้งผู้ใช้ว่าพร้อมขั้นพัฒนา/ตรวจข้อ2แล้วและหยุดที่จุดพักนี้

## 12. หลักฐานอ้างอิง

- [รุ่น38 รายงานส่วน5: source CAL sensitivity](../../results/cal_transfer_v38/DIAGNOSTIC_REPORT_TH.md)
- [ผล leave-source24กรณีเดิม](../../results/cal_transfer_v38/CAL_leave_source_sensitivity.json)
- [Inventory CAL รุ่น39](../../results/cal_group_bootstrap_v39/preparation/input_inventory.json)
- [ผลประเมินcandidate40](../../results/cal_tail_protocol_v40/revisions/stage_B_EVAL_001/EVAL_REPORT_TH.md)
- [SummarySimple41](../../results/cal_source_transfer_v41/SUMMARY_SIMPLE_TH.md)
