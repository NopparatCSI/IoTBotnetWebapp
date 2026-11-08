# Backlog และเกณฑ์ตรวจรับ — Dev review v1

วันที่ 29 ตุลาคม 2026 · **[เสนอ] ทุกงานยังไม่เริ่ม implement** · อ่านคู่กับ [แผนเทคนิค](./TECHNICAL_PLAN_DRAFT_TH.md)

## วิธีแจกงานและอ่านประมาณการ

- PO = เจ้าของระบบ/ผลิตภัณฑ์, FE = Frontend, BE = Backend, M = ML/Extractor, O = Operations, QA = ผู้ทดสอบ/ตรวจรับ, Network = ผู้ดูแลเครือข่าย, Analyst = ผู้ตรวจคำเตือน
- Owner เป็นบทบาทหลักหนึ่งบทบาท; contributors และ source mapping อยู่ใน [BACKLOG_DRAFT.json](./BACKLOG_DRAFT.json) ต้องมอบหมายคนจริงก่อนเริ่ม
- dependencies หมายถึงเงื่อนไขก่อนรับงานเสร็จ/เชื่อมจริง; FE ออกแบบและทำด้วย approved fixtures หลัง P0 ได้โดยไม่ต้องรอ backend ทุกงานเสร็จ
- effort เป็น person-days, 1 วัน = 6 ชั่วโมงมุ่งเน้น รวม review/tests ของงาน; ไม่ใช่วันปฏิทิน ไม่รวมจัดหาเครื่อง รอ/เก็บข้อมูลและ labels เวลาติดตาม pilot ฝึกโมเดล และวิจัยสูตร extractor ใหม่
- ช่วงประมาณเป็นข้อเสนอที่ต้อง re-estimate หลัง P0 และ benchmark แรก สมมติองค์กรเดียว/siteเดียว และทีมตามข้อ14ของแผนหลัก ไม่มีการจองทีม/กำหนดเสร็จในรอบนี้
- รหัส AC01–AC30 คือ checklist เดิมลำดับ C01–C30; งานเดิม C01–C08 ยังคงเป็น task IDs คนละ namespace ทุก AC ยังไม่ตรวจ implementation

## Effort ตามระยะ

| ระยะ | จำนวนงาน | Effort (person-days) | เงื่อนไขสำคัญ |
|---|---:|---:|---|
| P0 | 4 | 11–19 | scope/contracts/decisions ไม่รวมลงระบบ |
| P1 CSV | 16 | 62–103 | รวม auth, jobs, worker, UI, export, rollback, restore และ acceptance |
| P0+P1 | 20 | **73–122** | CSV รุ่นแรกครบขอบเขต; ไม่แปลงตรงเป็นจำนวนสัปดาห์ |
| P2 PCAP | 5 | 28–54 | อิงว่าหา recipe/reference ได้; research no-go แยกจาก engineering |
| P3 Live shadow | 7 | 36–63 | หลัง P2 ผ่าน; มี network/sensor access และ resource targets |
| P4 preparation + pilot | 3 | 15–26 | T33 ต้องเริ่มก่อน evaluate/aggregation ไม่รอ live จบ; ไม่รวมระยะสังเกตจริง |
| P5 upgrade | 3 | 18–34 | อิงว่ามี candidate/AE artifacts และ independent evaluation พร้อม |
| รวมกรอบทั้งหมด | 38 | **170–299** | เป็น engineering envelope; ไม่ใช่คำมั่นส่ง live/AE ภายในกรอบนี้ |

แผนเต็มมีงานด้านความต่อเนื่องและการกู้คืนมากกว่าเว็บแสดงผลทั่วไป ถ้าต้องลดเวลา ให้แบ่ง CSV internal demo เป็น milestone ภายในก่อน P1 gate โดยติดป้ายว่า auth/recovery/acceptance ส่วนใดค้างอยู่; ห้ามเรียก milestone นั้นว่าระบบผ่านเกณฑ์ CSV ทั้งหมด

## รายการงานพร้อมแจก

