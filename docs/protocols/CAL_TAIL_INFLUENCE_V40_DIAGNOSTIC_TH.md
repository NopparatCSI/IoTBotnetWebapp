# กติกาวินิจฉัยหาง CAL และเตรียม candidate — รุ่น40 ขั้นA

วันที่28ตุลาคม2026 · ตรึงก่อนคำนวณdiagnosticใหม่ · ขั้นAใช้ผล39เดิม; ขั้นBเป็นprotocolcandidateที่ยังไม่รัน

## ขอบเขต

ใช้24cachedsource-benignCALscoresรุ่น36/37, 15,000drawsเดิมและ600,000blockrecordsรุ่น39, baseline120blockorderstatsรุ่น38 และmetadata/rolesที่ตรึงเดิม ไม่สร้างdraw/seed/cut/score/โมเดลใหม่ ไม่อ่านheldEVALหรือouter4 ไม่เปลี่ยนdataset/reference10/โมเดล37/selectorหรือofficialcuts

ผลเป็นการวินิจฉัยdevelopmentจากCALต้นทาง ไม่ใช่causalproofหรือการตรวจcandidateบนEVAL ห้ามใช้ปัญหาsupportเป็นเหตุลดขั้นต่ำ1,000/normalize/resampleใหม่/ทิ้งblock

## คำถามและการคำนวณที่ตรึง

1. **Support:** ตรวจครบทุกattemptว่ารอบinvalidเกิดจากsource/blockใด นับหลายblockที่ขาดพร้อมกันและคงตัวหาร5,000 แยกvalidblock/allattempts, validblockในfullfoldvalid และvalidblockในfullfoldinvalid ใช้cutที่เก็บไว้เท่านั้น ไม่สร้างfullfoldcutจากblocksที่เหลือ เปรียบช่วงที่มีอยู่แบบdescriptiveเพื่อเปิดเผยผลของการคัดsupport
2. **หางคะแนน:** ทุก120model/fold/block ใช้boundary/cutของblockเดิมและofficialfoldcutเดิม นับแถว/uniquegroupsในtail(score>=boundary), alerts(score>=blockcut), จำนวนgroupsที่scoreเท่าboundary, สัดส่วนgroupใหญ่สุดและG_effของtail รายงานทุกblock ไม่เลือกเฉพาะcaseเด่น
3. **ความเปราะที่จุดตัดเดิม:** ที่cutเดิมเท่านั้น ให้เพิ่มcopyหนึ่งชุดของglobalinputgroupgทั้งหมดพร้อมกันข้ามsource/blocks เทียบงบfloor1%ของN+n_g นับว่าเงื่อนไขใดจะเสีย แต่ไม่หาcutใหม่ ไม่เปลี่ยนข้อมูลจริง นับครบทุกgในblock; รายงานtop5ตามexcessrows, groupmass, scoreแล้วgroupIDตามลำดับที่ตรึง การเพิ่มcopyเป็นlocalstressไม่ใช่ข้อมูลอิสระหรือboundของbootstrapทั้งหมด
4. **ติดตามหางในdrawsเดิม:** T_rคือweightedFPที่blockcutเดิม; T_0คือFPเดิม; b_r=floor(.01*N_r+1e-12) ใช้integerarithmetic ตรวจidentity `cut_r>cut_0 iff T_r>b_r` เฉพาะblockvalid และ `margin_r-margin_0=(T_r-T_0)-(b_r-b_0)` แยกตัวนับหางกับงบจากจำนวนแถว เป็นการแยกเชิงคำนวณ ไม่ใช่causality ไม่คำนวณcutรอบใหม่
5. **Binding switching:** บนfullfoldvalidเท่านั้น แบ่งตามexactbinding-setเดิมครบทุกtie ตรวจpopulationvarianceidentity `Var(cut)=Var(E[cut|binding_set])+E[Var(cut|binding_set)]` รายงานbetween/withinและจำนวนexactsets/ความถี่ ไม่ถือว่าbetweenคือผลเชิงสาเหตุของswitching และไม่poolfoldsเป็นCIเดียว

ทุกการกระจายใช้q2.5/q25/q50/q75/q97.5แบบlinearสำหรับสรุปเท่านั้น กรณีน้อยกว่า2ค่าให้quantiles=null ข้อมูลinvalidคงnullcutตามเดิม ไม่interpolateเพื่อสร้างcutใหม่ ทุกrateระบุตัวหาร

## ตรวจรับและการเก็บผล

แยก `src/diagnostics/cal_tail_protocol_v40/`, tests และ `results/cal_tail_protocol_v40/` ใหม่ ตรวจunitcasesด้วยข้อมูลจำลองสำหรับweightedtail/oneextracopy/budgetties/variancepartition/supportnull และตรวจอิสระจากrawrows/drawcountsของจริง ทวนSHAและจำนวนattempts/blocksกับ39 ตรวจไม่มีRNG/fit/predict/derivedcut calls

ตรึงsource/tests/protocol/inputmanifestก่อนคำนวณ ไม่แก้ผล39/oldmanifests เก็บฉบับเอกสารก่อนpublishและสร้างbindingsสายใหม่ อัปเดตHistorychatและSUMMARY_SIMPLE_TH.mdรุ่น40 โดยแยกขั้นAที่ทำแล้วจากขั้นBที่ยังไม่รัน

ขั้นBต้องเลือกcandidateเพียงหนึ่งวิธีตามหลักฐานต้นทางและตรึงนโยบายก่อนคำนวณcandidatecut ห้ามใช้median/upperbootstrapendpointหรือcut36floorโดยอัตโนมัติ ต้องคงprimary36/anchorA-source2CAL4/practical30CAL2 และFPR/Recall/F1/supportguardsเดิมทั้งหมด ผลขั้นAไม่อนุญาตให้รันcandidateหรือเปิดEVALเอง
