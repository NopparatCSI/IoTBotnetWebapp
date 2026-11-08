# Binary detector กับ RF11 — รุ่น30

28ตุลาคม2026 ทดลองตามข้อเสนอหลังsigned marginรุ่น29 ไม่แก้dataset/AE/currentreference และไม่promoteอัตโนมัติ ผลพัฒนานี้อาศัยglobalrolesรุ่น23ที่ทราบหลายผลแล้ว ไม่ใช่independentfinaltest

## แบบและข้อมูลที่ตรึง

- Primary binaryRF vs controlRF11 attack_sum ใช้RF300trees/maxdepth20/sqrt/leaf1/seed44/bootstrap/balanced_subsampleเดิม pipelineMaskMIH30/active85และแถวV24coverageที่selectedไว้แล้ว กรองเฉพาะsourceของfold ไม่มีresampling/extraweights
- Binarylabels=(canonicalclass>0);เก็บcanonical11labelsในmetadataเพื่อวัดRecallทุกclass Classweightbalanced_subsampleคำนวณตาม2labelsเทียบ11labels จึงเปลี่ยนทั้งtaskและน้ำหนักrelativeclass ไม่อ้างผลต่างเกิดจากlossอย่างเดียว
- Inner3folds: กันEcobee,Ennio,SimpleHome1003ทีละเครื่อง ฝึกRF11และbinaryจากอีก2เครื่องเหมือนกันทั้งหมด ใช้CALของ2sourceเท่านั้นตั้งcut ใช้V23EVALของinnerheldจากoriginaloutertrainประเมิน ไม่ใช้Danmini/Samsungเลือกcandidate
- หากRF11trainingขาดคลาสให้รายงานตรง ๆ เติมprobability0ในcanonical11 ห้ามใช้modelที่เคยเห็นinnerheldFITเป็นcontrol RF11ชื่อคลาสจากcontrolเดียวกันใช้ประกอบbinaryalerts ไม่ให้binaryสร้างชื่อชนิดเอง
- Freeze4samples(3inner+conditionalfull3source)และ10cohorts(CAL/EVALของoriginaltrain5)ก่อนfirstfit เฉพาะmetadata/featureidentityของconfirmationเตรียมล่วงหน้า ไม่predict/evaluateconfirmationก่อนinnerdecision

## การตั้งcutและการผ่าน

- คะแนนRF11=1−Pbenign;binary=Pattack ช่วง[0,1] ไม่มีposthocmargin/epsilon
- Innerแต่ละfold/armใช้max10sourceCALblockcut(2×5) งบfloor(.01*n+1e−12),min1000/block,nextafter(orderstat,+inf),alert>=cut Freezeทั้ง6models/18scorebundlesก่อนcut แล้วfreeze6cutoffsก่อนEVALmetrics
- เปรียบเทียบทุกclass/device,row/pattern,normalblocks,oldTPremoved/recoveredFN,FPremoved/newFP,closed/gatedRF11typeF1 คงเกณฑ์deviceFPR<=1.2%,blockFPR<=2%,perclassintegerrecallloss<=1pp,balancedmacrorecallloss<=0.1pp,closedpresentF1loss<=1pp ต้องผ่านทุกguardและmeanFPRลด
- ต้องมีsupport>=20ในอย่างน้อย2innerdevicesสำหรับTCP/UDP/Mirai_scan/UDPplain หากขาดให้ถือยังไม่ผ่านขยายconfirmation ไม่ผ่อนsupportย้อนหลัง
- Pairedglobalgroupbootstrap2000ครั้งseed[44,24,2400,class] ตามเดิมconditionalบนfixedmodels/cuts/split แยกrow/pattern ไม่ถือว่าเป็นmulti-seed uncertainty

## Conditional confirmation

ถ้าinnerผ่านทั้งหมดเท่านั้น จึงฝึกbinaryเพิ่ม1โมเดลจากfull3source257797แถวเดิม เทียบretainedRF11V24บนDanmini/Samsungเดิม ใช้CAL4อุปกรณ์อื่น/20blocksตามV25 ตรึงmodel/7scores(CAL5/EVAL2)และ4cutsก่อนmetrics ต้องreproducecontrolV25ทุกค่า ถ้าinnerไม่ผ่านงดfit/predictconfirmationและคงฐานเดิม แม้ผ่านconfirmationก็ยังต้องหลายfitsets/seedsก่อนสรุปเสถียร

## ตรวจรับ

ทดสอบbinarylabelmapping/probabilityclassorder/absentRF11padding/CALrole/held/minimum/ties/guardsemanticsก่อนprepare ตรวจrawinput85hash/globalroles/sources/selectedslots/modeltreeweightedroots300×6/maskinvariance/roundtrip/fullscorepredictionreproduction/thresholdorderstats/confusion/perclass/metrics/CI/models-parent-cache-CSVhashesก่อนสรุป การฝึกและคะแนนใหม่เก็บแยก ไม่เขียนทับหลักฐานเดิม