### P0 — ตรึงแผนก่อนพัฒนา

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T01 ตรึงขอบเขต CSV, decision register และเกณฑ์ล่วงหน้า | PO | — | 3–5 | Scope/decision register; ML owner ระบุ bundle ทดลองและเหตุผลก่อน inference; ตั้งเป้าหมาย CSV/load และแผนสำรวจ capture โดยไม่เลือกจาก EVAL; ไม่มีการ activate ในงานเอกสาร |
| T02 สัญญา API/state/สิทธิ์และจำนวนแถว | BE | T01 | 3–5 | Reviewed OpenAPI/JSON Schema draft + state/error/counter examples; reference 4 endpoints ไม่เสีย compatibility; full validator ก่อน freeze implement contract |
| T03 แผน reuse legacy และ wireframes ทุก state | FE | T01 | 3–5 | Wireframes upload→job→result→review→export และ model/health; loading/empty/error/partial/forbidden; แผนคัดลอก components พร้อม provenance ไม่ใช้ Detector/scaler เดิม |
| T04 Storage/retention/backup และ environment design | O | T01 | 2–4 | Data classes/quotas/retry window/RPO/RTO/holds/deletion journal และ target environment มี owner/decision; ไม่มีการรับข้อมูลจริงก่อนนโยบายที่จำเป็นตกลง |

### P1 — CSV + RF36

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T05 โครงแอปใหม่และ build/runtime separation | O | T02, T04 | 3–5 | แอปใต้ path ที่ตกลง; API/validation/RF worker images แยก; RF exact pins/import path; CI build/typecheck; ไม่มี dependency เว็บปะปน research requirements |
| T06 Auth/session และ resource scope | BE | T02, T05 | 4–7 | Login/logout/expiry/revoke/CSRF; tests ข้าม job/file/review/export scope ไม่ได้; viewer/analyst/admin แยก; logoutไม่หยุดacceptedjob |
| T07 Logical schema สู่ migrations และ private files | BE | T02, T04, T05 | 4–7 | Migrations/constraints/indexes; streamed upload+checksum+durable finalize; ไม่มี arbitrary path/static file access; orphan cleanup/retention holds; counters schemaไม่ปัดscore/cut |
| T08 RF36 adapter, registry และ readiness | M | T01, T02, T05 | 4–6 | ต้องมี bundle decision ก่อน real inference; target Linux image โหลดคู่ hash/cut/schema/runtime ผ่าน; reference/golden parity; class order/ties/float32/float64/ไม่มีAEscaler |
| T09 Full-file CSV validation และ staging | BE | T02, T07 | 4–7 | Header raw duplicate/mapping/115ครบ; strictก่อนpredict/skipinvalidoptin; allinvalid/headeronly/malformed failed; finitefloat32/negativecovariance/row index ledger; total unknownไม่สร้างเปอร์เซ็นต์ |
| T10 Outbox, Redis dispatch และ ledger reconciliation | BE | T07 | 4–7 | Acceptedหลังpayload+DBcommit; publish crashส่งซ้ำได้; Redisหายrebuildจากunfinishedwork; admissionbudget/ack/durablefailure testsผ่าน |
| T11 Chunk worker, fencing, checkpoint, cancel/retry | BE | T08, T09, T10 | 5–8 | Crashก่อนcommit/หลังcommitก่อนackไม่ซ้ำ; stale lease/generation commitไม่ได้; cancelทุกรัฐพร้อมrace test; retryattemptเดิมsnapshot/ไม่rewritecommittedchunks; counts reconcile |
| T12 Results query API และ synchronous gateway | BE | T06, T11 | 4–7 | GETread-only; filters/keyset snapshot; sync1–1000all-or-nothing422; worker-backed boundedwait503/retrykey; reference response/error schemasผ่าน; boundaryscore>=cut |
| T13 Frontend routes, session และภาพรวม | FE | T03, T06, T12 | 3–5 | Deep-link/reload/auth transitions; summaryจากserver/as_of; userไม่เห็นข้อมูลนอกscope; แยกno-alert/invalid/unavailable/stale |
| T14 Frontend upload/validation/job history | FE | T03, T09, T11, T13 | 4–6 | Uploadกับvalidationprogressแยก; Idempotency-Keyป้องกันกดซ้ำ; previewไม่อ้างทั้งไฟล์ผ่าน; cancel/retryตามallowedactions; reloadตามงานเดิม |
| T15 Frontend results/detail/review states | FE | T03, T12, T13, T16 | 4–7 | Serverpagination/filter; closedbenign+alertแสดงถูก; no-labelไม่มีmetrics; no-timeใช้rowindex; featureexpired/errorไม่0; reviewrevisionconflictและkeyboardflow |
| T16 Row review revisions และ audit | BE | T06, T12 | 3–5 | Append review revisions/optimistic concurrency; workflowแยกdisposition; immutablepredictions; auditactor/scope/request; feedbackไม่retrain/ปรับcut |
| T17 Filtered export พร้อม result snapshot | BE | T07, T12, T16 | 3–5 | Exportjobตรึงquery/highwatermark/modellineage; ตรวจสิทธิ์ตอนdownload/expiry/revoke; metadataformulaescapedโดยไม่เปลี่ยนfeatureตัวเลข; reportpartial/labelcoverage |
| T18 E01a: install/activate/rollback สำหรับ CSV | BE | T06, T08, T11 | 3–5 | Trustedinstall/preload/CASrevision/audit; failedloadactiveเดิม; queued/runningjobsคงsnapshot; rollbackเป็นrevisionใหม่ ผลเก่าไม่ถูกแก้ |
| T19 CSV health/retention/backup และ restore drill | O | T04, T07, T10, T11, T18 | 4–6 | Liveness/admission/inference/freshnessแยก; oldestpending/capacity visible; restoreDB+files+bundleบนเครื่องแยก+deletionjournal+reconcileงานผ่านตามRPO/RTOที่ตกลง |
| T20 CSV acceptance และ legacy separation regression | QA | T14, T15, T17, T18, T19 | 6–10 | End-to-endจริงทุกcriticalcaseในแผนข้อ14; ปิดbrowserแล้วpersistผลต่อ; security/recovery/bundle switch/rollback/restore/countsผ่าน; เก็บevidenceแต่ละAC; POรับscopeprototype |

