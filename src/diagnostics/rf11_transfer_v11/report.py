import json
from src.common import read_json,write_json,write_csv
from .run import OUT,META,FOCUS,verify

NAMES={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Samsung_SNH_1011_N_Webcam':'Samsung','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}
def label(r):return NAMES[r['calibration_device']]+'→'+NAMES[r['evaluation_device']]

def main():
    verify();cases=read_json(OUT/'case_diagnostics.json');policies=[];bounds=[]
    for a in cases:
        meta={k:a[k] for k in META}
        for p in a['policies']:
            m=p['metrics']['overall'];source_n=sum(q['normal_rows'] for q in p['source_blocks']);source_fp=sum(q['FP'] for q in p['source_blocks'])
            q=dict(meta,policy=p['policy'],threshold=p['threshold'],target_FPR=m['fpr'],target_FP=m['FP'],target_FN=m['FN'],target_worst_block_FPR=max(z['FPR'] for z in p['target_blocks']),source_FPR=source_fp/source_n,source_budget_failures=sum(z['FP']>int(.01*z['normal_rows']+1e-12) for z in p['source_blocks']))
            for cls,short in [('gafgyt_tcp','TCP'),('gafgyt_udp','UDP'),('mirai_udpplain','UDPplain')]:
                for group,suffix in [('common_unmatched',''),('effective_common_unmatched','effective_')]:
                    r=p['metrics'][group]['per_class'][cls];q[suffix+short+'_support']=r['support'];q[suffix+short+'_alerts']=r['alerts'];q[suffix+short+'_recall']=r['alert_rate']
            policies.append(q)
        bounds.append(dict(meta,target_only_feasible=a['target_only_count_constraints_feasible'],joint_feasible=a['source_and_target_count_constraints_feasible'],source_threshold=a['source_threshold'],target_gate_floor=a['target_gate_floor'],joint_floor=a['joint_floor'],recall_ceiling=a['recall_ceiling'],binding_constraints=a['binding_constraints']))
    write_json(OUT/'policy_summary.json',policies);write_csv(OUT/'policy_summary.csv',policies)
    family_counts=[]
    for family in ('baseline','mask_mih'):
        rr=[r for r in bounds if r['family']==family]
        family_counts.append(dict(family=family,routes=len(rr),target_only_feasible=sum(r['target_only_feasible'] for r in rr),joint_feasible=sum(r['joint_feasible'] for r in rr),target_only_impossible=sum(not r['target_only_feasible'] for r in rr),source_added_conflicts=sum(r['target_only_feasible'] and not r['joint_feasible'] for r in rr)))
    write_json(OUT/'feasibility_summary.json',family_counts);write_csv(OUT/'feasibility_summary.csv',family_counts)
    ftable=[]
    for pair in FOCUS:
        for family in ('baseline','mask_mih'):
            pp=[r for r in policies if (r['calibration_device'],r['evaluation_device'])==pair and r['family']==family]
            s=next(r for r in pp if r['policy']=='source');o=next(r for r in pp if r['policy']=='target_gate_oracle')
            ftable.append(f"| {label(s)} / {family} | {s['threshold']:.6f}→{o['threshold']:.6f} | {s['target_FPR']*100:.2f}%→{o['target_FPR']*100:.2f}% | {s['TCP_alerts']}/{s['TCP_support']}→{o['TCP_alerts']}/{o['TCP_support']} | {s['UDP_alerts']}/{s['UDP_support']}→{o['UDP_alerts']}/{o['UDP_support']} | {o['source_budget_failures']}/5 |")
    btable='\n'.join(f"| {label(r)} / {r['family']} | {r['source_threshold']:.6f} | {r['target_gate_floor']:.6f} | {r['recall_ceiling']:.6f} | {'มี' if r['target_only_feasible'] else 'ไม่มี'} | {'มี' if r['joint_feasible'] else 'ไม่มี'} |" for r in bounds)
    counts='\n'.join(f"| {r['family']} | {r['target_only_feasible']}/20 | {r['joint_feasible']}/20 | {r['target_only_impossible']}/20 | {r['source_added_conflicts']}/20 |" for r in family_counts)
    candidate=next(r for r in family_counts if r['family']=='mask_mih')
    result=('มีบางคู่ที่ไม่มีจุดตัดใดบนคะแนนชุดนี้ที่ผ่านทั้งtargetFPcountsและRecallcountguardsพร้อมกัน จึงไม่ควรคาดว่าเปลี่ยนจุดตัดอย่างเดียวจะทำให้ครบทุกเกณฑ์' if candidate['target_only_impossible'] else 'target-onlycomponentcountconstraintsมีช่วงที่เป็นไปได้ทุกคู่ แต่ยังต้องตรวจsourcebudgetและglobalmacroguard ไม่ใช่ผลเลือกthresholdใช้งาน')
    if candidate['source_added_conflicts']:result+=' และบางคู่มีความขัดแย้งเพิ่มเมื่อบังคับsourcebudgetเดิมร่วมด้วย'
    simple=f'''# ตรวจคะแนนและการถ่ายโอนจุดตัด RF11mask — รุ่น11

**ตรวจเสร็จแล้ว** RF11mask20คู่เทียบbaseline20คู่ ใช้40ชุดคะแนนเดิมในfold04/seed44 ไม่มีfit/inferenceใหม่ ไม่เปลี่ยนcutoffใช้งาน

**ผลเรื่องจุดตัด:** {result} ข้อพิสูจน์จำกัดเฉพาะคะแนน/แถว/เงื่อนไขที่วัดนี้ ไม่ได้บอกว่าโมเดลอื่นทำไม่ได้

## สี่คู่ที่มีปัญหาเด่น

เปรียบเทียบsourcecutoffเดิมกับtarget-gateoracle: จุดตัดต่ำสุดจากbenigntargetที่คุมFPRรายdevice<=1.2%/ทุกblock<=2% เพื่อดูขีดจำกัดเชิงวินิจฉัย **oracleใช้ข้อมูลปลายทางชุดเดียวกับที่วัดผล ห้ามนำไปอ้างเป็นวิธีdeployหรือผลทดสอบอิสระ**

| คู่/โมเดล | cutoffเดิม→targetoracle | target FPRเดิม→oracle | commonTCPพบก่อน→หลัง | commonUDPพบก่อน→หลัง | sourceblocksที่เกิน1%เมื่อใช้oracle |
|---|---:|---:|---:|---:|---:|
{chr(10).join(ftable)}

commonใช้cohort115featuresเดิม ส่วนกลุ่มที่ยังไม่ซ้ำหลังmaskจริงรายงานแยกในpolicy_summary.csvที่prefixeffective_ ตัวเลขเป็นแถวซ้ำข้ามโมเดล ไม่ใช่เหตุการณ์อิสระ

## มีช่วงจุดตัดที่ทำได้หรือไม่

| family | ผ่านtargetcounts+Recallcountsได้ | เพิ่มsourcebudgetแล้วยังทำได้ | target+Recallไม่มีช่วง | มีช่วงtargetแต่ติดsource |
|---|---:|---:|---:|---:|
{counts}

Recallcountguardsอ้างbaselineเดิมและยอมเสียfloor(1%×n)ต่อattackclass/overall/actual-unmatched/common-unmatched (noveln>=20) ถ้ามีช่วงยังไม่รับรองglobalmacroRecallgateหรือเลือกโมเดลผ่านทุกข้อ; ถ้าไม่มีช่วงแปลว่าจุดตัดตัวเดียวบนscoresนี้แก้componentconstraintsพร้อมกันไม่ได้

อ่าน [รายงานพร้อมกราฟ](./DIAGNOSTIC_REPORT_TH.md), [ผลทุกpolicy](./policy_summary.csv), [ขอบเขตทุกคู่](./threshold_bounds.csv), [ข้อจำกัดรายคลาส](./recall_constraints.csv) และ [ผลตรวจรับ](./integrity.json)

ยังไม่ปิดหัวข้อความเสถียร ไม่แก้dataset/labels/115features/AE/โมเดล/cutoffเดิม ไม่เปิดoutertest และไม่เริ่มฝึกหรือทดลองเลือกcutoffจริงต่ออัตโนมัติ
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(simple,encoding='utf-8')
    full=simple+f'''
