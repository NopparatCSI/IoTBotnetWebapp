> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/FEATURE_REPORT_TH.md) โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง

# รายงานตรวจfeature FP/TN/common TCP-UDP FN — รุ่น9

26ตุลาคม2026 — post hoc diagnostic หลังรุ่น8 ไม่ใช่independenttest ไม่ใช้ผลนี้เปลี่ยนโมเดลหรือเลือกthresholdใช้งาน

## ขอบเขตและวิธี

16กรณีเดิม fold04/seed44; fit_08ฝึกEcobee/Samsung/SimpleHome1003, calibrateDanmini,heldEnnio; fit_05ฝึกDanmini/Samsung/SimpleHome1003,calibrateEcobee,heldEnnio ทั้งหมดouterrole=train ไม่อ่านoutertest ทุกกรณีใช้benignEnnio39,100แถว และcommonTCP89/commonUDP100แถวเดิม จึงไม่ใช่16ชุดข้อมูลอิสระ คู่fit05/08เปลี่ยนทั้งชุดฝึกและsourcecalibration ไม่ใช่causalcomparisonของcalibrationdeviceเพียงตัวเดียว

ใช้115features float32เดิม ไม่มีการปรับscaleในanalysisหรือmodel ตรวจlookupด้วยfile_id/row_indexที่เริ่ม0ไม่รวมheader ผูกsourceSHA/cacheSHA; referencebenignเป็นแถวที่RFfitจริง13,113แถวต่อdevice ไม่ใช้fullfileแทนแถวฝึกโดยไม่ระบุ Sourcecalibrationอ่านbenignเต็มfile Danmini49,548/Ecobee13,113แถว

กลุ่มFP/TNมาจากscore>=sourcecutoffเดิม กลุ่มTCP/UDPจำกัดcommon-unmatchedที่inputไม่ตรงกับunionreferenceแถวฝึกของทุกrotation; FNคือscore<cutoff ไม่ใช่type misclassification ข้อมูลMiraiไม่มีในEnnioจึงไม่ขยายข้อสรุปไปUDPplainหรือการโจมตีทุกชนิด

Metricperfeature: AUC=P(A>B)+halfcreditties, Cliffdelta=2AUC-1; ค่าใกล้+1คือAมักสูงกว่าB ใกล้-1คือต่ำกว่าB เป็นความต่างmarginalของคอลัมน์ ไม่ใช่modelAUC,featureimportanceหรือcausalcontribution KSเป็นempiricalCDFdistance ไม่ใช้p-value เนื่องจากข้อมูลสัมพันธ์กันและเลือกdiagnosticsหลังเห็นผลแล้ว

uniquepatternsนับจากfingerprint128bitของ115float32เดิมภายในกลุ่ม และเลือก1ตัวแทนต่อpatternคำนวณeffectซ้ำ ไม่แก้dataset/แถวฝึกและไม่อ้างว่าpatternเหล่านี้independent Envelopeปกติคือmin(q01แต่ละfitdevice)ถึงmax(q99แต่ละfitdevice) ไม่ถ่วงโดยจำนวนแถวรวม; เทียบfullmin/maxเพิ่มเติมเพื่อไม่สับสนหางสูงกับข้อมูลนอกช่วงทั้งหมด

## จำนวนแถวและpatterns

แต่ละช่อง=จำนวนแถว / unique115inputpatterns จำนวนFN<20เป็นexploratory