### P2 — PCAP replay และ compatibility

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T21 Capture survey และตรึง extractor recipe | M | T01 | 5–10 | Capture scope/สูตร/หน่วย/direction/decay/clock/state/warm-up/toleranceพร้อมreference; สำรวจเริ่มP0ได้; ไม่มีreferenceต้องบันทึกno-goไม่เดา |
| T22 Extractor implementation และ numeric golden | M | T21 | 10–20 | Golden capture+independentexpectedfeatures; per-featuretoleranceตกลงก่อนดูผล; sharedstate/warm-up/reset/packetorderครบ; effortไม่รวมวิจัยrecipeใหม่ |
| T23 Replay worker/API/UI ด้วย capture time | BE | T20, T22 | 5–8 | PCAPprivateupload/job isolation/resource limits; virtualclockจากcapturetimestamps; persistedresults/state/epoch; browserไม่เป็นตัวเดินreplay |
| T24 Device registry/observations และ metadata provenance | BE | T21, T07, T12 | 3–6 | InternaldeviceID/observation source/validity/confidence; unknownได้; no inventedIP/MAC/time; manualmetadataติดlabelและscope |
| T25 Extractor/replay/live-path parity gate | QA | T22, T23, T24 | 5–10 | Captureเดียวหลายreplayspeeds/live simulator; numericfeaturesและdecisionตามเกณฑ์; statecheckpoint/restart/gap/warm-up; ไม่ผ่านให้หยุดCSV |

### P4 preparation — กำหนด protocol ล่วงหน้า (เริ่มได้ตั้งแต่ P0/P2)

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T33 Preregister pilot/incident quality protocol และ label plan | M | T01, T21 | 3–6 | เริ่มP0/P2ก่อนเลือกaggregation/evaluate; independentlabels/targetpopulation/recall/falsealertsperdeviceday/delay/support/absence/scope/rolesและstoprulesมีtimestampก่อนดูpilotผล |

