# ขั้น1: วิธีเลือกโมเดลแบบfit3และหมุนcalibrationครบทุกตัว — รุ่น6

26 ตุลาคม 2026 ผู้ใช้อนุญาตทดลองตามลำดับ เริ่มข้อ1 ออกแบบวิธีเลือกที่รักษาfit3และแยกอุปกรณ์ตรวจ หลังทราบผลv4/v5/paired comparisonแล้ว จึงเป็นdevelopment stress pilot ไม่ใช่ผลยืนยันอิสระใหม่

## ขอบเขตนำร่องก่อนขยาย

ใช้ **fold04/seed44 เพียง1งาน** ซึ่งมีปัญหาtransferและมีEnnio/Samsungที่ไม่มีMirai เพื่อstress-testวิธีเลือกและcoverage ไม่เลือกเพราะคาดว่าผลดี ไม่ใช้1foldสรุปทั้ง9อุปกรณ์/27งาน

คงoriginal5train/1model-validation/2threshold/1test ทุกอย่างทำใน5trainเท่านั้น คง115rawfloat32features,actualrf_train subsetเดิม,RFconfig/seed44/300treesของjobเดิม,baseline/weightedสูตรเดิมและAEเดิม ไม่มีhyperparameter searchใหม่ทั้งหมด รอบนี้ทดลอง **วิธีเลือก** ก่อนปรับวิธีฝึก/คะแนนในขั้น2 ไม่ประเมินoutertest ไม่เปลี่ยนdataset/fullmodels/thresholdเดิม

## การหมุนและการใช้โมเดลซ้ำอย่างถูกต้อง

สำหรับevaluationแต่ละตัว กันออกเสมอ แล้วหมุน4อุปกรณ์ที่เหลือเป็นcalibrationทีละตัว อีก3เป็นfit รวม5held×4cal=20directions ทุกfit3ต้องรวมครบ11classes ทุกcalibrationใช้benignเท่านั้น จึงรองรับEnnio/Samsungได้โดยไม่ต้องมีครบ11classes

Fitsetขึ้นกับคู่สองอุปกรณ์ที่กันออก มี10unique fitsets ซึ่งใช้modelเดียวกันได้เมื่อสลับcal/held เพราะfitrows/config/seed/familyเหมือนกัน ตรวจactualidentityก่อนreuse ไม่trainซ้ำเพียงเพราะเปลี่ยนบทบาทสองตัวที่ไม่ได้fit

10fitsets×2arms×2families=40models ใช้v4เดิม20modelsที่fitidentity/configตรงกัน และฝึกใหม่20modelsที่เหลือ ไม่คัดเลือกว่าจะreuseจากผลดี/แย่ Predicted full-device score bundles80ชุด: reusev4held20ชุดและคำนวณใหม่60ชุด ตรวจnormal scoresบนoldcalibrationdeviceตรงv4exactเมื่อmodelreuse ไม่คัดลอกต้นฉบับmodelไปเขียนทับ

**แต่ละdirectionใช้calibrationscoresจากโมเดลเดียวกับที่ตรวจheld** เลือกexactmax5benignblocks งบfloor(.01*n+1e-12),>=,min1000 ไม่เอาrawscoresต่างmodelมารวมเป็นcutoffเดียว ไม่มีpooledmulti-modelcutoffหรือensemblealertในการทดลองนี้

## ข้อมูลฝึก น้ำหนัก และcohorts

Fit3ใช้actualrf_trainเดิมเฉพาะสามdevices weightsของweightedและhashreferencesคำนวณจากactualfit3ของmodelนั้นเท่านั้น baselineไม่มีsampleweightเพิ่ม คงbalanced_subsampleเหมือนเดิม serializationroundtripต้องตรง เก็บmodel/newscore/provenanceในoutputใหม่

รายงานสองกลุ่มinputไม่ซ้ำ:

- actual unmatched ของroute: ไม่ตรงactualfit3ของmodelนั้น
- **common unmatched across rotations** ของheld: ไม่ตรงunionของactualfitreferencesทั้ง4rotation ซึ่งเท่ากับunionของactualsampledrowsจาก4potentialfitdevicesที่ไม่ใช่held ตรวจว่าเท่ากับintersectionของactual-unmatchedทั้ง4routes