| คู่/โมเดล | FP | TN | common TCP FN | common UDP FN |
|---|---:|---:|---:|---:|
| Ecobee→Ennio / Binary / baseline | 25,384 / 21,691 | 13,716 / 13,716 | 3 / 3 | 10 / 10 |
| Ecobee→Ennio / Binary / weighted | 25,392 / 21,699 | 13,708 / 13,708 | 3 / 3 | 11 / 11 |
| Ecobee→Ennio / RF11 / baseline | 25,250 / 21,557 | 13,850 / 13,850 | 4 / 4 | 12 / 12 |
| Ecobee→Ennio / RF11 / weighted | 25,036 / 21,348 | 14,064 / 14,059 | 6 / 6 | 12 / 12 |
| Danmini→Ennio / Binary / baseline | 11,111 / 9,013 | 27,989 / 26,394 | 39 / 39 | 42 / 42 |
| Danmini→Ennio / Binary / weighted | 6,163 / 4,809 | 32,937 / 30,598 | 40 / 40 | 40 / 40 |
| Danmini→Ennio / RF11 / baseline | 8,957 / 7,161 | 30,143 / 28,246 | 45 / 45 | 46 / 46 |
| Danmini→Ennio / RF11 / weighted | 5,060 / 3,973 | 34,040 / 31,434 | 46 / 46 | 42 / 42 |
| Ecobee→Ennio / Binary / leaf5 | 25,251 / 21,558 | 13,849 / 13,849 | 5 / 5 | 5 / 5 |
| Ecobee→Ennio / Binary / leaf20 | 25,314 / 21,621 | 13,786 / 13,786 | 27 / 27 | 24 / 24 |
| Ecobee→Ennio / RF11 / leaf5 | 25,076 / 21,383 | 14,024 / 14,024 | 16 / 16 | 12 / 12 |
| Ecobee→Ennio / RF11 / leaf20 | 18,698 / 15,536 | 20,402 / 19,871 | 32 / 32 | 49 / 49 |
| Danmini→Ennio / Binary / leaf5 | 17,109 / 14,129 | 21,991 / 21,278 | 51 / 51 | 48 / 48 |
| Danmini→Ennio / Binary / leaf20 | 13,404 / 10,984 | 25,696 / 24,423 | 79 / 79 | 80 / 80 |
| Danmini→Ennio / RF11 / leaf5 | 12,091 / 9,645 | 27,009 / 25,762 | 55 / 55 | 36 / 36 |
| Danmini→Ennio / RF11 / leaf20 | 20,042 / 16,739 | 19,058 / 18,668 | 60 / 60 | 45 / 45 |

## ตัวอย่างความต่างสำคัญ

## ตัวอย่างที่อ่านง่าย

ตารางนี้เป็น **ค่ากลางของRF11 baseline** ตัวเลขเป็นค่าตามคอลัมน์เดิม ไม่แปลงเป็นหน่วยเวลาหรือความเร็ว เพราะที่มาตัวสกัด/หน่วยของHH_jitยังต้องยืนยันแยกต่างหาก

| คู่ตรวจ | กลุ่มข้อมูล | จำนวนแถว | MI_dir_L0.01_mean | HH_jit_L0.1_mean |
|---|---|---:|---:|---:|
| Danmini→Ennio | ปกติที่เตือนผิด | 8,957 | 80.32 | 26.31 |
| Danmini→Ennio | ปกติที่ทายถูก | 30,143 | 83.23 | 39.88 |
| Danmini→Ennio | TCP ที่พลาด | 45 | 246.19 | 100,558,960.00 |
| Danmini→Ennio | UDP ที่พลาด | 46 | 105.83 | 225,193,384.00 |
| Ecobee→Ennio | ปกติที่เตือนผิด | 25,250 | 81.26 | 40.33 |
| Ecobee→Ennio | ปกติที่ทายถูก | 13,850 | 99.04 | 22.04 |
| Ecobee→Ennio | TCP ที่พลาด | 4 (น้อย) | 248.00 | 319,618,000.00 |
| Ecobee→Ennio | UDP ที่พลาด | 12 (น้อย) | 82.98 | 177,912,528.00 |

