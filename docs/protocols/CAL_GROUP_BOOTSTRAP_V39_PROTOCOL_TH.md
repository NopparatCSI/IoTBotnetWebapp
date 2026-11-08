# Protocol ตรวจความไม่แน่นอนของจุดตัดจาก CAL — แผนรุ่น39

วันที่ 28 ตุลาคม 2026 · **เตรียม protocol เท่านั้น ยังไม่รัน bootstrap และไม่มีผลรุ่น39**

## 1. สถานะและคำถาม

รุ่นฝึกล่าสุดคือ37 งานวินิจฉัยที่เสร็จล่าสุดคือ38 ส่วน reference ยังคงเป็น RF11 mask MI_dir/H, sqrt รุ่น10 รุ่น37ไม่ผ่าน primary/anchor/practical ครบ จึงไม่ promote และยังไม่รับรองใช้งานจริง รุ่น24ยังเป็น coverage ตัวทดลอง เลข39ในเอกสารนี้จองไว้สำหรับงานวินิจฉัยที่วางแผน ไม่ใช่โมเดลใหม่

อ่าน [handoff](../status/HANDOFF_AFTER_V38_2026-10-28_TH.md), [สถานะ](../status/LATEST_STATUS_TH.md), [สรุปรุ่น38](../../results/cal_transfer_v38/SUMMARY_SIMPLE_TH.md), [รายงานรุ่น38](../../results/cal_transfer_v38/DIAGNOSTIC_REPORT_TH.md), [ข้อเสนอถัดไป](../../results/cal_transfer_v38/NEXT_STEP_TH.md) และ [History](../history/MODEL_DEVELOPMENT_HISTORY_TH.md) แล้ว

รุ่น38ตรวจพบว่ากฎ CAL ถูกต้อง แต่ความถี่หางคะแนนปกติบน held ต่างจาก source CAL: รุ่น37 FPR held Ecobee/Ennio/SimpleHome เท่ากับ0.753%/1.741%/2.579% และ worst block1.317%/2.663%/5.535% สองเครื่องหลังยังเกินเกณฑ์1.2%/2% แม้ทุก CAL block ผ่าน1% ไม่มี held benign score สูงกว่า CAL maximum จึงดูแค่ range ไม่พอ

ผล EVAL เดิม 36@cut36=337FP/20FN → 37@cut36=292FP/18FN → 37@cut37=513FP/12FN เป็นบริบทวินิจฉัยที่ทราบแล้ว ไม่ใช้เลือก cut/seed/วิธีสุ่ม รุ่น37ที่ cut36 ยังไม่ผ่าน guards จึงไม่เสนอ old-cut floor ซ้ำเป็น candidate ใหม่

คำถามรอบนี้คือ **เมื่อเปลี่ยนองค์ประกอบกลุ่ม input ใน source CAL แต่คงคะแนนโมเดลและกฎ CAL เดิม จุดตัดและตัวกำหนดจุดตัดเปลี่ยนเพียงใด** เปรียบเทียบความเสถียรรุ่น36กับ37แบบจับคู่ โดยไม่ตั้งเป้าว่าการ bootstrap จะลด FP

## 2. สิ่งที่คงเดิมและขอบเขตเข้าถึง

- ใช้ cached source-benign CAL scores รุ่น36 arm `hybrid` และรุ่น37 arm `coverage` เท่านั้น: 2รุ่น ×3folds ×4source = **24 bundles** ไม่ทำนายใหม่
- `inner_00` กัน Ecobee, `inner_01` กัน Ennio, `inner_02` กัน SimpleHome1003; source สี่เครื่องต่อ fold ยึด `diagnostic_lock.json` รุ่น38ทุกชื่อ ไม่เพิ่ม folds/devices
- คง global `group_id` และ FIT/CAL/EVAL roles รุ่น23 นิยามจาก85 active features เดิม รับ115คอลัมน์และ mask MI_dir/H30คอลัมน์ HH_jitยังใช้ ไม่สร้าง group/hash/rounding ใหม่
- คง FIT selector รุ่น36/37 แต่ละตัว, benign5198/โควตาsource1299–1300, attack slots, RF300/depth20/sqrt/leaf1/seed44/bootstrap/balanced_subsample, class head และสูตร score ที่เก็บแล้ว ไม่ deserialize/fit RF หรือ AE
- ทุก source มี CAL blocks0–4 ตาม raw-row rank partition เดิม ไม่แบ่งใหม่หลังสุ่ม และไม่อ้างว่าเป็น sessions/time windows อิสระ
- runner ในอนาคตต้องมี allowlist เฉพาะ24 CAL score bundles, CAL cohort metadata, group-role metadata และไฟล์กฎ/หลักฐานที่ระบุ ห้ามโหลด EVAL score/features/labels หรือ outer4 validation/test เข้าทางคำนวณนี้ แม้ข้อมูลบางไฟล์ถูก hash ในการตรวจรับผลรุ่น38เดิม
- ไม่เปลี่ยน dataset, reference, โมเดล, official cutoffs, sampling หรือผลตัดสินเดิม ไม่เปลี่ยน CAL เป็น EVAL หรือเอา held EVAL ย้อนเป็น CAL

