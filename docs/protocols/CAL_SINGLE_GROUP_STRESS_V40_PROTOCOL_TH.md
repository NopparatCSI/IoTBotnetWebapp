# Protocol candidate CAL ทนต่อการเพิ่มสำเนาหนึ่งกลุ่ม — รุ่น40 ขั้นB

วันที่28ตุลาคม2026 · **ตรึงวิธีหนึ่งcandidateแล้ว ยังไม่คำนวณcandidatecut ยังไม่ประเมินEVALและยังไม่รันขั้นB**

## 1. เหตุผลจากขั้นAที่ทำเสร็จ

[รายงานขั้นA](../../results/cal_tail_protocol_v40/DIAGNOSTIC_REPORT_TH.md) ใช้คะแนนCALและdraws39เดิม ไม่สุ่ม/ฝึก/ทำนายใหม่ แยกได้ว่าsupportinvalidเกิดจากsourceEcobeeCALในfoldกันEnnio/SimpleHome ส่วนvariancepartitionของcut37ระหว่างexactbindingsets/ภายในsetsเป็น59.23%/40.77%, 8.48%/91.52%, 60.82%/39.18%ตามสามfold เป็นassociationไม่ใช่causality

ที่officialcut37เดิม การเพิ่มcopyหนึ่งชุดของglobalinputgroupเพียงหนึ่งกลุ่มทำให้CALbudgetเสียได้: foldกันEcobeeมี1กลุ่มในSimpleHomeblock3 (N1541/FP14/budget15 → N1543/FP16/budget15); foldกันEnnioมี2กลุ่มที่blockเดียวกันซึ่งแต่ละกลุ่มมี2แถว; foldกันSimpleHomeมี10กลุ่มในEcobeeblock2 (N1040/FP10/budget10 → N1041/FP11/budget10) แต่ละstressเกินงบ1แถว ไม่มีheldEVALป้อนการออกแบบนี้

จึงเลือกทดสอบเพียง **one-extra-global-input-group feasibility guard**: ให้จุดตัดผ่านกฎเดิมและผ่านการเพิ่มสำเนาหนึ่งชุดของกลุ่มใดกลุ่มหนึ่งด้วย ไม่ใช้bootstrapmedian/q97.5/oldcut36floorเป็นจุดตัด และไม่เลือกวิธีหลายแบบจากEVAL

นี่เป็นสมมติฐานปรับcalibrationตามlocaltailfragility ไม่ใช่วิธีที่พิสูจน์ว่าจะลดFPโดยรักษาRecall และไม่แก้เหตุที่bootstrap39มีรอบsupportไม่พอ การเพิ่มcopyในstressไม่ใช่ข้อมูลCALอิสระเพิ่ม

## 2. สิ่งที่คงเดิม

- Candidateใช้โมเดล37/armcoverageทั้ง3innerfoldsเดิม พร้อมcachedscoreformulaและclassheadเดิม ไม่fit/predictหรือโหลดโมเดลเพื่อทำนายใหม่
- คงFITselector/benign5198/sourcequotas/attackslots/targetvector/RF300-depth20-sqrt-leaf1-seed44-bootstrap-balanced_subsample/input115-maskMI_dirH30-active85และHH_jitเดิม
- ใช้source-benignCALสี่เครื่องต่อfoldจาก24bundlesที่คู่36/37มีเดิม Candidateคำนวณจาก12bundlesรุ่น37เท่านั้น รุ่น36ใช้เป็นcontrol/context ไม่เอาcut36เป็นfloor
- originaltrain5เดิม กันEcobee/Ennio/SimpleHomeทีละเครื่อง คงV23globalinputgroups/FIT-CAL-EVALroles ไม่เปิดouter4validation/test ไม่เพิ่ม/ลบแถวหรือแก้CSV/labels/reference10/AE/officialcuts
- คง4sources×5raw-row-rankblocks/source และoriginalsupportขั้นต่ำ1,000ทุกblock ไม่repartition/normalize/dropblockเพราะตัวเลขไม่ดี

## 3. นิยามcandidateเพียงหนึ่งวิธี

สำหรับfoldf ให้U_fเป็นglobalgroupIDsในsourceCALที่เข้าเกณฑ์ของfoldนั้นเท่านั้น กลุ่มที่ซ้ำข้ามsource/blockมีIDเดียวกัน ไม่รวมheldCAL/FIT/EVAL ในuniverse

สำหรับblockb ให้N_bเป็นจำนวนแถวเดิม, n_bgเป็นจำนวนแถวของกลุ่มgในblock, s_bgเป็นscoreเดิมของกลุ่มนั้น และFP_b(c)=จำนวนแถวเดิมที่score>=c