### P3 — Live shadow

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T26 Sensor credentials/session/batch contracts | BE | T06, T25 | 4–7 | Serverissuedsessionตรึงbundle/policy/schema/recipe; sensorcredentialsจำกัดscope; digest/sequence/epochidentity; duplicatekeychangedpayload409; rotate/revoke/crosssessiontests |
| T27 Continuous sensor service และ bounded spool/state | M | T22, T26 | 7–12 | Supervisedcapture/extractorต่อเนื่องปิดbrowser; boundedspool/fsdurability/retrysameIDs; contextowner/statecheckpointหรือnewepochwarm-up; loss/dropcountersไม่เงียบ |
| T28 Durable ingest/backpressure/live queue budgets | BE | T10, T26 | 5–8 | Receiptหลังpayload+DBcommit; retryไม่ซ้ำ; ack/admission/reject/quota; live/csv/replayแยกbudgets; queue/spoolfullแจ้งdegraded+gaps |
| T29 Stream inference และ session version boundary | BE | T11, T18, T27, T28 | 4–7 | Livebatchidempotent/pinnedsnapshot; latebatchsessionเก่ายังคู่รุ่นเดิม; workerfencing/epochs; model switchไม่resetextractorhistory |
| T30 Incident aggregation และ review workflow | BE | T16, T25, T29, T33 | 5–10 | Validatedtimestampedwindow/cooldown/latenesspolicy; watermark/lateevidence/versionboundary; duplicateไม่เพิ่มincident/evidence; rowvsincidentแยกและreviewไม่เป็นgroundtruthอัตโนมัติ |
| T31 Sensors/devices/live health screens | FE | T13, T24, T28, T29 | 4–7 | Heartbeat/lastcapture/received/processedต่างกัน; warm-up/offline/unknown/degraded/alertแยก; queueage/drops/gaps; ไม่มีcoverage%เมื่อไม่รู้ตัวหาร |
| T32 Shadow load/failure/continuous acceptance | QA | T27, T28, T29, T30, T31 | 7–12 | วัดtargetload/peak/p95/RAM/end-to-end; ปิดbrowserทุกเครื่อง; faultinjectloss/restart/duplicates/late/RedisDBstorageunavailable; recoveryและcoverageตามtargetพร้อมevidence |

### P4 — Pilot ตาม scope

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T34 Pilot evaluation และ usability | QA | T25, T32, T33 | 7–12 | Independentlabels+support+coverage/worstdevice; reviewedsubsetไม่แทนทั้งtraffic; usabilityผู้ใช้จริง; software/ML/opsผลแยก; ไม่ผ่านจำกัดscopeหรือno-go |
| T35 Pilot operations hardening/runbooks/acceptance | O | T19, T34 | 5–8 | Access/rotation/retention/restore/recoverydrillบนtargethost; runbooks/owner/oncall+qualifiedscope sign-off; ไม่มีautomaticblocking |

### P5 — Candidate/AE ภายหลัง

| งาน/สิ่งส่งมอบ | Owner | ก่อนรับเสร็จ | วันคน | เกณฑ์ตรวจรับ |
|---|---|---|---:|---|
| T36 E01b: rollout/rollback ขั้นสูง | BE | T18, T29, T35 | 4–7 | Preloadหลายruntime/routeตามbundle; sessionboundary+lategrace; currentjobsไม่rewrite; failedrollout/rollbackพร้อมretainedruntime/evidence; ไม่เพิ่มHAโดยนัย |
| T37 Candidate adapter/contract/qualification | M | T36, T33 | 6–12 | Immutablecandidateพร้อมschema/preprocessing/classes/score/cut/runtime/provenance; versionedAPIcompatibility+golden+independentqualitygateก่อนactivate; ไม่รวมฝึก/จัดlabelใหม่ในeffort |
| T38 AE detector และ combined-policy integration | M | T36, T33 | 8–15 | AEartifact/preprocessing/runtime/thresholdต้องมี; detectorcontractsแยก; OR/AND/BOTHvalidation/support+failuresemantics; ไม่ใช้AEscalerกับRF; ไม่รวมวิจัย/ฝึกAE |

## เชื่อม backlog เดิมครบ 28 งาน [จริง: มีรหัสในต้นฉบับ; เสนอ: mapping ใหม่นี้]

