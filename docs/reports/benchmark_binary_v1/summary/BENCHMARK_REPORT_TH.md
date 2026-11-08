> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/BENCHMARK_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# ผล Benchmark RF binary + pooled AE

วันที่ 24 ตุลาคม 2026 (Asia/Bangkok)

**เสร็จครบ 27/27 งาน ไม่มีงานล้มเหลว ตรวจผลซ้ำครบแล้ว และ dataset ต้นฉบับไม่เปลี่ยน**

ผลหลักยังไม่แสดงประโยชน์คุ้มต้นทุนจากการรวม AE: เมื่อเทียบ OR กับ RF เดี่ยวที่เลือกเกณฑ์ภายใต้งบ validation เดียวกัน OR ตรวจพบโจมตีเพิ่มสุทธิ 3 ครั้ง แต่เพิ่มการเตือนผิดสุทธิ 1,708 ครั้งเมื่อรวม 27 งาน ตัวเลขเหล่านี้นับซ้ำตาม seed ไม่ใช่จำนวนเหตุการณ์โจมตีอิสระ

## ข้อมูลและการทดลอง

- แผน ML1-PlanE-benchmark-v1 ล็อกก่อนเปิดผล test; หมุน test ครบ 9 อุปกรณ์ × seeds 42,43,44 แยก train 6 / เลือกโมเดล 1 / เลือกเกณฑ์ 1 / test 1 อุปกรณ์
- ใช้ทุก valid row ของ test ตามสัดส่วนจริง: 7,062,606 แถวต่อ seed (benign 555,932 / attack 6,506,674) รวมการประเมิน 21,187,818 ครั้งจาก dataset เดิม ไม่ใช่ 21 ล้านแถวอิสระ
- ฝึกจากแถวสุ่มตาม caps เดิมและบันทึก row identities ทุกงาน; sampled-training/full-evaluation ไม่ใช่ full-data training
- ทุกงานทดลอง RF 4 candidates และ AE 2 architectures จากแผนเดิม รวม RF fits 108 และ AE fits 54; ไม่ตรึง candidate ที่ชนะ Pilot เป็นคำตอบทุก fold และไม่เลือก seed ที่ดีที่สุด
- เลือกโมเดล/เกณฑ์จาก validation เท่านั้น ตรวจ artifact seal ก่อนเปิด test ไม่ refit/recalibrate หรือปรับสถาปัตยกรรมจากผล test

## ผลหลักที่งบ FPR บน validation 1%

ตารางนี้เฉลี่ย 3 seeds ภายในอุปกรณ์ก่อน แล้วให้น้ำหนักเท่ากันทั้ง 9 อุปกรณ์ Recall คิดจาก attack ทุกแถวของอุปกรณ์ ส่วน Macro attack recall เฉลี่ยเท่ากันระหว่างชนิดโจมตีที่มีข้อมูลภายในอุปกรณ์ก่อน ค่า FPR คือ benign ที่ถูกแจ้งเตือนผิด ไม่ใช่สัดส่วนผิดของทุกแถว

| วิธี | Recall | Macro attack recall | FPR |
| --- | ---: | ---: | ---: |
| RF เดี่ยว | 99.989560% | 99.992298% | 1.855715% |
| AE เดี่ยว | 55.112589% | 58.167625% | 2.131575% |
| OR เลือก threshold คู่ | 99.989574% | 99.992304% | 2.138609% |
| AND ที่คู่ threshold ของ OR | 32.573238% | 32.490440% | 0.484214% |
| AND เลือก threshold แยก | 99.989560% | 99.992298% | 1.855715% |

OR ได้เพิ่ม 5 ครั้งที่ RF เดี่ยวพลาด แต่เสีย 2 ครั้งที่ RF เดี่ยวตรวจพบ จึงเพิ่มสุทธิ 3 ครั้ง; benign FP เพิ่ม 1,714 และลด 6 จึงเพิ่มสุทธิ 1,708 ครั้ง เทียบทั้ง 3 seeds รวมกัน แถวโจมตีที่ OR ตรวจเพิ่มเป็น row identities ต่างกัน 4 แถว ดูรายการ trace ใน primary_RF_OR_disagreements.csv

