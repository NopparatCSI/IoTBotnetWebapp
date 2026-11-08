# รุ่น46 — เตรียม source-FIT-only depth proxy ก่อนทดลอง XGBoostสูตรใหม่

29 ตุลาคม 2026 · Metadata/weights preparationเท่านั้น ยังไม่ฝึกหรือเลือกสูตร

## Iteration Compact

Goal: ทดสอบสมมติฐานว่าต้นไม้ตื้นลงช่วยลดnormal-tailerrorsโดยไม่เสียRecall ภายใต้แถว36/weights44/feature85และCALguardsเดิม ผล45ใช้ตั้งสมมติฐาน ไม่เลือกparamsจากheld

Baseline: XGB44 depth6; provisionalcandidate depth3 เปลี่ยนmax_depthเพียงค่าเดียว คง300rounds/eta0.05/min_child_weight1/reg_lambda1/seed44/CPUhist/nthread1 และค่าที่เหลือ44 ไม่มีearlystop/gridหรือweightใหม่ หากproxyไม่รองรับหรือcandidateไม่ชนะให้หยุด ไม่เปลี่ยนไปลองdepthอื่นเอง

Owner: เจ้าของโครงการ/ผู้ดูแลคำเตือน ขอบเขตwebapp36prototypeและreference10คงเดิม ยังไม่มีproductionfalseevents/daybudget/qualifiedtargetCALใหม่

Data: selectedFIT36 metadata3fold/globalroleFIT=0/assignment/weights44ที่SHAตรึงแล้ว ไม่อ่านfeatures/CAL/EVALscores/modelobjects/outer4 ไม่เลือกแถวใหม่ ไม่เปลี่ยนglobaldatasetroles localproxyrolesเป็นsubpartitionภายในFITเท่านั้น

## P0 แบ่งกลุ่มอย่างกำหนดซ้ำได้ก่อนดูผล

ใช้globalinputgroup_idเดียวกันทุกfold (ไม่แยกgroupซ้ำต่างdevice/คลาส):

`bucket = int.from_bytes(SHA256(UTF8('v46|seed44|group|' + decimal_group_id)), 'big') % 5`

bucket0=PROXY_CAL;bucket1=MODEL_DEV;bucket2/3/4=INNER_FIT ไม่มีreroll/เปลี่ยนsaltเพราะsupportหรือคะแนนไม่ดี groupที่ซ้ำต้องอยู่roleเดียวกันทุกแถว/ทุกdevice/ทุกfold groupที่มีหลายlabelsในselectedFITให้รายงานและไม่ผ่าน ไม่silentlydrop

แถวทั้งหมดเก็บไว้ในpartition index ไม่มีการคัดทิ้ง แถวattackในPROXY_CALจะไม่ใช้ตั้งproxycutและไม่ฝึกในinnerfitรอบเลือกสูตร แต่กลับใช้ได้เมื่อrefitเต็มFITตามแผนหลังเลือกสูตร ไม่มีนำroleCAL/EVALจริงมาเติม

Freezeindicesและweightssubsetsตามตำแหน่งเดิม weightsใช้เวกเตอร์44เดิมsubsetตรง ไม่คำนวณclassweightsหรือnormalizeใหม่ในsubset เปรียบdepth3/6ด้วยแถว/weightsเดียวกันทุกตำแหน่ง FinalfullFITใช้fullweights44เดิม

## เกณฑ์feasibilityที่ประกาศก่อนอ่านmetadata

- ทุกselectedrowเป็นglobalFITและตรงfileassignment/class/device ไม่มีhelddevice
- Globalgroup3proxyrolesทับกัน0,ทุกrowมีroleเดียวและ3indexsetsครอบคลุมfullFITพอดี
- INNER_FITมี≥20distinctgroupsทุก11class
- MODEL_DEVมี≥20distinctgroupsทุก11class รวมbenign
- PROXY_CALใช้เฉพาะbenign:รวม≥500rows/≥200distinctgroups และ≥100distinctbenigngroupsต่อ4source
- MODEL_DEVnormal:รวม≥500rows/≥200groups และ≥100distinctbenigngroupsต่อ4source
- ไม่มีgroupที่มีหลายlabelsในselectedFIT; missing/NaN/SHA/roleผิดให้หยุด ไม่แทนด้วย0หรือสุ่มใหม่