รูปแบบคะแนนต้นทาง: `results/rf_benign_diversity_v36/scores/<fold>/hybrid/<source>/CAL/scores.npz` และ `results/rf_benign_coverage_v37/scores/<fold>/coverage/<source>/CAL/scores.npz` ตรวจรายการจริงและ SHA ใน [input inventory ขั้นเตรียม](../../results/cal_group_bootstrap_v39/preparation/input_inventory.json)

## 3. หน่วยสุ่มและการจับคู่ — ตรึงก่อนรัน

ใช้ **nonparametric global-input-group multinomial bootstrap ภายในแต่ละ fold** รวมกลุ่มจาก source CAL สี่เครื่องก่อนสุ่ม ไม่สุ่มแยกต่อแถว/source/block:

1. สร้าง `U_f = sorted(unique(group_id))` จาก CAL ของสี่ source ของ foldนั้นเท่านั้น ให้ `G_f = len(U_f)` ไม่รวมกลุ่มของ held หรือ FIT/EVAL และไม่แบ่งตาม score/class-tail
2. ใน replicate `r` สุ่มกลุ่มจำนวน `G_f` ครั้งแบบใส่คืน ความน่าจะเป็นเท่ากัน1/G_f ได้ integer multiplicities `m[f,r,g] ~ Multinomial(G_f; 1/G_f, ..., 1/G_f)` ผลรวม multiplicities ต้องเท่ากับ G_f
3. ทุกแถวต้นฉบับของกลุ่มgใน source/blockใด ได้ multiplicityเดียวกัน `m[f,r,g]` รวมแถวซ้ำเดิมทั้งหมด หากกลุ่มมี12แถวในblockAและ3แถวในblockB แล้วถูกสุ่ม2ครั้ง จะเป็น24และ6แถวตามลำดับ ไม่ยุบเหลือหนึ่งแถวต่อกลุ่ม
4. ใช้ multiplicities ชุดเดียวกันสำหรับคะแนน36/37 ใน fold/replicateเดียวกัน ไม่สุ่มใหม่ต่อรุ่น กฎนี้รักษาการซ้ำข้ามsource/blocksและทำให้ความต่างของ cut เปรียบเทียบแบบจับคู่ได้
5. Foldsใช้ universe และ streamแยกกัน เพราะ source eligibility ต่างกัน คำว่าglobalหมายถึงgroup IDจากฐาน85featuresและการสุ่มร่วมทุกsource/blockที่เข้าเกณฑ์ของfoldนั้น **ไม่รวม CAL ของheldเข้ามาสร้างuniverse** ไม่รวมผลสามfoldเป็น CI เดียวและไม่ถือfoldsเป็นการทดลองอิสระ เพราะข้อมูล/โมเดลมีส่วนร่วมกัน

นี่เป็นความไม่แน่นอนเมื่อสุ่มองค์ประกอบกลุ่มใน empirical CAL โดยให้กลุ่มแต่ละแบบมีโอกาสสุ่มเท่ากันและคงจำนวนแถวภายในกลุ่ม ไม่ใช่การทำให้แต่ละ pattern มีน้ำหนักหนึ่งในการตั้ง cut และไม่ใช่การเปลี่ยนน้ำหนักฝึก/selector ความเป็นอิสระระหว่างกลุ่มยังเป็นสมมติฐาน ไม่ได้พิสูจน์จากการที่inputต่างกัน

