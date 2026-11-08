# ร่างแผนเทคนิค Web App ตรวจทราฟฟิก IoT + RF36

วันที่ 29 ตุลาคม 2026 · Dev review v1 · รอพิจารณาก่อนเริ่มพัฒนา

เอกสารนี้เป็นผลส่งมอบด้านการวิเคราะห์และออกแบบเท่านั้น งานพัฒนาใน backlog ทุกงานยังเป็น `proposed` ไม่ได้แก้โค้ดแอป ติดตั้ง dependency เปิดบริการ โหลดโมเดล ทำนายใหม่ ฝึก ปรับ threshold หรือเลือก active bundle ในรอบนี้

เอกสารประกอบร่างนี้: [Backlog และเกณฑ์ตรวจรับ](./BACKLOG_AND_ACCEPTANCE_TH.md) · [Backlog แบบ JSON](./BACKLOG_DRAFT.json) · [ขอบเขตหลักฐานที่ตรวจ](./EVIDENCE_AND_LIMITS_TH.md)

## 1. วิธีอ่านและข้อสรุป

- **[จริง]** อ่านหรือคำนวณตรวจจากไฟล์ในรอบนี้ ระบุรหัสแหล่งอ้างอิงในตารางหลักฐาน; ถ้าเป็นผลทดสอบเดิมจะเขียนว่า “รายงานเดิมระบุ” ไม่ถือว่ารันซ้ำแล้ว
- **[เสนอ]** การออกแบบของทีมสำหรับพัฒนาต่อ ยังไม่ implement และยังไม่ใช่การตัดสินใจของเจ้าของระบบ
- **[ค้าง]** ต้องยืนยัน ตัดสินใจ หรือทดสอบภายหลัง ไม่สมมติว่าใช้ได้

**[เสนอ] คงลำดับ CSV + RF36 → PCAP replay → Live shadow → Pilot ตาม scope → candidate/AE ภายหลัง และคง stack ที่ตั้งต้นมา** โครงการเดิมใช้ต่อด้านรูปแบบหน้าจอและแนวทาง FastAPI ได้ แต่ต้องสร้างระบบงานถาวรและเส้นทาง RF36 แยก การปิด browser/logout ไม่ใช่คำสั่งหยุด job หรือ sensor

**[จริง]** เอกสารแผนหลักและ traceability ครอบคลุมประเด็นสำคัญแล้ว แต่ยังไม่ใช่ API/state/database specification ที่แจกงานได้ทันที ชุดส่งต่อมี reference inference และ API proposal ไม่ได้มี HTTP/jobs/auth/queue/database ของระบบใหม่นี้ [S01–S06]

**[เสนอ] CSV รุ่นแรกเป็นเครื่องมือทดลองเพื่อช่วยผู้ตรวจผล** มี upload → full validation → background inference → results → review → export/history พร้อม auth/audit/health/restore ห้ามอ้างว่าซอฟต์แวร์เสร็จแล้วเท่ากับโมเดลผ่าน production

## 2. ข้อเท็จจริงที่ใช้เป็นฐาน

| หัวข้อ | สิ่งที่ตรวจพบ | ผลต่อการออกแบบ |
|---|---|---|
| [จริง] ชุดส่งต่อ | อ่าน ZIP ได้; 60 ไฟล์ตรง SHA-256 กับโฟลเดอร์สำเนา; manifest 59 รายการตรงกับเนื้อหา ZIP | ใช้ไฟล์สำเนาอ่านรายละเอียดได้; hash ยืนยันความตรงกัน ไม่ใช่ความน่าเชื่อถือหรือคุณภาพโมเดล |
| [จริง] RF36 | 11 คลาส; 3 fold bundles แยกกัน; `active_bundle_id=null`; ไม่มี AE | ห้าม ensemble/route ตามชื่อ device/เลือกตัวแรกเอง |
| [จริง] Input | schema `ML1-schema-v1`, 115 ชื่อไม่ซ้ำ | จัดลำดับตามชื่อที่ตรวจแล้ว ส่งครบเข้า saved pipeline |
| [จริง] Pipeline | `MaskMIH → RF`; transformer มี import path และ hash เฉพาะ | ไม่ใช้ Detector/scaler เดิม; แยก Python environment และ namespace |
| [จริง] Runtime | constructor ตรวจ Python patch และ 5 package versions แบบตรงกัน | ต้องสร้าง image และพิสูจน์ Linux parity ก่อนใช้; ยังไม่ได้ตรวจว่า image ปลายทางใช้ได้ |
| [จริง] Contract | synchronous JSON 1–1000 แถว; unknown fields ถูก reject; error/response schemas มี `additionalProperties=false` | metadata, jobs, request status และ HTTP error extensions ต้องอยู่นอก reference request/response หรือออก schema ใหม่ |
| [จริง] คุณภาพ | รายงาน RF36 เดิมไม่ผ่าน primary/practical ครบ; FP337/FN20 เป็นผลรวมสาม fold | หน้าโมเดล/รายงานต้องอ้าง cohort/fold และข้อจำกัด ห้ามอ้างเป็นผลของหนึ่งโมเดลบนทุก device |
| [จริง] Tests | รายงาน handoff บันทึก 14 contract tests; full OpenAPI validator และ HTTP/auth/queue/database tests เป็น false | เป็นหลักฐานเดิม ไม่ใช่การตรวจรับ Web App ในรอบนี้ |
| [จริง] Research reference | ไฟล์ CURRENT_RESEARCH_REFERENCE ยังระบุ parent_version=10 | deployment registry ของแอปแยกจาก reference วิจัย |

| Bundle ที่มีจริง [S05] | Threshold เต็ม | Hex ที่ต้อง round-trip ได้ |
|---|---:|---|
| rf36-inner_00-cal4-v1 | 0.5300000000000001 | `0x1.0f5c28f5c28f7p-1` |
| rf36-inner_01-cal4-v1 | 0.5333333333333334 | `0x1.1111111111112p-1` |
| rf36-inner_02-cal4-v1 | 0.6566666666666668 | `0x1.50369d0369d05p-1` |

## 3. ช่องว่าง/ข้อขัดแย้งที่ต้องแก้ในแผน

| ประเด็นจากไฟล์ | วิเคราะห์ | ข้อเสนอให้ตรึงในรอบออกแบบ |
|---|---|---|
| [จริง] แผนเก่า S03 ใช้ RF binary + AE และ BOTH/RF_ONLY/AE_ONLY | ขัดกับ RF36 ปัจจุบันถ้านำมารวมเป็นรุ่นแรก | ใช้ S05/S06 เป็น ML contract; เก็บแนวคิด AE เป็น P5 |
| [จริง] backlog เดิมวาง B01 หลัง A09 และ D01 หลัง C08 | สำรวจ feasibility/ตั้งเกณฑ์ช้าเกินไป | สำรวจ capture/ขอบเขตและตั้งเกณฑ์ตั้งแต่ P0; ไม่เปิด live ก่อน P2 |
| [จริง] traceability เสนอ E01a/E01b แต่ backlog JSON เดิมยังไม่มี | ถ้า A09 ต้องตรวจ switch แต่รอ E01 ที่รอ A09 จะเกิดวงจรในแผนใหม่ | แยก activation CSV ก่อน A09 กับ rollout live ภายหลังตาม backlog ร่างนี้ |
| [จริง] model input/response enums จำกัดสาม IDs และค่าคงที่ RF36/shadow/AE=false | เปลี่ยน joblib หรือเติม field แล้วอ้างว่า compatible ไม่ได้ | adapter ใหม่ + contract version/capability negotiation; ไม่แก้ handoff ต้นฉบับ |
| [จริง] Error schema เดิมมี code/message/request_id/details เท่านั้น | การเติม retryable/field_errors ที่ top level ขัด schema | เก็บสองค่าไว้ใน details ของ 4 reference endpoints; jobs API มี schema ของตนเอง |
| [จริง] OpenAPI เดิมตั้งชื่อ sessionAuth แต่ type=http/scheme=bearer เป็นตัวอย่าง ขณะที่แผนหลักเสนอ cookie | ชื่อ scheme ไม่ได้ทำให้เป็น cookie และยังไม่มี auth implementation | ตรึง cookie สำหรับ browser แล้วแก้ security scheme ในสเปกใหม่อย่างเปิดเผย; คง ML payload เดิม แยก sensor credentials |
| [ค้าง] แผนมี strict/skip_invalid แต่ไม่ครบทุก transition และ counter | cancel ระหว่าง validation หรือ parser พังอาจยังไม่รู้ total | ใช้ state/counter contract ในข้อ 7; total=null ได้ ห้ามสร้างเปอร์เซ็นต์ |
| [ค้าง] plan ใช้ทั้ง explicit bundle และไม่มี active แล้ว not-ready | ต้องแยก “โหลดได้” กับ “ได้รับอนุญาตรับงาน” | require deployment activation ใน scope ก่อนรับ inference; explicit bundle ต้องอยู่ใน allowed set ไม่ bypass admin |
| [ค้าง] API sync กับ worker แยก environment ยังไม่มีเส้นทางแน่นอน | ห้าม API เรียกโมเดลใน Python เดิม | API enqueue งาน sync แบบจำกัด + รอผลที่ worker บันทึก; timeout คืน unavailable พร้อม request reference ไม่มี fallback |
| [จริง] GET events เดิมทำนาย/บันทึก; README/API docs เรียก replay | ใช้แทน continuous capture/PCAP ไม่ได้ | legacy demo แยก; GET ใหม่อ่านผลล้วน |
| [จริง] docs/api.md เดิมกล่าว monotonic cursor แต่ implementation ใช้ time.time คำนวณตำแหน่ง | เอกสารไม่ตรงรายละเอียดเวลาในโค้ด | ไม่ยึดเวลา replay นี้เป็น capture/event time หรือ detection delay |
| [ค้าง] strict CSV เป็นข้อความ แต่ JSON contract รับ number | parser อาจแปลงผิด/เติมค่าเอง | ตรึง numeric grammar/encoding/metadata mapping/parser version; ห้าม bool/NaN/impute |
| [ค้าง] DB+files+queue ไม่ใช่ธุรกรรมเดียวกัน | accepted อาจสูญหายหรือผลซ้ำเมื่อ crash | staged durable file → DB receipt+outbox → queue; ledger/checkpoint/fencing ตามข้อ 8 |
| [ค้าง] qualification, readiness, active ใช้สถานะเดียวไม่ได้ | โหลดได้ไม่แปลว่าคุณภาพผ่าน | แยก 3 แกนและจำกัด prototype/shadow scope; active ไม่เปลี่ยน production flag |
| [ค้าง] export ขณะงานกำลังรัน | pagination/counts อาจเปลี่ยนระหว่างอ่าน | ตรึง result snapshot/checkpoint ให้ export; UI ระบุ as_of และ partial |