- **แถวปกติที่เตือนผิด:** ตัวอย่างEcobee→Ennio ค่ากลางMI_dir_L0.01_meanอยู่ที่81.26 เทียบ99.04ในแถวปกติที่ทายถูก ขณะที่ข้อมูลปกติที่ฝึกจริงของDanmini/SimpleHome1003/Samsungมีค่ากลาง92.53/230.00/285.31ตามลำดับ จึงมีความต่างระหว่างอุปกรณ์ชัดในคอลัมน์นี้
- **TCP/UDPที่พลาด:** คู่Danmini→Ennio มีHH_jit_L0.1_meanค่ากลางประมาณ100.56ล้าน/225.19ล้าน เทียบ26.31/39.88ของFP/TN แสดงว่าในข้อมูลยังมีคอลัมน์ที่ต่างกัน แม้คะแนนRFจะทับซ้อนกัน ไม่ได้แปลว่าใช้ค่าเดียวนี้ตั้งกฎตรวจจับได้ทันที เพราะข้อมูลปกติก็มีค่าหางสูงมากได้
- **ความต่างไม่ได้หายเมื่อให้น้ำหนักแต่ละinputที่ไม่ซ้ำเท่ากัน:** เช่นMI_dir_L0.01_meanระหว่างFP/TNของRF11/Ecobee มีขนาดความต่างประมาณ0.997ทั้งแบบนับแถวและแบบให้น้ำหนักpatternเท่ากัน จึงอธิบายด้วยความถี่แถวซ้ำอย่างเดียวไม่ได้
- ไม่พบ115featuresตรงกันทั้งแถวระหว่างcommonTCP/UDPที่ตรวจ กับbenignEnnioตามfingerprintfloat32เดิม จึงไม่มีหลักฐานว่าFNกลุ่มนี้เกิดจากการมีinputเหมือนbenignEnnioทุกค่า ทั้งนี้ยังอาจมีรูปแบบใกล้กันหรือความสัมพันธ์ระหว่างแถวได้

## อีกจุดที่มีผลต่อการอ่าน RF11

FPจำนวนมากยังมีclassที่ได้คะแนนสูงสุดเป็นbenign: Danmini→Ennio **8,549/8,957แถว (95.44%)**, Ecobee→Ennio **24,847/25,250แถว (98.40%)** แต่ระบบตรวจจับใช้คะแนนโจมตีรวม1-P(benign)เทียบจุดตัด จึงยังเตือนได้แม้benignจะเป็นclassอันดับหนึ่ง การเตือนโจมตีและผลจำแนก11classเป็นคนละการตัดสินใจ



### Referenceของคอลัมน์ MI_dir_L0.01_mean

| คู่ | reference | n | q10 | median | q90 |
|---|---|---:|---:|---:|---:|
| Danmini→Ennio | fit_benign:Ecobee_Thermostat | 13,113 | 176.0487 | 200.4111 | 229.1925 |
| Danmini→Ennio | fit_benign:Samsung_SNH_1011_N_Webcam | 13,113 | 264.3575 | 285.3085 | 298.8196 |
| Danmini→Ennio | fit_benign:SimpleHome_XCS7_1003_WHT_Security_Camera | 13,113 | 211.7197 | 230.0037 | 239.0628 |
| Danmini→Ennio | source_benign | 49,548 | 90.9334 | 92.5351 | 94.0423 |
| Ecobee→Ennio | fit_benign:Danmini_Doorbell | 13,113 | 90.9123 | 92.5278 | 94.0136 |
| Ecobee→Ennio | fit_benign:Samsung_SNH_1011_N_Webcam | 13,113 | 264.3575 | 285.3085 | 298.8196 |
| Ecobee→Ennio | fit_benign:SimpleHome_XCS7_1003_WHT_Security_Camera | 13,113 | 211.7197 | 230.0037 | 239.0628 |
| Ecobee→Ennio | source_benign | 13,113 | 176.0487 | 200.4111 | 229.1925 |

ตัวอย่างRF11/Ecobee: FP99.72%อยู่นอกenvelopeMI_dir_L0.01_meanของfitbenign เทียบTN5.09% แต่ทั้งFP/TNยังอยู่ในfullmin/maxทั้งหมด แสดงว่าต่างจากช่วงที่ข้อมูลปกติฝึกกระจุกตัว ไม่ได้พิสูจน์ว่าอยู่นอกทุกค่าที่โมเดลเคยพบ

RF11/Danmini: ทั้งFP100%และTN99.88%อยู่นอกenvelopeคอลัมน์นี้ แต่FPต่างจากTNในweight/meanคอลัมน์อื่นด้วย การใช้คอลัมน์เดียวหรือenvelopeเพียงอย่างเดียวอธิบายผลผิดทั้งหมดไม่ได้