## 4. จำนวนรอบ RNG และการตรึง draws

| รายการ | ค่าตรึง |
|---|---|
| จำนวนรอบ | 5,000 attempts ต่อ fold; รวม15,000 paired attempts |
| ลำดับ fold | inner_00=0, inner_01=1, inner_02=2 |
| ลำดับกลุ่ม | group_id จำนวนเต็มเรียงขึ้นในแต่ละfold |
| RNG ต่อ replicate | `Generator(PCG64(SeedSequence([44, 39, 20261028, fold_index, replicate_index])))` |
| replicate_index | 0–4999 ไม่มีการข้าม/เปลี่ยนseed |
| คำสั่งสุ่ม | `rng.multinomial(G_f, np.full(G_f, 1.0/G_f, dtype=np.float64))` หนึ่งครั้งต่อ replicate |
| Runtime ขั้นเตรียม | Python3.11.15 / NumPy1.26.4; implementationต้องlockรุ่นจริงก่อนสุ่ม |
| การเก็บ draws | chunks100replicatesต่อfold; group IDs int64 และ multiplicities uint32; SHAทุกchunk |

ก่อนคำนวณ derived cut ใด ต้องเก็บ group-universe, drawsทั้ง5,000ของทุกfold และ draw-manifestพร้อม protocol/config/source/runtime SHA ให้ครบแล้วตรึง manifest ห้ามลองseed/จำนวนรอบหลายแบบแล้วเลือกผลที่ชอบ การ resume อ่าน draws ที่ตรึงและตรวจSHAก่อน ไม่สุ่มทดแทน หาก runtimeเปลี่ยนหรือข้อมูลไม่ตรงให้หยุดและแยก revision ก่อนรัน

## 5. Support และรอบที่ใช้ไม่ได้

ให้ `n*[source,block] = sum_i m[group_i]` นับทุกแถวของblockเดิมด้วย integer multiplicity ขนาดแต่ละblock/sourceเปลี่ยนได้ตามการสุ่มกลุ่ม ไม่ normalize กลับให้เท่าจำนวนเดิม ไม่สุ่มsourceใหม่ และไม่ stratify แยกblock

- block valid เมื่อ `n* >= 1000` ตามขั้นต่ำเดิม ทุก score ต้อง finite และอยู่ใน[0,1] หาก inputเสียเป็น fatal error ไม่ใช่การตัดreplicateทิ้ง
- fold replicate valid สำหรับจุดตัดรวม **ต่อเมื่อครบทั้ง20blocks valid** ทั้งสองรุ่นใช้ metadata/drawsเดียวกันจึงต้องมี support-valid maskตรงกัน หากไม่ตรงถือว่าimplementationผิด
- blockใดไม่พอ ให้เก็บ rows/unique groups/reason ของblockนั้น และให้ fold cut/paired delta/bindings ของreplicateนั้นเป็น `null` ไม่ใช้maxจากblocksที่เหลือ ไม่เติมแถว ไม่ลดขั้นต่ำ ไม่สุ่มเพิ่มให้ครบ5,000valid
- คงทุก5,000attemptsในรายงาน แม้validเป็นศูนย์ รายงานinvalidrateของแต่ละblock และจำนวนรอบที่ล้มเพราะหลายblockพร้อมกัน
- รายงานทั้ง weighted rows, จำนวน original rows ที่มีน้ำหนัก>0, unique groupsที่ถูกเลือก, max group row share และ concentration `G_eff=(sum_g a_g)^2/sum_g(a_g^2)` โดย `a_g=m_g × original_rows_in_block_g` ค่านี้เป็นdescriptive concentration ไม่ใช่จำนวนเหตุการณ์อิสระที่รับรอง

การที่จำนวนแถวหลังทำซ้ำผ่าน1,000ไม่ได้สร้าง observationsอิสระเพิ่ม หากweighted rowsผ่านแต่เหลือกลุ่มน้อยต้องเปิดเผย ไม่เพิ่มเกณฑ์ขั้นต่ำuniquegroupsหลังดูผล

## 6. คำนวณ cut ด้วยกฎ CAL เดิมทุกบิต

สำหรับทุกvalidblockและแต่ละรุ่น ใช้คะแนนcachedเดิมกับ integer row multiplicities แทนการmaterializeแถวซ้ำ:

