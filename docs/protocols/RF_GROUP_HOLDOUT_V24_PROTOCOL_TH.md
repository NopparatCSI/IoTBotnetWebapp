# RF11 สองแบบบนชุดแบ่งกลุ่มรุ่น23 — Pilot รุ่น24

27 ตุลาคม 2026 · ผู้ใช้อนุญาตทดลองสองแบบแล้ว · ตรึงกติกาก่อน fit/score ใหม่

ใช้เฉพาะ fit_07 และสองทิศทางเดิม: fit3 คือ Ecobee, Ennio, SimpleHome1003 ส่วน Danmini/Samsung สลับเป็น calibration/evaluation กัน ใช้ global roles รุ่น23 ตรงเดิม ไม่แบ่งใหม่ ไม่หา seed ที่ทำให้ผลผ่าน ไม่เปิด outer validation/test ไม่เปลี่ยน CSV/labels/AE/current reference งานนี้ฝึกใหม่ 2 โมเดลเท่านั้น ไม่ขยายครบ10fitsetsอัตโนมัติ

## เปลี่ยนเฉพาะวิธีเลือกแถว

Uniform control: ต่อไฟล์ใน fit3 เลือกไม่คืนตัวอย่างจาก fit_positions รุ่น23 ด้วย default_rng([44,file_id,24,0]) งบจาก fit_pool_plan ของ fit_07: attack10kต่อไฟล์และbenign2599ต่อไฟล์ รวม257797แถว/benign7797 ครบ11คลาส เลือกเรียง slot ตามผล RNG

Coverage candidate: เริ่มจาก uniform เดียวกัน เปลี่ยนเฉพาะ gafgyt_tcp/gafgyt_udp/mirai_scan ให้มีตัวแทนทุก actual85 input group ใน FIT pool ของไฟล์นั้น ใช้ minimum replacement และคงหนึ่งตัวแทนทุกกลุ่มที่ uniform เคยเลือกไว้ Seedตัวแทน/ผู้ถูกแทน=[44,file_id,24,1] คงslotของแถวที่ไม่ถูกแทน คงจำนวน labels/device/file/คลาสอื่น/benign ทุกslot ถ้าจำนวนกลุ่มเกินงบให้หยุด ไม่สุ่ม fallback หรือดึง CAL/EVAL กลับเข้ามา Selectorรับเพียง FIT pool groups,budget,file_id,coverage flag ไม่มีข้อมูลคะแนน/ข้อผิดพลาด CAL/EVAL เป็น argument

ตรึง samples ทั้งสองแบบและ4cohorts (สองdevices×CALbenign/EVALall) ก่อน fit แรก บันทึกrow IDs/group IDs/metadata/source feature SHA และตรวจ group intersection ทั้ง FIT/CAL/EVAL เท่ากับ0 ใช้ dataset caches แบบอ่านอย่างเดียว

## RF และการตั้งจุดตัด

สร้าง RF11 ใหม่ทั้งสองแบบด้วย parameters เดียวกับ10kเดิม fit_07: 300trees,max_depth20,max_features=sqrt,min_samples_leaf1,random_state44,class_weight=balanced_subsample,bootstrapTrue ใช้ordered115inputและMI_dir/H mask30เดิม เหลือactive85 HH_jit_L0.01_meanยังเปิด ไม่มี extra sample weights Fit threads2 แล้ว inference threads1 เก็บpipeline maskในmodel ตรวจserialize roundtrip, inputไม่ถูกแก้ และmasked-column invariance

คะแนนโจมตี=1-P(benign) เก็บclosed_setargmaxและcandidateattackclassด้วย ทุกmodel score เฉพาะ4cohortsที่ตรึงแล้ว รวม8scorebundles ตรึงทุกmodel/scoreก่อนตั้งจุดตัด CutoffรับเฉพาะCAL benign scoresของcaldeviceและ5blocksรุ่น23 ใช้1%integerbudget,>=,nextafterและmax5blocks/min1000เดิม ไม่ใช้EVALเลือกthreshold ไม่ปรับเกณฑ์หลังเห็นผล