## วิธีและขอบเขต

ใช้20directionsของfit3/cal1/held1ที่ตรึงในรุ่น10 อุปกรณ์ทั้งหมดroleoutertrain source/held/fit3ไม่ทับกันต่อroute ไม่มีการรวมscoreข้ามโมเดล ทั้งสองfamilyมีclasses/devices/file_id/row_index/blocks/matched/common_unmatchedตรงกัน ใช้effective-commonจากcandidateกับทั้งสองfamilyบนแถวเดียวกัน ไม่ถือว่าbaselineได้รับinputmask

คะแนนsource/targetbenign: quantiles/ECDF/KSเป็นeffectsizeไม่มีp-valueเพราะแถวอาจสัมพันธ์กัน AUC=P(scoreattack>scorebenign)+halfties ใช้commonTCP/UDP/UDPplainแยกoriginal/effective ไม่รับรองผลatlowFPRจากAUCอย่างเดียว

sourcecutoffทำซ้ำexact1%max5blocks,n>=1000,nextafterboundary,alert>=cutoff บล็อกเป็นvalid-row-rankไม่ใช่timewindow; target_1pct_oracleใช้สูตรเดียวกันบนtarget ส่วนtarget_gate_oracleใช้floor1.2%รวมdeviceและfloor2%รายblock เลือกlowerboundสูงสุด ค่าแสดงในตารางปัดเพื่ออ่านแต่ใช้float64เต็มคำนวณ ทุกoracleใช้benigntargetซ้ำในการวัดผลและไม่ใช้attacklabelsสร้างfloor