เมื่อเทียบที่คู่ threshold ของ OR เอง AE rescue=7 และ extra benign FP=1,733 ตัวเลขนี้ต่างจากการเทียบกับ RF เดี่ยวที่ tune แยก เพราะ RF threshold ของสองวิธีอาจต่างกัน จึงไม่อ้างว่า OR ต้องครอบคลุมคำทำนายของ RF เดี่ยวที่ threshold อีกค่าเสมอ

AND ที่ใช้คู่ OR ลดการเตือนผิดแต่พลาดโจมตีมากขึ้น ส่วน AND ที่ tune แยกเลือก AE threshold=0 ครบ 81 จุด (27 งาน × 3 งบ) ทำให้ AE เตือนทุกแถวและคำตัดสินเหมือน RF เดี่ยวทุกแถว จึงไม่ใช่หลักฐานประโยชน์จาก fusion

ผลแบบ micro ซึ่งรวม confusion counts ครบ 9 อุปกรณ์ในแต่ละ seed ก่อนเฉลี่ยข้าม seeds: RF Recall=99.994283%, FPR=2.648705%; OR Recall=99.994298%, FPR=2.751116% การให้น้ำหนักต่างจากตารางหลักจึงได้ค่า FPR ต่างกัน ดูตาราง micro_metrics_by_seed.csv สำหรับยอดจริง

## ผลรายอุปกรณ์

ตัวเลขเป็นค่าเฉลี่ย 3 seeds ที่งบ validation 1% เช่นเดียวกัน

| อุปกรณ์ | RF Recall | RF FPR | OR FPR | AE Recall |
| --- | ---: | ---: | ---: | ---: |
| Danmini_Doorbell | 99.999966% | 0.238153% | 0.238153% | 77.956680% |
| Ecobee_Thermostat | 99.996597% | 0.228781% | 0.282163% | 70.237156% |
| Ennio_Doorbell | 99.984829% | 0.492754% | 0.492754% | 26.145491% |
| Philips_B120N10_Baby_Monitor | 99.998303% | 5.061059% | 5.097390% | 42.662214% |
| Provision_PT_737E_Security_Camera | 99.994909% | 0.411344% | 0.411344% | 49.028986% |
| Provision_PT_838_Security_Camera | 99.998465% | 1.412320% | 1.434652% | 67.141672% |
| Samsung_SNH_1011_N_Webcam | 99.935618% | 0.000000% | 0.000000% | 14.663604% |
| SimpleHome_XCS7_1002_WHT_Security_Camera | 99.997469% | 7.904547% | 7.909556% | 72.349416% |
| SimpleHome_XCS7_1003_WHT_Security_Camera | 99.999880% | 0.952478% | 3.381469% | 75.828083% |

RF มี FPR สูงกว่า 1% ใน 9/27 งาน และ OR ใน 11/27 งาน อุปกรณ์ที่ RF มี FPR เฉลี่ยสูงสุดคือ SimpleHome 1002 ประมาณ 7.9045%; Philips ประมาณ 5.0611% ส่วน SimpleHome 1003 มี RF FPR ประมาณ 0.9525% แต่ OR ขึ้นเป็น 3.3815% งบที่เลือกจาก validation จึงไม่รับรอง FPR บนอุปกรณ์ใหม่

## ความไวต่อ FPR budget

เป็นการวิเคราะห์ที่ประกาศไว้ล่วงหน้า ไม่เลือกเปลี่ยนจุดหลักหลังดู test คงจุดหลักที่ 1%

| งบ validation | RF Recall เฉลี่ยอุปกรณ์ | RF FPR | OR Recall เฉลี่ยอุปกรณ์ | OR FPR |
| --- | ---: | ---: | ---: | ---: |
| 0.1% | 99.981389% | 0.789080% | 99.981420% | 0.869608% |
| 0.5% | 99.986305% | 1.257011% | 99.986332% | 1.735440% |
| 1% | 99.989560% | 1.855715% | 99.989574% | 2.138609% |

## Overlap ที่วัดจากการใช้ข้อมูลจริง

สัดส่วนด้านล่างรวมการประเมินทุกอุปกรณ์/seed และเทียบครบ 115 features การตรงกันหมายถึงค่าตัวเลขตรงกัน ไม่พิสูจน์การบันทึกเดียวกัน float32 อาจทำให้ค่าต่างเล็กน้อยใน float64 กลายเป็นค่าเดียวกัน