HH_jit_L0.1_meanของFNสูงหลักร้อยล้านและตรวจตรงค่าต้นฉบับตัวอย่างแล้ว แต่ข้อมูลปกติฝึกก็มีหางสูง: envelopeบนประมาณ225,077,925.12 และfullmin/maxครอบคลุมFNตัวอย่างทั้งหมดในคอลัมน์นี้ ดังนั้นค่ามากเพียงอย่างเดียวไม่พิสูจน์ข้อมูลเสียหรือการโจมตี ค่า/หน่วย/ตัวสกัดHH_jitยังต้องยืนยันจากprovenanceแยกต่างหาก

### Featuresที่ต่างFP/TNเด่นแต่ละกรณี

ตัวเลข=Cliffdeltaแบบนับแถว / แบบpatternเท่ากัน ไม่ใช่featureimportance

| คู่/โมเดล | Top4ตามขนาดความต่าง |
|---|---|
| Ecobee→Ennio / Binary / baseline | H_L0.01_mean: -0.996 / -0.995; MI_dir_L0.01_mean: -0.996 / -0.995; MI_dir_L0.01_variance: -0.753 / -0.752; H_L0.01_variance: -0.752 / -0.752 |
| Ecobee→Ennio / Binary / weighted | MI_dir_L0.01_mean: -0.995 / -0.995; H_L0.01_mean: -0.995 / -0.995; MI_dir_L0.01_variance: -0.752 / -0.752; H_L0.01_variance: -0.752 / -0.752 |
| Ecobee→Ennio / RF11 / baseline | H_L0.01_mean: -0.997 / -0.997; MI_dir_L0.01_mean: -0.997 / -0.997; MI_dir_L0.01_variance: -0.744 / -0.744; H_L0.01_variance: -0.744 / -0.743 |
| Ecobee→Ennio / RF11 / weighted | MI_dir_L0.01_mean: -0.997 / -0.998; H_L0.01_mean: -0.997 / -0.998; H_L0.01_variance: -0.747 / -0.748; MI_dir_L0.01_variance: -0.747 / -0.748 |
| Danmini→Ennio / Binary / baseline | H_L5_weight: +0.722 / +0.719; MI_dir_L5_weight: +0.722 / +0.719; H_L3_weight: +0.721 / +0.718; MI_dir_L3_weight: +0.721 / +0.718 |
| Danmini→Ennio / Binary / weighted | H_L0.01_mean: -0.782 / -0.782; MI_dir_L0.01_mean: -0.782 / -0.782; MI_dir_L0.1_weight: +0.740 / +0.741; H_L0.1_weight: +0.740 / +0.741 |
| Danmini→Ennio / RF11 / baseline | H_L0.01_mean: -0.715 / -0.723; MI_dir_L0.01_mean: -0.715 / -0.723; H_L3_weight: +0.659 / +0.647; MI_dir_L3_weight: +0.659 / +0.647 |
| Danmini→Ennio / RF11 / weighted | HpHp_L1_weight: +0.819 / +0.841; HpHp_L5_weight: +0.818 / +0.841; HpHp_L3_weight: +0.818 / +0.841; HH_L1_weight: +0.814 / +0.821 |
| Ecobee→Ennio / Binary / leaf5 | H_L0.01_mean: -0.999 / -0.998; MI_dir_L0.01_mean: -0.999 / -0.998; MI_dir_L0.01_variance: -0.745 / -0.745; H_L0.01_variance: -0.745 / -0.744 |
| Ecobee→Ennio / Binary / leaf20 | H_L0.01_mean: -0.997 / -0.996; MI_dir_L0.01_mean: -0.997 / -0.996; H_L0.01_variance: -0.740 / -0.740; MI_dir_L0.01_variance: -0.740 / -0.739 |
| Ecobee→Ennio / RF11 / leaf5 | H_L0.01_mean: -0.999 / -0.999; MI_dir_L0.01_mean: -0.999 / -0.999; MI_dir_L0.01_variance: -0.747 / -0.746; H_L0.01_variance: -0.746 / -0.746 |
| Ecobee→Ennio / RF11 / leaf20 | H_L0.01_mean: -0.807 / -0.813; MI_dir_L0.01_mean: -0.807 / -0.813; MI_dir_L0.01_variance: -0.529 / -0.541; H_L0.01_variance: -0.529 / -0.541 |
| Danmini→Ennio / Binary / leaf5 | H_L0.01_mean: -0.794 / -0.797; MI_dir_L0.01_mean: -0.794 / -0.797; H_L0.1_mean: -0.544 / -0.540; MI_dir_L0.1_mean: -0.544 / -0.540 |
| Danmini→Ennio / Binary / leaf20 | H_L0.01_mean: -0.837 / -0.844; MI_dir_L0.01_mean: -0.837 / -0.844; H_L0.1_mean: -0.784 / -0.784; MI_dir_L0.1_mean: -0.784 / -0.784 |
| Danmini→Ennio / RF11 / leaf5 | H_L0.01_mean: -0.773 / -0.771; MI_dir_L0.01_mean: -0.773 / -0.771; H_L5_weight: +0.554 / +0.562; MI_dir_L5_weight: +0.554 / +0.562 |
| Danmini→Ennio / RF11 / leaf20 | H_L0.01_mean: -0.908 / -0.908; MI_dir_L0.01_mean: -0.908 / -0.908; H_L0.1_mean: -0.535 / -0.528; MI_dir_L0.1_mean: -0.535 / -0.528 |