1. จำนวนแถว `n=n*`, งบ `b=int(np.floor(0.01*n + 1e-12))` ให้ตรง implementationรุ่น38 ซึ่งใช้กฎงบfloor1%เดิม `1e-12` ตรงนี้เป็นสูตรจำนวนงบที่มีอยู่แล้ว ไม่ใช่ tolerance สำหรับ alert/binding
2. เรียงscorefloat64ขึ้น รวมinteger weightsของscoreที่เท่ากันได้ เลือกboundaryที่ expanded order statistic ตำแหน่ง `n-b-1` แบบ0-based หรือscoreแรกที่cumulativeweightมากกว่าตำแหน่งนั้น ข้ามweightsศูนย์
3. `block_cut = float(np.nextafter(boundary, np.inf))`; alertเมื่อ `score >= block_cut` ตรวจinteger weightedFPไม่เกินb ไม่interpolatequantileเพื่อหาจุดตัด ไม่ใช้epsilonใหม่ ไม่ปัดทศนิยม/clipค่าสูงสุด แม้nextafter(1,+inf)>1
4. เมื่อครบ20blocksvalid ใช้ `fold_cut=max(block_cuts)` ทุกblockต้องอยู่ภายใต้งบเดิม ค่าที่ได้ทุกreplicateเป็น **diagnostic bootstrap cut** เท่านั้น ไม่บันทึกทับofficial cutหรือรับเป็นpolicyใช้งาน
5. ก่อนสุ่มให้ทดสอบbaseline multiplicityทุกกลุ่ม=1 ต้องreproduce6officialcutsและbindingconstraintsตรงทุกบิต รวม120blockorderstats ตามรุ่น38 ข้อทดสอบนี้ไม่ใช่หนึ่งใน5,000attempts

## 7. สิ่งที่จะรายงาน และตัวหาร

รายงานแยกแต่ละรุ่น/fold ไม่เลือกเฉพาะfoldหรือblockที่ดูดี:

- จุดตัดเดิม, distributionของvalidfoldcuts, min/max, q2.5/q25/q50/q75/q97.5, ช่วงq97.5−q2.5, จำนวนcutที่ต่างกันจริง และสัดส่วนcutต่ำกว่า/เท่ากับ/สูงกว่าจุดตัดเดิม ใช้ exact float comparisons
- percentile95% = [q2.5,q97.5] ของ **valid attemptsเท่านั้น** ด้วย `np.quantile(..., method='linear')` สำหรับสรุปdistribution ไม่ใช่สูตรหาcut ระบุชัดว่าเป็นช่วงbootstrapแบบมีเงื่อนไขต่อsupportและempiricalCAL ไม่ใช่ขอบเขตFPRหรือหลักประกันcoverage95%บนเครื่องใหม่
- เปิดเผย `valid/5000` ทั้งจำนวนและอัตราคู่กับทุกช่วงเสมอ ถ้าvalid<4,000 (80%) ให้ติดธง `support_unstable` และแสดงquantilesเป็นdescriptive conditionalเท่านั้น ไม่สรุปว่าจุดตัดเสถียรจากช่วงแคบ ค่า80%เป็นเกณฑ์ธงรายงานที่ตั้งล่วงหน้า ไม่ใช่modelguard หากvalid<2ไม่คำนวณquantiles ใช้null; ถ้า0ระบุไม่มีdistributionที่ประเมินได้
- paired `delta_r=cut37_r-cut36_r` บนsupport-valid attemptsเดียวกัน รายงานquantiles/ช่วงและสัดส่วนdelta<0/=0/>0 เป็นความต่างเชิงวินิจฉัย ไม่ใช่เกณฑ์เลือกโมเดล ไม่ลบปลายช่วง36/37มาสร้างpaired interval
- รายblock: valid/invalid counts, rows/group/concentration summaries, block-cutquantilesบนvalidblock attempts ระบุว่าตัวหารต่างจากfull-foldvalidและไม่นำบางblockไปสร้างcutรวมเมื่อfoldinvalid
- Bindingคือทุก(source,block)ที่ `block_cut==fold_cut` แบบexactfloat ไม่มีtoleranceหรือเลือกผู้ชนะตัวเดียวเมื่อtie รายงานtie-countdistribution, any-binding frequencyและfractional frequencyที่แบ่ง1/kให้kblocksที่tie ตัวหารคือvalidfoldattempts; invalidไม่มีผู้ชนะและแสดงแยก
- รายsource: any-bindingเมื่อมีblockใดของsourceนั้นbind; fractional creditเป็นผลรวมblockcreditsของsourceนั้น any-bindingรวมอาจเกิน100% แต่fractionalรวมทุกsource/blocksต้องเป็น100%เมื่อมีvalidattempts ไม่เอาชื่อเครื่องเรียงเป็นtie-breakแล้วอ้างความถี่
- ตรวจMonteCarlo sensitivityด้วยครึ่งแรกreplicates0–2499และครึ่งหลัง2500–4999ที่กำหนดไว้แล้ว รายงานvalidcountและq2.5/q50/q97.5/ความต่างของquantilesของสองครึ่งโดยกฎnullเดียวกัน ไม่ใช้เลือกครึ่งหนึ่งและไม่เพิ่มรอบอัตโนมัติ ไม่อ้างว่าเป็นการแก้device shift
- ไม่รายงานFP/FN/Recall/F1ใหม่จากheldEVAL และไม่ประเมินderivedcutsกับheld แม้เพื่อคัดเลือกmedian/upper endpoint/winningblock/bootstrapquantile ไม่มีการใช้ช่วงนี้เป็นcutใหม่ในรอบนี้

