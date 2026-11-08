# ประเมิน candidate40 ด้วย cached EVAL ที่จุดตัดตรึงแล้ว

อ่าน [protocolประเมิน](../../../docs/protocols/CAL_CANDIDATE_EVAL_V40_PROTOCOL_TH.md) และ [protocolcandidateเดิม](../../../docs/protocols/CAL_SINGLE_GROUP_STRESS_V40_PROTOCOL_TH.md) ใช้CALcutmanifestที่ผ่านauditแล้ว ห้ามปรับcutจากEVAL

```powershell
python project.py -m unittest tests.experiments.cal_candidate_eval_v40.test_methods -v
python project.py -m src.diagnostics.cal_candidate_eval_v40.run prepare
python project.py -m src.diagnostics.cal_candidate_eval_v40.run evaluate
python project.py -m src.diagnostics.cal_candidate_eval_v40.run audit
python project.py -m src.diagnostics.cal_candidate_eval_v40.run verify
```

ใช้environmentnongpla รันทีละคำสั่งผ่านproject.py ไม่รันพร้อมกัน Freeze source/tests/runtime/inputSHA/สำเนา3candidatecutsก่อนโหลดEVALarrays ใช้9cachedbundles:37coverage/36hybrid/34source2อย่างละ3 Anchor/practicalใช้source2scoreร่วมแต่คนละcutเดิม ไม่มีouter4/model/rawfeatures/CALsolver

Mainmetrics/guardsใช้semantics37เดิม Control/context12routesต้องreproduceตรงผลเก่า Candidate3routesตรวจด้วยindependentrowloop/confusion/F1/classcounts/75normalblockrates/3guarddecisions ไม่fit/predict/RNG/bootstrapใหม่ รายงานpointmetrics/row-patternweightsและfixedscoretransitionsเท่านั้น ไม่มีการใช้EVALเลือกpolicy

Output `results/cal_tail_protocol_v40/stage_B_EVAL_001/` exclusivewrites ปฏิเสธรันevaluateซ้ำหรือเขียนทับผลค้าง Auditก่อนcompletion ไม่มีauto-promote แม้ผ่านหรือFPลด ผลยังเป็นdevelopment/posthoc ต้องคงreference10/โมเดล37/officialcuts/oldresults และอัปเดตHistorychat/SummarySimpleพร้อมrevisionarchive
