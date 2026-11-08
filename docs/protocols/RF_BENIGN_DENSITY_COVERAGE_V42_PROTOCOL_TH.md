# Protocol42 — เลือก benign FIT ให้รักษาความถี่และความครอบคลุม

29 ตุลาคม 2026 · ขั้นเตรียมและตรึงนโยบายเท่านั้น ไม่ได้เลือกแถวจริง ฝึก ทำนาย หรือตั้งจุดตัดใหม่

## 1. โจทย์และขอบเขตที่ตัดสินใจแล้ว

**สมมติฐานเดียว:** ภายใต้งบและโควตาเดิม การกันประมาณ20%เป็นตัวแทนกระจายห่าง แล้วจัดสรรแถวที่เหลือตามความถี่ของ benign FIT จะช่วยลด mean-device FPRเมื่อเทียบ36 โดยรักษา Recall/F1และทุกguardเดิม

เป็นการประนีประนอมระหว่างcoverageแบบ37กับความถี่แถว ไม่ใช่ข้อพิสูจน์ว่าสัดส่วน20/80ดีที่สุด สูตรนี้เลือกก่อนเปิดข้อมูลเชิงตัวเลขรอบ42 ไม่ใช้คะแนนFP/FN, featureค่าของheld, CAL หรือ EVALเลือกสัดส่วน ทดลองเพียงหนึ่งcandidateต่อfold ไม่grid search ไม่rerollseed

รอบนี้ใช้ **source-only CAL / no-target-CAL** ตาม [ข้อกำหนดขั้น1](../../deliverables/cal_operating_assumption_2026-10-29_v1/CAL_OPERATING_ASSUMPTION_TH.md) ไม่ใช้target benign, oracle, EVALเลือกcut และไม่ย้ายrolesเดิม รุ่นฝึกล่าสุด37 งานวินิจฉัยเสร็จล่าสุด41 reference10เดิม รุ่น42ในเอกสารนี้คือเลขของงานที่จะพัฒนา ไม่ใช่โมเดลที่ฝึกแล้ว

ผล35–41ที่เคยเห็นใช้เป็นที่มาของสมมติฐานอย่างเปิดเผย งานใหม่ยังเป็นposthoc development ไม่ใช่independent confirmation

## 2. สิ่งที่คงเดิมและสิ่งที่เปลี่ยน

| รายการ | ข้อกำหนด |
|---|---|
| เปลี่ยน | วิธีเลือกbenign V23FITภายในแต่ละsourceเท่านั้น |
| ต้นทาง/held | originaltrain5เดิม; inner_00 heldEcobee, inner_01 heldEnnio, inner_02 heldSimpleHome1003; source4และCAL4เดิมของแต่ละfold |
| งบbenign | 5198แถว/fold; โควตาsource1299/1300ตามbenignslots36ทุกslot ไม่ย้ายโควตาระหว่างsource |
| Attack | source2/metadataทุกattackslotตรง36 ทั้งclasses/devices/file_id/row_index/group_id/blocks; canonical target vectorและclasscountsเท่าเดิม |
| FITรวม | 155198/205198/155198ตามfoldเดิม ไม่ใช่ฝึกทั้งโมเดลด้วย5198แถว |
| Input/model |115คอลัมน์float32; savedMaskMI_dir/Hindices0–29; active85; RF300/depth20/sqrt/leaf1/seed44/bootstrap/balanced_subsample พารามิเตอร์เต็มตามlock37 |
| น้ำหนัก | ไม่เพิ่มsample weights ไม่สังเคราะห์ข้อมูล และไม่เลือกraw rowเดิมซ้ำ; natural input patternsซ้ำได้จากคนละแถวจริง |
| CAL | source4×5blocks/min1000ต่อblock/งบfloor(0.01N)/maxblockcut/nextafter/alert>= เหมือนเดิม |
| อื่นๆ | dataset/AE/reference10/officialcutsและผลรุ่นเก่าไม่เปลี่ยน ไม่เปิดouter4 ไม่activatebundleหรือservice |

geometryใช้เลือกแถวเท่านั้น ไม่เปลี่ยนfeatureที่RFรับ ไม่ส่งpercentileเข้าRF ไม่เพิ่มAE scaler/log ไม่ลบHH_jitหรือfeatureอื่นตามheldFP