ตารางข้อมูลดิบต้องเก็บreplicate IDsรวมinvalid, support reasons, exactcuts/boundariesและbindingsที่ตรวจย้อนกลับได้ JSONใช้nullแทนNaN และเก็บfloat64ต้นฉบับควบคู่ตารางอ่านง่าย

## 8. ใช้ source/block stress ที่มีอยู่ พร้อมข้อจำกัด

อ้าง [leave-CAL-sourceเดิม](../../results/cal_transfer_v38/CAL_leave_source_sensitivity.json) 24กรณี และ [leave-blockเดิม](../../results/cal_transfer_v38/CAL_leave_block_sensitivity.json) 120กรณีพร้อมSHA ไม่รันซ้ำแล้วนับเป็นการค้นพบใหม่ รุ่น36มี0/12sourcecasesเกินเกณฑ์ รุ่น37มี1/12 โดยfoldกันEcobee/กันSimpleHomeจากCALเป็นกรณีที่พบ

sourceที่กันออกจากCALยังอยู่ในFITของโมเดล เป็นstressของcalibrationบนแหล่งที่โมเดลเคยเห็น ไม่ใช่unseen-model-device validation และcasesสัมพันธ์กัน การผ่านstressไม่รับประกันheldจริง การbootstrapนี้ตรึงsourceทั้งสี่ไว้จึงไม่ประมาณความไม่แน่นอนของการสุ่มอุปกรณ์ใหม่/trainingseed/เวลา/sessionหรือextractor

ถ้าช่วงcutแคบแต่heldที่เคยตรวจต่างมาก ยังมีdevice shift; ถ้ากว้างแสดงsensitivityภายใต้หน่วยสุ่มนี้ แต่ไม่พิสูจน์สาเหตุและไม่รับประกันว่าปรับCALแล้วจะดีขึ้น สถิติmaxของdiscreteblockcutsและtiesอาจให้distributionไม่เรียบ จึงไม่อ้างnominal95%coverageโดยไม่มีการตรวจแยก ผลทั้งหมดเป็นdevelopment/posthocเนื่องจากโครงการเห็นEVALหลายรอบแล้ว

## 9. เกณฑ์ตรวจรับimplementationก่อนรันจริง

ขั้นนี้ยังไม่สร้างrunnerหรือรันtestsใหม่ รายการต่อไปเป็นข้อกำหนดก่อนทำงานคำนวณในอนาคต:

