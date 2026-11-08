# ภาคผนวกก่อนฝึก44 — Native XGBoost และน้ำหนักตัวเลขเดียวกัน

29 ตุลาคม 2026 · หลัง P0 metadata และ synthetic P1 attempt001 ก่อนFIT features/การฝึกจริง

ทดลองสังเคราะห์22tests พบ1error: XGBoost3.0.5 sklearn wrapper save_model เรียก _estimator_type ที่ไม่รองรับ sklearn1.8.0 ในruntimeนี้ การfit/predict/joblib smokeผ่าน แต่ยังไม่ยอมรับช่องทางnativeartifact จึงไม่แก้หรือupgradebaseenv ใช้ xgboost.train/Booster.save_model/load_modelโดยตรงแทน classifier wrapper

Recipeเดิมเท่าเดิมในรูปnativeAPI: n_estimators300→num_boost_round300,random_state44→seed44,n_jobs1→nthread1,objective multi:softprob/num_class11/CPUhistและค่าที่เหลือตามprotocolP0 ไม่มีevals/early_stopping รอบทดสอบสังเคราะห์ใช้10roundsซึ่งไม่ใช่recipeฝึกจริง

น้ำหนักตามclasscountเดิม N/(11*n_class) ถูกคำนวณfloat64 แล้วทำfloat32canonicalหนึ่งครั้ง จากนั้นpromotefloat64แบบlosslessเป็นเวกเตอร์ที่ส่งให้RFและXGBเหมือนกัน XGB DMatrixใช้float32ภายใน ต้องตรวจget_weightตรงcanonicalfloat32ทุกค่า RFได้ค่าเดียวกันแบบfloat64 ไม่อ้างว่า massแต่ละclassเท่ากับN/11แบบexactหลังquantization ให้รายงานmassจริงและSHA ทั้งcanonicalและsharedvector

การปรับนี้แก้APIcompatibilityและความเท่ากันเชิงตัวเลข ไม่เลือกจากheldperformance ไม่อ่านEVALscoresเพื่อแก้recipe ไม่เปลี่ยนrows/dataset/sourcequota/CAL/reference/guards P0weightsSHAเดิมเป็นunquantizedplanningmetadataและคงไว้ เวกเตอร์ใช้จริงต้องตรึงSHAแยกในP2

ต้องทดสอบP1ใหม่ทั้งชุดก่อนlock รวมnativeconfig/weights/probabilitydtype/scorefloat64/save-load/maskinvariance/RFroundtrip การผ่านsyntheticไม่ใช่ผลคุณภาพโมเดล

[Protocolหลัก](./RF_XGB_V44_PREPARATION_TH.md) · [Native training API](https://xgboost.readthedocs.io/en/release_3.0.0/python/python_api.html#xgboost.train)