## 3. นิยามข้อมูลและ geometry

สำหรับsourceหนึ่งเครื่อง ใช้เฉพาะbenignแถวที่มีglobal role FIT=0จาก23 โดยอ้างmetadata/feature SHAเดิม เรียงsource rowsตามraw row indexของbenignfileเดิม และยืนยันว่าfile_idเดียว/deviceเดียว/label0/unique(file_id,row_index)

ให้Nเป็นจำนวนแถว และGเป็นจำนวนmasked85 global input groupsในsourceนั้น กลุ่มเรียงตามglobalgroupID ตัวแทนgroupคือraw rowต่ำสุดของsource FITgroupนั้น ไม่สร้างgroupใหม่จาก115คอลัมน์และไม่รวมคนละgroupเพราะpercentileใกล้กัน

ใช้row-weighted empirical midrank basisของแต่ละ85featureจากfullsource benignFITเหมือน37: `z_j(x)=(count(X_j<x_j)+count(X_j<=x_j))/(2N)` คำนวณตามฟังก์ชัน20เดิม เก็บpercentilefloat32ก่อนpromoteเป็นfloat64ตามgeometry37 ระยะใช้85คอลัมน์เท่ากันทั้งหมด ไม่มีstandardization/featureweightที่เลือกจากEVAL

metadata37มีsourcepoolN/Gที่บันทึกไว้แล้ว2599/2594ถึง10484/9943 งานเตรียม42อ่านเพียงidentityJSONและอ้างSHA ไม่เปิดpool_rows.npz/geometry_and_order.npz ไม่ถือว่าrecomputegeometryแล้ว

runnerภายหลังต้องrebuild/ตรวจsourcepool,grouprepresentatives,geometryและfarthest-orderกับ37ที่ผูกSHA ถ้าไม่ตรงให้หยุด ไม่เปลี่ยนbasisเพื่อให้ได้ผลที่ชอบ การreusegeometryหรือrankingทำได้เมื่อbytes/metadataตรงและindependent auditตรวจจากFITได้

## 4. Selectorที่ตรึง: anchors + allocationตามความถี่สองระดับ

### 4.1 จำนวนanchors

ให้qเป็นโควตาของsourceจากslots36 กำหนด `K=max(1,q//5)` และ `R=q-K`:

| q | K: coverage anchors | R: frequency allocation |
|---:|---:|---:|
|1299|259|1040|
|1300|260|1040|

ต้องมีN>=qและG>=K ถ้าไม่พอให้fail readiness ไม่ลดK/เติมจากsourceอื่น/สุ่มซ้ำเพื่อให้ครบ Coverage20%เป็นข้อกำหนดการจัดสรร ไม่รับประกันว่า80%ของทุกpatternจะถูกเลือกตามสัดส่วนเป๊ะ

เลือกKgroup anchorsด้วยfarthest-firstเดิมของ37: แรกใกล้vector0.5ที่สุด จากนั้นเลือกgroupที่มีระยะต่ำสุดถึงชุดที่เลือกอยู่มากที่สุด คำนวณsquaredEuclideanด้วยfloat64ตามruntimeที่ตรึง tieเลือกgroupIDต่ำสุด ต้องตรงprefixของranking37เมื่อยืนยันgeometry/runtimeแล้ว ไม่คำนวณrankingจากCAL/EVAL

### 4.2 สร้างcells

แต่ละanchorเป็นหนึ่งcell เรียงcellตามanchor globalgroupID กำหนดownerของgroupเป็นanchorใกล้สุดตามsquaredEuclidean85 tieเลือกanchorIDต่ำสุด **ยกเว้นanchorแต่ละตัวต้องเป็นownerของตัวเองเสมอ** เพื่อให้cellไม่ว่างหากdistinctgroupsมีgeometryตรงกันหลังrounding ไม่mergegroups

ทุกแถวในglobalgroupเดียวกันของsourceต้องอยู่cellเดียวกัน ให้n_cเป็นจำนวนrawFITrowsจริงของcellc นับความถี่แถว ไม่ใช่จำนวนgroups เลือกraw rowตัวแทนanchorหนึ่งแถวไว้ก่อนและหักแถวนั้นจากpool ทำให้remainingcapacityของcell `m_c=n_c-1`