1. Lockprotocol/config/source/tests/runtime/inputSHAและdrawmanifestก่อนหาderivedcuts ตรวจallowlist, roleCAL=1/benignclass0, sourceexclusion, ครบblocks0–4, groupIDs และ metadata36/37ตรงกันทุกแถว ตรวจscorefinite/[0,1]และscoreของกลุ่มเดียวกันคงที่ภายในโมเดล/fold
2. Unit testsด้วยข้อมูลจำลอง: groupซ้ำข้ามsource/blockได้รับmultiplicityเดียวกัน; weights0/มากกว่า1; RNGทำซ้ำได้และไม่ขึ้นกับchunk/resume; budgets/ties/nextafter/score=1; support999/1000; foldinvalidถ้าblockเดียวขาด; multiplebinding/fractionalcredits; pairedmask; nullเมื่อ0/1valid; EVAL/heldinputถูกปฏิเสธ; existingoutputถูกปฏิเสธ
3. เทียบweightedorderstatกับการขยายแถวจริงในตัวอย่างเล็ก และindependentauditด้วยdescendingweightedrank; baselineallonesเทียบ120blockstats/6cuts/bindingsเดิม
4. ทุกdrawsum=G_f, nonnegativeintegers, 5,000attemptsต่อfold, supportmaskตรงสองรุ่น; ตรวจทุกvalidblock/foldด้วยweightedFPbudgetและทวนquantiles/delta/bindingdenominatorsอิสระ ตรวจdrawsจากseedและSHA
5. Auditparentbindingsก่อน–หลังและAST/callpathไม่เรียกfit/predict/predict_proba/decision_function ไม่โหลดEVALผ่านhelperรุ่น38ที่วนอ่านheld; deepverificationของparentอาจhashไฟล์เดิมเพื่อintegrityได้แต่ห้ามนำเนื้อหาประเมินมาคำนวณbootstrap
6. ส่งมอบรายงานสรุป/รายงานละเอียด, supporttables, attempts, bindings, draws, locks, audit, source snapshotและmanifestของตนเอง สถานะcompletedต้องมีผลจริงและauditผ่าน หากsupportไม่พอให้รายงานข้อจำกัด ไม่แก้กติกาเพื่อให้ได้ช่วงที่ต้องการ

## 10. การรักษาผลเก่าและลำดับถัดไป

ขั้นเตรียมนี้เพิ่มเฉพาะไฟล์ใหม่ในprotocolนี้และ `results/cal_group_bootstrap_v39/preparation/` ซึ่งเก็บ [แผนอ่านด้วยโปรแกรม](../../results/cal_group_bootstrap_v39/preparation/protocol_plan.json) และ [คู่มือขั้นเตรียม](../../results/cal_group_bootstrap_v39/preparation/README_TH.md) ไม่มีdraws/cuts/โมเดล/ผลbootstrapใหม่ ไม่แก้LATEST_STATUS/History/READMEหรือSHAbindings/manifestรุ่น38เพื่อให้สถานะตรงกับแผนที่ยังไม่รัน

อนาคตเมื่อเริ่มimplementationให้ใช้ `src/diagnostics/cal_group_bootstrap_v39/`, `tests/experiments/cal_group_bootstrap_v39/` และoutputใหม่ `results/cal_group_bootstrap_v39/run_001/` เท่านั้น ตรวจว่าไม่มีอยู่ก่อนและปฏิเสธเขียนทับ ไม่รันprepare/runรุ่น38ใหม่ ไม่แก้source snapshotหรือmanifestของรุ่นเก่า หากเปลี่ยนแผนให้เก็บฉบับนี้และสร้างrevisionพร้อมเหตุผลก่อนสร้างdraws ไม่ย้อนแก้หลังเห็นผล

หลังรายงานuncertaintyจึงออกแบบcalibrationcandidateและตรึงกติกาล่วงหน้าเป็นงานแยก ต้องคงFPRทุกdevice≤1.2%/ทุกbenignblock≤2%; perclassRecallลดได้ไม่เกินfloor(1%×support)แถว; class/device-balancedmacroattackRecallลด≤0.1pp; present-classclosedF1ลด≤1pp; meanFPRลดจริง; targetclasssupport≥20ใน≥2เครื่องสำหรับGafgytTCP/UDPและMiraiScan/UDPplain และผ่านทั้งprimaryเทียบ36, anchorA/source2-CAL4, practicalรุ่น30-CAL2 ห้ามเปลี่ยนcontrolให้ผ่านง่ายขึ้น

ไม่มีpromotionหรือการเลือกcutจากผลเตรียมนี้ หากออกแบบtarget-benignCALในอนาคตต้องเป็นprotocolและข้อมูลอิสระใหม่ แยกผลจากzero-target-CALเดิม
