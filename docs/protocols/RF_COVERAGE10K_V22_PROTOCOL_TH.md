# เตรียมเลือกแถวฝึก10kให้ครอบคลุม — รุ่น22

27ตุลาคม2026 · preparation-only · ยืนยันกลับconfigurationเดิม ไม่ฝึก/scoreโมเดลใหม่

รุ่นอ้างอิงยังเป็นRF11mask/sqrtรุ่น10/2k ส่วนฐานทดลองใช้10kรุ่น16เดิม MI_dir/Hmask30คอลัมน์/effective85/115inputcolumns HH_jit_L0.01_meanindex78ใช้งานตามเดิม ไม่ใช้benign×2 ไม่แก้CURRENT_RESEARCH_REFERENCEหรือไฟล์โมเดลที่ตรึงhashอยู่ ยืนยันด้วยmodelpaths/SHA/mask/RFparams/rootmassจาก2kและ10kเดิมครบ20โมเดล เก็บรุ่น21เป็นผลทดลองไม่ผ่านตามเดิม

เปลี่ยนเฉพาะนโยบายเลือกrow IDsของgafgyt_tcp,gafgyt_udp,mirai_scan ใน10fitsets fold04/seed44/fit3-cal1-held1เดิม แต่ยังไม่fit คงจำนวนmin(10000,valid_rows)ต่อsource file,benign/คลาสอื่น,labels/device/file slots/weights/RF/seed/mask/calibrationเดิม CSVต้นฉบับไม่เปลี่ยน รายการแถวใหม่อยู่resultsแยก

เลือกจากhashmasked85ของsinglefit-sourcefileเท่านั้น APIรับfullhashes,oldselectedpositions,file_id,cap ไม่มีheldfeatures/labels/scores/FP/FN/metric budgetรับไฟล์จริง;คงตัวแทนอย่างน้อยหนึ่งแถวของทุกpatternเดิม เพิ่มตัวแทนหนึ่งแถวต่อmissingpattern เลือกdonorsจากpatternเดิมที่มีซ้ำด้วยseed[44,file_id,22] จำนวนreplacementเท่าจำนวนmissingpatternsจึงน้อยที่สุด ถ้าจำนวนuniqueเกินbudgetให้หยุดรายงานว่าไม่พอ ไม่fallbackแบบเงียบ

คงslotเดิมของทุกแถวที่ไม่ได้ถูกแทน เปลี่ยนrow IDเฉพาะslotของdonorsด้วยตัวแทนpatternใหม่ ไม่sort/shuffleไฟล์ใหม่ทั้งชุด ดังนั้นจำนวนrow-ID-slotsที่เปลี่ยนเท่าจำนวนreplacementจริง ลดการเปลี่ยนbootstrapassignmentของแถวอื่นเมื่อมีการทดลองfitภายหลัง

ตัวเลือกsource3ของแต่ละโมเดลต้องไม่รวมcalibration/held ข้อมูลอุปกรณ์หนึ่งอาจเป็นfitในอีกrotationได้ตามdesignเดิม ตรึงsource/tests/protocol/inputs/cache/modelrefsก่อนสร้างsamples และตรึง10samples+patternreferencesก่อนตรวจheld overlap ห้ามเลือกpartialcoverageหรือแก้seedจากผลheldsupport

สร้างcandidateactualและjointreferencesทั้งraw115/effective85แยกfit/common โดยjoint=union(old2k,old10k,candidate) Old2krawอยู่ในold10krawแบบnested ส่วนcandidate85ต้องรักษาold10k85ครบ Commonrefsรวมเฉพาะfitsetsที่กันheldออก รายงานfixedraw115เดิม,control10k85,candidate85/joint85ใหม่ รวมแถวที่เคยunmatchedแล้วกลายเป็นmatched ไม่เรียกfixedrawที่ตรง85trainแล้วว่าใหม่จริง

ตรวจsupportก่อนอนุญาตวางแผนfit: เกณฑ์เดิมTCP/UDP/UDPplainต้องมี>=20แถวต่อheldอย่างน้อย2held ในทั้งjointrawและjointeffectivecommon นับแต่ละheldครั้งเดียวไม่ซ้ำrotation รายงานจำนวนdistinctpatternsแยกจากจำนวนแถวและmirai_scanทุกคลาสด้วย ถ้าsupportไม่พอให้fit_authorized=false หยุดที่preparationและแผนประเมิน ไม่fit/ผ่อนเกณฑ์/ปรับsamplingจากheldเพื่อให้ผ่าน แม้supportพอ taskนี้ก็ยังไม่อนุญาตfit ต้องตรึงfitprotocolแยกก่อน

การวัดknown-patterncoverageยังมีประโยชน์ แต่ไม่ใช่หลักฐานgeneralization การเพิ่มcoverageอาจทำให้TCP/UDPเหลือnovelเพียง2/1แถวแบบรุ่น15 ไม่ทำการทดลองเดิมซ้ำแล้วอ้างคะแนนสูงจากmemorized/matchedpatterns การประเมินรูปแบบใหม่ต้องมีข้อมูลใหม่จริงหรือแผนgroup/patternholdoutที่แยกdevelopment/finaltestและตรึงก่อนfit ห้ามเปิดoutervalidation/testเพื่อปรับแผนในtaskนี้

ตรวจรับ: samplerunit tests/budget/minimalchanges/determinism/inputnonmutation/roleisolation,ทำซ้ำทุกfilechoicesตรง/labelsและbenign/non-targetunchanged/hashจากactualXตรงcache/fitcommonreferencesและoverlapmasksตรง/directsupportcounts,oldreference20โมเดล85features/rootclassmass1/11/SHAคงเดิม,source/dataset/cache/parent artifactsไม่เปลี่ยน เก็บsource snapshot/แถวก่อนและหลัง/changes/หน่วยseal/readiness/reportไทย/กราฟ/updatecurrentdocsพร้อมก่อนแก้/manifest ไม่มีการรายงานqualityscoreใหม่เพราะยังไม่train