### 4.3 Exact largest-remainder allocation

นิยาม `H(t,w,key)` สำหรับจัดสรรtหน่วยตามintegerweights w_i>=0 โดยsumweightsW>=t:

1. ถ้าt=0ให้ศูนย์ทุกช่อง รวมกรณีW=0; ถ้าt>0และW=0หรือt>Wให้fail
2. คำนวณ `base_i=(t*w_i)//W`, `remainder_i=(t*w_i)%W` ด้วยinteger arithmeticที่ไม่overflow
3. แจกที่เหลือ `t-sum(base)` ช่องละ1ตามremainderมากไปน้อย tieเลือกkeyน้อยสุด ไม่แจกช่องweight0
4. ยืนยันsum=t, 0<=allocation_i<=w_i และabs(allocation_i-t*w_i/W)<1 โดยauditใช้integerinequalities ไม่floatrounding

ระดับcell: จัดสรร `a_c=H(R,m,anchor_groupID)` จึงมีจำนวนแถวสุดท้ายในcell `1+a_c` และครบq เนื่องจากR<=N-K ไม่มีการเติมแถวเกินcapacity

ระดับgroupในcell: ให้v_gเป็นจำนวนrawrowsของgroupหลังหักanchorrowหนึ่งแถวของcellนั้น หากv_g=0ยังเก็บgroupidentityไว้ในallocationlog จัดสรร `b_g=H(a_c,v,globalgroupID)` เพื่อรักษาความถี่ภายในcellด้วย ต้องไม่ลืมว่านี่เป็นการapproximateความถี่หลังมีcoveragefloor ไม่ใช่global density preservationสมบูรณ์

### 4.4 เลือกแถวจริงและวางslots

สำหรับgroupg ให้remainingrawrowsเรียงrawrowascendingเป็นlistLยาวv_g ไม่รวมanchorrowที่กันไว้ ถ้าb_g>0เลือกตำแหน่ง `floor((2j+1)*v_g/(2*b_g))` สำหรับj=0..b_g-1 ด้วยinteger arithmetic ตำแหน่ง0-based ต้องไม่ซ้ำและอยู่ในขอบเขต ไม่เรียกRNG

รวมanchorrowsKกับfrequencyrowsR แล้วเรียงrawrowascending ก่อนวางลงbenignslotsของsourceเดิมซึ่งเรียงslotindexascending ปฏิเสธduplicate rawrow/ต่างfile/ผิดrole/class/device จำนวนรวมต้องq

โควตา1299และ1300มีKต่างกัน ต้องสร้างcells/allocationsใหม่ตามq ห้ามใช้selectedrows1299เป็นprefixของ1300โดยอัตโนมัติ Sourcegeometry/rankingreuseได้ แต่selectedsetเป็นfunction(source,q)ที่ตรึงแยก ไม่reuseheldsourceเข้าฝึกfoldของตัวเอง

### 4.5 ตัวอย่างตรวจด้วยมือสำหรับโปรแกรมในขั้นถัดไป

