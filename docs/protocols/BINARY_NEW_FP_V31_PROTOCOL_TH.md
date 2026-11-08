# วินิจฉัย413ปกติที่binaryเพิ่มคำเตือน — รุ่น31

28ตุลาคม2026 ตรวจต่อจากรุ่น30 โดยใช้โมเดลและคะแนนที่ตรึงไว้แล้ว ไม่fit/predict/ตั้งcutใหม่ ไม่แก้dataset/weights/mask/currentreference/AE และไม่เปิดoutervalidation/test/confirmation

1. ตรวจครบnewFP413:Ennio234,SimpleHome1003 128,Ecobee51 นิยามtruebenign+RF11ไม่เตือน+binaryเตือนตามsourceCALcutsรุ่น30 ไม่เลือกเฉพาะคะแนนรุนแรง รักษากลุ่มpersistentFP1080/resolvedFP62/stableTN และMiraiACKที่oldTP→binaryFN1แถวแยกจาก413
2. ControlsคือstableTN(ทั้งสองmodelไม่เตือน)สุ่มไม่คืนแถวให้จำนวนเท่ากับnewFPในแต่ละEVALrankblock ใช้seed[44,31,fold_index,block]ที่ตรึงก่อนวิเคราะห์ พร้อมดูstableTNทั้งหมด/persistentFP/sourceCALall/sourceCALbinarytail ตรวจทั้งrowsและหนึ่งตัวแทนต่อgroupภายในfold ไม่รวมgroupข้ามโมเดลเป็นหน่วยเดียว
3. อ้างอิงFIT/CALเฉพาะ2sourceของแต่ละfold ห้ามใช้helddeviceFIT/CALเป็นreference ตรวจinputhashactive85/globalrolesก่อนเปรียบเทียบ fullFITbenignคือroleFITทั้งหมดตามV23ไม่ใช่ทั้งCSV ส่วนselectedFITตรงแถวที่ใช้ฝึกรุ่น30
4. Featuresเปรียบเทียบmedian/IQR/zero fraction/signedrankbiserial/percentilerankบน85คอลัมน์ ใช้float64quantiles/integersสำหรับrankties ป้องกันการปัดmedianfloat32 ไม่มีp-value/causalclaim จัดอันดับเมื่อทั้งกลุ่มมี>=20rowsหรือpatternsเท่านั้น แจ้งsmallgroups
5. วัดoutside min/maxและq01–q99ของselected/fullFITbenignและCAL เปรียบเทียบnewFPกับstableTN/matched/persistent/resolved/ACK แยกfold ไม่มีการfitnormalizationบนheldEVAL/CAL
6. พิกัดระยะใช้empiricalmidrankจากselectedFITbenignของsource2เท่านั้น อ้างอิงselected/fullFITbenign,CALall,CALbinarytail,selectedFITattack ใช้หนึ่งตัวแทนต่อgroup QueryคือnewFP+matchedTN+resolvedFP+ACK แล้วdedupตามgroupภายในfold mapกลับrawrows ตรวจfullbenigndistance<=selectedbenigndistanceและraw85equalityแยกจากrankdistance ระยะ0ไม่ใช่หลักฐานแถวซ้ำ
7. ตรวจคะแนนRF11/binaryและระยะจากcutเดิม พร้อมsourceCAL10blockconstraints/heldnormal5blockFPR แบบdescriptive ไม่เลือกcutย้อนจากheld ดูfeatureimportance/splitusage/rootclassmassจาก6modelsเดิมเป็นassociation ไม่ถือglobalimportanceเป็นlocalcause
8. ส่งออก413แถวพร้อมCSVoriginalstrings115features/file/rawrow/CSVline/group/fold/scores/cuts,featureprofiles/envelopes/nearestpairs/scoreprofiles/ACKประกอบ ตรวจseedcontrol/file+rawrowidentity/roles/rankeffectfloat64/nearestbruteforceตัวอย่าง/parentmodel-score-cache-datasethashesก่อนสรุป ไม่ถือแถวหรือblockเป็นเหตุการณ์หรือลำดับเวลาที่พิสูจน์แล้ว