| เทียบ test กับ | Precision | แถวประเมินที่มีค่าตรง | ทั้งหมด | สัดส่วน |
| --- | --- | ---: | ---: | ---: |
| rf_train | float64 | 1,681,054 | 21,187,818 | 7.934059% |
| all_prior_development_exposure | float64 | 12,723,131 | 21,187,818 | 60.049275% |
| rf_train | float32_before_AE_transform | 6,431,109 | 21,187,818 | 30.352861% |
| all_prior_development_exposure | float32_before_AE_transform | 12,823,095 | 21,187,818 | 60.521074% |

all_prior_development_exposure รวม RF train, AE fit/stop และ validation ทั้งสอง ไม่รวม AE gap ที่ไม่ได้ใช้ และไม่รวมแถวที่ไม่ได้ใช้ฝึก รายงาน per-class และ scope อื่นครบใน test_overlap.csv ของแต่ละงาน

กลุ่ม nonmatching เมื่อเทียบ RF train แบบ float32 มี RF Recall แบบ pooled 99.991810%, FPR=2.648674%; เมื่อเทียบ development exposure ทั้งหมดมี RF Recall=99.999686%, FPR=2.648308% ใช้ weights/threshold เดิม ไม่หา cutoff ใหม่ให้กลุ่มย่อย ตัวเลขนี้รวม evaluation instances ทั้ง 3 seeds และไม่ใช่การรับรองว่า recording เป็นอิสระ

ไม่มีการลบ/แก้ค่าหรือกรองแถวซ้ำออกจากผลหลัก การไม่ตรงแบบ exact equality ก็ไม่ยืนยันความเป็นอิสระของแหล่งบันทึก ต้องรายงานข้อจำกัด provenance ต่อไป

## Precision และการใช้งานจริง

Precision บน benchmark สูงเพราะ attack มีประมาณ 92.13% ของ dataset จึงไม่แปลว่าแจ้งเตือนในเครือข่ายจริงแล้วจะเป็นโจมตีเกือบทั้งหมด ตัวอย่างสมมติต่อไปนี้ใช้ micro TPR/FPR ของ test แต่ละ seed คำนวณใหม่ภายใต้ prevalence ที่กำหนดแล้วเฉลี่ย 3 seeds โดยสมมติว่า TPR/FPR ไม่เปลี่ยน ไม่ใช่ผลภาคสนาม

| สัดส่วนโจมตีสมมติ | Precision RF สมมติ | Precision OR สมมติ |
| --- | ---: | ---: |
| 0.1% | 3.837996% | 3.658183% |
| 1% | 28.449426% | 27.512049% |
| 10% | 80.930223% | 80.305096% |

## การตรวจซ้ำและทรัพยากร

- Automated tests ก่อนเริ่มผ่าน 28 รายการ ภายใต้ source/config ที่ล็อกไว้ และตรวจ lock หลังจบยังผ่านทั้ง 277 ไฟล์
- ตรวจ outputs hashes และ artifact seal ครบ 27 งาน โหลดโมเดลใน process แยก: RF exact / AE rtol=1e-6, atol=1e-7 บน reference 1,000 แถวต่อโมเดล
- คำนวณคำตัดสินจากคะแนนและ frozen thresholds ซ้ำครบ E1–E5 × 3 budgets × 27 งาน = 405 จุด พร้อมตรวจ alert groups, confusion counts, per-class support/rates และ row identities ทุก valid test row
- ตรวจลำดับการเข้าถึงข้อมูลและ source checksums ครบ 89 CSV ต่อทุกงาน การอ่าน test อยู่หลัง train/validation และไม่มีการกลับไปอ่าน train/validation หลังเริ่ม test
- ตรวจ overlap แยกด้วย sorted search ครบ 108 scope/precision checks เทียบ RF train และ all prior development exposure ทั้ง float64/float32 พร้อมตรวจ masks ใน prediction partitions และยอดรายคลาส
- SHA-256 ไฟล์ dataset ต้นทางตรงเดิม 25/25 ไฟล์ experiment_plan.json และโมเดล Pilot ตรงเดิม ไม่เปลี่ยน dataset หรือสถาปัตยกรรม
- ไม่มี failed attempts; คิวสำรอง multiclass 27 งานไม่ถูกรัน

