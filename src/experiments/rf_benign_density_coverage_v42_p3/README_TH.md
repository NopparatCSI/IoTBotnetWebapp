# รุ่น42: P3–P5 ฝึก ตั้งจุดตัด ประเมิน และตรวจรับ

ใช้FITจากP2เท่านั้น ไม่เปลี่ยนselector/rows/weights/RFparams และไม่แตะreference10หรือouter4

`access.py` ขยายการอ่านcohortsอย่างชัดเจนแยกจากP2 ตรวจSHA/fileassignment/globalrole/class/device/fingerprintsและfeatureSHA โดยEVALต้องมีglobalCALcutsealครบ3foldก่อนตีความแม้แต่rowmetadata

`run.py` ฝึกRF11สามfoldด้วย300trees/depth20/sqrt/seed44และ115→mask85เดิม ตรวจbootstrap/treeseeds/balancedrootsกับ36และ30ทั้งคู่ ตรวจroundtrip/maskinvariance แล้วscoreCAL12bundles ทุกbatchทำนายสองรอบและตรวจสูตร1−Pbenign/closed/candidateอย่างอิสระ

ตรึงmodels/CALscoresทั้งหมดก่อนcalibration ใช้60sourceblockconstraintsจากCALเท่านั้น ทวนdescendingrankและnextafter แล้วตรึง3cutfloat64ก่อนEVAL3bundles รวม15newscorebundles ไม่มีการกลับมาเลือกcutจากEVAL

`audit.py` ทวนconfusion/perclasscounts/closedและgatedF1/normalblocks/guardsจากcountsโดยไม่ใช้productionmetrichelpers `bootstrap.py` ใช้group/classstratifiedsharedmultiplicityแบบเดิม2000รอบต่อcomparisonพร้อมnullเมื่อvalid0 และทวนactualdraws/intervalsกับimplementationเก่าที่ตรึงไว้

เทียบprimary36/CAL4, anchorA/source2CAL4, practical30/CAL2 โดยeachmodelใช้headของตนเอง รุ่น37เป็นcontextเท่านั้น Reproducecontrol/context12routesก่อนรับผลcandidate คงguardsเดิมทุกข้อ

```powershell
python -B -X utf8 project.py -m src.experiments.rf_benign_density_coverage_v42_p3.run prepare
python -B -X utf8 project.py -m src.experiments.rf_benign_density_coverage_v42_p3.run run
```

คำสั่งนี้ใช้แล้ว ผลอยู่P3_P5_001 ทั้งcompleteและpartialถูกปฏิเสธการเขียนทับ หากต้องทำงานใหม่ต้องแยกrevision/lock ไม่ลบผลหรือฝึกซ้ำเพื่อหาผลที่ผ่าน ไม่มีauto-promoteและการผ่านdevelopmentไม่ใช่productionqualification