กลุ่มcommonจึงเป็นแถวเดียวกันของheldตลอด4calchoices ใช้เพื่อเปรียบเทียบ/เลือกfamily ไม่ใช้เป็นtrainingreferenceของmodelและไม่ใช้เลือกcutoff การอ้างsampledrowsของcaldeviceในunionมีเพื่อกำหนดintersectionเชิงประเมินข้ามrotationsเท่านั้น ไม่ให้attacklabels/attackscoreช่วยcalibration

Missingclasses=N/A สำหรับRF11ใช้present-true-classargmaxMacroF1แยกจากcanonical11 ทุกdevice/classcommon support>=20ใช้guard ส่วนtargetcoverageต้องนับ **uniquehelddevices** อย่างน้อย2ตัวต่อTCP/UDP/UDPplain ห้ามนับ4rotationsเป็น4อุปกรณ์

## วิธีเลือกและเกณฑ์สองระดับ

ระดับโครงสร้าง: ครบ20directionsต่อfamily/arm,fit3/cal1/held1แยกdevice,10unique fitsets/40models,80scorebundles,sourcecutoffbenignonlyและsourcecalibrationbudgetครบ,refs/weightsถูกต้อง,legacyv4scores/cutoff/recountตรงoldsource

ระดับคุณภาพcandidate: ทุก20directionsต้องdeviceFPR<=1.2% และblockFPR<=2%,useful=trueทุกroute; MacroRecall lossเทียบbaseline<=0.1pp; ทุกsupportedclass Recall loss<=1pp; actualและcommonunmatched support>=20 Recallloss<=1pp; RF11present-classF1 loss<=1pp; targetcommoncoverage>=2uniquehelddevicesต่อclass ใช้integeralertloss floor(.01*n+1e-12)

สูตรmacro: averagecalrotationsภายในheld,averageheldที่มีsupportภายในclass แล้วaverageattackclasses กฎคุณภาพเดิมไม่ถูกลดลงเพื่อให้ผ่าน เพิ่มcommonguardควบคู่actualguard

ตรวจbaselineและweightedทั้งคู่ ถ้าไม่มีผ่านรายงานno_eligible_candidateโดยไม่fallbackbaselineราวกับผ่านคุณภาพ ถ้ามีผ่านเลือกworst-target-commonRecallมากที่สุด ตามด้วยcommonMacroRecall,worst-deviceFPRต่ำที่สุด และbaselineเมื่อตัวเลขเท่ากัน Baselineที่ผ่านเป็นeligible referenceไม่ใช่อ้างว่าปรับดีขึ้นใหม่ Weightedที่ผ่านเป็นcandidateในขอบเขตpilotเท่านั้น

ตรึงการตัดสินใจทั้งหมดก่อนรายงานเปรียบเทียบ ไม่เลือกcaldeviceหรือfitsetที่ดูดีเป็นตัวแทนย้อนหลัง **โครงสร้างผ่านไม่ได้หมายความว่าโมเดลผ่านคุณภาพ** ความสำเร็จขั้น1คือวิธีเลือกทำงานครบและตรวจได้ แม้ผลโมเดลลบ หัวข้อความเสถียรยังไม่ปิดจนมีcandidateผ่านและยืนยันหลายjobs/seeds/ข้อมูลอิสระตามลำดับ

## ตรวจรับและรายงาน

Locksource/runtime/protocol/designก่อนfit ตรวจtests,actualrowidentity,sourceSHA/parameters,reusefit/model/probabilityroundtrip,cal/helddisjoint,numericrefs,weights,commonintersection,sourcecutoffงบทุกblock,metrics/directcounts,selectionreproduction,oldv4/v5/pairedresultsและdataset25/89unchanged ตรวจกราฟก่อนส่ง

รายงานทั้งlegacy5routesที่v4เคยตรวจและfull20routes พร้อมsupportและส่วนเปลี่ยนของcommoncohort ห้ามเปรียบเทียบmacroของv4กับv6โดยละเลยcohortนิยามต่างกัน การประเมินhelddevice4ครั้งใช้ข้อมูลแถวเดิมซ้ำ ไม่ใช่4independentsamples ไม่มีCIpopulationจากseedเดียว ไม่ขยายfolds/seedsหรือปรับarchitectureในขั้น1นี้โดยอัตโนมัติ
