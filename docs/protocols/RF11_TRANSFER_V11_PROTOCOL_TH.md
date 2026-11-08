# ตรวจคะแนน/การถ่ายโอนจุดตัด RF11 mask — รุ่น11

26ตุลาคม2026 เป็นposthocdevelopmentdiagnosticหลังเห็นรุ่น10 ไม่ใช่การทดลองยืนยันอิสระ

ขอบเขต: RF11 fold04/seed44 ครบ20directionsของmask_mihเทียบbaselineเดิม20directions รวม40กรณี/40uniqueNPZscorebundles ใช้ผลบันทึกเดิม ไม่มีfit/inferenceใหม่ ไม่โหลดmodelเพื่อpredict เน้น4คู่ที่ระบุล่วงหน้าจากรุ่น10: Danmini→Samsung,Danmini→SimpleHome1003 (FPสูง),SimpleHome1003→Danmini,SimpleHome1003→Ecobee (UDPRecallลด) ตรวจคู่ที่เหลือเพื่อบริบท

## คะแนนและกลุ่ม

เทียบbenignsource/target 5valid-row-rankblocks (ไม่ใช่timewindows), quantiles/ECDF/KSdistance(no p-value), commonTCP/UDP/UDPplainAUCพร้อมtieshalfcredit เทียบbaseline/maskบนแถวและ115float32overlapcohortเดิม; auxiliaryใช้fixed effective-common cohortที่เหลือหลังmaskจากรุ่น10กับทั้งสองfamilyเพื่อเทียบแถวตรงกัน ไม่เรียกbaselineว่าได้maskinput

## จุดตัดเพื่อวินิจฉัยสี่แบบ

1. source: ทำซ้ำจุดตัดรุ่น10/รุ่น6 max5benignblocks floor1%budget,n>=1000,nextafterboundary,score>=cutoff
2. target_1pct_oracle: สูตรsourceเดิมบนbenigntargetชุดเดียวกับที่วัดผล เพื่อดูscore shift ไม่ใช้เลือกใช้งาน/ไม่อ้างindependentperformance
3. target_gate_oracle: จุดตัดต่ำสุดที่ผ่านempiricaltargetdeviceFPR<=1.2%และทุกblock<=2% จากbenigntargetเท่านั้น จึงให้Recallมากสุดภายใต้สองcountconstraintsนี้ ต้องปัดfloorbudgetและใช้nextafterตามties ไม่ใช้attacklabelsเลือกthresholdนี้
4. source_and_target_gate_oracle: max(sourcecutoff,target_gate_oracle) เป็นlowerboundที่คุมsource1%ทุกblockและtargetqualitycountsพร้อมกัน ในsampleนี้เท่านั้น

## ขอบเขตจุดตัดที่รักษาRecall

ใช้baselinealertsที่sourcecutoffเดิมเป็นreferenceของguardsV6/V10: allattackclassทุกsupport>0, actual/common-unmatchedเฉพาะsupport>=20 ยอมเสียalertsได้floor(1%×support) สำหรับแต่ละgroup/class ต้องคงalerts>=baselinealerts-floorbudget จึงได้upperboundเป็นscoreของm-thhighest (เท่ากับcutoffยังนับalertเพราะ>=) minupperboundทุกconstraintเป็นrecallceiling

เปรียบเทียบtargetgatefloorและjointfloorกับceiling ถ้าfloor>ceilingยืนยันได้เพียงว่าไม่มีthresholdบนคะแนน/แถวชุดนี้ที่ผ่านcomponentcountconstraintsที่กำหนดพร้อมกัน ไม่ใช่ข้อพิสูจน์ว่าโมเดลอื่น/ข้อมูลอื่นทำไม่ได้ ถ้าfloor<=ceilingยังไม่รับรองglobalmacroRecallgateหรือselectionทั้งหมดและไม่ได้อนุญาตนำcutoffไปdeploy

upperboundใช้labelsattackของheldเพื่อวินิจฉัยหลังผลถูกตรึง ต้องระบุชัดว่าห้ามนำไปเลือกcutoffใช้งาน,ไม่ปรับguard/cohortย้อนหลัง,ไม่อ้างเป็นcalibrationrecipe ไม่ใช้labelsattackในtargetbenignoraclefloor

## ตรวจรับ

เก็บแยกresults/rf11_transfer_v11 ตรึงsources/protocolก่อนคำนวณ ตรวจsourcecutoff40ตรงเดิมและsourceblocks200ผ่านbudget,cohortidentity; independentcountsทุกpolicy/ทุกclass/overlap,sklearnAUC/scipyKS,พิสูจน์floorminimalityและrecallceilingด้วยnextafterข้างboundary,เปรียบเทียบFP/FNsourceกับผลเดิม ตรวจSHAparentผล/โมเดล/คะแนนและ25supplied+89extractedก่อนหลัง ตรวจPNGทุกภาพและตรึงmanifest

ไม่แก้dataset/labels/115features/AE/โมเดล/cutoffใช้งานเดิม ไม่เปิดoutertest ไม่เริ่มการทดลองฝึกหรือเลือกthresholdใช้งานจริงโดยอัตโนมัติ หัวข้อความเสถียรยังไม่ปิดเมื่อเพียงตรวจวินิจฉัยเสร็จ
