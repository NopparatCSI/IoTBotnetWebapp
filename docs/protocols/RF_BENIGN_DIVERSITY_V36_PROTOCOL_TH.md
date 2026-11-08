# RF11 เพิ่มเฉพาะ benign source เป็น4เครื่อง — รุ่น36

วันที่28ตุลาคม2026 ผู้ใช้อนุญาตให้ทดลองตามข้อเสนอรุ่น35 ฝึกใหม่3โมเดลแยกจากผลเดิม ไม่มีการเปลี่ยนdatasetต้นฉบับ/AE/รุ่นอ้างอิง ไม่มีการสุ่มแถวตามEnnio226FP

## ตัวแปรที่ควบคุม

A=source2 RF11รุ่น30ที่ใช้CAL4รุ่น34 เป็นprimarycontrol B=คงattackslotsจากsource2ทุกรายการ(ทั้งclasses/devices/file/rawrow/group/block) เปลี่ยนเฉพาะbenignslotsเป็นsource4ที่ตรึงรุ่น33; C=source4เต็มรุ่น34เป็นcontextเชิงบรรยาย ไม่ใช้แทนprimarycontrol Practicalcontrolคือรุ่น30/CAL2เดิม

คง155198/205198/155198แถว/benign5198ต่อfold/จำนวนแต่ละclass/targetvectorทุกslot RF300/depth20/sqrt/leaf1/seed44/bootstrap/balanced_subsample ไม่มีextraweights MaskMI_dir/H30รับ115ใช้85features ใช้เฉพาะV23FITของoriginaltrain5 กันEcobee/Ennio/SimpleHomeทีละเครื่อง Danmini/Samsungเป็นdevelopmentsource ไม่เป็นconfirmationอิสระ ไม่เปิด4outervalidation/test

## การตรึงและการประเมิน

1. ผูกparentmanifest35/34/33/source/tests/runtimeก่อนfit Freeze3hybridsamples/8cohorts ตรวจfeatureSHA/fingerprints/role/sourceexclusion/ทุกattackslotตรงsource2/ทุกbenignslotตรงsource4 จำนวนคลาสและลำดับtargetตรงกัน ไม่มีFIT-CAL-EVALgroupoverlap
2. ฝึกBใหม่3โมเดล ตรวจ300treeseeds/bootstrapdrawsและbalancedrootsคู่กับA พร้อมroundtrip/maskinvariance ทำนายB4CAL+1EVALต่อfoldรวม15newscorebundles ส่วนA/Cใช้30scorebundlesรุ่น34เดิมที่ตรวจpredictionครบแล้วและยืนยันSHAไม่เปลี่ยน Freezeทั้งหมดก่อนcut
3. Bมี3cutsใหม่จากCAL4เดียวกับA/C 20blocksต่อcut minimum1000/maxblock/งบfloor1%/nextafter/>= A/CcutsและpracticalCAL2คงเดิมทุกบิต Freeze3Bcutsก่อนEVALmetrics
4. ประเมิน4วิธี A/CAL4, B/CAL4, C/CAL4, Aรุ่น30/CAL2 แต่ละRF11ใช้closed/candidateheadของตัวเอง ต้องreproduceA/C/รุ่น30metricsตรงรุ่น34ทุกค่า

## เกณฑ์เดิมก่อนดูผล

Bต้องผ่านprimaryกับA/CAL4และpracticalกับรุ่น30/CAL2ทั้งคู่ FPR≤1.2%ทุกdevice/≤2%ทุกblock, perclassrecallลดได้floor(1%×support)แถว, classbalanced-devicebalancedmacroattackrecallloss≤0.1pp, presentclassclosedF1loss≤1pp, meanFPRลดจริง และอย่างน้อย2เครื่องมีsupport≥20ของgafgytTCP/UDP/miraiScan/UDPplain พร้อมpairedglobalgroupbootstrap2000seedเดิม รายงานrow/patternweightedและทุกclass/normalblock ไม่เลือกจากFPรวม

Auditตรวจ11inputs/slotidentities/3newและ3pairedoldmodels/1800roots/fullBpredictions15bundlesและ30reusedscoreSHAกับparentที่ทำนายซ้ำแล้ว ตรวจ3cuts/60constraintsด้วยorderstatisticsอิสระ/confusion/closedF1/classcounts/guardsและrecomputeทั้งสองbootstrap2000 รวมsecondary13lostcases/Ennio226FPเดิมจากcachedscoresเท่านั้น ไม่ใช้เลือกcut/model/seed

หากผ่านทั้งคู่จึงหลายseeds/foldsภายในtrain5ก่อนfinalevaluation ไม่มีauto-promote หากไม่ผ่านคงฐานเดิม ไม่ปรับguards/seed/cutจากEVAL ผลนี้จำกัดเฉพาะนโยบายbenignsubsetที่ตรึง ไม่พิสูจน์benigndiversityทั่วไป และยังเป็นposthocdevelopment