HและMI_dirหลายคอลัมน์มีdistributionsเหมือนหรือใกล้กัน จึงไม่ถือว่าติดอันดับพร้อมกันเป็นหลักฐานอิสระสองชุด ไม่สรุปให้ลบคอลัมน์จากrankนี้

### พฤติกรรมFNและFPใหม่

- RF11/Danminibaseline TCP_FN45แถว: HH_jit_L0.1_meanเทียบTNมีCliffdelta0.9963 และMI_dir_L0.01_meanเทียบFPมีdelta1.0000 แสดงว่าคอลัมน์เหล่านี้มีความต่างของกลุ่มในชุดนี้ แม้RFให้scoreต่ำ ไม่รับรองว่าสามารถเรียนรู้กฎgeneralizeจาก45แถวนี้
- UDP_FN46แถว: HH_jit_L0.1_meanเทียบTNdeltaประมาณ0.997 และเทียบFPประมาณ0.957 แสดงความต่างที่ยังเห็นเมื่อให้patternเท่ากัน แต่ข้อมูลมีหางหนา/หลายกลุ่มจึงไม่ใช้medianสร้างกฎทันที
- RF11/Danminileaf20มีnewFP11,113แถว/9,606patterns,แก้FPเดิม28แถว แถวnewFPต่างจากbothcorrectเด่นที่MI_dir/H_L0.01_mean (deltaประมาณ-0.890) สอดคล้องกับปัญหากลุ่มfeatureนี้ แต่ยังไม่พิสูจน์pathหรือcausalcontributionของต้นไม้
- commonTCP/UDPไม่พบhashfloat32ตรงกับbenignEnnioทุก115featuresเลยทุกกรณี จึงไม่มีlabelconflictแบบinputเท่ากันทั้งหมดในกลุ่มนี้ ไม่ได้แปลว่าปราศจากnear-duplicates,recordingdependenceหรือleakageทั้งdataset
- argmaxRF11ยังเป็นbenignในFPส่วนใหญ่ เพราะdetectionรวมP(attack classes)=1-P(benign)แล้วเทียบcutoff; ไม่ใช่ทุกFPถูกจำแนกชื่อเป็นattack การเพิ่มเงื่อนไขargmaxต้องเป็นattackจะเป็นการจำกัดsubsetของalerts จึงแก้FNที่มีอยู่ไม่ได้ด้วยตัวมันเอง ต้องตรวจtradeoffในprotocolใหม่ถ้าจะทดลอง