ตรึงชุดstressเป็น nominal และ **เพิ่มสำเนาอีกหนึ่งชุดให้กลุ่มเดียวg**:

- nominal: m_h=1ทุกกลุ่ม
- stressg: m_g=2 และm_h=1สำหรับhอื่นทุกกลุ่ม ใช้multiplicityนี้ร่วมกันข้ามsource/blocksของfold ไม่เพิ่มทุกกลุ่มพร้อมกัน ไม่เพิ่มเพียงหนึ่งแถวแทนหนึ่งกลุ่ม
- N_bg*=N_b+n_bg; FP_bg*(c)=FP_b(c)+n_bg×I(s_bg>=c)
- ถ้ากลุ่มไม่มีแถวในblockนั้น ให้n_bg=0และstressเท่ากับnominal
- ทุกกรณีใช้budget `int(np.floor(0.01*N + 1e-12))` ตามimplementationเดิม และalertเมื่อscore>=cut

เลือกblockcutที่ต่ำที่สุดซึ่งผ่าน **ทั้งnominalและทุกg**:

`FP_b(c) <= floor(1%*N_b)` และ `FP_b(c)+n_bg*I(s_bg>=c) <= floor(1%*(N_b+n_bg))` ทุกg

ใช้finitecandidates `np.nextafter(v,+inf)` สำหรับทุกdistinctcachedfloat64scorevของblock เรียงขึ้น เลือกค่าต่ำสุดที่ผ่านconstraintsครบ ไม่ใช้interpolatedquantile/epsilonใหม่/ปัดทศนิยม จุดตัดfoldคือmaxของ20robustblockcuts หากnextafter(1,+inf)>1ให้เก็บตามจริง ไม่clip

กฎfeasibilityเป็นmonotoneเมื่อcutสูงขึ้น จึงbinarysearchได้ แต่ต้องauditเทียบexpandedrowsแบบenumerateในsynthetictests ห้ามเปลี่ยนcandidatelevelsหรือstressseverityเพราะผลcutที่ได้

nominalconstraintทำให้candidatecutไม่ต่ำกว่าcut37เดิม เป็นการเพิ่มข้อกำหนดจากsourceCAL ไม่ได้ใช้cut36หรือheldEVALกำหนดตัวเลข กฎใหม่อาจทำFNเพิ่มและไม่แก้closedclassconfusion

## 4. Supportและความล้มเหลว

ตรวจoriginalN_b>=1000ก่อนหาcutทุกblock หากblockเดิมไม่พอให้หยุดfoldและreportineligible ห้ามใช้stressedNเพื่อทำให้originalsupportผ่าน การเพิ่มcopyไม่เป็นหลักฐานจำนวนobservationsอิสระเพิ่ม

Stressแบบเพิ่มหนึ่งcopyไม่ลดN จึงไม่ใช้valid-onlyCDFของbootstrap39เป็นส่วนเลือกcut; การที่ขั้นBไม่ต้องdiscardstressไม่ได้แปลว่าsupportinstabilityของ39หายไป ไม่เติมข้อมูลจริง ไม่สุ่มทดแทน และไม่เปลี่ยนกฎ39ย้อนหลัง

หากไม่พบcutที่ผ่าน, inputSHA/rolesไม่ตรง, scoreในกลุ่มเดียวไม่คงที่ หรือconstraintsไม่ตรงaudit ให้หยุดและเก็บผลค้าง ไม่แก้กฎเพื่อผ่าน ไม่สลับไปcandidateสำรอง หากcandidateเท่ากับbaselineทั้ง3foldให้รายงานว่าไม่มีbehaviorchangeและไม่เปิดEVALใหม่เพียงเพื่อค้นผลต่าง

## 5. Controlsและลำดับfreeze

1. เก็บprotocolนี้/decisionlock/source/tests/runtime/inputSHAก่อนคำนวณcandidatecut ไม่แก้protocolหลังเห็นผล Candidateตัวเดียว severityคงoneextracopy ไม่มีhyperparametergrid/seedsearch
2. ใช้เฉพาะsourceCALรุ่น37คำนวณ3candidatecuts/60robustblockcuts และconstraintsพร้อมauditรายgroup ตรึงcutmanifestก่อนเข้าขั้นEVAL ไม่สร้างdrawใหม่
3. Controlsต้องคงprimaryB36/CAL4, anchorA-source2/CAL4จากรุ่น34, practicalRF11รุ่น30/CAL2เดิม ครบทั้งสาม ไม่เปลี่ยนไปใช้controlที่อ่อนกว่า D37@officialcut37เป็นwithin-modelcontextเพื่อแยกผลcalibration
4. หลังcutsผ่านauditแล้วจึงประเมินครั้งเดียวตามprotocolบนinnerEVALrowsเดิม โดยcachedscores/classheadเดิมและmetadataเทียบตรงทุกแถว ไม่ปรับcut/สูตร/stress/selectorจากผลEVAL ถ้าจะออกแบบวิธีใหม่ต้องเป็นงานแยกและระบุposthocชัดเจน
5. source-onlyleave-CAL-source/blockstressรุ่น38เป็นบริบทเดิม sourceนั้นยังอยู่ในFIT ไม่ใช่unseen-model-devicevalidation ไม่รันซ้ำเป็นdiscoveryใหม่หรือใช้เลือกcutจากheld

