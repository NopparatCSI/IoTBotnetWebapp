# หลักฐาน ขอบเขตการตรวจ และข้อมูลที่ยังขาด

29 ตุลาคม 2026 · งานวิเคราะห์เอกสาร/อ่าน source แบบ read-only และจัดทำร่างใหม่

## 1. แหล่งข้อมูลที่ใช้

รหัสนี้ใช้ใน [แผนเทคนิค](./TECHNICAL_PLAN_DRAFT_TH.md) ข้อเท็จจริงหมายถึงอ่านไฟล์หรือคำนวณตรวจในรอบนี้; ผลทดสอบเก่าที่อยู่ในไฟล์เป็นหลักฐานที่รายงานไว้ ไม่ได้รันซ้ำ

| รหัส | ไฟล์/กลุ่มไฟล์ที่อ่าน | สิ่งที่ตรวจและข้อจำกัด |
|---|---|---|
| S01 | [แผนหลัก](D:/ProjectFinal4Y/docs/WEBAPP_MASTER_PLAN_TH_2026-10-29.md) | ขอบเขต สถาปัตยกรรม RF36 หน้าจอ API/state/queue/upgrade/decision register; เป็นร่างข้อเสนอ |
| S02 | [Traceability](D:/ProjectFinal4Y/docs/WEBAPP_PLAN_TRACEABILITY_TH_2026-10-29.md) | mapping 28 งาน, N01–N12, checklist30ข้อและข้อเพิ่ม; ทุก implementation ยังไม่ตรวจรับ |
| S03 | [แผนเดิม](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/plans/WEBAPP_PLAN_TH.md) | เป้าหมาย RFbinary+AE และส่วนต่อยอด; ใช้เปรียบเทียบ ไม่ถือว่ามี artifact ที่ตรง RF36 แล้ว |
| S04 | [Blueprint](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/webapp_development_blueprint_2026-10-29_v1/WEBAPP_DEVELOPMENT_BLUEPRINT_TH.md), README, DEVELOPMENT_BACKLOG.json, DEVELOPMENT_CHECKLIST_TH.md, SYSTEM_STATE.json, VALIDATION_REPORT.json, BLUEPRINT_MANIFEST.json | สถานะ design/handoff, 28 tasks,30uncheckeditems; อ่านรายงานเดิมและตรวจ hash แยกในรอบนี้ |
| S05 | [bundle_registry.json](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/webapp_development_blueprint_2026-10-29_v1/model_handoff/rf36_webapp_handoff_2026-10-29_v1/bundle_registry.json), feature_schema/class_schema, requirements-rf, runtime_provenance, manifest และ cutoff/bundle files ที่อ่านตรวจ hash | 115 unique names,11classes,3bundles,pairedthresholds/fullhex/runtime/active=null/AE=false; ไม่deserializemodelหรืออ่านFIT/CAL/EVALrows |
| S06 | [INTEGRATION_SPEC_TH.md](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/webapp_development_blueprint_2026-10-29_v1/model_handoff/rf36_webapp_handoff_2026-10-29_v1/INTEGRATION_SPEC_TH.md), WEBAPP_DESIGN_TH.md, README_TH.md, rf36_runtime.py, MaskMIH source, test_contract.py, contracts/*.schema.json, openapi.proposed.json และ validation report | input validation/pipeline/class order/score/threshold/output/error/auth transport/schema constraints; รายงานเดิมระบุ14tests; ไม่รันtestsหรือทำนายใหม่ |
| S07 | [README เดิม](D:/ProjectFinal4Y/README.md), frontend/package.json, pyproject.toml | คำอธิบาย research replay, dependencies/toolchain; อ่าน lockfile existence จากรายการเท่านั้น ไม่audit supply chain/ติดตั้ง |
| S08 | [backend/app.py](D:/ProjectFinal4Y/backend/app.py), [inference.py](D:/ProjectFinal4Y/src/iot_botnet/inference.py) | อ่านroutes/models/authabsenceในไฟล์นี้, SQLite/RLock/cache/GETpredict, scalerและ>; ไม่importแอปหรือเชื่อมdatabase |
| S09 | [main.tsx](D:/ProjectFinal4Y/frontend/src/main.tsx), style.css | อ่านactual UI/polling/event types/Plotly/dialog/review; ไม่มี browser run/visual usability test |
| S10 | [compose.yaml](D:/ProjectFinal4Y/deployment/compose.yaml), Dockerfile, docs/api.md, docs/usability-protocol.md, tests/test_api.py และส่วนเกี่ยวข้องของ tests/test_pipeline.py | service/runtime/SQLite/cursor/legacy equality-normal test; ไม่run/buildcontainer/tests; docs/apiกล่าวmonotonicแต่codeใช้time.time |
| S11 | [RF36 summary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/rf_benign_diversity_v36/SUMMARY_SIMPLE_TH.md), models/research_reference/CURRENT_RESEARCH_REFERENCE.json | รายงานเดิมไม่ผ่านprimary/practicalครบ/ผลสามfoldและreference10; ไม่คำนวณmetricsวิจัยใหม่ |

ไฟล์อ้างอิงอยู่บนไดรฟ์ D: ของเครื่องผู้ใช้ รายงาน JSON บันทึก source paths และ hashes สำหรับตรวจซ้ำ

## 2. ตรวจ ZIP จริงในรอบนี้

**[จริง]** เปิด `D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/deliverables/webapp_development_blueprint_2026-10-29_v1.zip` ด้วย archive reader โดยไม่แตกไฟล์ทับหรือเรียกสคริปต์ในแพ็ก

- ZIP SHA-256: `a2a0e7f586765fa7d73ac971b0d3bd5704c35fd819860e29fa29c4d4a96b33fc`
- มี file entries60รายการ (ไม่นับdirectoryentries)
- คำนวณSHA-256จากuncompressedentryเทียบไฟล์โฟลเดอร์สำเนา: ตรง60/60 ไม่มีpathที่หายหรือdigestต่าง
- `BLUEPRINT_MANIFEST.json.files`59รายการตรงเนื้อหาZIPทั้งหมด; manifestไม่hashตัวเองจึงไม่ใช่ไฟล์ขาด
- ตรวจschemaจากJSONโดยตรง: `ML1-schema-v1`,115ชื่อและunique115; class_names11รายการ
- ไม่โหลด `model.joblib`; ไม่รับรอง trusted origin/คุณภาพโมเดล/ผลของ code execution จากการตรวจhash

**[จริง]** อ่าน payload/สเปกผ่านโฟลเดอร์สำเนาหลังยืนยันbytesตรงกับZIP จึงไม่สมมติว่าโฟลเดอร์นั้นเป็นชุดเดียวกันโดยไม่ตรวจ

## 3. รายการที่เข้าถึงไม่ได้ และสิ่งที่ยังไม่ได้ตรวจ

| รายการ | สถานะ | ผลกระทบ |
|---|---|---|
| ไฟล์หลักทั้ง3รายการที่ผู้ใช้ให้ | เปิดได้ครบ | ไม่มีเอกสารหลักที่ขาด |
| localfilelinksแบบ D:/ ในแผนหลัก/traceability | ตรวจexistence12occurrences ทุกปลายทางมีอยู่ | existenceไม่ใช่การauditเอกสารทุกไฟล์ที่เชื่อมโยงต่อหลายชั้น; ใช้เฉพาะแหล่งเกี่ยวข้องตามตารางS01–S11 |
| Git metadata/status ของ D:/ProjectFinal4Y | gitปฏิเสธเนื่องจากownershipต่างกับผู้ใช้ปัจจุบัน | ไม่ยืนยันbranch/uncommittedchanges/commitbaseline; อ่านsourceได้ตามปกติ ไม่แก้globalgitconfig |
| Git repository ของ ML1byPlanE/parent ณที่ตรวจ | gitรายงานnot a repository | ยังไม่มีGitbaselineสำหรับimplementationใหม่; ต้องเลือกแนวทางQ02ก่อนพัฒนา |
| RF36 target Linux image/Python runtime/inferenceใหม่ | ยังไม่ตรวจและไม่รันตามขอบเขตผู้ใช้ | ไม่รับรองLinuxcompatibility/RAM/throughput/goldenparityใหม่ |
| HTTP/queue/database/authใหม่,fullOpenAPIvalidator | ยังไม่implement/ไม่ทดสอบในรอบนี้ | API/state/schemaในร่างเป็นproposal ต้องตรวจและสร้างภายหลัง |
| extractorสูตร115/goldencaptureพร้อมexpectedfeaturesที่รับรอง | ไม่พบเป็นartifactที่รับรองในชุดส่งต่อนี้; ไม่auditทุกโครงการภายนอก | ขวางP2gateและlive; ไม่ขวางCSVที่สกัดถูกต้องแล้ว |
| actualnetwork/capturepoint/NAT/VLAN/trafficrate/sensorhardware | ยังไม่มีข้อมูลและไม่ได้ต่อเครื่องเครือข่าย | sizing/stateownership/devicecoverage/liveSLOยังTBD |
| independentlabels/pilotreviewcapacity/acceptancevalues | ยังไม่ได้รับหรือเก็บใหม่ | ไม่คำนวณquality/อ้างpilotผ่าน ต้องทำprotocolล่วงหน้า |
| legacySQLitedata contents/ผลวิจัยทุกrun/411-413dashboardอื่น | ไม่อ่านหรือmigrateฐานข้อมูลจริง/ไม่auditทั้งหมด | reuseประเมินจากsourceเฉพาะที่ระบุ; migrationและการreuseส่วนอื่นต้องสำรวจเพิ่ม |
| security/dependency/licensing auditทั้งระบบ | ยังไม่ทำ | versionchoiceและexternalexposureต้องตรวจตอนimplementation ไม่อ้างว่าผ่านsecurityreviewแล้ว |

ไม่มีการขอเปิดสิทธิ์เพิ่มหรือแก้ownershipเพื่อทำGitstatus เพราะไม่จำเป็นต่อรอบอ่านและร่าง การอ่านsourceไม่ได้รับผลกระทบ

## 4. ข้อเท็จจริงใหม่ที่ต้องสะท้อนใน implementation

1. **[จริง]** reference Error schema `additionalProperties=false` มี code/message/request_id/details; top-levelretryable/field_errorsต้องไม่ใส่โดยไม่version schema
2. **[จริง]** OpenAPIตั้งชื่อ `sessionAuth` แต่ definitionเป็น `http/bearer` พร้อมคำว่าexampletransport แผนcookieเป็นการออกแบบใหม่ ต้องระบุการเปลี่ยนsecurityscheme
3. **[จริง]** PredictionRequest/Responseผูก3bundleIDs/RF36/shadow/qualificationfalse/AEfalse; เปลี่ยนรุ่นต้องจัดการadapter/contractsไม่เพียงrenamejoblib
4. **[จริง]** legacyDetectorเรียกscalerและใช้ `>`; testsเดิมยังคาดscoreเท่าthresholdเป็นnormal; RF36ต้องใช้savedpipelineและ `>=` ไม่แก้testsเก่าให้เปลี่ยนความหมายlegacyตามกัน
5. **[จริง]** GETreplayeventsเดิมทำนายและสร้างEventrecord; ชุดใหม่นิยามGETread-only/workerpersistโดยไม่ต้องมีbrowser
6. **[เสนอ]** strictCSVตรวจทั้งไฟล์ก่อนinference/totalunknownได้; checkpointsคือstagedchunksที่มีhash+rowmap; partialไม่ได้ใช้แทนinfrastructurefailure
7. **[เสนอ]** snapshotผลใช้commit_seqแทนmaxrowเพราะchunksอาจจบไม่เรียง; reviewfilters/exportตรึงreviewrevisionหรือmembershipไม่ให้งานเปลี่ยนระหว่างแบ่งหน้า

## 5. เอกสารอ้างอิงภายนอกและสกิลที่ใช้

เปิดเอกสารผู้พัฒนาอย่างเป็นทางการเพื่อยืนยันหลักการทางเทคนิควันที่29ตุลาคม2026 ไม่ได้ใช้แทนข้อกำหนดartifact RF36

- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/): พิจารณาเครื่องมืองานเบื้องหลังแยกสำหรับheavycomputation
- [Redis XAUTOCLAIM](https://redis.io/docs/latest/commands/xautoclaim/): reclaimownershipของpendingstreamentries ไม่ให้exactly-onceผลระบบเอง
- [Redis persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/): AOF/RDBมีtradeoffs; ใช้ประกอบledger/recoverydesign
- [scikit-learn Model persistence](https://scikit-learn.org/stable/model_persistence.html): trustedartifactและdependencycompatibility; หน้าstableปัจจุบันไม่ได้แปลว่าให้upgradebundle1.8.0
- [PostgreSQL Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html): ใช้เป็นฐานออกแบบtransaction/concurrency
- [Docker Compose in production](https://docs.docker.com/compose/how-tos/production/): productionconfigurationและsingle-serverdeployment
- [Supabase Postgres Best Practices](C:/Users/noppa/.codex/plugins/cache/openai-curated-remote/supabase/1.0.0/skills/supabase-postgres-best-practices/SKILL.md): อ่านreferencesเรื่องFK/compositeindexes/keysetpagination/shortclaimwithSKIPLOCKEDเพื่อออกแบบPostgreSQLทั่วไป; ไม่ได้เสนอเปลี่ยนเป็นบริการSupabase

## 6. ขอบเขตไฟล์ที่สร้างในรอบนี้

สร้างเฉพาะโฟลเดอร์เอกสาร `docs/plans/webapp_dev_review_2026-10-29/` ในpathหลักของผู้ใช้ มีแผนเทคนิค Backlog Markdown/JSON หลักฐานและรายงานตรวจความครบถ้วนร่าง ไม่แก้ต้นฉบับmasterplan/traceability/ZIP/handoff/legacyapp/researchartifacts

ผลตรวจท้ายรอบอยู่ใน [DOCUMENT_CHECK_REPORT.json](./DOCUMENT_CHECK_REPORT.json): JSON parseผ่าน, dependencyไม่มีวงจร, mappingครบ28/12/30, ไม่พบlocal linkขาดหรือตารางจำนวนคอลัมน์ผิด, JSONexamples3ชุดอ่านได้ และrecheckZIP60ไฟล์/manifest59รายการตรงทั้งหมด รายงานนี้ตรวจเฉพาะความครบถ้วนเอกสาร ไม่ใช่ผลทดสอบapp/model/API/deployment