| งานเดิม | ชื่องานเดิม | งานร่างที่รับผิดชอบ |
|---|---|---|
| A01 | กำหนดbundleต้นแบบและสัญญาข้อมูล | T01, T02 |
| A02 | ออกแบบauthและสิทธิ์ไฟล์/งาน/ผล | T02, T06 |
| A03 | สร้างmodel registryและworker readiness | T05, T08 |
| A04 | สร้างCSV parserและvalidation | T02, T09 |
| A05 | สร้างjobs/queue/chunk storage | T02, T04, T07, T10, T11 |
| A06 | สร้างAPIทำนายและผลแบบpagination | T12, T17 |
| A07 | สร้างupload/jobs/results/detail UI | T03, T13, T14, T15 |
| A08 | สร้างreviewและaudit history | T03, T15, T16, T17 |
| A09 | ตรวจรับCSV end-to-end | T20 |
| B01 | สำรวจจุดcaptureและตัวตนอุปกรณ์ | T01, T21, T24 |
| B02 | ตรึงextractor recipe/schema/clock/state | T21 |
| B03 | พัฒนาตัวสกัดและgolden capture | T22 |
| B04 | สร้างreplay jobsด้วยcapture time | T23 |
| B05 | ตรวจreplayและinference consistency | T25 |
| C01 | สร้างsensor/session registryและauth | T26 |
| C02 | ออกแบบbatch schema/idempotency/sequence | T26 |
| C03 | สร้างcapture/extractor serviceต่อเนื่อง | T27 |
| C04 | สร้างingest queue/ack/retry/backpressure | T28 |
| C05 | เชื่อมworkerกับstream sessions | T29 |
| C06 | สร้างsensor/queue/worker health dashboard | T31 |
| C07 | สร้างevent aggregationและreview workflow | T30 |
| C08 | Load/recovery/continuous shadow tests | T32 |
| D01 | กำหนดSLO/ML/ภาระคำเตือนตามscope | T01, T21, T33 |
| D02 | ประเมินpilotด้วยข้อมูลที่ตรวจยืนยัน | T34 |
| D03 | ตรวจสิทธิ์backuprestoreและคู่มือปฏิบัติงาน | T04, T05, T19, T35 |
| E01 | สร้างinstallation/activation/rollbackของbundle | T18, T29, T36 |
| E02 | เพิ่มcandidateใหม่ผ่านadapterและqualification | T37 |
| E03 | เพิ่มAEเป็นdetectorแยกเมื่อมีผลประเมิน | T38 |

E01 ถูกกระจายเป็น T18 (E01a/CSV), T29 (session boundary) และ T36 (E01b/advanced rollout) จึงไม่มีวงจรรอ A09 ก่อนทำ rollback ที่ A09 ต้องตรวจ D03 เริ่ม T04/T05/T19 และตรวจเต็ม T35; B01/D01 ส่วนสำรวจและตั้งเกณฑ์เริ่มก่อน CSV เสร็จได้

## เชื่อมงานเพิ่ม N01–N12 จาก traceability

| รหัส | งานร่าง |
|---|---|
| N01 | T03, T24 |
| N02 | T05, T08 |
| N03 | T02, T06 |
| N04 | T10, T28 |
| N05 | T11, T29 |
| N06 | T02, T09, T11, T14 |
| N07 | T12, T16, T17 |
| N08 | T27, T28, T32 |
| N09 | T04, T07, T19, T35 |
| N10 | T04, T05, T18, T19, T35, T36 |
| N11 | T03, T13, T14, T15, T20, T31, T34, T35 |
| N12 | T01, T21, T30, T33, T34, T37, T38 |

## เชื่อม checklist เดิม 30 ข้อ (ทุกข้อยังไม่ตรวจรับ)