ตัวอย่างallocationย่อย q=5,K=2,R=3 (ใช้Kระบุเองสำหรับfixtureเพื่อทดสอบallocator ไม่ใช่productionruleq//5): cellmass8และ2 → remainingcapacities7และ1 → cellfrequencyallocation3และ0 → celltotal4และ1 ถ้าcellแรกมีgroupA6แถว/groupB2แถวและanchorเป็นA จะเหลือA5/B2; แจก3ได้A2/B1 เมื่อรวมanchorแล้วA3/B1 และcellที่สองanchor1

ตัวอย่างrowpicking: Aเดิมraw0..5โดยanchorraw0 เหลือ1..5และb=2เลือกraw2,4; Bเดิมraw6,7และb=1เลือกraw7 ถ้าอีกanchorraw8 ผลสุดท้าย0,2,4,7,8 ทั้งหมดเป็นแถวจริงคนละแถว ตัวอย่างนี้เป็นexpected fixture ไม่ได้รันselectorหรือข้อมูลจริงในขั้นเตรียม

## 5. ข้อจำกัดและสิ่งที่ต้องรายงานจากFIT

Coveragefloorทำให้rare cellsมีน้ำหนักเพิ่ม ส่วนHamiltonและจำนวนเต็มทำให้frequencyคลาดเคลื่อน และsystematicตำแหน่งแถวอาจสัมพันธ์กับลำดับข้อมูล คอลัมน์สัมพันธ์กันยังมีอิทธิพลหลายมิติ ไม่มีการรับประกันmean/maxdistanceหรือFPRดีขึ้นพร้อมกัน

หลังผ่านtestsและได้รับอนุญาตเลือกFITจริง ให้รายงานต่อsourceและq ทั้ง36/37/candidateในgeometryเดียวกัน โดยไม่ใช้ตัวเลขเหล่านี้เปลี่ยนสูตรรอบนี้:

- rawrows/groups/selecteduniquerows/selectedpatterns/frequenciesทุกgroupและcell/anchorretention
- nearest-selected-patterndistanceหารsqrt85: max, unweighted patternmean/q95, row-frequency-weightedmean/q95 โดยใช้weighted empiricalinverseCDFนิยามq95เป็นค่าต่ำสุดที่cumulativemass>=0.95; unweightedq95ใช้นิยามเดียวกันในรายงาน42ทุกarm ไม่แอบเทียบตรงกับnp.quantile37โดยไม่ติดป้าย
- TVระหว่างselectedและfullFITgroupmass `0.5*sum_g abs(s_g/q-n_g/N)` รวมgroupsที่ไม่ถูกเลือก; cellmassTVและfeaturepercentileKSอาจรายงานเป็นsecondaryที่กำหนดไว้ ไม่เลือกarmจากmetricเดียว
- capacity/quota/tie decisionsและHamiltonremainders แบบauditreconstructable; time/memoryสำหรับselectorบนruntimeจริง

ตัวชี้วัดFITเหล่านี้เป็นdiagnostic ไม่เพิ่มguardที่บังคับว่าต้องดีกว่าทุกด้าน และไม่ใช้เป็นข้ออ้างตัดอุปกรณ์/แถวออกหลังเห็นผล ถ้าcandidateเหมือน36/37ในfoldใดให้รายงานdegeneratecaseตามจริง ห้ามrerollหาตัวใหม่

## 6. Controls, metrics และเกณฑ์เดิม

PrimaryเทียบB36/CAL4; anchorเทียบA/source2-CAL4ของ34ที่reuseRF11รุ่น30; practicalเทียบRF11รุ่น30/CAL2 ทุกโมเดลใช้closed/candidateheadของตัวเอง รุ่น37เป็นcontextของselectorเดิม ไม่ใช้แทนprimaryหรือcontrolที่อ่อนลง ไม่ต้องฝึก37ซ้ำ

ต้องผ่านครบทั้ง3comparisonsตามsemantics34/37:

- FPRทุกhelddevice<=0.012 และทุกnormalblock<=0.02; blocksเป็นraw-rankblocksเดิม ไม่อ้างtime/sessionอิสระ
- lostalertsรายคลาส<=floor(0.01*support) โดยexactintegerguard; supportคู่เท่ากัน
- class-balanced/device-balancedmacroattackrecallลด<=0.001; present-classclosedheadmacroF1ลด<=0.01 ใช้tolerance1e-12ตามimplementationเดิม
- mean-deviceFPRลดจริงมากกว่า1e-12 ไม่ใช้pooledFPRแทน; usefulmacroattackrecall>0
- targetgafgyt_tcp/gafgyt_udp/mirai_scan/mirai_udpplainมีsupport>=20ใน>=2devices
- missing/empty/supportไม่พอ/NaN/hash mismatchไม่ถือว่าผ่าน ไม่ผ่อนguards/เปลี่ยนcontrol/ratioหลังดูEVAL

รายงานrow/patternweightedconfusions,ทุกclass/device/normalblock, closedและgatedtypeF1แยก ตรวจพบโจมตีไม่แปลว่าระบุชื่อถูก คะแนนRFไม่ใช่probabilityติดเชื้อที่calibrated

pairedglobalgroupbootstrap2000รอบต่อcomparison ใช้class0/4/5/7/10และseed`[44,24,2400,class_index]`เดิม แชร์multiplicityข้ามarms/devices รายงานvalid/invalidและช่วงconditionalกับfixedmodel/cut/split ไม่ทำbootstrapเลือกcut ไม่ใช้CIเพิ่ม/ลดgateย้อนหลัง หากvalid0ให้nullพร้อมsupportflag ห้ามquantileบนarrayว่าง

## 7. ลำดับงานและสิ่งที่ต้องfreeze

| Stage | งาน/หลักฐาน | สถานะเมื่อเตรียม42 |
|---|---|---|
| P0 | protocol/plan/source-parentmetadata/เอกสารเก่าที่เก็บก่อนแก้ | ทำในรอบนี้ |
| P1 | implementselector/allocator/independentauditและsynthetictestsตามtestplan; locksource/runtime/testsก่อนrealFITarrays | ยังไม่เริ่ม |
| P2 | โหลดFITเท่านั้น rebuildgeometry/anchor/cells/allocations/selectedrows5sourcesและ3samples; freezeทั้งหมดก่อนCAL/EVALfeatureaccess | ยังไม่เริ่ม |
| P2 audit | ตรวจattackslots/classcounts/quotas/group-role/sourceheldexclusionกับmetadataเดิม; ผูกSHAทั้ง11inputunitsคือ3samples+5sourceCAL+3heldEVAL โดยEVALfeaturesยังไม่เปิด | ยังไม่เริ่ม |
| P3 | หลังreadinessผ่านจึงfit3models ตรวจpairedtarget/300treeseeds/bootstrapdraws/balancedrootsกับ36/30; predict12sourceCALbundles | ยังไม่เริ่ม |
| P3 freeze | freeze3models/12CALscores; คำนวณ3candidatecuts/60constraintsจากCALเดิมและauditorderstatisticsอิสระ; freezecutทุกbit | ยังไม่เริ่ม |
| P4 | หลังcutfreezeจึงเปิดheldEVALfeaturesและpredict3bundles; freezeEVALscoresก่อนmetrics; reusecontrolsตามSHA; ทวนoldmetricsก่อนรับผลcandidate | ยังไม่เริ่ม |
| P5 | guardsets3/pairedbootstrap3/independentaudit/report/history/summary/revision/seal | ยังไม่เริ่ม |

การตรวจEVALmetadata/bytehashล่วงหน้าใช้ยืนยันcohortเดิมเท่านั้น ห้ามเปิดfeaturematrix/labels/scoresเพื่อเลือกselectorหรือtrainingconfig เก็บinput-access logแยกmetadata/bytehash/numericalaccess ไม่ใช้counter0ที่ครอบคลุมไม่ตรงงานจริง

มี15newscoresรวม12CAL+3EVALในอนาคต ไม่จำเป็นต้องเปิดEVALก่อนcut Freezeinputunitsที่P2หมายถึงผูกmetadata/bytehashและตรวจroles ไม่ได้อ้างว่าpredictหรือloadEVALfeaturesแล้ว

ต้องทวนRFpipeline roundtrip,canonicalclasses0–10,scorefloat64`1-P[:,0]`,cutfloat64nextafterและ`>=`,masknonmutating,finiteinputและfeatureSHA คู่bootstrapจะมีtargetvector/จำนวนแถวตรงกันแต่featurebenignเปลี่ยน ไม่อ้างtreestructureหรือpredictionต้องเหมือน

รอบเตรียมนี้ยังไม่มีrunner/runtimeexecutionlock/source42หรือunit-testrecord ห้ามถือว่าprotocolfreezeเป็นimplementationtested Runtimeเวอร์ชัน/CPUthreadsและadapterต้องlockในP1ก่อนโหลดFIT ไม่upgradepackageโดยอัตโนมัติ

## 8. แผนตรวจโปรแกรมก่อนใช้ข้อมูลจริง

ดู [IMPLEMENTATION_TEST_PLAN.json](../../results/rf_benign_density_coverage_v42/preparation/IMPLEMENTATION_TEST_PLAN.json) ซึ่งทุกcaseยังpending ครอบคลุมอย่างน้อย:

1. inputfinite/shape85/role0/class0/sourceidentity/duplicate rawID/uniqueglobalgroup/lowcapacity
2. row-weightedmidrank/constant/ties/masked30invariance/rowpermutationinvarianceหลังcanonicalsort/sourcebasisindependence
3. farthestprefixตรง37/lowestIDties/self-ownedanchorsแม้geometrycollision/cellsไม่ว่าง/blockmemoryequivalence
4. Hamiltont0/W0/capacity/zero weights/largeintegers/exactsum/tiesและindependentexhaustiveoracleบนsmallintegercases
5. two-levelallocation/anchorremainingmass/rare1rowcell/allrowsselected/q1299–1300แยก/fixture5rowsและrowmidpoints
6. distinctrawrowsแต่นับnaturalduplicatepatternsได้/slotsorting/attackslotbyteidentity/labelsquotas/groupisolation
7. ปฏิเสธCAL/EVALnumericalselectorinputs/unknownconfig/ratiorewrite/outputoverwrite/partialstage; sourcehash mismatchต้องหยุด
8. scoring/cutboundary/support999–1000/degeneracy/allguards/oldcontrolsreproduction/independentquotaaudit/bootstrapemptyhandling

ทดสอบเพื่อจับข้อผิดพลาดallocation/role/metricที่มีผลต่อข้อสรุป ไม่สร้างtestsที่assertเพียงข้อความconfigตรงกับตัวเอง P1ต้องมีimplementationและindependentauditorคนละวิธีคำนวณ ไม่ใช้productionfunctionยืนยันผลตัวเองทั้งหมด

## 9. การหยุด การเก็บประวัติ และสิ่งส่งมอบ

ถ้าtests/hash/role/quota/pairedidentityไม่ตรง ให้หยุดเก็บpartialและerror ห้ามซ่อมผลเก่าหรือเติมrowจากroleอื่น ถ้าสูตรselectorต้องเปลี่ยนก่อนrealrunให้ทำrevisionใหม่พร้อมเหตุผล/สูตรเดิมเก็บครบ ไม่เปลี่ยนหลังเห็นheldเพื่ออ้างcandidateเดิมผ่าน

หากผ่านทุกcomparisonจึงเสนอvalidationหลายseeds/foldsในขั้นถัดไป ไม่เปิดouter4/promoteหรือรับรองproductionอัตโนมัติ หากไม่ผ่านให้คงreference10และปิดcandidateตามเกณฑ์ ไม่ขยายseedsเพื่อหาผลดี

ผลใหม่ทั้งหมดอยู่ `results/rf_benign_density_coverage_v42/` stagesใหม่ต้องexclusive-createและresumeเฉพาะstageที่sealedตรวจSHAแล้ว ก่อนแก้sharedHistory/status/indexเก็บก่อนหน้าและบันทึกbefore/afterSHA ในpreparation42ได้เก็บเอกสารก่อนแก้5ไฟล์ ไม่แก้manifestหรือpointer41เพื่อกลบการเปลี่ยนแปลง

ทุกรอบที่พัฒนา/ทดลองจริงต้องอัปเดตHistorychat/HistoryและSummarySimpleพร้อมrevisionarchives ขั้นเตรียมนี้มี [Historychat42](../../results/rf_benign_density_coverage_v42/HISTORYCHAT_TH.md), [SummarySimple42](../../results/rf_benign_density_coverage_v42/SUMMARY_SIMPLE_TH.md), [plan](../../results/rf_benign_density_coverage_v42/preparation/protocol_plan.json) และ [next step](../../results/rf_benign_density_coverage_v42/NEXT_STEP_TH.md) สรุปชัดว่าP1–P5ยังไม่เริ่ม

หลักฐานที่ใช้: [protocol37](./RF_BENIGN_COVERAGE_V37_PROTOCOL_TH.md), [protocol36](./RF_BENIGN_DIVERSITY_V36_PROTOCOL_TH.md), [ผล37](../../results/rf_benign_coverage_v37/SUMMARY_SIMPLE_TH.md), [ผล41](../../results/cal_source_transfer_v41/SUMMARY_SIMPLE_TH.md) และ [MLE review](../../deliverables/mle_model_review_2026-10-29_v1/MODEL_PROBLEM_REVIEW_AND_ACTION_PLAN_TH.md) ใช้skillmle-workflowต่อจากงานก่อน โดยไม่เพิ่มบริการMLOpsหรือเปลี่ยนMLstackในขั้นนี้
