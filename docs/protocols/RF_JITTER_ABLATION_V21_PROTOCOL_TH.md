# ทดลองปิดHH_jit_L0.01_meanบนแถว10kเดิม — รุ่น21

27 ตุลาคม 2026 · Candidateหนึ่งตัวแปรจากการวินิจฉัยรุ่น20 เป็นposthocdevelopment ไม่ใช่ผลทดสอบอิสระ/production

ใช้fold04/seed44/10fitsets/20ทิศทางเดิม RF11เท่านั้น แต่ละfit3/cal1/held1มาจากoriginaltrain5 ไม่อ่านoutervalidation/test เปลี่ยนเพียงการzero-maskfeatureindex78 HH_jit_L0.01_meanเพิ่มเติมจาก30MI_dir/Hเดิมในpersistedpipeline ทั้งfit/score คง115inputcolumns เหลือ84activefeatures ไม่ลบCSV

ตรึงrow IDs/labels/device/file/order/rawXจากรุ่น16cap10kทุกค่า ไม่มีsamplingใหม่ ไม่เพิ่มbenignหรือsampleweight คงclass_weightbalanced_subsample,300trees/depth20/leaf1/sqrt/bootstrap/seed44เดิม RF.n_features_in=115,max_featuresจริง10 ใช้2threadsfit/1threadscoreตามเดิม ฝึก10โมเดลใหม่/20fullscore bundles เก็บผลแยก ไม่แทนโมเดลเก่า

ก่อนfitแรกตรึงsource/tests/protocol/parent artifacts/currentreference/runtime/cache identities และ84dimhashesของ45trainfiles,10actualfitreferences,5commonreferences,20cohortbundles มีunitsealsและall_cohorts_frozen marker ระบุoverlap/coverageจำนวนจริงก่อนเห็นผลfit

การเปรียบเทียบ: original115reference,2kcurrent,10kcontrolและcandidate รวม80records รายงานfixedraw115เดิม,jointrawเดิม และsharedjoint-effective84ใหม่ สำหรับ84noveltyใช้candidate10kprojected84referencesทั้งfitและcommonที่กันheldออก projectionและnestedrowsทำให้novel84เป็นsubsetของnovel85/rawของcontrols ต้องพิสูจน์subset/metadataตรงกันก่อนfit Controlsคำนวณmetricsบน84cohortsเดียวกันจากscoresเดิม ห้ามเอา85cohortsเดิมมาเรียกว่าunseenหลังmaskเพิ่ม

Candidateแต่ละทิศทางcalibrateใหม่จากsourcebenignของตัวเองเท่านั้น กฎ1%integerต่อ5rankblocks/min1000,comparator>=,nextafterและmaxcutเดิม ตรึงmodels/scoresทั้งหมดก่อนเลือกcut ไม่ใช้heldlabelsเลือกcutหรือปรับmaskเพิ่ม

คงV6/V13qualityguardsและmarginsเดิมทั้งabsoluteFPRdevice<=1.2%/ทุกblock<=2%,macro/per-class/actual-unmatched/common-unmatchedRecall,typeF1,targetcoverage>=20แถวอย่างน้อย2heldต่อTCP/UDP/UDPplain/useful ทดสอบpreservationเทียบทั้ง2kและ10kในสามviews Researchadvancementต้องไม่ทำworstdevice/blockFPRแย่กว่า2kและobjectiveดีขึ้นตามกฎเดิม ถ้าnovel84เล็กเกินsupportให้รายงานinsufficient ไม่ผ่อนเกณฑ์หรือใช้fixedrawคะแนนสูงชดเชย

ตรวจรับ: actualrawX/metadataเหมือน10k,fit3roleguard,3000ต้นไม่split31maskcols/bootstrapseedsตรงcontrol/benignและattacknormalizedrootmass1/11ไม่ใช่benign×2,bootstrapclass-weightproductอิสระ30ต้น,roundtrip/maskinvariance,fullscores20ชุดทำซ้ำตรง,sourcecalibration100blocks/directclasscounts/typeF1/AUCกับindependentlibraries,84hashesเทียบXและsubsetnoveltyก่อน/หลัง,parent/models/dataset/cache/currentreferencehashesไม่เปลี่ยน พร้อมต้นทุนfit/score/RAM/ขนาดโมเดล นิยามเดียวกับรุ่น16 controlsเป็นค่าประวัติไม่ใช่benchmarkพร้อมกัน

รายงานภาพรวมและคู่Danmini→Samsung/SimpleHome พร้อมข้อจำกัดgroupเล็กและposthocselection ถ้าไม่ผ่านคง2k เก็บผลลบ ไม่เพิ่มfeaturemaskอื่น/weights/sampling/folds/seedsอัตโนมัติ แม้pilotดีขึ้นก็ยังไม่รับรองproductionหรือเปลี่ยนreferenceเอง