| รหัสในร่าง / เดิม | สาระตรวจรับ | งานที่สร้างหลักฐาน |
|---|---|---|
| AC01 / C01 | เลือก bundle/ตรวจคู่ artifact-runtime โดยไม่เปลี่ยน reference | T01, T08, T20 |
| AC02 / C02 | ครบ115ชื่อ/ไม่ซ้ำ/headerสลับคืนถูก/metadataแยก | T02, T09, T14, T20 |
| AC03 / C03 | invalid/null/bool/NaN/Inf/overflow ไม่เติม0หรือbenign | T02, T09, T14, T20 |
| AC04 / C04 | saved pipeline115inputs ไม่มีAEscaler/ตัด85เอง | T05, T08, T20 |
| AC05 / C05 | API-reference parity รวม>=และclosedbenign+alert | T12, T15, T20 |
| AC06 / C06 | lineage/thresholdเต็ม/hex round-trip | T07, T08, T11, T12, T17, T20 |
| AC07 / C07 | chunks/progress/partial/error/cancel/restart/counts | T02, T09, T10, T11, T14, T20 |
| AC08 / C08 | ไม่มีlabelsไม่แสดงAccuracy/Recall/FPRปลอม | T03, T12, T13, T15, T17, T20 |
| AC09 / C09 | resource permission/trustedmodel/data downloads | T02, T04, T05, T06, T07, T13, T16, T17, T20, T35 |
| AC10 / C10 | reviewแยกworkflow/prediction/ไม่มีretrainเอง | T03, T15, T16, T20, T30 |
| AC11 / C11 | extractor recipe/units/clock/state | T21, T22, T25 |
| AC12 / C12 | numeric golden features ตามtoleranceล่วงหน้า | T22, T25 |
| AC13 / C13 | capture-time replay/live-path parity | T23, T25 |
| AC14 / C14 | warm-up/reset/restart/historyขาดประเมินไม่ได้ | T22, T23, T25 |
| AC15 / C15 | device identity/source/validity/confidence/unknown | T03, T24, T25, T31 |
| AC16 / C16 | capture scope/passiveและมองเห็นเป้าหมายจริง | T21, T26, T32 |
| AC17 / C17 | ปิดbrowserแล้วยังcapture/infer/persist | T27, T29, T32 |
| AC18 / C18 | sessionตรึงbundle/policy/schema ไม่รับoverride | T26, T29, T32 |
| AC19 / C19 | duplicate/late/gap/epochไม่มีผลซ้ำ | T26, T28, T29, T30, T32 |
| AC20 / C20 | loss/offline/queuefull/workererrorมีhealthตรงจริง | T27, T28, T31, T32 |
| AC21 / C21 | extractorstateownership/recovery/warm-up | T22, T27, T32 |
| AC22 / C22 | end-to-end load/peak/latency/RAM/rate | T32 |
| AC23 / C23 | incident policy quality/falsealerts/delay/recall | T30, T32, T33, T34 |
| AC24 / C24 | retention/backup/restore/logging/sensorrights | T04, T06, T07, T10, T19, T20, T32, T35 |
| AC25 / C25 | immutablebundleครบcontract/runtime/provenance | T08, T18, T20, T36, T37, T38 |
| AC26 / C26 | switchระหว่างงานค้างไม่เปลี่ยนงานและผลเก่า | T11, T18, T20, T29, T36 |
| AC27 / C27 | readiness/golden/rollbackก่อนรับรุ่นใหม่ | T05, T08, T18, T19, T20, T36, T37, T38 |
| AC28 / C28 | protocolก่อนevaluate/ไม่ใช้EVALเลือกcut | T01, T20, T21, T33, T34, T37, T38 |
| AC29 / C29 | AEpreprocessing/policyและcombinedvalidation | T38 |
| AC30 / C30 | ผู้ดูแลรับทราบqualification/scope/ข้อจำกัด | T01, T20, T33, T34, T35, T37, T38 |

สำหรับ CSV ให้ AC29 เป็น not applicable พร้อมเหตุผลว่า AE ยังไม่รวม; AC11–23 ส่วน PCAP/live ไม่ได้ผ่านเพียงเพราะ P1 ผ่าน AC25–30 ที่เกี่ยวกับ candidate/pilot ต้องตรวจซ้ำใน scope ใหม่ ห้ามใช้ผลทดสอบ CSV เหมารวมทั้งระบบ

## Gate evidence และ Definition of Done

ทุกงานต้องมี owner/reviewer ที่เป็นคนจริง, contract/version ที่ใช้, diff หรือสิ่งส่งมอบ, test cases ที่สัมพันธ์กับ acceptance, environment/image/config hashes, ผลผ่าน/ไม่ผ่าน, known limitations และลิงก์หลักฐาน สิ่งที่ตรวจด้วย synthetic ต้องติดป้าย synthetic; ห้ามเขียนว่า production qualified จากการผ่าน contract tests

แต่ละ gate มีใบตรวจรับ: gate_id, task_ids, AC IDs, scope, protocol version/กำหนดก่อนวัด, tested_at UTC, tester, target environment, dataset/label provenance, bundle/model/schema/policy hashes, counts/load/fault scenario, outcome, unresolved issues, owner sign-off ไม่ติ๊กผ่านจากเอกสารรอบนี้

Critical path CSV โดยย่อ: T01→T02/T04→T05/T07/T08→T09/T10→T11→T12/T16→T14/T15/T17 และ T18→T19→T20 งาน UI ใช้ fixtures หลัง T03 ออกแบบคู่ขนานได้ แต่รับเสร็จเมื่อเชื่อมจริง ส่วน P2 ต้องผ่าน T25 ก่อนเปิด live และ T33 ต้องได้ protocol ก่อน T30/T34 ไม่เลือก window/threshold จากผล pilot ย้อนหลัง

## สิ่งที่ยังไม่แจก implementation ในรอบนี้

ทุกงานเป็น proposed_not_started; ไม่มี migration, install, model load, sensor start หรือ activation ที่ได้รับการดำเนินการในรอบวิเคราะห์นี้ การจัดทำ JSON/Markdown เป็นเพียงเอกสารเพื่อพิจารณาร่วมกัน
