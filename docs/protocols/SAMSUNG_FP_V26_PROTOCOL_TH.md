# วินิจฉัย397 Samsung benign false positives — รุ่น26

ใช้โมเดลcoverageรุ่น24และprimaryblock_maxcutoffรุ่น25ที่ตรึงแล้ว Samsung=0.5633333333333335 เทียบsingle-sourcecutเดิม0.5000607534367374 งานนี้diagnostic/posthocdevelopmentเท่านั้น ไม่มีfit/predict/thresholdใหม่ ไม่เปลี่ยนCSV/labels/model/AE/features/weights/reference ไม่เปิดoutervalidation/test ไม่ใช้397EVALแถวไปฝึกหรือเลือกเกณฑ์รอบนี้

## กลุ่มเปรียบเทียบ

ใช้Samsung EVALbenign20,797แถว: persistentFP397, currentTN20,400, resolvedFP322(เคยเตือนที่cutเดิมแต่ไม่เตือนที่cutใหม่),stableTN20,078 แยกFPที่closed-setargmaxยังเป็นbenignกับFPที่closed-setargmaxเป็นattack เพื่อแยกผลscore=1−P(benign)จากการเลือกattackclass ตรึงขอบเขตนี้หลังทราบcountsจากparentแล้ว ไม่อ้างblindedtest

เทียบCALbenign4sourceของrouteSamsung: Danmini/Ecobee/Ennio/SimpleHome ไม่ใช้SamsungCALในdiagnosticนี้ แยกCALทั้งหมดกับCALalerttailที่score>=cutปัจจุบันเพื่อตรวจnormalที่scoreสูงอยู่แล้ว รายงานsource/block/rows/globalgroups/score/candidateprob/margin/closed-set/gatedcandidate ทุกblockใช้rankรุ่น23 ไม่อ้างว่าเป็นเวลา/sessionอิสระ

สร้างTNblock-matched397แถว โดยจำนวนTNต่อblockเท่าจำนวนFPในblockนั้น เลือกไม่คืนตัวอย่างด้วยseed[44,26,block] ใช้controlนี้เพิ่มจากTNทั้งหมด ไม่ใช้เลือกthreshold กลุ่มinputซ้ำมีเพียงหนึ่งเสียงในpatternweighted summaries/profile ผลrowweightedและpatternweightedต้องแยกกัน ไม่ถือ397แถวเป็น397รูปแบบอิสระ

## Featuresและcoverage

วิเคราะห์เฉพาะ85featuresหลังMI_dir/Hmask30เดิมที่RFเห็นจริง HH_jit_L0.01_meanยังเปิด Export397แถวพร้อมmetadata/scores/rowIDและ115rawfeaturesตามschema โดยระบุว่า30คอลัมน์maskedไม่มีผลต่อRFรุ่นนี้ เทียบmedian/IQR/zero-fractionและsignedrank-biserial(รวมties) ของFPกับTNทั้งหมด,matchedTN,CALทั้งหมด,CALtail,resolvedFP และแยกFPclosed-benign/FPclosed-attackกับTN แสดงทั้งrowและหนึ่งตัวแทนต่อglobalgroup ไม่มีp-value/การสรุปcausalityหรือเลือกfeaturesใหม่จากผลนี้

Referencebenignได้แก่selectedFIT7797และfullFITeligiblebenignของfit3(Ecobee/Ennio/SimpleHome)14,323แถว เฉพาะglobalroleFITเท่านั้น ไม่ใช้fullfileที่รวมCAL/EVAL ตรวจจำนวนfeaturesที่อยู่นอกmin/maxและq01–q99ของselectedFIT/fullFIT/CAL ให้FP/TNเทียบกัน ไม่ใช้exactoverlap0เป็นคำอธิบายเหตุ เพราะV23กันexactgroupsอยู่แล้วและTNก็เป็นunseenเช่นกัน

Nearest-neighbor ใช้85D empiricalmidrank percentilesจากselectedFITbenignเท่านั้นระบุscaleแล้วหารEuclideanด้วยsqrt85 Referenceยุบexact85groupก่อนค้นหา: selectedFITbenign,fullFITbenign,CAL4all,CAL4tail,selectedFITattack(uniquegroupsจากtrainingจริง) Queriesใช้FP397ทั้งหมด,matchedTN397และresolvedFP322 โดยคำนวณครั้งเดียวต่อuniquequerygroupแล้วmapกลับทุกrow Distanceเป็นdescriptiveใกล้เคียงในembeddingนี้ ไม่ใช่scoreโมเดล/เหตุการณ์อิสระ/การพิสูจน์causality/การเหมือนrawinput ค่าpercentileอาจsaturateเป็น0/1เมื่ออยู่นอกtrainingrange จึงรายงานrawenvelopeประกอบ ไม่ตีความdistance0ว่าexactpatternmatch

ตรวจmodelแบบอ่านอย่างเดียว: mask/RFparams/featureusage/impurityimportanceเพื่อประกอบassociation ไม่คำนวณpredict,SHAPหรือcounterfactualใหม่ ไม่อนุมานfeatureเหตุจากimportanceหรือrankอย่างเดียว ไม่ลบHH_jitตามcorrelationโดยไม่ทดลองแยกในอนาคต

## ตรวจรับและส่งมอบ

ตรึงsource/tests/protocol/parent/cacheก่อนเริ่ม สร้างcohortmask/identities/arrayhashesตรวจจำนวน397/20400/322และdisjointness exportall397และunique227groups/CSVlineindices ตรวจ85hashesจากfeaturesตรงV23group IDs ตรวจprofile/summary/coverageซ้ำและrecomputeallnearestqueriesหรือเทียบbrute-forcepointdistancesกับผลที่บันทึก พร้อมparentmodel/cache/threshold/CSVhashเดิม บันทึกThaiมือใหม่+ละเอียด+กราฟ และปรับcurrentdocsโดยเก็บก่อนแก้ ต้องแยกสิ่งที่พบโดยตรงจากhypothesesและข้อเสนอตรวจรอบถัดไป