เวลาภายใน worker ทั้ง 27 งานรวม 4.33 ชั่วโมง (ไม่รวม startup/ตรวจ hashes หลังงาน/การตรวจอิสระและเขียนรายงานท้ายงาน) peak working set สูงสุดของ worker 2.272 GiB; selected artifacts รวม 25.68 MiB

ค่ามัธยฐานข้าม 27 งานสำหรับ batch 1,000: p50 21.03 ms, p95 22.15 ms, throughput 47,569 แถว/วินาที ไม่รวม CSV I/O หรือการสกัด features จาก packets จึงไม่ใช่ SLA ของเว็บหรือทราฟฟิกสด รายละเอียด batch 1 และ 1,000 อยู่ใน performance.json ของแต่ละงาน

RF ที่เลือก: depth20/leaf1 11 งาน, depth20/leaf5 12 งาน, depthNone/leaf1 2 งาน, depthNone/leaf5 2 งาน; AE 115→64→16→64→115 เลือก 22 งาน และแบบ bottleneck32 เลือก 5 งาน ทั้งหมดเลือกจาก validation ไม่ใช่ test

## ข้อสรุปและงานที่ยังไม่ทำ

ภายใต้การทดลองนี้ RF เดี่ยวเป็น baseline ที่ให้การตรวจพบสูงและเตือนผิดต่ำกว่า OR ขณะที่ OR เพิ่มการตรวจพบสุทธิน้อยมาก AE เดี่ยวและ AND ที่คู่ OR พลาดโจมตีมากกว่า ไม่พบหลักฐานพอเสนอ Plan E แทน RF จากผลชุดนี้ ทั้ง RF และ OR ยังมี FPR ต่างกันมากรายอุปกรณ์ และยังยืนยัน recording independence ไม่ได้

ยังไม่ได้เลือกโมเดล deployment จาก 27 งาน ไม่เลือก seed ที่ดีที่สุด ไม่ฝึก RF 11 คลาส ไม่รันคิวเปรียบเทียบสำรอง และไม่เชื่อมเว็บ การเปลี่ยนโมเดล/threshold หลังเห็น test ต้องถือ exploratory จนมีการประเมินใหม่ที่เหมาะสม ไม่ใช้ test ชุดนี้จูนซ้ำแล้วอ้างเป็นผลยืนยันเดิม

## ไฟล์สำหรับตรวจย้อนหลัง

- [ผลตรวจอิสระทุกงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/independent_verification.json)
- [ตรวจ overlap อิสระ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/overlap_verification.json)
- [checksum ต้นทางหลัง Benchmark](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/source_integrity_after_benchmark.json)
- [สรุป macro/micro](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/macro_micro_metrics.csv), [รายอุปกรณ์](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/metrics_by_device.csv), [ยอด micro ต่อ seed](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/micro_metrics_by_seed.csv)
- [Worst-device และ FPR budget exceedances](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/worst_device_metrics.csv)
- [Policy comparison ต่ออุปกรณ์/seed](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/policy_comparison_by_device_seed.csv), [แถวที่ RF และ OR ตอบต่างกัน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/primary_RF_OR_disagreements.csv)
- [Overlap summary](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/overlap_summary.csv), [Subgroup pooled metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/subgroup_pooled_evaluations.csv)
- [Per-attack metrics](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/per_attack_metrics.csv), [Hypothetical prevalence](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/hypothetical_prevalence_precision.csv)
- [เวลาทรัพยากรต่ออุปกรณ์/seed](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/performance_by_device_seed.csv), [สรุปข้อมูลเพื่อสร้างรายงาน](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/benchmark_binary_v1/summary/analysis_summary.json)
- โมเดล/thresholds/schema/policy ของแต่ละงานอยู่ใน `../fold_XX/seed_YY/attempt_001/artifacts/` พร้อม source snapshot, row identities, predictions และ completion.json ของงานนั้น
- ไฟล์ models ในแต่ละงานเป็น artifacts เพื่อประเมิน Benchmark ไม่ใช่การประกาศเลือก deployment model