Proxybenignsupportต่ำกว่าofficialCAL4×5blocksขั้นต่ำ1000/block จึงห้ามเรียกproxyนี้เป็นfinalCALหรือcertificationเครื่องใหม่ เป็นmodel-selectionproxyภายในsourceFITเท่านั้น

## แผนทดลองถัดไปเมื่อP0ผ่าน (ยังไม่รันใน46)

1. พัฒนาrunnerและindependentauditorทดสอบsyntheticก่อนfitจริง แยกสิทธิ์INNER_FIT/PROXY_CAL/MODEL_DEV ทุกอันglobalFIT=0 ไม่มีofficialCAL/EVALaccess
2. ฝึกdepth3และdepth6บนINNER_FITคู่กัน3fold (6inner models); parameters/weights/source/runtime/nativeAPIตาม44ที่ตรึงไว้
3. ตั้งproxycutจากnormalPROXY_CALแบบpooledrowquantile:budget=n//100,nextafterdescendingboundary,maxไม่ได้ใช้20blocks ไม่มีclaimผ่านsourceCALจริง ตรึง6proxycutsก่อนMODEL_DEVscores
4. MODEL_DEVเป็นsource-onlyสำหรับเลือกglobaldepthเพียงค่าเดียว ไม่เลือกต่างfold:depth3ต้องลดmean-sourceFPRเฉลี่ย12source/foldcellsแบบstrict;ทุกcellFPR≤1.2%;lostalerts/class/fold≤floor1%×support;balancedmacroattackrecallลด≤0.1pp;closedpresentF1ลด≤1pp ต่อfold เทียบdepth6 ทั้งนี้เป็นproxyselectiongate ไม่ใช่finalacceptance ไม่มี5blockproxyguardเพราะsupportไม่พอ
5. หากไม่ผ่านทุกข้อคง44/หยุด ไม่refitdepth6เต็มเพื่อสร้างผลเดิมซ้ำ และไม่peekofficialCAL/EVALเพื่อเลือกสูตรอื่น
6. ถ้าdepth3ผ่าน ให้freezeconfigurationgloballyก่อนrefitfullFIT36/weights44ครบ3fold แล้วค่อยใช้officialsourceCAL4×5block/1000ขั้นต่ำ/1%maxblockcutsเดิม ตรึง3cutsก่อนheldEVAL ต้องตรวจรับเทียบmatchedRF44+historical36/A/30เดิมครบ4comparisonsและabsoluteguardsเดิมทั้งหมด

12source/foldcellsไม่ใช่12เครื่องอิสระ เพราะsourceซ้ำข้ามfold และproxyMODEL_DEVยังมาจากเครื่องต้นทางในINNER_FIT จึงไม่พิสูจน์deviceshiftถูกแก้ ถึงผ่านproxyก็อาจไม่ผ่านheld ต้องแสดงaccesshistoryของdevelopmentEVALเดิมและวางconfirmationอิสระก่อนpromote ไม่เปิดouter4เอง

## งาน46และเกณฑ์จบ

ตรึงcode/tests/metadataSHAก่อนอ่านจริง ทดสอบhashassignment/groupdisjoint/determinism/classsupport/mixedlabels/weightsidentity/no-rerollและroleSHAguard จากนั้นindependentauditorใช้scalarhash/Counter/setsทวนทุกrow/indices/weights/support เก็บผลว่าfeasibleหรือinfeasibleพร้อมเหตุผล โดยไม่เลือกdepthหรือfit

อัปเดตHistorychat/SummarySimple46และglobaldocsโดยarchiveเดิม ผล45/44/cuts/ทุกโมเดล/reference10/WebApp36เดิมคงไว้ ขั้นต่อไปเป็นrunnerpilotตามfeasibility ไม่ใช่เริ่มปรับparamsจากEVAL
