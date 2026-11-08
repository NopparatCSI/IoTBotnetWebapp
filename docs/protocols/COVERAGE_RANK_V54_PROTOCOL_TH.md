# รุ่น54 — แก้ geometry สำหรับวินิจฉัย coverage โดยคง model preprocessing

30 ตุลาคม 2026 · ตรึงสูตร/ขอบเขต/การทดสอบก่อนอ่านFITfeatures54

ผู้ใช้สั่งแก้วิธีวัดcoverageไม่ให้featureที่IQRใกล้ศูนย์ครอบงำระยะ ก่อนเลือกสูตรฝึกใหม่ รอบ54เป็นdiagnosticเท่านั้น ไม่มีfitmodel/predict/newcut/weight/selector/label/dataset/reference10/WebApp36หรือmodelpreprocessเปลี่ยน ไม่แก้sealed52/53

## วิธีหลักและsensitivityที่กำหนดล่วงหน้า

1. ใช้activecolumns30..114(85ช่อง)จากnormalglobalFIT0เดิม47ทั้งหมด5198/fold ×3fold ผ่านBoundReader42P2ตรวจrole/file/SHA/device/class/fingerprint อ่าน3fullrowmetadataและ3partitionmetadataเฉพาะlocal_roles/indices ไม่อ่านweightarraysหรือattackfeatures/officialCAL/EVAL/outer4/modelobjects
2. สร้างempiricalmidrankmapต่อfeatureจากINNER_FITnormalเท่านั้น: u(x)=(#train<x + 0.5×#train=x)/n ไม่มีsubsampling/randomjitter/interpolationหรือIQRในสูตร ใช้float64ของข้อมูลfloat32เดิม ไม่ใช้CAL/DEVfitmap
3. Main=row_ecdf นับทุกINNERnormalrowตามความถี่ ส่วนsensitivity=group_ecdf ใช้หนึ่งแถวแรกต่อglobalgroupที่เรียงgroup_id ฟิตmapโดยgroupเท่ากัน ทั้งสองแบบกำหนดก่อนผลจริง ไม่เลือกวิธีจากค่าFPที่ดูดีกว่า รายงานทั้งคู่
4. ทุกrankอยู่[0,1] วัดRMS Euclideanบน85ช่องถึงINNERnormalใกล้สุดทั้งglobalและsame-source ด้วยreference rowsเดิม52; INNERqueryต้องกันทุกrowของglobalgroupเดียวกันจากneighborcandidate ไม่มีqueryในCAL/DEVเป็นreference
5. แต่ละfeatureมีcontributionต่อRMS²ไม่เกิน1/85 และdistanceไม่เกิน1ตามขอบเขต ไม่ได้หมายความว่าทุกfeatureมีrelativeinfluenceเท่ากัน: หากต่างเพียงช่องเดียว ช่องนั้นอาจเป็น100%ของระยะรวมได้
6. รายงานtrainmin/max/constant/unique/tie-supportต่อfeature, querybelow/abovefittedrange/novelconstantfeatures, nearestzero-rank-distanceของคนละrawgroup พร้อมtopfeaturecontributions ไม่แปลrankdistance0ว่าเป็นexactinputหรือcoverageสมบูรณ์ เพราะECDFstepและการอิ่มตัวนอกช่วงทำให้rankcollisionได้
7. เปรียบเทียบกับcached52IQRdistanceบนrowidentityเดียวกัน ใช้above-own-INNERleave-group-out-p95เป็นdescriptiveflagเท่านั้น ไม่เทียบขนาดrawdistanceคนละmetricโดยตรง ไม่เปลี่ยนp95ตามFPหรือใช้เป็นattackcut เลือกselector/สูตรฝึก หรืออ้างว่าcoverageเป็นเหตุFPจากassociation
8. ข้อจำกัด: mapฟิตบนINNERทั้งหมด ดังนั้นINNERleave-group-outใช้กับneighbor candidates ไม่ใช่cross-fittransform; baselinep95นี้เป็นdiagnostic ไม่ใช่calibratedcoverageguarantee กลุ่มซ้ำข้ามfoldทำให้ผลรวมไม่อิสระและsourceproxyไม่รับรองunseen-device

## ตรวจรับ

ทดสอบก่อนจริงเรื่องexactmidranks/ties/constant/out-of-range/rankcollisions/scaleinvariance/near-zero-IQR/extremes/readonly/row-vs-groupfrequency/neighborleave-group-out/missingNaN/sourceSHAdenial/modelmaskinvariance/independentscalarparity

หลังfreezeexecutionlock/source/tests/runtime/inputSHAsแล้ว คำนวณrankทุกค่าด้วยvectorและscalarbisectเทียบอิสระ ตรวจbestdistances/contributionboundทุกqueryทั้งสองvariant และrecomputefullnearestminimaสำหรับknownFPunionทุกแถวและ2แถวแรกต่อrole/source เปรียบเทียบ52metadata/FPannotationsเดิมครบ

เก็บfitteddiagnosticmaps/rankednormalframes/nearestrecords/profiles/sensitivity/independentauditและaccesslogเป็นผลใหม่54 exclusivecreate ไม่รันทับ ถ้าผิดเก็บattemptเดิมและแก้ก่อนseal อัปเดตHistorychat/SummarySimple54/History/Status/indexพร้อมเก็บเอกสาร53ฉบับก่อน ผลclassification53/51และreference/modelpreprocessเดิมต้องคงเดิม

แนวคิดECDFboundedมีเอกสารอ้างอิง [QuantileTransformer](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.QuantileTransformer.html) แต่54ใช้exactempiricalmidrankของตนเอง ไม่อ้างว่าเหมือนimplementation/interpolationของsklearn และไม่ได้ใส่transformนี้ในmodelpipeline