## 6. Guardsที่ต้องผ่านครบ

- FPR≤1.2%ทุกhelddevice และ≤2%ทุกbenignblock
- PerclassRecallลดได้ไม่เกินfloor(0.01×support)แถวเมื่อเทียบแต่ละcontrol
- Class/device-balancedmacroattackRecallลด≤0.1จุดเปอร์เซ็นต์
- Present-classclosedtypeF1จากclassheadโดยตรงลด≤1จุดเปอร์เซ็นต์ ใช้classheadของแต่ละโมเดลตามกติกาเดิม
- MeanFPRต้องลดจริงในการเทียบที่กำหนด และtargetclassesGafgytTCP/UDP/MiraiScan/UDPplainต้องมีsupport≥20แถวใน≥2เครื่องตามกฎเดิม
- ต้องผ่านprimary/anchor/practicalทั้งสาม ไม่มีauto-promoteจากFPรวมลดหรือcandidatecutผ่านCAL

Classheadรุ่น37ถูกตรึง จึงไม่มีเหตุให้closedtypeF1ดีขึ้นเพียงเพราะเปลี่ยนcut หากmetricที่ไม่ขึ้นกับcutทำให้การผ่านguardเป็นไปไม่ได้ ให้รายงานข้อจำกัดนั้น ไม่ลบguardหรือเปลี่ยนhead/controlเพื่อให้ผ่าน

ทั้งโครงการเคยเห็นEVALเพื่อพัฒนาหลายรอบแล้ว การตรึงcandidateครั้งนี้ยังเป็นdevelopment/posthoc ไม่ใช่confirmationอิสระหรือการทำให้EVALเดิมกลับเป็นข้อมูลที่ไม่เคยเห็น

## 7. ตรวจรับimplementationก่อนอนุญาตขั้นB

Unit/integrationtestsต้องครอบคลุมglobalgroupซ้ำข้ามsource/block, กลุ่มหลายแถว, nominal+gallconstraints, updateintegerbudget, scoreties/nextafter/>=, score1, originalsupport999/1000, traversal/EVAL/heldinputrejection, existingoutputrejection และdegeneratecandidate

Independentauditใช้expandedrowsenumerationในชุดจำลองและdescendingweightedrank/FPcountของจริง ตรวจcandidatecut≥officialcut37เดิมและnominal20blocksไม่เกินงบ; สำหรับทุกglobalgตรวจmultiplicityร่วมทั้งfold แม้implementationคำนวณแบบperblockเพื่อประหยัดเวลา

รายงานnominal/stressFPbudget, จำนวนgroups/stresscases, source/block/groupที่bindทุกtie, exactfloatcut/boundary, cutchangeจาก37 และfixedscorepairedmetricsเมื่อเข้าสู่EVALเท่านั้น ไม่อ้างbinomial/conformal/95%coverageจากlocalstressนี้

## 8. Outputและสถานะการอนุญาต

ขั้นBในอนาคตต้องมีsource/tests/locks/auditของตนเอง และoutputใหม่ `results/cal_tail_protocol_v40/stage_B_candidate_001/` ซึ่งยังไม่สร้าง ไม่เขียนทับdiagnosticขั้นAหรือรุ่น39 sourceที่ล็อกเก่าไม่แก้ ไม่ใช้ชื่อโมเดล40แทนรุ่น37

เอกสารนี้เป็นผลขั้นเตรียมตามคำสั่งข้อ1–2เท่านั้น ยังไม่สร้างrunnerขั้นB/candidatecuts/ผลEVALใหม่ ไม่ฝึกใหม่/เปลี่ยนdataset/reference ไม่รับรองproduction

หลังการทดลองทุกversionให้อัปเดตHistorychatและSUMMARY_SIMPLE_TH.md พร้อมเก็บpreviouseditions/revisionbindings/oldresultsทั้งหมด หากcandidateไม่ผ่านให้คงreference10และรายงาน ไม่ขยายtrainingseeds/foldsโดยอัตโนมัติ