**[เสนอ] ไม่มีเหตุผลจากหลักฐานปัจจุบันให้เปลี่ยน stack หลัก** ความเสี่ยงสูงสุดของเส้นทาง live คือ extractor compatibility และ model quality ไม่ใช่ frontend framework

## 4. ใช้โครงการเดิมต่ออย่างไร

**[จริง]** อ่าน source files โดยตรงได้ แต่ Git status ของ `D:/ProjectFinal4Y` ถูกปฏิเสธเรื่อง ownership; ไม่เปลี่ยน Git configuration และไม่ยืนยันสถานะ branch/ไฟล์ที่แก้ค้างอยู่ อ่านเนื้อหาและออกแบบ reuse ได้ [S07–S10]

| ส่วนจริงในโครงการเดิม | ใช้ต่อ/ปรับ/สร้างใหม่ [เสนอ] | เหตุผล/ขอบเขต |
|---|---|---|
| frontend React/TS/Vite, style.css, Lucide, Plotly Chart | ใช้ visual patterns, table/dialog/focus handling; แยก components/routes | ไม่ต้องเปลี่ยน framework แต่ main.tsx ปัจจุบันรวม state/หน้าจอและ contract legacy ไว้ด้วยกัน |
| main.tsx api helper, polling, events array | สร้าง client/types/cache ใหม่; ใช้รูปแบบ fetch/error เป็นตัวอย่าง | polling ทุก 500ms สะสมทุก event ใน browser ไม่เหมาะกับผลขนาดใหญ่; เพิ่ม abort/backoff/stale/as_of |
| กราฟ anomaly แบบ log และการ์ด Normal | ปรับเป็น RF score [0,1] แบบ linear; “ไม่แจ้งเตือน” | threshold/score RF ไม่ควรใช้คำอธิบายและสเกลของ AE เดิม |
| หน้า experiment metrics | เก็บเป็น legacy research page แยก provenance | ไม่เอาผล IF/PCA/AE เดิมไปแสดงเป็นคุณภาพของ RF36/ไฟล์ผู้ใช้ |
| backend FastAPI, Pydantic, SQLAlchemy | ใช้แนวคิดโครงการ; สร้าง service modules `/api/v1` ใหม่ | ไม่มี auth/owner checks ใน routes ที่อ่าน; global RLock ไม่ใช่ cross-process concurrency control |
| Detector ใน src/iot_botnet/inference.py | ไม่ใช้เป็น RF36 adapter | โหลด scaler และใช้ score > threshold; ขัด saved pipeline/กฎ >= ของ RF36 |
| SQLite reviews/events/replays | คง legacy store; migration เป็นงานแยกถ้าจำเป็น | ไม่มี reviewer identity/history; looks_normal ไม่ใช่ confirmed ground truth |
| tests/test_api.py และ test_pipeline.py | ใช้เป็น legacy regression checklist | ไม่รันในรอบนี้; ไม่แทน tests ใหม่เรื่อง scope/worker/recovery |
| Dockerfile Python3.13 + frontend build, compose service เดียว | ใช้แนว multi-stage frontend; สร้าง Compose ใหม่แยก API/worker/DB/Redis/storage/proxy | RF36 ต้อง runtime ตรงรุ่น; ไม่ copy environment เดิมไปรวม |
| artifacts, experiments, raw data, active.json | คงแยกและอ่านเฉพาะเมื่อจำเป็น | ไม่เขียนทับผลวิจัย/active run เพื่อทำ prototype ใหม่ |

**[เสนอ] ตำแหน่ง implementation ในอนาคต:** `ML1byPlanE/webapp/` มี frontend/, backend/, worker/, contracts/, deployment/, tests/ และ README ของแอป; ไม่สร้างในรอบนี้ โค้ดหน้าจอที่เลือกจากโครงการเดิมจึงคัดลอกพร้อม provenance ภายหลัง หลีกเลี่ยงเติม web dependencies ลง requirements งานวิจัย และ mount handoff แบบ read-only เป็น root แยกเพื่อรักษา import path `src.experiments.rf_group_mask_v10.pipeline`

**[ค้าง]** เจ้าของระบบต้องรับรองว่าจะสร้างแอปใน path หลักนี้หรือทำ branch ใน repo เดิม; ข้อเสนอนี้เลือก path หลักตามคำสั่งล่าสุด การสร้าง repository/worktree/migration จริงยังไม่ทำ

## 5. สถาปัตยกรรมและ stack

ทุกองค์ประกอบในภาพเป็น **[เสนอ]** การเชื่อมต่อที่ยังต้องพัฒนา

```mermaid
flowchart TB
    User[ผู้ใช้] --> Proxy[HTTPS reverse proxy + React]
    Proxy --> API[FastAPI: auth / commands / read APIs]
    API --> Store[Private file storage]
    API --> DB[(PostgreSQL: ledger / results / audit)]
    DB --> Dispatcher[Outbox dispatcher + reconciler]
    Dispatcher --> Queue[Redis Streams: แยกชนิดงาน]
    Queue --> Validator[Validation / export worker]
    Queue --> RF[RF36 worker: pinned runtime]
    Store --> Validator
    Validator --> Store
    Validator --> DB
    Store --> RF
    Bundle[Immutable trusted bundles] --> RF
    RF --> DB
    PCAP[PCAP: P2] --> Replay[Replay + stateful extractor]
    Net[SPAN/TAP: P3] --> Sensor[Sensor service + bounded spool]
    Sensor --> Ingest[Authenticated ingest / receipts]
    Replay --> Ingest
    Ingest --> Store
    Ingest --> DB
    DB --> Aggregator[Event aggregation: P3]
    Aggregator --> DB
    DB --> API
```

| ส่วน [เสนอ] | การตัดสินใจ/ปัญหาที่แก้ | ผลต่อของเดิมและภาระดูแล |
|---|---|---|
| React + TS + Vite | ใช้ UI เดิมเป็นฐาน; route ตาม resource ID, API types จาก reviewed contracts; Plotly เฉพาะข้อมูลสรุป/กราฟ downsample | เก็บ toolchain เดิมในแอปใหม่ก่อน; ตรวจ lockfile/security ช่วง implement ไม่อัปเกรดตามเดา |
| FastAPI modular monolith | modules auth/files/jobs/results/reviews/registry/admin; HTTP ไม่ทำ inference ยาว | จัดการแอปเดียวก่อน ลดภาระ microservices; เพิ่ม schemas และ service tests |
| RF worker image แยก | Python3.11.15; numpy1.26.4; sklearn1.8.0; joblib1.5.3; scipy1.17.1; threadpoolctl3.6.0 | ไม่รวม torch/legacy scaler; pin image digest/adapter source; package ที่ใช้ queue/DB ต้องตรวจว่าไม่เปลี่ยน pins |
| Validation/export process | สแกน full file, staging, export; ไม่มี joblib loader | ป้องกัน parser/large CSV แย่ง API; Python/service dependencies แยก RF |
| PostgreSQL | source of truth ของ accepted work/result/version; SQLAlchemy + Alembic เป็นข้อเสนอ | เพิ่ม migration/backup/connection budgets; ไม่เปลี่ยน SQLite URL แล้วคาดว่าทำงานทันที |
| Redis Streams | consumer groups + explicit ack/reclaim; queue ส่งแค่ IDs ไม่ใส่ feature matrix | เพิ่ม AOF/persistent volume/monitoring; DB ledger ใช้ rebuild; ไม่มี exactly-once guarantee |
| Private storage | P1 Linux volume ที่ไม่อยู่ web root; API-mediated downloads; interface รองรับ object store | เริ่มไม่ต้องเพิ่ม S3 server; multi-host ค่อยใช้ object store + verify read-after-write/durability |
| Polling | เริ่มช่วงเสนอ 2–5s สำหรับ active job, backoff+jitter เมื่อผิดพลาด; หยุด polling เมื่อ terminal/ซ่อนหน้า | server snapshot เป็นหลัก; SSE ภายหลังพร้อม cursor/resume/auth ไม่ผูกอายุงานกับ connection |
| Linux + Compose + HTTPS proxy | แยก persistent volumes; health/restart/graceful stop/resource limits; public เฉพาะ proxy | single host ไม่มี HA; ต้อง restore drill ตาม RPO/RTO จริง |

