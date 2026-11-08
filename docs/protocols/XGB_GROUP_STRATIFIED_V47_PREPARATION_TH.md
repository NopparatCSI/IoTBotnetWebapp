# รุ่น47 — group-aware stratification และ mixed-attack-label contract

29 ตุลาคม 2026 · ตรึงก่อนใช้FITmetadataคำนวณpartitions47 · preparationเท่านั้น

## เป้าหมายและขอบเขต

ทำsourceFIT-onlyproxyให้มี≥20distinctinputgroups/classทั้งINNER_FITและMODEL_DEV โดยคงselectedrows36/labels/weights44/115mask85/globaldatasetrolesเดิม ไม่อ่านfeatures/officialCAL/EVALscores/modelobjects/outer4 ไม่fit/predict/เลือกdepthใน47

46ยังinfeasibleตามprotocolเดิม ไม่แก้ย้อนหลัง รุ่น47ประกาศกติกาใหม่ที่ใช้เฉพาะFITmetadata เพราะพบrareclassgroupsและmixedattacklabels ไม่เลือกจากคะแนนEVALหรือสุ่มseedจนผ่าน

## Mixed-label contract ใหม่

- globalinputgroupเป็นหน่วยแบ่งภายในแต่ละfold ทุกแถวต่างclass/deviceของgroupเดียวกันต้องอยู่localroleเดียว คงป้ายจริงทุกแถว/weightsเดิม ไม่มีdrop/relabel/softtargets/เปลี่ยนmask
- purebenignคือclassset={0}; pureattackคือclasssetมีคลาสเดียวใน1..10; mixedattackคือหลายคลาสแต่ทุกคลาส>0 อนุญาตพร้อมรายงานทุกgroup/row/weightmass
- groupที่มีทั้งbenignและattackไม่ผ่าน ห้ามตีความเป็นattack-onlyหรือแก้labelเอง
- การอนุญาตmixedattackไม่ผ่อนper-classRecall/closedF1guardsของการทดลองเดิม ข้อมูลที่ป้ายชนิดโจมตีต่างกันในrepresentationเดียวกันมีข้อจำกัดtypeidentification ให้รายงานmetadata lower-boundชนิดผิดอย่างน้อย `sum_groups(n_group−max_class_count_group)` แยกจากbinarydetection ห้ามนำboundไปลบข้อผิดพลาดเพื่อให้ผ่าน

## กฎแบ่ง47ที่กำหนดก่อนคำนวณ

ใช้FITmetadataเฉพาะsourceของแต่ละfold ไม่ใช้helddeviceFITจากอีกfoldเพื่อกำหนดpartitionของfoldนั้น GlobalroleทุกแถวยังFIT=0 localrolesจึงอาจต่างข้ามfoldตามsource support ไม่อ้างfoldsเป็นตัวอย่างอิสระ กลุ่มภายในแต่ละmodelต้องไม่รั่ว

1. Purebenignคงbucket46เดิมทุกgroup: SHA256('v46|seed44|group|'+decimalgid)%5;0=PROXY_CAL,1=MODEL_DEV,2..4=INNER_FIT ไม่เปลี่ยนsalt/normalrowsเพราะผลsupportหรือscores
2. Attackgroupsทั้งหมดอยู่INNER_FITก่อน ไม่ส่งattackเข้าPROXY_CAL (proxycutใช้normalเท่านั้น)
3. นับn_c=distinctattackgroupsที่มีclassc;กำหนดMODEL_DEVquota q_c=max(20,ceil(n_c/5)) และต้องเหลือINNER_FIT≥20groups/class ไม่มีlower-minimumเมื่อไม่พอ
4. Dominantanchor:ถ้า2×groupclassrows>fullFITclassrowsสำหรับคลาสโจมตีใด ให้wholegroupอยู่INNER_FITตลอด เพื่อไม่เอามวลฝึกส่วนใหญ่ไปอยู่devทั้งก้อน เกณฑ์ใช้จำนวนแถวซึ่งเทียบweightmassภายในคลาสได้เพราะ44weightคงค่ารายclass ไม่ใช่เลือกจากคะแนน บันทึกanchorและข้อจำกัดheldoutชัดเจน
5. จัดMODEL_DEVแบบdeterministicgreedy:เลือกคลาสที่quotaยังขาดซึ่งมีn_cน้อยสุดก่อน tieclassID;เลือกgroupที่ไม่anchor/ยังไม่เลือก/ย้ายแล้วทุกคลาสในgroupยังเหลือINNER_FIT≥20 โดยเรียง `จำนวนคลาสที่quotaยังขาดในgroup` มากก่อน แล้ว SHA256('v47|seed44|group|'+decimalgid) bytesน้อยก่อน แล้วgroupIDน้อยก่อน ย้ายwholegroupและนับquotaทุกlabelในgroup ทำซ้ำจนquotaครบหรือไม่มีcandidate แล้วreportinfeasible ไม่ลองordering/seedอื่น
6. ไม่บังคับquotaสูงสุดเพราะmultilabelอาจเติมเกินquotaของอีกคลาสเล็กน้อย บันทึกactualcounts ไม่มีoptimizeตามrowFPR/typeperformance
7. กลุ่มโจมตีที่เหลืออยู่INNER_FITทั้งหมด ทุกแถวครบหนึ่งrole Freezeindices/weightsเดิมsubsetตามลำดับ ไม่มีrenormalize/recomputeclassweights

