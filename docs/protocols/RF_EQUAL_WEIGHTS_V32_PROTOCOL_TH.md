# RF11กับbinary น้ำหนักแถวเท่ากัน — รุ่น32

28ตุลาคม2026 ทำตามแผนหลังรุ่น31 ตรึงก่อนฝึกและEVALmetricใหม่ เป็นposthocdevelopmentบนsplitเดิม ไม่ใช่independentfinaltest

## การทดลองที่ตรึง

- 3source-heldoutfoldsเดิมEcobee/Ennio/SimpleHome1003 แต่ละfoldฝึกRF11_fixedและbinary_fixedจาก2sourceด้วยselectedslotsV30เดิม155198/205198แถว ไม่มีresampling/เพิ่มbenign/เปลี่ยน85featuresหรือHH_jit
- weightsfloat64 w_i=N/(11*N_canonical_class_i) จากFITที่ใช้ฝึกของfoldเท่านั้น คำนวณก่อนbinarizeและเก็บvectorhash เป้าหมายRF11คือcanonical11;binaryคือcanonical>0 ทั้งคู่class_weight=None และใช้rf__sample_weightเดียวกันทุกแถว ไม่ให้น้ำหนักจาก413FP/1ACKหรือEVAL/CAL
- RF300trees/depth20/sqrt/leaf1/bootstrap/seed44เดิม ความต่างweightsglobalนี้ต้องแยกจากbalanced_subsampleเดิมที่สมดุลใหม่ต่อbootstrap Weightedbenignmassglobal1/11ทั้งสองarm ไม่ใช่1/2ของbinaryรุ่น30
- ตรึง3samples+weightsและ6sourceCAL/EVALcohortsก่อนfirstfit ตรวจtree random states/bootstrap drawhashตรงกันทั้งคู่ และตรวจweightedrootmassจากweightsจริงของแต่ละbootstrap ไม่บังคับrootmassทุกtreeเท่ากันแบบbalanced_subsample
- ไม่fit/predictDanmini/Samsung/outervalidation/test/confirmation และไม่promote แม้ผลinnerผ่าน การขยายเป็นขั้นถัดไปแยกต่างหาก

## Cutและการเปรียบเทียบ

- ใหม่6models/18scorebundlesตรึงก่อนcut แล้วตรึง6newcutsจาก2sourceCAL/10blocks1%integer/min1000 ใช้nextafter(orderstat,+inf),max10constraints,alert>=cut ก่อนmetricsEVALทั้งหมด
- Primary:binary_fixedเทียบRF11_fixed ใช้ชื่อคลาสจากRF11_fixedทั้งสองdetectors
- Practical:binary_fixedเทียบRF11_balanced_subsampleรุ่น30เดิม ใช้ชื่อคลาสจากRF11รุ่น30เดียวกันทั้งสองdetectors การเลือกbinarydetectorต้องผ่านทั้งprimaryและpractical ไม่เลือกเพราะcontrolใหม่อ่อนลง ไม่อ้างว่าbinaryทำนายชื่อคลาสเอง
- Secondarypointcomparisons RF11_fixedกับRF11รุ่น30 และbinary_fixedกับbinaryรุ่น30 เพื่อเห็นผลของweightpolicy แต่ไม่ใช้เปลี่ยนprimaryย้อนหลัง
- คงเกณฑ์deviceFPR<=1.2%,blockFPR<=2%,perclassintegerrecallloss<=1pp,balancedmacrorecallloss<=0.1pp,closedpresentF1loss<=1pp,meanFPRต้องลด และTCP/UDP/Mirai_scan/UDPplainsupport>=20ในอย่างน้อย2sourceEVALdevices
- pairedglobalgroupbootstrap2000ครั้งเหมือนเดิมสำหรับprimaryและpractical แยกrow/patternseed[44,24,2400,class] conditionalบนmodels/cuts/split ไม่รวมtrainingseedvariability
- รายงานทุกEVALrow/class/device/block/oldTPremoved/recoveredFN/FPremoved/newFP และ413FPเดิม+ACK1เป็นsecondarydiagnosticเท่านั้น ไม่เลือกweights/cutจากกรณีที่ทราบแล้ว

## ตรวจรับ

ทดสอบweightsจากcanonicalcounts/targetmapping/globalmass/missingclass/parameterไม่มีclassweightซ้อน/bootstraprootexpected/bothguardsrequiredก่อนprepare ตรวจslots/rawinputhash/role/sourceexclusion/weightsSHAก่อนและหลังfit/6models1800trees/identical300seedsและbootstrapdrawsต่อfold/maskinvariance/roundtrip/fullscorepredictionreproduction/independentcut/confusion/metrics/CI/parentdataset-model-scorehashesก่อนสรุป ไม่แก้dataset/AE/currentreference