**[เสนอ/อ้างอิงภายนอก]** การแยกงานคำนวณหนักออกจาก FastAPI process สอดคล้องกับ [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/). Streams reclaim ย้าย ownership ได้ แต่ผลไม่ซ้ำยังต้องออกแบบเอง ([Redis XAUTOCLAIM](https://redis.io/docs/latest/commands/xautoclaim/)). AOF/RDB เป็น persistence options ที่มี tradeoff; ไม่ถือว่าการเปิด persistence เพียงอย่างเดียวทำให้ accepted work ไม่มีวันสูญหาย ([Redis persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/)).

**[ค้าง]** เวอร์ชัน API/DB/Redis/OS/image digest, server CPU/RAM/disk, HTTP/file/row limits, chunk size และ concurrency ให้ตรึงหลัง dependency review และ benchmark บนเครื่องปลายทาง ไม่อนุมานความเร็วจาก model_bytes หรือจำนวนต้นไม้

## 6. Frontend: หน้าจอและ state contract

ทั้งหมดในส่วนนี้เป็น **[เสนอ]**; หน้า P2/P3 ไม่แสดง live data ปลอมใน CSV release

| Route/หน้า | ข้อมูลและ action หลัก | Loading/empty/error/partial/ไม่มีสิทธิ์ |
|---|---|---|
| /login | login/logout, session expiry, scope; ไม่มี public signup | กำลังยืนยัน/ยังไม่ login/ข้อมูลไม่ถูก/เครือข่ายขาด; session หมดให้กลับมา login แล้วอ่าน job เดิม |
| /overview | recent jobs, assessed/alert/invalid, reviews pending, readiness | skeleton; ยังไม่มีงาน → upload; stats บางส่วนผิดให้แยก panel; stale ระบุเวลาล่าสุด; scope ไม่พอไม่แสดง counts |
| /uploads/new | template115, file, metadata/label mapping, strict default, allowed bundle, preview | upload progress แยก validation; empty; 413/415/header mismatch; preview ไม่ใช่ผล full validation; analyst เท่านั้น |
| /jobs | filters owner/status/time-created/bundle, pagination | ไม่มีงาน/ไม่พบตามตัวกรองต่างกัน; error retry ไม่สร้าง job ใหม่; restricted scope |
| /jobs/:id | stage, bytes/rows scanned, attempts, checkpoint, counts, cancel/retry | total ไม่รู้ใช้ indeterminate; results บางส่วนเปิดได้พร้อมป้าย; cancel_requested ยังไม่ใช่ cancelled; 404/403 ไม่เผยชื่อไฟล์ |
| /jobs/:id/results | row index, assessment, score, alert, candidate, review; filters/server pagination/export | invalid แยก tab; partial snapshot/as_of; ไม่ใช้ error เป็น benign; ไม่มีผลยังประเมินไม่ได้; export permission แยก |
| /predictions/:id | input provenance, 115 features แบบแบ่งกลุ่ม, scores/threshold, model card, review history | feature หมดอายุระบุ expired ไม่ใช่ 0; no metadata → unknown; หลักฐานบางส่วนหาย → partial; ไม่มี RF local explanation ที่ตรวจแล้วไม่สร้าง top-causes |
| /review | row queue P1; assignment/workflow/disposition/comment/revisions | empty review queue ไม่เท่ากับปลอดภัย; optimistic revision conflict ให้ reload+เทียบ; offline save ไม่แสดงสำเร็จ |
| /models | installed/integrity/runtime/golden/active, fold/quality scope, activation history | ไม่มี active → not-ready; load failed ระบุเหตุผล; viewer อ่าน card, admin activate/rollback ด้วย reason+revision |
| /devices [P2] | internal ID, observation source, IP/MAC validity, confidence, asset metadata | unknown เป็นค่าจริงได้; CSV ไม่มี identity ไม่ auto-create; ไม่มีสิทธิ์อ่าน metadata ให้ซ่อนตาม field policy |
| /sensors, /live [P3] | session/capture scope, instance/epoch, heartbeat, drops/gaps, queue age, warm-up | ไม่มี sensor → setup guidance; offline/stale/degraded/partial เป็นคนละสถานะกับ no-alert; admin commands เท่านั้น |
| /health | API/DB/storage/Redis/worker last successful processing, quota, oldest backlog | API online แต่ inference unavailable ได้; probes หาย → unknown ไม่ green; ผู้ใช้เห็นข้อความอ่านง่าย, admin เห็น diagnostics |
| /exports, /audit [P1] | export lifecycle/expiry, who/what/when/reason/request ID | preparing/ready/failed/expired/revoked; โหลดซ้ำตรวจสิทธิ์; audit admin หรือผู้ได้รับสิทธิ์เฉพาะ |

**[เสนอ] กติกากลางของ UI:**

1. มี status badge เป็นข้อความ+สัญลักษณ์ ไม่พึ่งสี; แป้นพิมพ์/focus/aria-live สำหรับเปลี่ยน stage; route/deep link reload ได้
2. แยก `service_status`, `assessment_status`, `is_alert` เป็นคนละแกน ห้าม ternary error → normal
3. สำหรับ assessed: “แจ้งเตือน · รอผู้ตรวจยืนยัน” หรือ “ไม่แจ้งเตือน”; สำหรับ invalid/warm-up/offline: “ประเมินไม่ได้” พร้อมเหตุผล ไม่มี score หรือ benign label ปลอม
4. closed-set benign + alert แสดง “แจ้งเตือนจากคะแนนรวมโจมตี” พร้อม candidate ในฐานะข้อเสนอ; no-alert ไม่แสดง candidate ว่าเป็นชนิดโจมตีที่พบ
5. คะแนน 0.8 ไม่แสดงว่าโอกาสถูกโจมตี 80%; tooltip ระบุ 1−p(benign); rounding ใช้แสดงผลเท่านั้น
6. CSV ไม่มี event time ใช้แกน row index; uploaded_at เป็นเวลารับไฟล์ ไม่ใช่เวลาทราฟฟิก IP/MAC/device/event_time ขาดให้ null และระบุ source ของ metadata ที่ผู้ใช้เพิ่ม
7. ไม่มี labels ให้เฉพาะ counts/alert rate = alert/assessed พร้อมตัวหาร; invalid/unprocessed ไม่เข้า no-alert และไม่เข้า rate denominator
8. ใบรายงานติด prototype, bundle/policy, input checksum, time basis, as_of, partial status และ label coverage เสมอ

## 7. CSV workflow และนิยามสถานะ

ทั้งหมดเป็น **[เสนอ]** ที่ต้องทดสอบใน P1

### 7.1 รับไฟล์และ snapshot

1. POST /input-files ตรวจ auth/quota/content limits แบบ streaming → temporary generated object key → checksum/size → flush+durable finalize ก่อน commit file record; ไม่ใช้ filename ผู้ใช้เป็น path
2. Preview จำกัดจำนวนแถว เป็นผลแนะนำ mapping ไม่ใช่การรับรองทั้งไฟล์ Parser proposal เริ่ม UTF-8/UTF-8 BOM, comma, header required, CSV quoting ตามมาตรฐาน; encoding/delimiter อื่นต้อง reject พร้อมคำแนะนำหรืออนุญาตเป็น option ที่ versioned ภายหลัง
3. ผู้ใช้เลือก bundle ที่ active+allowed ใน scope และ policy strict/skip_invalid ก่อนสร้าง job; ไม่รับ threshold/path override
4. POST /analysis-jobs รับ file_id, bundle_id, mapping, invalid_policy, schema_version, client request key ตรวจ file ownership/readiness; snapshot ทุกค่าใน transaction พร้อม outbox แล้วตอบ 202
5. Snapshot มี file SHA, parser/mapping digest, adapter/contract version, bundle/model/cutoff/transformer/schema hashes, threshold_float64+hex, policy, allowed scope/owner และ activation revision; ไม่ไปอ่าน active ใหม่ทุก chunk

### 7.2 Full validation

- ตรวจ raw header ก่อน parser library จะ rename duplicate: ต้องพบ115featuresครบและไม่ซ้ำ; คอลัมน์เพิ่มต้องอยู่ metadata/label mapping ที่ยอมรับชัดเจน ไม่เดาจากตำแหน่ง/ไม่ลบทิ้งเงียบ
- CSV numeric cells แปลงด้วยกฎ decimal/scientific notation ที่ตรึงไว้; trim whitespace รอบตัวเลขตาม parser version; ไม่รับ thousands separators ตาม locale, bool tokens, empty/null/NaN/Inf หรือค่าไม่ finite หลัง float32; ค่า covariance/pcc ติดลบไม่ผิดโดยตัวมันเอง
- เก็บ record ordinal เริ่ม1หลัง header เป็น `row_index`; CSV ที่มี quoted newline อาจไม่ตรง physical line number จึงเก็บ source line/byte span แยกเพื่อช่วยแก้ไฟล์
- Validation เขียน canonical staged chunks แบบ immutable มี row indices/digest/parser version ไม่มี scaler/clip/impute; 115ค่าเข้า runtime ยังคงครบ แม้ MaskMIH จะ mask30ภายหลัง
- strict: สแกนทั้งไฟล์ก่อน inference; มี invalid ใดให้ failed พร้อม ledger และ assessed=0; valid rows ที่ไม่ประมวลผลยังเป็น unprocessed
- skip_invalid: เป็น opt-in; รุ่นแรกเสนอให้สแกนทั้งไฟล์ก่อน inference เช่นกัน ลด state ซ้อน; process valid rows หลัง scan เสร็จ ถ้ามี invalid ให้ partial_completed ไม่ใช่ completed
- malformed quoting/header/encoding หรือ structure กู้แถวต่อไม่ได้ให้ file-level failed แม้เลือก skip_invalid; header-only/ไม่มี valid rows ให้ failed ไม่เรียกสำเร็จ
- label validation แยก input validation; label ที่อ่านไม่ได้ไม่แปลงเป็น benign และไม่นำมาประเมิน metrics; P1 เก็บ provenance ได้แต่ยังไม่ต้องมี evaluation UI เต็มรูปแบบ

### 7.3 State และ counters

`queued → validating → running → completed | partial_completed | failed`

`queued | validating | running → cancel_requested → cancelled`

| State | เงื่อนไข/ข้อมูลที่ API ต้องส่ง |
|---|---|
| queued | accepted durable แล้ว; มี snapshot/outbox, อาจยังไม่ dispatch |
| validating | phase_progress มี bytes_read/bytes_total/rows_scanned; total_rows=null จนสแกนครบ |
| running | full validation จบและมี valid rows; inference progress จากผล chunk ที่ commit แล้ว |
| completed | total>0, assessed=total, invalid=0, unprocessed=0, ไม่มี unfinished work |
| partial_completed | skip_invalid, assessed>0, invalid>0, unprocessed=0, validทุกแถวถูกประเมินแล้ว |
| failed | fatal validation/runtime/infrastructure/retry exhausted; เก็บผล committed ถ้ามี, error_code และ retry eligibility |
| cancel_requested | ขอหยุดแล้ว; ไม่มีการรับรองว่ากำลังคำนวณหยุดทันที; หยุด schedule งานใหม่ |
| cancelled | ไม่มี worker ที่มีสิทธิ์ commit ต่อแล้ว; เก็บ assessed/invalid และส่วนที่ยังไม่ทำ |

Counters: `rows_scanned`, `validated_valid_rows`, `invalid_rows`, `assessed_rows`, `alert_rows`, `no_alert_rows`, `unprocessed_rows`; เมื่อ total ทราบต้องมี `total_rows = assessed_rows + invalid_rows + unprocessed_rows` และ `assessed_rows = alert_rows + no_alert_rows`. valid เป็นผล validation ไม่ใช่ assessed จึงห้ามนำสองตัวนี้บวกซ้ำ

ถ้า parser หยุดก่อนรู้ total ส่ง total/unprocessed=null พร้อม known_rows/scanned_bytes และ completeness=unknown; ไม่สร้างจำนวนคงเหลือหรือ 100% ขึ้นเอง ทุก terminal state ต้องมี counts ที่ตรวจเทียบได้ตามขอบเขตที่อ่านสำเร็จ

### 7.4 Cancel และ retry

- Worker คำนวณนอก DB transaction; ก่อน commit lock job/work unit ตรวจ cancel flag, attempt generation และ lease token อีกครั้ง ถ้า cancel มาก่อน ให้ discard ผล chunk ที่ยังไม่ commit; ถ้า chunk commit ก่อน cancel ผลนั้นคงอยู่
- queued cancel ให้ controller ปิด work units และ transition ได้ทันทีใน transaction; running cancel รอ acknowledgement/lease expiry+revocation จาก supervisor ก่อน cancelled; worker เก่ากลับมาห้าม commit
- retry เฉพาะ failed ที่สาเหตุแก้ได้ ใช้ job เดิม snapshotเดิม เพิ่ม attempt_no/generation; read committed chunk manifest แล้วทำเฉพาะส่วนที่ไม่สำเร็จ ไม่ reset counters หรือ rewrite predictions
- strict invalid ต้องแก้ไฟล์แล้วสร้าง job ใหม่; completed/partial_completed/cancelled ถ้าต้องการ rerun ให้ clone เป็น job ใหม่พร้อม parent_job_id; retry request ของสถานะไม่อนุญาตคืน409
- ถ้าต้องการโมเดลใหม่สร้าง job ใหม่เสมอ; ถ้า retained payload หมดอายุ retry ต้องปฏิเสธอย่างชัดเจน

## 8. Queue, checkpoint และการกู้คืน

ทั้งหมดเป็น **[เสนอ]**; นิยาม delivery เป็น at-least-once พร้อม idempotent effects

### 8.1 หน่วยงานและ ownership

คิวแยก `validation`, `csv-inference`, `sync-inference`, `exports`, `replay`, `live-inference`, `aggregation`. P1 เปิดเฉพาะที่ใช้จริง; process/thread/CPU/RAM budgets แยก live ใน P3 เพื่อไม่ให้ไฟล์ใหญ่ทำ live อดงาน ค่า concurrency/timeout/backoff ต้องกำหนดจาก benchmark

Message มี work_unit_id, job/session_id, generation, payload_ref/digest, bundle_id, envelope_version; DB เป็นข้อมูลอ้างอิงจริงไม่เชื่อ version จาก message ล้วน Consumer group อ่าน pending/new, XAUTOCLAIM เมื่อหมดเวลา แต่ ownership ใน Redis ไม่ให้สิทธิ์เขียนผลแทน DB lease

`work_units` มี kind/status/attempt/generation/lease_token/lease_expires_at/worker_id/next_retry_at. Claim/renew ใช้เวลาฝั่ง DB; ทุก commit ตรวจ fencing token+generation ใน transaction เดียวกับผล งานที่ถูก worker ใหม่ claim แล้วทำให้ token เก่าใช้ไม่ได้ ทั้ง dispatcher/reconciler ใช้ short transactions และ lock ข้ามแถวที่ถูก claim; ไม่ถือ lock ขณะทำนาย

### 8.2 Commit protocol

1. durable payload/staged chunk พร้อม checksum → DB receipt/job/work_unit + outbox ใน transaction; ตอบ accepted หลัง commit เท่านั้น
2. dispatcher ส่ง outbox ไป Redis แล้ว mark dispatched; crash หลัง publish อาจส่งซ้ำได้
3. inference worker claim lease → โหลด pinned bundle ที่ตรง snapshot → ประมวลผล chunk ไม่เกิน1000แถวต่อ reference call; chunk sizeจริงเป็นผล benchmark
4. transaction ตรวจ token/cancel → insert predictions+chunk manifest → update counters เฉพาะแถว/chunk ที่ใหม่ → enqueue finalize/aggregation outbox → commit แล้วค่อย XACK
5. checkpoint คือ committed chunk/staged cursor+hash ไม่ใช่แค่ byte offset ใน CSV ที่ยัง parse ไม่ครบ; parser version/mapping/row map ต้องเหมือนเดิม
6. duplicate key+digestเดิม → อ่านผลเดิม/ack ไม่เพิ่ม counts; keyเดิมแต่ payload/result digestต่าง → conflict/quarantine+audit ไม่ overwrite
7. finalizer สรุป terminal เฉพาะเมื่อ work units และ counters reconcile; duplicate finalization ไม่มีผลซ้ำ

### 8.3 Failure matrix

| เหตุการณ์ | การจัดการ/เกณฑ์ตรวจรับ |
|---|---|
| upload ขาดกลางทาง/DB commit ไม่สำเร็จ | ไม่ตอบ accepted; temp/orphan janitor ลบหลัง grace period โดยตรวจไม่มี reference |
| DB commit แล้ว Redis ล่ม | ถ้า payload+ledger durable และ admission budgetยังพอ อนุญาต202พร้อม queued/degraded; outboxส่งภายหลัง ถ้างานค้างเกิน budget ให้503/429โดยไม่รับใหม่ |
| Redis สูญหายทั้งคิว | reconciler scan unfinished ledger แล้ว publish work ใหม่ภายใน recovery target; ไม่ต้องให้ผู้ใช้อัปโหลดซ้ำ |
| worker ตายก่อน commit | lease หมดแล้ว retry chunk เดิม ไม่มีผลบางแถวหลงว่าทำแล้ว |
| worker ตายหลัง commit ก่อน ack | redelivery พบ committed chunk ไม่เพิ่มผล/reviews/alerts/countsซ้ำ |
| workerเก่ากลับมา | token/generationเก่าเขียนไม่ได้ รวมกรณี cancelled/retried |
| storage/DB unavailable | ไม่รับใหม่ถ้า durable writeไม่ได้; งานค้างอยู่ retry/backoff; healthแยกจากผลโมเดล |
| bundle/hash/runtime mismatch | readinessปิด, work failed/blockedด้วย code; ไม่สลับ bundleอัตโนมัติ ไม่คืน benign |
| poison data/ไม่ retry ได้ | validation error หรือ failed+DLQ record; retryจำกัดจำนวน/ระยะเวลา ไม่วนถาวร |
| hostเสีย | restore DB+files+bundles+config จาก backupที่สอดคล้อง; reconcile ledger; ขอบเขตสูญเสียตาม RPOจริง |

**[เสนอ]** Redis AOF และ volume เป็นชั้นช่วยกู้เร็ว; ledger/reconciler คือวิธีกู้ logical work หาก queue หาย การรับ durable บนเครื่องเดียวไม่ได้รับรองรอดเมื่อดิสก์/hostทั้งหมดเสีย ต้องตกลง backup/RPO/RTO [S01; Redis persistence]

## 9. API draft สำหรับแจกออกแบบ contract

ทุก endpoint ในตารางเป็น **[เสนอ/ยังไม่ implement]** ในระบบใหม่; 4 endpoint อ้างอิงมี schema proposal เดิม แต่ไม่มี HTTP service ใน handoff

### 9.1 Reference compatibility

- GET `/api/v1/feature-schema`, GET `/api/v1/model-bundles`, POST `/api/v1/predictions`, GET `/api/v1/health/ready` คงความหมาย S06
- synchronous request คง exactly `{bundle_id,schema_version,columns,rows:[{row_id,features}]}`; validateทั้งrequestก่อน enqueue; invalid422ทั้งหมด ไม่มีผล benignแทน
- worker ตอบตาม PredictionResponse เดิมไม่เติมjob metadataลง object; request_id ใส่ HTTP header; errorsคง `{code,message,request_id,details?}` โดย retryable/field_errorsอยู่ details
- เสนอ sync gateway จำกัดสิทธิ์และ capacity ใช้ queue/ledgerและ worker เดียวกับ async; valid200ตอบเมื่อผลพร้อมเท่านั้น; worker/down/timeout503พร้อม request_id และ details ที่บอกว่าอาจมีงาน durableต่อ client retryด้วย Idempotency-Key เดิมเพื่อตรวจผลเดิม ไม่ enqueueใหม่ไม่จำกัด
- `GET /prediction-requests/{id}` เป็นส่วนขยายสำหรับตรวจสถานะ sync timeoutโดยไม่เปลี่ยน reference response; ใช้สิทธิ์เจ้าของ/scopeและ TTL ที่ชัดเจน
- Auth transport ของ OpenAPI เดิมเป็น bearer example; ฉบับแอปเสนอ cookie และ CSRF จึงต้องปรับ securitySchemes/ตัวอย่าง client ในสเปกใหม่ ไม่อ้างว่า HTTP authentication compatible โดยไม่มีการเปลี่ยนแปลง ส่วน JSON inference payload คงเดิม
- readinessไม่มีactive default →503สำหรับ inference capability แต่ liveness/login/admin/historyยังเปิด; GET `/health/live` เพิ่มสำหรับ process health ไม่โหลดjoblibเพื่อทำ GET

### 9.2 P1 application API

| Method/path ใต้ /api/v1 | Request ที่สำคัญ | Response/สิทธิ์ |
|---|---|---|
| POST /auth/login; POST /auth/logout; GET /me | credentials/session; CSRFตามวิธีที่เลือก | session cookie; roles/scopes/capabilities; logout revoke session |
| POST /input-files | multipart file + declared type; byte quotaก่อนรับ | 201 file_id/checksum/bytes/uploaded_at; Analyst |
| GET /input-files/{id}/preview | จำกัดแถว; explicit parser options | header/records/mapping suggestions/warnings; ไม่ใช่ full validation |
| POST /analysis-jobs | JSON file_id/bundle_id/schema_version/invalid_policy/mapping | 202 id/status/snapshot/links; Location; Idempotency-Keyจำเป็น |
| GET /analysis-jobs | scope/owner/status/bundle/cursor/limit | items/next_cursor/as_of; server filter |
| GET /analysis-jobs/{id} | resource ID | snapshot/stage/status/counters/attempts/last_error/allowed_actions/revision |
| POST /analysis-jobs/{id}/cancel | expected_revision/reason | 202 cancel_requested หรือ terminal snapshotถ้าจบแล้ว; repeated requestไม่มีผลซ้ำ |
| POST /analysis-jobs/{id}/retry | expected_revision/reason + key | 202 new attemptตามsnapshotเดิม; 409ถ้าไม่อนุญาต |
| GET /analysis-jobs/{id}/predictions | alert/class/score/review filter; cursor/limit; snapshot token | assessed rowsเท่านั้น; cursorผูกfilter+scope+result high watermark |
| GET /analysis-jobs/{id}/validation-errors | cursor/limit/error_code | invalid row/column/code, จำกัดข้อมูลดิบ; ไม่ส่ง featuresทั้งหมดอัตโนมัติ |
| GET /predictions/{id} | ID | prediction + provenance + metadata + evidence availability |
| GET /review-items; PATCH /review-items/{id} | assignment/status/expected_revision | row-review workflow open/acknowledged/closed; แยก disposition |
| POST /predictions/{id}/reviews | disposition/note/evidence_refs/expected_revision | 201 append revision/history; Analyst; no prediction mutation |
| POST /exports; GET /exports/{id}; GET /exports/{id}/download | job/filter/result_snapshot/format | 202 preparing →ready/failed; downloadตรวจสิทธิ์+expiryอีกครั้ง |
| GET /model-bundles/{id}; GET /model-activations | model card/filter | runtime/qualification/history; ไม่เผย filesystem pathsต่อ viewer |
| POST /model-bundles/{id}/activate | scope/expected_revision/reason | 201 activation revision; admin; readiness preflight |
| POST /model-activations/{id}/rollback | expected_revision/reason | 201 activationใหม่ชี้previousพร้อมใช้งาน; ไม่ลบประวัติ |
| GET /system-status; GET /audit-logs | scope/filter/cursor | capability health; diagnostics/auditตามสิทธิ์ |

**[เสนอ] กติกา HTTP:** 401ยังไม่ยืนยัน, 403สิทธิ์ไม่พอ, 404ไม่พบหรือปิดบัง resourceนอกscope, 409revision/idempotency/state conflict, 410รายละเอียดหมดอายุเมื่อผู้มีสิทธิ์เข้าถึง resourceได้, 413เกินbytes, 415ชนิด/encodingไม่รองรับ, 422สัญญาข้อมูลผิด, 429quotaพร้อมRetry-After, 503ไม่พร้อมพร้อมrequest_id/retry hint. Full-file validation failureของ job ที่acceptedแล้วเป็น job.failed ใน GET200 ไม่ย้อนเปลี่ยน POSTเดิมเป็น422

Idempotency key scopedตามactor+scope+operation; digestรวมfile SHA/bundle/mapping/policy/options; keyเดิม+digestเดิมคืนresourceเดิมตามสิทธิ์ปัจจุบัน, ต่างdigest409; authก่อนตรวจduplicate เพื่อไม่เผยงานผู้อื่น เก็บkeyอย่างน้อยตลอดretry windowที่ตกลง

Paginationเสนอ limit default50/max200 สำหรับหน้าตาราง (ยังต้องทดสอบ); cursor opaque/validated ผูกsort/filter/scope/snapshotไม่ให้ใช้ข้ามquery; resultsเรียง row_index,id และอ่านไม่เกินcommitted high watermarkที่ตรึงไว้ Exportผลทั้งหมดใช้snapshotที่backendสร้าง ไม่ไล่หน้าเว็บเพื่อรวมเอง

นิยาม snapshot ให้ตรวจรับได้: ทุก chunk commit เพิ่ม `job.result_commit_seq` ภายใต้ job lock และบันทึก `commit_seq` บนผลใน transaction เดียวกัน; snapshot ใช้ commit_seq ไม่ใช้ max(row_index) เพราะ chunks อาจจบไม่เรียงกัน Query เก็บเฉพาะผล commit_seq≤snapshot_seq แล้วเรียง row_index/id สำหรับ filter ที่ขึ้นกับ review ซึ่งเปลี่ยนได้ ให้ตรึง review revisions/สมาชิกผลเป็น server-side query snapshot ก่อนแบ่งหน้าหรือ export; ไม่ใช้ latest review ที่เปลี่ยนระหว่างอ่านจนแถวข้าม/ซ้ำ

ตัวอย่าง application job contract **[เสนอ/สังเคราะห์]** ใช้ inner_00 เพื่ออธิบายรูปแบบเท่านั้น ไม่ใช่การเลือก active bundle ในรอบนี้:

```json
{
  "input_file_id": "<uploaded-file-id>",
  "bundle_id": "rf36-inner_00-cal4-v1",
  "schema_version": "ML1-schema-v1",
  "invalid_policy": "skip_invalid",
  "mapping": {"metadata_columns": [], "label_column": null}
}
```

ตัวอย่าง terminal job ที่ข้อมูลเสียบางแถว แยกจาก PredictionResponse ของ reference:

```json
{
  "id": "<job-id>",
  "status": "partial_completed",
  "revision": 8,
  "stage": "finished",
  "counts": {
    "total_rows": 6, "rows_scanned": 6, "validated_valid_rows": 4,
    "assessed_rows": 4, "alert_rows": 1, "no_alert_rows": 3,
    "invalid_rows": 2, "unprocessed_rows": 0
  },
  "time_basis": "row_index",
  "result_snapshot": {"snapshot_seq": 2},
  "allowed_actions": ["view_results", "export", "clone_job"]
}
```

ตัวอย่าง reference-compatible error **[เสนอ]** (details เป็น extension point ที่มีอยู่จริงใน schema):

```json
{
  "code": "FEATURE_VALUE_INVALID",
  "message": "ประเมินไม่ได้: มีค่าที่ไม่ผ่านการตรวจข้อมูล",
  "request_id": "<request-id>",
  "details": {
    "retryable": false,
    "field_errors": [{"row_id": "row-2", "column": "HH_L5_covariance", "reason": "not_finite_after_float32"}]
  }
}
```

ค่า message/field_errors ที่ละเอียดมาจาก parser/adapter diagnostics ที่ต้องพัฒนาเพิ่ม; reference ContractError ปัจจุบันมีเพียง code/message จึงห้ามอ้างว่าระบุทุกคอลัมน์ได้แล้ว

### 9.3 P2/P3 application API

| กลุ่ม | Draft contract [เสนอ] |
|---|---|
| replay | POST /replay-jobs {file_id,recipe_version,bundle_id,clock_policy}; GET status/resultsใช้job contract; metadata/time_basis=capture; requestไม่มีthreshold/path |
| sessions | POST /monitoring-sessions {sensor_id,capture_scope_id,recipe_id,bundle_id}; POST /monitoring-sessions/{id}/stop {boundary/reason/revision}; serverเป็นผู้ตรึงsnapshot |
| ingest | POST /sensor-batches มีsensor/instance/session/stream/epoch/batch_id/sequence/schema/recipe/rows/event_time/quality/digest; receiptตอบ202หลังdurable; IDsเดิมdigestต่าง409 |
| health | POST /sensors/{id}/heartbeat ส่งcounters+clock quality+instance/epoch; serverเติมreceived_at; ไม่ใช้heartbeatแทนว่ามีpredictionล่าสุด |
| devices | GET /devices,/devices/{id},/sensors; PATCHทะเบียนmanualแบบaudit; observationsมีvalidity/source/confidence; unknownได้ |
| incidents | GET /alerts; PATCH /alerts/{id} status/assignee/revision; POST /alerts/{id}/reviews disposition/evidence; raw predictionsคงimmutable |

**[ค้าง]** ต้องเขียน OpenAPI3.1 และ JSON schemasเต็มสำหรับส่วนขยาย พร้อม examples/error/security/limits และ full validator ก่อนimplement ไม่ถือว่าตารางนี้ผ่าน validationแล้ว

## 10. Logical database และ storage

ทั้งหมดเป็น **[เสนอ]** logical schema ไม่มี migration/SQLที่นำไปรันในรอบนี้ ใช้ UUIDสำหรับresource IDs, bigintสำหรับrow/counter/sequence, timestamptzสำหรับเวลาที่ทราบ, double precisionสำหรับscore/threshold, JSONBเฉพาะsnapshot/detailsที่ยืดหยุ่น ไม่เก็บทุก115featuresซ้ำเป็นJSONในทุกตาราง

| Entity/คีย์ | Fields/relations หลัก | Constraints/ดัชนีที่ต้องออกแบบ |
|---|---|---|
| users, roles, memberships, auth_sessions | user_id; scope_id+role; credential hash/provider subject; session hash/expiry/revoked | unique membership; ไม่เก็บsession token/plaintext password; expiry index |
| scopes, permissions | organization/site scope, allowed capability/resource policy | P1องค์กรเดียวแต่ทุกresourceมีscope_id; ไม่รับscopeจากclientโดยไม่ตรวจmembership |
| feature_schemas, class_schemas | id/version/content_sha/storage_ref | immutable hash/version; canonical115/11 |
| model_bundles | bundle_id PK, artifact/runtime/adapter/transformer/cutoff hashes, schema refs, threshold f64+hex, policy_id, install source | immutable content; bundle_idเดิมhashต่างreject |
| bundle_readiness, qualification_records | bundle_id+worker_image_digest+environment; checks/result/time; qualification protocol/scope/evidence | readinessเปลี่ยนได้แต่manifestไม่เปลี่ยน; production qualificationเป็นrecordแยก |
| deployment_scopes, model_activations | active pointer/revision; before/after bundle, actor/reason/time | CAS revision+auditในtransaction; activationhistoryappend-only |
| input_files | id/scope/owner/storage_key/sha/bytes/parser metadata/status/expires_at | storage keyunique; checksumไม่ใช่สิทธิ์download; index scope+created_at+id |
| analysis_jobs | id/scope/owner/input_file_id/parent_job_id/state/revision/snapshot/total nullable/counters/active_attempt | indexes scope+created_at+id, scope+status+created_at; nonnegative counts; enforceinvariantsเมื่อtotalknown |
| job_attempts | job_id/attempt_no/generation/start/end/error/reason | unique(job_id,attempt_no); ไม่ resetประวัติ |
| work_units, job_chunks | work_id/job/attempt/kind/chunk_index/input_digest/staging_ref/lease/fence/status/checkpoint | unique(job_id,kind,chunk_index); processing indexes status+next_retry_at; chunksอ้างrow mapและsource checksum |
| predictions | id/scope/job_id+row_index หรือ batch_id+row_id, score/is_alert/class outputs, bundle/policy/schema ref, runtime/commit lineage | unique(job_id,row_index) สำหรับCSV; unique(batch_id,row_id)สำหรับlive; XORsource; scorefinite[0,1]; classFK/constraints |
| invalid_rows | job_id/row_index/column/code/source span/details | unique(job_id,row_index,column,code); invalid countนับdistinctrowsไม่ใช่จำนวนerrors |
| idempotency_records, ingest_receipts | actor/scope/operation/key/digest/resource/accepted_at/expiry | compositeunique; digest mismatch409; sensor keyตามข้อ12 |
| outbox, processing_failures | event_id/work_id/generation/payload/delivery status/next_attempt; DLQ reason | uniqueeffect/eventkey; partialindexเฉพาะยังไม่dispatch; payloadส่งqueueเป็นreferences |
| review_items, review_revisions | targetpredictionหรือincident, workflow/assignee/revision; disposition/note/actor/evidence/time | XORtarget; unique(target,revision); reviewappend-only; latestprojectionupdateด้วยexpected_revision |
| exports | owner/scope/query_digest/result_snapshot/bundle refs/storage/status/expiry | downloadscheckaccessทุกครั้ง; status+expiryindex |
| result_snapshots, snapshot_members | job_id/scope/snapshot_seq/filter_digest/created_at/expiry; optional prediction_id+review_revision_id members | ผล scalar ใช้ commit_seq bound; mutable-review filters/export ตรึงสมาชิกและ revision; snapshotไม่ให้สิทธิ์เกิน resource |
| audit_logs | scope/actor/service/action/resource/request_id/job/batch/before_after_summary/reason/time | append-onlyสำหรับapp role; time/scope/resource indexes; ไม่logsecret/rawPCAP |
| retention_runs, deletion_journal, evidence_holds | object/recordrefs/policyversion/reason/status/deleted_at/hold | deletionแบบตรวจreferences; restoreใช้journalซ้ำ; ห้ามcascadeล้างlineageไม่ตั้งใจ |
| sensors, sensor_instances [P3] | scope/capturepoint/version/credentialref/lastheartbeat/instance | sensorcredentialแยกuser; instancehistoryเมื่อrestart |
| monitoring_sessions, extractor_contexts [P2/P3] | session snapshot, context owner/recipe/state_epoch/checkpoint/clock/warm-up | session→bundle+schema+recipeimmutable; contextownerแน่นอน |
| devices, device_observations [P2] | device_id, source/valid_from/to, address type/value, confidence | IP/MACไม่uniqueglobal identity; unknowndevice_idnullได้ |
| feature_batches, stream_sequences [P3] | receipt/session/stream/epoch/sequence/event range/received_at/quality/storage_ref | uniquesequenceและbatchidentity; received_atจากserver |
| alerts, alert_evidence [P3] | context/device/timewindow/policy/bundle/workflow/revision; predictionrefs | unique(policyversion,context,incidentkey); unique(alert,prediction); versionboundaryไม่รวมเงียบ |
| label_sets, labels, evaluation_runs [P4] | independent label source/version/support/split/protocol/prediction snapshot | labelกับreviewแยก; evaluation immutable; no metrics withoutvalidlabels |

**[เสนอ] ดัชนี/ธุรกรรม:** FKที่join/filter/restrict-deleteต้องมีดัชนีเหมาะสม ไม่สร้างซ้ำถ้า compositeuniqueรองรับแล้ว; queriesหลักใช้scope/jobก่อนrange; filteralertใช้(job_id,is_alert,row_index,id). review revisionsแยกhistoryออกจากmutableprojectionทำpaginationไม่ซ้ำ ผลที่กำลังเพิ่มใช้snapshot watermark; statsเป็นserveraggregateจากcommitteddata มีversion/as_of ไม่ใช้จำนวนแถวที่browserโหลด

เลือกDBpoolขนาดจำกัดต่อprocessตามconnectionbudget; bulk insertต่อchunkและshorttransactions; เริ่มไม่partitionจนวัดtable/index growth หากpartitionภายหลังต้องรักษาuniquenessของsource rowsข้ามpartitionด้วยledger/keysที่ถูกต้อง ไม่droppartitionที่ยังมีevidencehold ([PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html); สกิล Postgres Best Practices)

### Storage layout/retention proposal

private rootsแยก uploads/, staging/, results/, exports/, pcaps/, bundles/; keyสร้างจากระบบและscope/resource IDs; user filenamesเก็บเป็นmetadataเท่านั้น ป้องกัน traversal/symlinkescape ไม่มีstaticmountให้downloadโดยตรง bundles read-onlyสำหรับworkerและไม่มีdata-uploadendpointใดโหลดpickle/joblib

ผล scalarที่ค้น/กรองอยู่DB; features115คอลัมน์และbulkresultpartitionsอยู่immutablefilesพร้อมmanifest/checksum/formatversion. ตรวจexpiryก่อนอ่านพร้อมevidence_availability; ถ้าbulkfileเขียนสำเร็จแต่DBไม่commitเป็นorphanได้และjanitorตรวจreferenceก่อนลบ

| ข้อมูล | Retention floor [เสนอ] | เรื่องต้องตัดสินใจ [ค้าง] |
|---|---|---|
| uploads/staged features | อย่างน้อยจนjobterminal+retry/recoverywindow และไม่ถูกhold | จำนวนวัน/quota/สิทธิ์rawfeatures |
| committed predictions/summaries | ตลอดอายุประวัติที่ตกลง; tombstone/lineageเมื่อdetailexpired | แถวละเอียดเทียบsummaryเก็บกี่วัน |
| review/evidence/audit/modelmanifest | เก็บตามevidencepolicy ไม่ลบพร้อมuploadอัตโนมัติ | ผู้ถือpolicy/expiry/hold/release |
| exports | short-lived;หมดสิทธิ์แล้วdownloadไม่ได้แม้ไฟล์ยังอยู่ | TTLและdownloadbudget |
| PCAP | ไม่เก็บrawต่อเนื่องโดยdefault; จำกัดช่วง/bytesและpermission | captureapproval/access/retentionก่อนP2ข้อมูลจริง |
| backups | DB/files/models/config/checksummanifestที่restoreร่วมกันได้ | RPO/RTO/location/backupTTL/restoreowner |

การลบสองขั้น: plan deletion+ตรวจunfinishedwork/evidenceholds → markexpired+บันทึกjournal → deleteobjects → finalizeaudit; faileddeleteสามารถretryได้ Backuprestoreต้องใช้deletionjournalป้องกันคืนข้อมูลที่นโยบายลบไปแล้ว

## 11. RF36 adapter, activation และ rollback

**[จริง]** reference engineตรวจmodel/schema/class/cutoff/transformerhash, runtime, pipeline steps, maskindicesและclass IDs; tieใช้canonicalclassต่ำสุด รายงาน14testsเป็นผลเดิม [S05/S06]

**[เสนอ] ML adapterไม่ดัดแปลงโมเดล:** เรียก RF36Bundle.predict_request ตามต้นฉบับจากworkerrootที่ถูกต้องเท่านั้น เก็บrequestenvelopeแยกmetadata ตรวจpipelineทั้ง115inputs; schema/classesเรียงcanonical0..10; คง float32input/float64probabilities และ `attack_score=1-p[0]`, `is_alert=score>=paired_threshold`. ห้ามใช้maxattackscoreหรือclosed_set!=benignแทน ไม่มีscaler/logที่เพิ่มเอง

Predictionspersistทั้งis_alert/closed_set/candidate/candidatescore/margin/gatedพร้อมlineage; ไม่สร้างpredictionrowสำหรับinvalid. เก็บthresholdเป็นdoubleprecision+hexไม่ใช้numericที่ปัดทศนิยมและไม่คำนวณdecisionใหม่ในbrowser ผลเก่าห้ามUPDATEscore/labelเมื่อเปลี่ยนactive

**[เสนอ] Install/activate:**

1. ผู้ดูแลนำbundleจากแหล่งที่เชื่อถือได้เข้าพื้นที่quarantineนอกdataupload ตรวจmanifest/hashes/importpath/runtimepolicy
2. workerimage+adapterโหลดและผ่านgolden/contractในtargetenvironment; เก็บreadinessreportผูกimage/manifesthash มิใช่เพียงinstalled=true
3. ผู้รับผิดชอบMLระบุbundleทดลองหนึ่งชุด/เหตุผล/scope/protocolไม่เลือกตามEVALที่ดูดีที่สุด; ยังไม่ทำในรอบนี้
4. activationเตรียมworkerรับbundleใหม่แล้วCASdeploymentrevision+audit; ถ้าrevisionเปลี่ยน409 ถ้าโหลดไม่ผ่าน503และactiveเดิมคงอยู่
5. jobsใหม่ตรึงsnapshotใหม่; jobsเดิมยังใช้bundleเก่าในimageที่รับรอง เก็บworker/bundleเก่าจนคิวเก่าจบ ระบุcapacityกรณีสองรุ่นอยู่พร้อมกัน
6. rollbackสร้างactivationrevisionใหม่ชี้bundleก่อนหน้าที่readinessยังvalid; queued/runningjobsไม่ย้ายรุ่นเอง ถ้าจะหยุดให้cancelแล้วcloneเป็นjobใหม่

**[เสนอ] Live switch:** sessionใหม่ที่batch/sequenceboundaryพร้อมserver-issuedassignment; latebatchของsessionเก่ายังคู่รุ่นเดิมตามgracewindow; ไม่เปลี่ยนmappingใต้sessionIDเดิม Featurestateอยู่extractorcontextแยกจากmodelsession หากrecipe/schemaไม่เปลี่ยนไม่resetstate; ถ้าความหมายstateเปลี่ยนใช้epochใหม่และwarm-up เหตุการณ์ข้ามรุ่นแยกincidentแล้วlinkว่าเกี่ยวข้องกัน

**[เสนอ] รุ่นใหม่/AE:** contract RF36มีenums/constผูกสามbundles/shadow/AEfalse จึงต้องสร้างadapter/schemaใหม่หรือAPIversionที่ชัดเจนก่อนเพิ่มmodelfamily; genericjobresultenvelopeบอกcapabilitiesและdetectorcontractversion Frontendอ่านcapabilitiesไม่เดาชื่อไฟล์ AEต้องแยกpreprocessing/score/thresholdของตนเองและประเมินกฎร่วม OR/AND/BOTH; AEunavailableไม่เปลี่ยนเงียบเป็นno-alert

**[ค้าง]** targetLinuxruntime/goldenparity/โหลดmodelจริงยังไม่ตรวจ การใช้joblibยึดtrustedartifactและversioncompatibilityตาม [scikit-learn persistence](https://scikit-learn.org/stable/model_persistence.html) ไม่ตีความว่าเวอร์ชันล่าสุดใช้แทนpinned1.8.0ได้

## 12. PCAP/live design และเกณฑ์หยุด

ทั้งหมดเป็น **[เสนอ]** เว้นแต่ระบุจริง/ค้าง

- **[จริง]** ในชุดส่งต่อยังไม่มีvalidatedextractor; syntheticbatchที่ให้มาเป็นตัวอย่างpayload ไม่ใช่sensorหรือexpectedbenignfeatures
- **[ค้าง]** ต้องหาrecipe/referenceและgoldencaptureที่มีexpectednumericfeaturesอิสระ; หลังอ่านแผนยังยืนยันความเข้ากันได้ของAfterImage/Kitsuneไม่ได้
- ต้องตรึงสูตร/หน่วย/ทิศทาง/decay/clock/packetorder/sharedstate/stateownership/warm-up/reset/toleranceก่อนเปรียบเทียบ ไม่ผ่านด้วยจำนวน115ชื่ออย่างเดียว
- replayใช้capturetimeเป็นvirtualclockไม่ใช้wallclockอ่านไฟล์ Replayหลายความเร็วและlive-path simulatorของcaptureเดียวกันต้องให้features/decisionsตามเกณฑ์เดียวกัน รวมrestart/statecheckpoint loss
- statefulextractorมีownerต่อnetworkcontextที่พิสูจน์แล้ว; ไม่shardตามdeviceโดยเดา เพราะstatisticsอาจแชร์ข้ามflow; featurestatecheckpointต้องจับคู่inputposition/stateversionอย่างสอดคล้อง ถ้ากู้ไม่ได้epochใหม่+warm-up
- sensorส่งheartbeat/spoolbatchเป็นserviceภายใต้supervision; ปิดเว็บ/หมดsessionผู้ใช้ไม่หยุด; stopmonitoringเป็นadmincommandพร้อมboundary+audit
- ingestkeyเสนอ `(sensor_id,sensor_instance_id,monitoring_session_id,stream_id,state_epoch,batch_id)` และuniqueอีกชุด `(session_id,stream_id,state_epoch,sequence)`; เปรียบเทียบdigestที่canonicalencoding ติดตามsourceidentityระดับrowด้วยเพื่อไม่ให้batchใหม่แอบซ้ำช่วงsequence
- sensorretryต้องใช้IDs/digestเดิม; serverตรวจcredentialกับsensor/site/sessionก่อนdedupe; receipt202หมายถึงdurableรับเข้า ไม่ใช่ประเมินแล้ว; sensorลบspoolหลังreceiptตามpolicy
- sequencegap/latebatch/restartทำgaprecords; serverไม่เรียงreceived_atเพื่อเปลี่ยนfeaturehistoryที่สกัดเสร็จแล้ว packetout-of-orderต้องจัดการในextractorrecipe
- spool/queue/storageมีbudgetและhighwatermarks; เมื่อเต็มให้backpressure/503+Retry-After และdrop/gapcounterเมื่อเก็บไม่ได้ ห้ามtrimunackedpayloadโดยไม่มีledger/evidenceว่ากู้ได้
- eventaggregationใช้eventtime/watermark/allowedlatenessที่validateแล้ว; policyversionผูกincident boundary/device/context/bundle; lateevidenceนอกwindowเก็บแยกไม่เงียบ; duplicateprediction/aggregationoutboxไม่เพิ่มalertซ้ำ
- deviceidentityเก็บinternalID+observations+source+validity+confidence; captureหลังNATอาจระบุภายในไม่ได้ ไม่มีตัวหารtrafficทั้งหมดห้ามสร้างcoverage%ทั้งnetwork

**[เสนอ] จุดหยุด P2:** ถ้าไม่มีreference/goldenที่พิสูจน์numericcompatibility หรือสูตรเปลี่ยนความหมาย ให้คงCSVและออกML/extractorassessmentใหม่ ห้ามเปิดRF36liveเพียงเพราะparserสร้าง115columnsได้ ไม่รับประกันeffortของการวิจัยแก้extractorภายใต้งบพัฒนาซอฟต์แวร์

## 13. สิทธิ์ audit และการปฏิบัติงาน

ทุกข้อเป็น **[เสนอ]** ต้องตกลงidentityproviderและผู้ดูแลก่อนใช้ข้อมูลจริง

| บทบาท | ดูผล/ไฟล์ | Upload/cancel/retry | Review/export | Model/sensor/admin |
|---|---|---|---|---|
| Viewer | เฉพาะscopeที่ให้; rawdownloadไม่ให้โดยdefault | ไม่ได้ | อ่านreview; exportต้องgrantแยก | modelcard/healthแบบย่อ |
| Analyst | ตามscope/ownershippolicy; rawfileตามgrant | ownjobs; jobคนอื่นต้องoperatorgrant | reviewตามscope; exportpermissionแยก | ไม่เปลี่ยนmodel/cut |
| Admin | account/scope/config; ไม่ได้สิทธิ์PCAPอัตโนมัติ | operationตามscope | auditตามสิทธิ์ | activate/rollback/provision/revokeพร้อมreason |
| Sensor identity | ส่งเฉพาะsensor/sessionของตน | batch/heartbeatเท่านั้น | ไม่มี | อ่านเฉพาะassignment/configที่จำเป็น ไม่มีmodelpathoverride |

sessioncookieHttpOnly/Secure/SameSite, expirations/revocation/CSRFสำหรับstatechanges; localadmin-provisionedaccountsเป็นค่าเสนอถ้ายังไม่มีSSO Passwordhashใช้ไลบรารีที่ตรวจแล้ว; failedloginrate-limit; ไม่มีpublicsignup Secretsแยกconfigที่เผยแพร่, sensorcredentialsรายตัวrotate/revokeได้

ทุกresourcequeryตรวจscopeรวมfiledownload/export/preview/review/healthdetails/SSEในอนาคต; UIซ่อนปุ่มไม่แทนAPIauthorization; serviceDBrolesจำกัดสิทธิ์, auditappend-onlyสำหรับapp, modelmanifest/predictionแก้ได้เฉพาะcontrolledmaintenanceที่auditและไม่rewriteผลเชิงความหมาย

auditสำคัญ: loginfailure/revoke/upload/accept/cancel/retry/reviewrevision/export/download/activation/rollback/permissionchange/retention/restore; มีactor+scope+resource+timeUTC+request/job/batchID+reason ไม่logpassword/token/CSVทั้งไฟล์

backupตั้งแต่P1ไม่รอpilot: snapshotDBและreferencedimmutablefiles/bundles/configที่จับคู่กัน+checksummanifest; restoreบนเครื่องแยกตรวจlineage/deletionjournal/unfinishedledgerแล้วrequeue; code/databaseversionrollbackใช้expand-contractmigrationไม่บังคับdowngradeที่ทำลายผลใหม่

healthแยก liveness, admission readiness, inference readiness และfreshness. ตรวจworkerlastheartbeatกับlastsuccessfulcommitแยกกัน; Redis/DB/storagecapacity, oldestacceptedunprocessed, retries/DLQ/leaseexpiry, APIerrorrate, invalidrate, drops/clock/warm-up Countersไม่มีข้อมูลให้unknownไม่0/healthy

**[ค้าง]** RPO/RTO/backupinterval/retentionperiod/canceldeadline/staleheartbeat/latencytargetเป็นdecisionก่อนเปิดscopeนั้น ไม่ประกาศSLAจากการใช้Compose ([Docker Compose production](https://docs.docker.com/compose/how-tos/production/))

## 14. ระยะพัฒนา effort และเกณฑ์ตรวจรับ

รายละเอียดแจกงานอยู่ [BACKLOG_AND_ACCEPTANCE_TH.md](./BACKLOG_AND_ACCEPTANCE_TH.md) และ JSON ทุกงานเชื่อม28งาน/12งานเพิ่มในtraceability และใช้เลขตรวจรับ `AC01–AC30` แทน C01–C30 เพื่อไม่ชนtask C01–C08

**[เสนอ] สมมติฐาน effort:** 1person-day=6ชั่วโมงงานมุ่งเน้น รวมcode review/unit+integrationtestsที่จำเป็นและdocumentationของงานนั้น; QAระบบรวมแยกT20/T25/T32 ไม่รวมซื้อhardware/รอข้อมูล/เก็บlabels/เวลาติดตามpilot/ฝึกcandidate/วิจัยextractorใหม่ นี่เป็นroughorderestimateก่อนP0ไม่ใช่กำหนดส่ง ทีมสมมติ FE1/BE1/ML-Extractor0.5–1/Ops0.25–0.5/QA0.5 พร้อมเจ้าของผลิตภัณฑ์/เครือข่าย/MLที่ตัดสินใจได้ คนเดียวหลายบทบาททำได้แต่calendarยาวขึ้น

| ระยะ | Dependencies/ผลส่งมอบ | Gate ตรวจรับ [เสนอ; ยังไม่ผ่าน] |
|---|---|---|
| P0 T01–T04 | scope/bundledecisionplan/contracts/wireframes/retention/targets; capturefeasibilityสำรวจได้คู่ขนาน | decisionregisterและcontractsreviewพร้อมลงมือ; ถ้าbundleยังไม่เลือกเริ่มUI/authด้วยsyntheticfixturesได้ แต่realinferenceยังblocked |
| P1 T05–T20 | app/runtime/auth/DB/storage/validation/jobs/worker/UI/review/export/rollback/restore | AC01–10,24–28,30ส่วนCSV; end-to-end/recovery/permission/countsผ่านตามmatrix; RF36ยังprototype |
| P2 T21–T25 | recipe/golden/extractor/replay/observations | AC11–15; numericandclockparityผ่าน; ถ้าไม่ผ่านหยุดที่CSV |
| P3 T26–T32 | sensor/session/ingest/spool/worker/aggregation/health/shadow | AC16–24และ26–27live; ปิดทุกbrowserแล้วยังpersistผล, failure/loadตามtarget, gapsมองเห็น |
| P4 T33–T35 | protocolล่วงหน้า+independentlabels+pilot/usability+operations | AC23–24,28,30; software/ML/operationsผ่านแยกพร้อมscopeและownerลงชื่อ |
| P5 T36–T38 | rolloutadvanced/candidateadapter/AEตามartifactที่มี | AC25–30; contract/golden/quality/rollbackใหม่ผ่านก่อนenable |

**[เสนอ] Minimum P1 test matrix:** headerสลับ/ซ้ำ/ขาด/เกิน/labelแยก; bool/null/NaN/Inf/float32overflow/negativecovariance; strict fullfile/skipinvalid/allinvalid/headeronly/malformedCSV; closedbenign+alert/score=cut/nearcut/ties/classorder; duplicatekeychangedpayload; crashก่อนcommit/หลังcommitก่อนack/Redislost/staletoken; cancelทุกstage/retrycheckpoint; switchbundleขณะqueued/running/failedload/rollback; objectscope/exportexpiry/reviewconcurrency; no-label/partial-label/no-time/workerunavailable UI; backuprestoreและปิดbrowser

Contracttestsเดิมไม่แทนHTTP+DB+queuefailuretests; metricsคุณภาพใช้independentlabelsพร้อมsupport/absentclasses/evaluationprotocolเท่านั้น ไม่คำนวณAccuracy/Recall/FPRจากpredictions/reviewsubsetเพียงอย่างเดียว

## 15. คำถามที่จำเป็นและเวลาที่ต้องได้คำตอบ

ทั้งหมดเป็น **[ค้าง]** พร้อมข้อเสนอเริ่มต้น ไม่ต้องรอคำตอบliveเพื่อออกแบบCSV

| ID | คำถาม/ข้อเสนอ | ขวางอะไร/ต้องได้เมื่อใด | ผู้ตัดสินใจ |
|---|---|---|---|
| Q01 | bundleใดเป็นprototypeหนึ่งชุดและเหตุผลที่ไม่เลือกจากEVALดีที่สุด? | ขวางrealinference/AC01ก่อนT08,T18; ไม่ขวางwireframes/auth | M+เจ้าของระบบ |
| Q02 | ใช้webappใต้ML1byPlanEหรือrepoเดิม; ต้องคงlegacydemoให้เปิดคู่กันหรือไม่? | ขวางcodebase/releaseboundaryก่อนT05; เสนอpathหลักใหม่ | PO+BE |
| Q03 | localaccountsหรือSSO; ใครprovision; analystดูงานร่วมscopeหรือเฉพาะowner; ใครdownload/export? | ขวางauth/resourceauthorizationก่อนT06 | PO+ผู้ดูแลข้อมูล |
| Q04 | ยอมรับstrictdefaultและskip_invalidopt-inหรือไม่; metadata/labelcolumnsที่อนุญาตมีอะไร? | ขวางparser/contractก่อนT09; ไม่เลือกแทนในระบบจริง | PO+M+BE |
| Q05 | ตัวอย่างCSVที่ใช้ได้จริง, typical/maxbytes/rows/concurrency, targetserver และเวลารอที่รับได้? | ขวางlimits/sizing/acceptanceก่อนทดสอบP1; mockออกแบบได้ก่อน | PO+O |
| Q06 | เก็บuploads/features/results/reviews/auditนานเท่าใด; retrywindow/evidenceholds/backupRPO/RTO? | ขวางข้อมูลจริง/restoregateP1; syntheticdevเริ่มได้ | ผู้ดูแลข้อมูล+O |
| Q07 | ใครเป็นผู้ตรวจรับ/MLowner/reviewerประจำ; CSVreleaseเป็นการทดลองกลุ่มใด? | ขวางqualificationและP1releaseตามscope | PO+M+QA |
| Q08 | ผังSPAN/TAP/VLAN/NAT/capturepoint/permission/devices/clocksourceมีอะไร? | ขวางP2captureจริง/P3; ไม่ขวางCSV | Network+O |
| Q09 | referenceextractorสูตร115featuresและgoldencaptureพร้อมexpectedvaluesอยู่ที่ใด; ใครรับรองtolerance? | ขวางP2compatibilitygateและliveทั้งหมด | M/Extractor |
| Q10 | stateownership/checkpoint/warm-up/reset/orderpolicyที่ถูกต้องตามrecipeคืออะไร? | ขวางT22/T25/T27 ไม่เดาจากจำนวนpacket | M/Extractor |
| Q11 | peakpacket/feature-rate/burst/queuebudgets/spoolcapacity/permittedloss/stalelimit/p95latency? | ขวางP3load/recoveryacceptance; สำรวจP0ได้ | Network+O+PO |
| Q12 | independentbenign/attacklabelsได้อย่างไร; falsealerts/device-day/recall/delayเท่าใดยอมรับ; ใครreviewและกี่ชั่วโมง? | ขวางaggregationpolicyqualificationและpilot; กำหนดก่อนevaluate | M+PO+Analyst |
| Q13 | eventwindow/cooldown/lateness/deviceconfidence/incidentdefinitionมาจากvalidationใด? | ขวางT30ใช้งานจริง; CSVไม่มีincidentaggregation | M+BE+Analyst |
| Q14 | internalURL/TLS/backupoffhost/rotation/hostrecoveryowner; ต้องHAหรือไม่? | ขวางdeploymentข้อมูลจริง; HAเพิ่มscope | O+PO |
| Q15 | ต้องส่งแจ้งเตือนภายนอกผ่านอะไร/ถึงใคร/เวลาใด? | เฉพาะเปิดexternalnotification; P1/P3ในเว็บทำได้ก่อน | PO+Analyst |
| Q16 | candidate/AEartifact/preprocessing/runtime/threshold/combinedvalidationมีเมื่อใด? | เฉพาะP5; ไม่ขวางRF-only | M |

## 16. ความเสี่ยงและข้อเสนอขอบเขต CSV รุ่นแรก

| ความเสี่ยง | ผลกระทบ | วิธีลด/ผู้รับผิดชอบ [เสนอ] |
|---|---|---|
| [จริง] RF36qualityยังไม่ผ่านครบ | alertburden/พลาดโจมตี/ผู้ใช้เข้าใจเกินหลักฐาน | prototypebadge+modelcard+humanreview, restrictscope; M/PO |
| [ค้าง] extractorไม่มีgoldennumericproof | PCAP/liveอาจใช้กับRF36ไม่ได้ทั้งหมด | feasibilityspike/gateP2; คงCSVถ้าไม่ผ่าน; M |
| [จริง] exactPythonpatch/packages/importpath | Linuximageโหลดไม่ได้หรือผลต่าง | pinnedimage+isolation+goldenparityก่อนrelease; M/O |
| [ค้าง] ขนาดไฟล์/จำนวนผล/โหลดจริง | DB/RAM/disk/queueล้น | streaming+chunks+quotas+cursor+benchmarkก่อนlimit; BE/O |
| [ค้าง] concurrency/cancel/retry/switch | ผลซ้ำ/counterคลาด/รุ่นเปลี่ยนกลางงาน | ledger+outbox+fencing+immutablesnapshot+faulttests; BE/QA |
| [จริง] legacylabels/reviewไม่มีidentity | migrationเปลี่ยนความหมายและauditไม่ได้ | ไม่migrateอัตโนมัติ; legacyprovenance+unknownreviewer; BE/PO |
| [ค้าง] backup/retentionไม่สอดคล้อง | กู้jobไม่ได้หรือevidenceหาย/ข้อมูลที่ลบกลับมา | manifest/journal/hold/restoredrillP1; O |
| [ค้าง] ไม่มีindependentlabels/reviewer | ประเมินqualityและpilotไม่ได้ | preregisterprotocol/labelplan+reviewcapacityก่อนpilot; M/PO |

**[เสนอ] CSV v1 รวม:** login+role/scope, CSV115featuretemplate, explicitapprovedRF36bundle, preview/fullvalidation, strict+opt-inskipinvalid, durablejobs/cancel/retry, results/detail/invalidledger, rowreviewhistory, immutablelineage, filteredexportพร้อมsnapshot, models/readiness/activation/rollback, health/audit/backuprestore และการใช้งานต่อได้เมื่อปิดเว็บ

**[เสนอ] CSV v1 ยังไม่รวม:** PCAP/rawcapture/live/devicediscoveryจริง, incidenttimeaggregationจากCSVไร้เวลา, AE/combinedrules, automatedblocking/retraining/thresholdtuning, arbitrarymodelupload, HA, publicsignup, externalnotification และหน้าประเมินmodelqualityเต็มชุด; เก็บlabelprovenanceแต่ไม่สร้างAccuracy/Recall/FPRเอง

**[เสนอ] ความพร้อมเริ่มงาน:** หลังพิจารณาร่างให้ตรึงQ02–Q06ตามงานที่เกี่ยวข้อง; เลือกQ01ก่อนrealinference; เปิดงานdesign/contractด้วยfixturesที่ติดป้ายsyntheticได้ โดยยังไม่ต้องตอบคำถามเครือข่ายทั้งหมด การผ่านP1คือผ่านsoftwarecontractและoperationsสำหรับCSVprototypeภายใต้scope ไม่ใช่การยกระดับRF36เป็นproductionqualified
