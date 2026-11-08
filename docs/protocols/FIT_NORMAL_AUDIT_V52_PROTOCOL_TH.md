# รุ่น52 — ข้อ2 ตรวจ FIT normal coverage/labels/retained weightmass

30 ตุลาคม 2026 · ตรึงก่อนอ่านFITarrays/featuresรอบ52 ผู้ใช้อนุญาตดำเนินตามลำดับหลัง50/51

รอบ52เป็นdiagnostic ไม่มีselector/weight/label/model/dataset/reference/WebAppเปลี่ยน ไม่ฝึก/predict/คำนวณcut อ่าน3fullFITrows36,3partition47,3weights44ที่ตรึง และเฉพาะglobalFITnormal featuresผ่านBoundReader42P2 (role/file/row/group/class/device/SHA/fingerprintครบ) ไม่มีofficialCAL/EVAL/outer4/modelobjects ให้คะแนนเดิมผ่านJSONannotation50เท่านั้น

## แผนตรวจที่ตรึงไว้

1. ตรวจทุกlocalindices/roles/weightsSHAและsubsetเท่ากับ44จริง ทุกfullFITrowยังglobalrole0/sourceภายในfold กลุ่มไม่ข้ามlocalrole labelsคงเดิม ตรวจมวลและจำนวนแถว/กลุ่มแต่ละclassในfullFIT/INNER_FIT/PROXY_CAL/MODEL_DEVด้วยvectorและscalarCounter แยกfullFIT10:1จากอัตราINNERจริง
2. ตรวจFPunion23globalgroups50/FNknown5groupsในmetadata47 พร้อมinventorysource-label เดิม ไม่ใช้scoreเปลี่ยนlabel Datasetbenignlabelไม่ใช่การรับรองbenignจากการเก็บจริงใหม่
3. ใช้normalในINNER_FITเป็นreferenceเท่านั้น diagnostictransform: activecolumns30..114, median/IQRจากINNERnormal, IQR=0ใช้scale1, ไม่clip/log คงmodeltransformเดิมทุกค่า ไม่เอาCAL/DEVร่วมfittransform
4. วัดRMSระยะeuclideanใน85ช่องที่scaleแล้ว ถึงnormalINNERที่ใกล้สุด ทั้งรวม4sourceและsourceเดียวกัน สำหรับINNERLOOต้องกันทุกrowที่groupเดียวกับqueryออก; CAL/DEVgroupdisjointอยู่แล้ว ใช้stablepairwise differences ไม่ใช้norm-dot expansionที่อาจcancellation
5. เปรียบเทียบdistanceของDEVnormalFPdepth6กับTNและknownFPunion โดยรายงานrow/groups/support/quantilesและสัดส่วนเกินp95ของINNERLOOเป็นdiagnosticเท่านั้น ไม่เลือกcut/modelweightsจากระยะนี้ ไม่ถือว่าขาดexacthashในINNERแปลว่าcoverageขาดเพราะgroup-disjointบังคับเช่นนั้นอยู่แล้ว
6. ตรวจระยะbestmatchของทุกqueryและrecomputeglobal/same-source minimaอิสระบนFPunionทุกแถวและ2queriesแรกต่อrole/source เพื่อตรวจการเลือกเพื่อนบ้าน ไม่ทำfeatureimportanceเชิงสาเหตุจากnearestnormalเพียงอย่างเดียว
7. ทดสอบsyntheticก่อนจริง: shape/dtype/finite/normalonly/IQR0/groupLOO/heldlabel/sourcescope/highdynamicrange/knownnearest/independentdistance/weightmass/subset/annotation/support ตรวจmissing/NaN/SHAผิดหยุด เก็บsource/tests/runtime/inputlockก่อนอ่านจริง

ขั้นนี้ไม่มีnearestattackdistance/พิสูจน์groundtruthlabelหรือเหตุผลเชิงcausal ถ้าได้เพียงassociationให้รายงานเช่นนั้น ก่อนข้อ3ต้องเลือกสมมติฐานและcandidateหนึ่งสูตรพร้อมguard/testsแยกversion ไม่ถือว่าน้ำหนัก10:1เป็นสาเหตุFPโดยอัตโนมัติ

เก็บHistorychat/SummarySimple52และฉบับก่อนshared docsครบ รุ่นฝึกล่าสุด49/fullFIT44 วินิจฉัย50และreplay51เดิม reference10/WebApp36เดิม