Recallupperboundเป็นการตรวจหลังเห็นlabelheldอย่างเปิดเผย ใช้baselinealertsเดิม: required=max(0,before-floor(.01*n));ถ้าrequired>0 จุดตัดสูงสุดคือscoreของrequired-thhighest (รวมtiesด้วย>=) แล้วเลือกminทุกconstraint คู่ที่floor>ceilingไม่มีช่วงที่ผ่านพร้อมกันในsampleนี้ เพราะthresholdสูงขึ้นทำFPลดและRecallไม่เพิ่ม ไม่มีการใช้ceilingนี้เลือกcutoffจริง

jointfloor=max(sourcecutoff,targetgatefloor) targetonlyfloorอาจลดลงต่ำกว่าsourceและทำให้sourcebudgetเกิน จึงต้องรายงานสองแบบแยกกัน Feasibilityของcomponentguardsไม่ครอบคลุมglobalmacroRecallloss<=0.1ppหรือการเลือกfamilyทั้งหมด ไม่ตีความผ่านสองสามข้อว่าqualifiedmodel

## ขอบเขตครบทุกคู่

| คู่/family | sourcefloor | targetgatefloor | Recallceiling | target-onlyมีช่วง | source+targetมีช่วง |
|---|---:|---:|---:|---:|---:|
{btable}

## กราฟ

![Focus score ECDF](./01_focus_ECDF.png)

![Candidate threshold feasibility](./02_threshold_bounds.png)

![Focus policy tradeoffs](./03_focus_tradeoff.png)

## การตรวจรับ

ทดสอบties/floor/counts/ceiling>=/กรณีไม่มีช่วง ตรวจsourcecutoff40ตรงเดิม sourceblocks200ผ่านงบ, independentcountsทุกpolicy/class/subgroup,sklearnAUC/scipyKS และboundaryminimalityทั้งfloorและceilingด้วยnextafter รายละเอียดจำนวนจริงในintegrity.json ตรวจSHAparentV10/V6รวมโมเดล/คะแนน/ผลและ25supplied+89extractedก่อนหลัง ไม่มีfit/inferenceใหม่

source/protocolตรึงก่อนคำนวณในdiagnostic_lock.json เป็นposthocdevelopment ไม่ใช่preregisteredindependenttest ไม่เปลี่ยนguards/label/overlapหลังเห็นผล ไม่เปลี่ยนcutoffใช้งานหรือเปิดoutertest
'''
    (OUT/'DIAGNOSTIC_REPORT_TH.md').write_text(full,encoding='utf-8')
    write_json(OUT/'findings.json',dict(diagnostic_complete=True,topic_resolved=False,cases=40,mask_routes=20,baseline_routes=20,unique_score_bundles=40,fold='fold_04',seed=44,feasibility=family_counts,new_fit=False,new_inference=False,outer_test=False,dataset_modified=False,deployable_threshold_selected=False,recall_ceiling_uses_target_attack_labels_for_diagnostic_only=True,global_macro_guard_not_implied=True))
    print(json.dumps(dict(status='reports_ready',feasibility=family_counts)),flush=True)

if __name__=='__main__':main()
