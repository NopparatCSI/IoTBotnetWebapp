# RF11 เลือก benign FIT ให้ครอบคลุมพฤติกรรม — รุ่น37

วันที่28ตุลาคม2026 ผู้ใช้อนุญาตให้ปรับวิธีเลือกbenignFIT โดยคงattacksource2เดิม ทดลองใหม่3RF11แยกจากรุ่น36 ไม่เปลี่ยนdatasetต้นฉบับ ไม่ใช้Ennio226FPหรือEVAL/CALมาป้อนselector

## นโยบายที่ตรึงก่อนเลือกแถวและฝึก

ใช้benign V23FITของแต่ละsourceเท่านั้น แยกbasis/rankingต่อsourceไม่ผสมกัน คงโควตาต่อsource1299/1300ตรงbenignslotsรุ่น36และรวม5198ต่อfold ใช้4sourceเดิมที่ไม่รวมheld แต่ละrankingอาจreuseข้ามfoldเฉพาะเมื่อเครื่องนั้นเป็นsource ไม่ใช้rankingของheldในการฝึกfoldของตน

ใช้85activefeaturesเดิมทั้งหมด แปลงแต่ละfeatureเป็นempiricalmidrank percentileจากfullbenignFITของsourceนั้น โดยนับความถี่แถวFITในการสร้างbasis ไม่ใช้คะแนนโมเดล/labelsโจมตี/ข้อมูลCAL/EVAL หรือเฉพาะHHjitที่เห็นจากFP

เลือกหนึ่งตัวแทนต่อmasked85inputgroup เป็นrawrowต่ำสุดในFITของsource เรียงgroupIDก่อน แล้วทำdeterministicfarthest-first: จุดแรกใกล้vector0.5ที่สุด จากนั้นเลือกจุดที่มีระยะEuclideanต่ำสุดถึงชุดที่เลือกอยู่ไกลที่สุดต่อเนื่องจนถึงโควตา tiesเลือกgroupIDต่ำสุด ไม่มีสุ่มseedใหม่ ใช้prefixเดียวกันสำหรับ1299/1300 ไม่มีfallbackถ้าuniquegroupsไม่พอโควตา

นำแถวที่เลือกวางลงbenignslotsของsourceเดิมตามลำดับranking คงmetadataของattackทุกแถว/ทุกslot จำนวนแต่ละ11classและcanonicaltargetvector/RF300/depth20/sqrt/leaf1/seed44/balanced_subsample/bootstrap/Mask30รับ115ใช้85เดิม ไม่มีextraweights Percentileใช้เลือกแถวเท่านั้น ไม่เพิ่มscaler/เปลี่ยนinputที่RFได้รับ

นโยบายนี้เน้นพื้นที่ที่representedpatternsห่างกัน จึงอาจเพิ่มความสำคัญของbenignหายาก ลดความถี่patternปกติที่ซ้ำ และfeaturesที่สัมพันธ์กันอาจมีอิทธิพลหลายมิติ ไม่รับประกันว่าดีขึ้นจากcoverageอย่างเดียว รายงานFITpatterncount/max/q95/meannearestcoverageก่อน–หลังโดยไม่เลือกนโยบายใหม่จากผล และไม่เปลี่ยนselectorเมื่อเห็นผลEVAL

## การตรึงและขอบเขต

Originaltrain5เดิม กันEcobee/Ennio/SimpleHomeทีละเครื่อง Danmini/Samsungเป็นdevelopmentsource ไม่อ้างconfirmationอิสระ ไม่เปิด4outervalidation/test ใช้V23globalrolesเดิม

ตรึงsourceFITrankings5ชุดและselectedsamples3ชุดก่อนโหลดCAL/EVALfeaturesเพื่อตรวจรับ แล้วตรึง11inputsก่อนfit ตรวจrawfeatureSHA/fingerprints/role/sourceexclusion/quotasและattackslotsคงเดิม ไม่มีFIT–CAL–EVALgroupoverlap ฝึกใหม่3โมเดล/15scoresและreuse45scoresของA/Cรุ่น34กับBรุ่น36ที่ตรวจรับแล้ว Freezeทุกscoreก่อน3CAL4cuts60blockconstraints และfreezecutsก่อนmetrics CALชุดเดิม4source/5blocks/source/min1000/งบfloor1%/maxblock/nextafter/>= ไม่ใช้EVALตั้งcut

## การเทียบและเกณฑ์ก่อนดูผล

- Primary: candidate37เทียบBรุ่น36/CAL4 เพื่อวัดผลเปลี่ยนbenignsampling
- Anchor: candidate37เทียบA/source2รุ่น34/CAL4 เพื่อไม่ผ่านเพราะเลือกตัวควบคุมใหม่ที่อ่อนกว่า
- Practical: candidate37เทียบRF11รุ่น30/CAL2เดิม
- C/source4เต็มรุ่น34เป็นcontext ไม่ใช้แทนตัวควบคุม **ต้องผ่านทั้ง3การเทียบ**

ทุกการเทียบใช้guardsเดิม FPR≤1.2%ทุกdevice/≤2%ทุกblock; perclassRecallลดได้floor(1%×support)แถว; classbalanced-devicebalancedmacroattackRecallลด≤0.1pp; presentclassclosedF1ลด≤1pp; meanFPRลดจริง; ≥2เครื่องมีsupport≥20ของGafgytTCP/UDP/MiraiScan/UDPplain RF11แต่ละตัวใช้classheadของตนเอง pairedglobalgroupbootstrap2000seedเดิมสำหรับ3การเทียบ รวมrow/patternweighted/class/normalblocks ไม่ผ่อนguardsย้อนหลัง

Auditrebuildsourcegeometry/ranking/greedystepsและFITcoveragedistances แยกsource ตรวจ11inputs/attackslots/quotas/6pairedmodelidentities/1800roots/fullnewpredictions15+45reusedSHA/3cut60constraints/orderstats/confusion/F1/3guardsets/3bootstrap2000 และติดตาม239กรณีรุ่น35เป็นsecondaryเท่านั้น ไม่มีauto-promote หากผ่านทั้ง3จึงหลายseeds/folds หากไม่ผ่านคงreferenceเดิม ผลเป็นposthocdevelopment ไม่ใช่productionqualification