## รายงาน/ตัดสินใจ pilot

รายงานทั้งสองทิศทางและสองarms: FPR/FP/FN/attackRecall/macroattackRecall/binaryF1,perclassalertRecall,closed-set11classconfusion/present-classmacroF1 (เกณฑ์เดิม),gated11classconfusion/F1เป็นข้อมูลเสริม,normalblockFPR และthreshold ใช้same EVAL rows ในแต่ละrouteและกลุ่มEVALไม่มีFIT/CALของอุปกรณ์ใด

เพิ่มpatternweighted: หนึ่งเสียงต่อglobalgroupภายในอุปกรณ์ประเมิน (ตรวจlabel/score/typeเท่ากันภายในgroupก่อนยุบ) แสดงrows/groups/devicesเสมอ ไม่บวกgroupข้ามdeviceแล้วเรียกเป็นหลักฐานอิสระ

Pilot gates candidate ต่อuniform: FPRทุกheld<=1.2%,ทุกbenignblock<=2%,perclassattackalertsลดไม่เกินfloor(1%×support)ต่อroute,macroattackRecallแบบclass-balanced/device-balancedลด<=0.1percentagepoint,present-classclosed-setmacroF1ลด<=1percentagepointต่อroute และตรวจattackrecallเป็นบวก Objectiveตามลำดับ: worstsupportedtargetRecall(TCP/UDP/UDPplainที่support>=20),macroattackRecall,meanFPRต่ำลง ต้องมีการดีขึ้นจริงอย่างน้อยหนึ่งลำดับและไม่ลดลำดับก่อนหน้า ถ้าผ่านgatesและobjectiveจึงเสนอขยายครบ10fitsets ไม่เลื่อนreferenceจากpilotนี้

Global V23 preflightมีTCP/UDP/UDPplain>=20แถวใน>=2held แต่pilotนี้UDPplainมีเฉพาะDanmini จึงยังไม่ผ่านการตรวจ target coverage ครบหลายอุปกรณ์ภายในpilot และไม่ถือเป็นqualificationครบ5devices ต้องระบุชัดแม้FPR/Recallดีขึ้น

## ความไม่แน่นอน

คำนวณ paired class-stratified global-group bootstrap 2000replicates สำหรับ delta(Coverage-Uniform) ของFPR benignและRecall TCP/UDP/mirai_scan/UDPplain ทั้งrowweightedและpatternweighted ใช้unionglobalgroupsของclassนั้นข้ามสองheld จับฉลากgroupแล้วนำทุกแถว/ทุกdeviceของgroupไปพร้อมกัน ใช้multiplicityเดียวกันทั้งสองarms Seed=[44,24,2400,class_index] แสดง95%percentileCIและpoint estimates แบบmeanของdevicesที่มีclassนั้น ช่วงCIconditionalบนmodels/cuts/splitที่ตรึง ไม่ครอบคลุมuncertaintyการฝึกหรืออุปกรณ์ใหม่ ไม่ใช้CIเลือกseed/threshold

งานนี้เป็นposthoc development/frequency-anchored exact85 new-input stress test คลาสโจมตีเดิม ไม่ใช่zero-day/session-independent/finaltest และไม่แทนFPRของnaturaltrafficทั้งหมด TCP/UDPมีเพียง24/27globalgroupsในV23 Benignฝึกลดจากเดิม ต้องrefitcontrolsทั้งคู่ ห้ามเทียบคะแนนตรงกับbaselineเก่าที่คนละsplit/จำนวนbenign

ตรวจรับโดย reconstruct sample choicesจากFIT-only pools,ตรวจbudgets/slots/metadata/no-overlap,ตรวจ600tree root masses/masked split nodes,รันscoreซ้ำครบ8bundles,คำนวณthresholds/metrics/bootstrap/decisionซ้ำ คงparent manifests/cache/models/referenceเดิมและเก็บเอกสารก่อนแก้พร้อมmanifestใหม่ ผลไม่ดีให้รายงานและหยุดcandidate ไม่ปรับgates/split/seedเงียบๆ