## Feasibility47

- SOURCE/FIT/SHA/fileassignment/labels/deviceตรงparent ไม่มีhelddevice ทุกrow/globalgroupอยู่localroleเดียวภายในfold ทุกrowครอบคลุมครั้งเดียว
- INNER_FITและMODEL_DEVทุก11class≥20groups;attackMODEL_DEVครบq_c;anchorอยู่INNER_FIT
- INNER_FITเก็บ≥50%ของfullFITrows/weightmassทุกclass (เทียบด้วย2*n_inner>=n_fullเมื่อperclassweightคงที่) ถ้าไม่ผ่านให้หยุด ไม่ย้ายกลุ่มหลังเห็นคะแนน
- PROXY_CALเป็นpurebenignเท่านั้น;normalPROXY_CAL/MODEL_DEVรวม≥500rows/≥200groups และ≥100benigngroupsต่อ4source ตาม46
- Mixedattackอยู่roleเดียว/ทุกป้ายและน้ำหนักคงเดิม;normal+attackmixedไม่ผ่าน ไม่ซ่อนmixedcasesจากmetrics

## ข้อจำกัดและแผนหลังเตรียมผ่าน

Dominantanchorไม่ได้รับการทดสอบในMODEL_DEV และnormalproxyใช้เครื่องต้นทางเดิม จึงไม่ใช่representativeunseen-devicevalidation ไม่แก้ข้อจำกัดdeviceholdout1/12ของ44 ไม่ใช้proxyเป็นfinalqualificationหรือแทนofficialsourceCAL4×5blocksขั้นต่ำ1000

ถ้า47ผ่านจึงพัฒนาrunner/synthetic/independentauditorสำหรับdepth3เทียบ6ตามrecipe46 เปลี่ยนเพียงmax_depth ใช้weights44subsetเดียวกัน/canonicalnativeAPI44 ไม่มีearlystop OfficialCAL/EVALยังไม่เปิดในpilot

คงproxyselectiongatesที่46ประกาศ:6inner-models/6pooledbenignproxycutsตรึงก่อนMODEL_DEV,depth3ต้องชนะglobalmean-sourceFPRและcell≤1.2%,classlostalerts≤floor1%/macrorecalldrop≤0.1pp/closedF1drop≤1pp ครบfold เลือกglobaldepthเดียว ไม่ignoremixedrowsหรือใช้patternmetricแทนrowguard เมื่อไม่ชนะหยุด ไม่ค้นdepthอื่น

เมื่อproxyผ่านจึงเสนอfullFIT36/sourceCAL/heldEVALพร้อม4controlsและguardsเดิม ไม่promoteเอง ไม่เปิดouter4หรือtargetCALใหม่ รุ่นฝึกล่าสุด44/reference10/WebApp36เดิม

## ก่อนเปิดmetadataและเกณฑ์ปิดงาน47

ทดสอบsynthetic:determinism/rowreorderinvariance/no-same-group-leak/normal46parity/rareclasssupport/multilabeljointquota/anchors/weightidentity/infeasible/no-reroll/readerSHA-role refusal จากนั้นlocksource/tests/runtime/inputsก่อนarraysจริง

auditorอิสระใช้Counter/sets/hashsort+list scanแทนproductionheap ทวนassignmentทุกgroup/row/quota/anchors/normalmembership/weights/support/ambiguityboundและคำตัดสิน เก็บsplittrace ไม่ใช้featuresหรือscores เก็บ46/45/44ทุกไฟล์และarchiveHistorychat/SummarySimple/globaldocsก่อนอัปเดต
