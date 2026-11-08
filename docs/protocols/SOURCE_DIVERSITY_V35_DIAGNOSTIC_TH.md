# วิเคราะห์ Ennio226FP และโจมตีหลุดใหม่หลังรุ่น34 — รุ่น35

วันที่28ตุลาคม2026 ขอบเขตวินิจฉัยจากข้อมูล/โมเดล/คะแนน/cutsรุ่น34ที่ตรึงไว้ ไม่ฝึก ไม่ปรับcut ไม่ทดลองfeature/weightใหม่ ไม่มีการเลือกโมเดลใหม่จากEVAL

## กลุ่มวิเคราะห์ก่อนดูfeatures

1. Ennio EVAL benignที่source4แจ้งเตือนทั้งหมด226แถว/69inputpatterns ไม่ใช่เฉพาะแถวที่เพิ่งเตือน เทียบstableTNที่source2/CAL2และsource4/CAL4ไม่เตือนทั้งหมด และcontrol226แถวที่สุ่มblock-matchedไม่คืนแถวseed[44,35,block] เทียบCAL4benignทั้งหมด/แต่ละsource/CALที่ยังเตือนและselected/fullFITbenign
2. โจมตีที่source2รุ่น30/CAL2ตรวจได้แต่source4/CAL4พลาดทั้งหมด13แถว รวมกลุ่มที่ไม่ทำclassguardเสียด้วย พร้อมretainedTPcontrol13แถว classเดียวกัน เลือกblockเดียวก่อนและrawrowใกล้ที่สุด(ไม่เลือกจากfeatures) และ3โจมตีที่กลับตรวจได้ แยกจำนวนlost13/recovered3/netFN+10
3. เปรียบsource2/CAL4ร่วมด้วย และทำcounterfactualเฉพาะcutsเดิม3ค่าต่อfoldเพื่อแยกผลmodelscoreกับcut ห้ามค้นcutใหม่ หากscoreของsource4ต่ำกว่าcutรุ่น30เดิมอยู่แล้ว ให้รายงานscore-side; หากผ่านcutเดิมแต่ต่ำกว่าcutsource4ใหม่ให้รายงานcut-side เป็นคำอธิบายเชิงคำนวณ ไม่ใช่พิสูจน์สาเหตุของfeatures
4. วิเคราะห์closedconfusionของSimpleHomeจากcachedheadsเป็นsecondary เพราะclosedF1ลดเกินเกณฑ์และcutไม่เปลี่ยนclosedprediction

## วิธีวิเคราะห์

ใช้85activefeaturesเดิม ทุกกลุ่มรายงานrow-weightedและpattern-weighted quantiles/rank-biserial/zero fraction เป็นassociationเท่านั้น basisระยะใกล้คือempiricalmidrankของsource4selectedFITbenignของfoldนั้น คำนวณEuclidean/sqrt85 และหนึ่งตัวแทนต่อreferencegroup อ้างอิงselectedFITbenign2/4,fullFITbenign2/4,CAL4และCALalerttail,selectedFITattack ส่วนโจมตีเพิ่มselected/fullFITsameclass ไม่ใช้heldEVALเป็นreference

ตรวจminmax/q01q99 envelopesเป็นรายfeature ไม่ถือว่าอยู่ในminmaxแล้วเคยเห็นjointpattern ไม่ถือnearestdistanceเป็นmodeldecisionหรือcausalexplanation ไม่ใช้จำนวนแถวซ้ำเป็นจำนวนเหตุการณ์อิสระ หากกลุ่มน้อยกว่า20ให้รายงานsmallgroupโดยไม่ตีความอันดับเป็นข้อยืนยัน

คะแนนเตือนใช้cacheเดิมทั้งหมด สำหรับโจมตี13lost+13controls+3recovered=29แถว อนุญาตrecomputeprobabilitiesด้วยfrozenRF11สองโมเดลต่อfoldรวม58model-row pairs เพื่อดูคะแนนtrueclass/benignและตรวจตรงcachedoutputs ไม่สร้างscorebundleใหม่/ไม่ฝึก/ไม่ตั้งcutใหม่ Auditตรวจprobabilitiesด้วยผลเฉลี่ย300ต้นไม้ซ้ำ

ตรวจfingerprints/role/sourceexclusionและparentSHA ก่อนและหลัง Export226FPและ13lostจากCSVต้นฉบับเป็นstringvaluesและตรวจfloat32featuresตรง พร้อมfile_id/rawrow/CSVline+2 ไม่เขียนกลับdataset ตรวจrankeffectsด้วยMannWhitneyfloat64และnearestdistancesแบบbruteforceบางตัวอย่าง

## ข้อสรุปที่อนุญาต

ระบุหลักฐานเกี่ยวกับnormalshift/benigncoverage/sourcecomposition/classconfusionและcuttransfer พร้อมข้อจำกัด ไม่อ้างว่าเปลี่ยนfeature/เพิ่มแถว/ลดcutจะช่วยก่อนทดลองแบบตรึงแผน ไม่เปิด4outervalidation/test ไม่เปลี่ยนAE/reference ผลเป็นposthocdevelopmentและไม่มีproductionqualification