### สัดส่วนนอกfit-benignenvelope เฉลี่ยต่อfeatureในแต่ละprefix

เปอร์เซ็นต์นี้เฉลี่ยต่อคอลัมน์ ไม่ใช่เปอร์เซ็นต์แถวที่anyfeatureอยู่นอกช่วง และไม่ใช่OODdetector; prefixมี15/15/35/15/35คอลัมน์ตามลำดับ

| คู่/โมเดล / prefix | FP | TN | TCP FN | UDP FN |
|---|---:|---:|---:|---:|
| Ecobee→Ennio / Binary / baseline / MI_dir | 9.22% | 3.46% | 22.22% | 22.00% |
| Ecobee→Ennio / Binary / baseline / H | 9.22% | 3.46% | 22.22% | 22.00% |
| Ecobee→Ennio / Binary / baseline / HH | 0.66% | 1.06% | 11.43% | 2.29% |
| Ecobee→Ennio / Binary / baseline / HH_jit | 1.57% | 0.13% | 62.22% | 28.67% |
| Ecobee→Ennio / Binary / baseline / HpHp | 0.83% | 0.52% | 11.43% | 2.29% |
| Ecobee→Ennio / RF11 / baseline / MI_dir | 9.22% | 3.52% | 20.00% | 22.78% |
| Ecobee→Ennio / RF11 / baseline / H | 9.21% | 3.52% | 20.00% | 22.78% |
| Ecobee→Ennio / RF11 / baseline / HH | 0.66% | 1.05% | 13.57% | 1.90% |
| Ecobee→Ennio / RF11 / baseline / HH_jit | 1.57% | 0.14% | 50.00% | 31.11% |
| Ecobee→Ennio / RF11 / baseline / HpHp | 0.83% | 0.51% | 15.00% | 1.90% |
| Danmini→Ennio / Binary / baseline / MI_dir | 11.32% | 8.34% | 19.49% | 16.03% |
| Danmini→Ennio / Binary / baseline / H | 11.32% | 8.34% | 19.49% | 16.03% |
| Danmini→Ennio / Binary / baseline / HH | 0.53% | 0.20% | 10.40% | 6.53% |
| Danmini→Ennio / Binary / baseline / HH_jit | 3.42% | 0.12% | 37.61% | 43.33% |
| Danmini→Ennio / Binary / baseline / HpHp | 0.81% | 0.65% | 12.09% | 7.48% |
| Danmini→Ennio / RF11 / baseline / MI_dir | 12.32% | 8.26% | 21.04% | 15.22% |
| Danmini→Ennio / RF11 / baseline / H | 12.32% | 8.26% | 21.04% | 15.22% |
| Danmini→Ennio / RF11 / baseline / HH | 0.66% | 0.19% | 10.03% | 6.21% |
| Danmini→Ennio / RF11 / baseline / HH_jit | 4.03% | 0.17% | 34.81% | 42.17% |
| Danmini→Ennio / RF11 / baseline / HpHp | 0.94% | 0.62% | 11.81% | 7.02% |

## ข้อเสนอถัดไปและข้อจำกัด

## ควรทำอะไรต่อ

แนะนำ **ทดลองปิดกลุ่มMI_dir/Hชั่วคราวแบบgroup ablationหนึ่งปัจจัย** เพื่อทดสอบสมมติฐานว่าRFพึ่งกลุ่มที่ต่างตามอุปกรณ์มากเกินไปหรือไม่ คงdatasetต้นฉบับและ115คอลัมน์เดิม ใช้maskเฉพาะในpipelineทดลอง ไม่ถอดfeatureถาวรหรือสรุปว่าจะดีขึ้นก่อนเห็นผล

เทียบbaselineเดิมด้วยแถวฝึก/กรอบfit3-cal1-held1และเกณฑ์เดิม ตรวจทั้งFP, TCP/UDPกลุ่มinputไม่ซ้ำ และF1ของ11class ต้องรักษาHH_jitไว้ในรอบนี้เพื่อไม่เปลี่ยนหลายปัจจัยพร้อมกัน รายละเอียดใน [ข้อเสนอการทดลองถัดไป](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reports/feature_diagnostics_v9/NEXT_EXPERIMENT_PROPOSAL_TH.md) **ยังไม่ได้เริ่มทดลองฝึกนี้**

**งานตรวจfeaturesรอบนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่ปิด** ผลใช้Ennioอุปกรณ์เดียวซ้ำหลายโมเดล บางกลุ่มFNมีเพียง3–12แถว จึงเป็นหลักฐานตั้งสมมติฐาน ไม่ใช่ข้อสรุปพร้อมใช้งานจริง

ไม่แก้dataset/labels/115featuresต้นฉบับ/AE/โมเดล/จุดตัดเดิม ไม่เปิดoutertest ตรวจSHA25supplied+89extractedและผลเดิมผ่าน



การปรับlog/standardizationแบบmonotonicอย่างเดียวไม่ได้เป็นหลักฐานว่าจะแก้RF เพราะการแบ่งค่าของต้นไม้ส่วนใหญ่คงลำดับเดิมไว้ การทดลองgroupablationทดสอบการพึ่งกลุ่มfeaturesโดยตรงกว่า แต่มีความเสี่ยงเสียข้อมูลที่ใช้แยกattack จึงต้องคงnovelRecall/typeF1guards ไม่รับรองว่าจะดีขึ้น

## กราฟ

![FP-TN contrasts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/01_FP_TN_feature_effects.png)

![Fit/calibration/target ranges](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/02_reference_feature_ranges.png)

![Empirical coverage](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/03_fit_benign_coverage.png)

กราฟแรกเลือกtop12จากmean|delta|สี่baselinecasesตามprotocol กราฟที่สองเลือกMI_dir_L0.01_meanและHH_jit_L0.1_meanเพื่อแสดงFP/FNหลังอ่านผล (posthocdisplay) ใช้signedlogเฉพาะแกนแสดงผล ไม่เปลี่ยนmodelinput รูปtop2เดิมซึ่งเป็นH/MI_dirmeanซ้ำลักษณะกันเก็บในplot_history กราฟที่สามเป็นaveragecoverageperfeature ไม่ใช่FPR

## ตรวจรับและการทำซ้ำ

tests5ผ่าน; auditตรวจfitidentity2ชุด,rawCSV56แถวตรงcache,quantilesที่เลือก1,200ค่า,AUCเทียบsklearn504ค่าและuniqueอีก504ค่า,KSเทียบscipy504ค่า countsตรงรุ่น8ทุกกรณี SHAของcache7filesetsและV4/V6/V7/V8รวมผล/โมเดลเดิม/25supplied+89extractedผ่าน ไม่มีmodel.fit/model.predictใหม่

ระหว่างส่งออกครั้งแรกreferenceCSVมีfieldต่างกัน ทำให้exportหยุดหลังคำนวณครบ16กรณี แก้เฉพาะCSVให้ใช้unioncolumnsในexport_repair.py เก็บlock/partialเดิมและตรวจanalyticalJSONที่สำเร็จแล้ว5ไฟล์ซ้ำbyte-for-byteตรงทั้งหมด ไม่เปลี่ยนanalysiscodeที่ตรึงไว้ วิธีทำซ้ำจากต้นทาง: tests→prepare→analyze (เกิดexporterrorที่บันทึกไว้)→export_repair→audit→render→render_focus→report→finalize; ผลสำเร็จสุดท้ายอยู่ในcompletion/REPORT_MANIFEST ไม่ใช้partialCSVเป็นผล

[protocol](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/docs/reading/protocols/FEATURE_DIAGNOSTICS_V9_PROTOCOL_TH.md), [diagnostic lock](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/diagnostic_lock.json), [export repair lock](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/export_repair_lock.json), [integrity](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/integrity.json), [feature contrasts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/feature_contrasts.csv), [reference profiles](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/reference_profiles.csv), [counts](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/cohort_counts.csv), [ตัวอย่าง115ค่า](D:/ProjectFinal4Y1T/PlanForTestModel/ML1byPlanE/results/feature_diagnostics_v9/row_examples.json)
