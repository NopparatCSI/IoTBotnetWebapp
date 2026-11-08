import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from fit_device_comparison_v1.methods import auc_sorted
from rf_rotation_v6.methods import metrics_summary
from .common import OUT,FAMILY,verify
from .run import source_score

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')


def device_mean(rows,field):
    rr=[r for r in rows if r[field] is not None]
    return float(np.mean([np.mean([r[field] for r in rr if r['evaluation_device']==d]) for d in sorted({r['evaluation_device'] for r in rr})])) if rr else None


def pct(value):return 'N/A' if value is None else f'{100*value:.3f}%'


def main():
    verify();records=read_json(OUT/'route_metrics.json');decision=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[];samples=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','family','evaluation_device','calibration_device','threshold')};m=r['metrics']
        points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],type_F1=m['types']['present_class_macro_f1']))
        groups={'overall':m['overall'],'fixed_raw_unmatched':m['unmatched'],'fixed_raw_common':m['common_unmatched'],
            'joint_raw_unmatched':r['joint_raw_metrics']['unmatched'],'joint_raw_common':r['joint_raw_metrics']['common_unmatched'],
            'joint_effective_unmatched':r['joint_effective_metrics']['unmatched'],'joint_effective_common':r['joint_effective_metrics']['common_unmatched'],
            'actual_raw_unmatched':r['actual_input_diagnostics']['raw']['unmatched'],'actual_effective_unmatched':r['actual_input_diagnostics']['effective']['unmatched']}
        for group,metric in groups.items():
            for c in CLASSES:
                q=metric['per_class'][c];classes.append(dict(meta,subgroup=group,class_id=c,support=q['support'],alerts=q['alerts'],recall=q['alert_rate']))
        with np.load(source_score(r['fit_id'],r['evaluation_device'],r['family']),allow_pickle=False) as a,np.load(source_score(r['fit_id'],r['evaluation_device'],FAMILY),allow_pickle=False) as masks:
            negative=np.sort(a['scores'][a['classes']==0]);pred=a['scores']>=r['threshold']
            for group in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
                for cls in TARGETS:
                    pos=masks[group]&(a['classes']==CLASSES.index(cls));n=int(pos.sum())
                    ranking.append(dict(meta,subgroup=group,class_id=cls,support=n,alerts=int(np.sum(pos&pred)),recall=float(pred[pos].mean()) if n else None,auc=auc_sorted(negative,a['scores'][pos]),score_path=str(source_score(r['fit_id'],r['evaluation_device'],r['family']))))
    aggregate=[];common=[];paired=[]
    for family in ('baseline','mask_mih',FAMILY):
        rr=[r for r in records if r['family']==family];pp=[r for r in points if r['family']==family]
        aggregate.append(dict(family=family,mean_device_FPR=device_mean(pp,'FPR'),type_macro_F1=device_mean(pp,'type_F1'),**metrics_summary(rr),device_FPR_failures=sum(r['FPR']>.012 for r in pp),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in pp)))
        for subgroup in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
            for cls in TARGETS:
                rows=[r for r in ranking if r['family']==family and r['subgroup']==subgroup and r['class_id']==cls]
                first={r['evaluation_device']:r for r in rows}
                common.append(dict(family=family,subgroup=subgroup,class_id=cls,source_rows_no_rotation_repeat=sum(r['support'] for r in first.values()),devices_with_positive_support=sum(r['support']>0 for r in first.values()),eligible_devices_support20=sum(r['support']>=20 for r in first.values()),mean_device_recall=device_mean(rows,'recall'),worst_route_recall=min((r['recall'] for r in rows if r['recall'] is not None),default=None),mean_device_AUC=device_mean(rows,'auc')))
    for cand in [r for r in points if r['family']==FAMILY]:
        for base in ('baseline','mask_mih'):
            old=next(r for r in points if r['family']==base and all(r[k]==cand[k] for k in ('fit_id','evaluation_device','calibration_device')))
            paired.append(dict(fit_id=cand['fit_id'],held=cand['evaluation_device'],calibration=cand['calibration_device'],reference=base,FPR_change_pp=100*(cand['FPR']-old['FPR']),FP_change=cand['FP']-old['FP'],FN_change=cand['FN']-old['FN'],type_F1_change_pp=100*(cand['type_F1']-old['type_F1'])))
    for fid in sorted({r['fit_id'] for r in records}):
        for r in read_json(OUT/'samples'/fid/'file_rows.json'):
            samples.append(dict(fit_id=fid,**{k:r.get(k) for k in ('file_id','source_file','device_id','class_id','budget','pool_rows','pool_patterns','old_patterns','new_patterns','retained_original_rows')},added_rows=len(r['added_raw_rows']),removed_rows=len(r['removed_raw_rows'])))
    for name,data in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking),('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired),('sampling_summary',samples)]:write_json(OUT/(name+'.json'),data);write_csv(OUT/(name+'.csv'),data)
    unique={r['source_file']:r for r in samples if r['class_id'] in ('gafgyt_tcp','gafgyt_udp')}
    write_json(OUT/'sampling_unique_sources.json',list(unique.values()));write_csv(OUT/'sampling_unique_sources.csv',unique.values())
    names={'baseline':'RF11เดิม115','mask_mih':'Mask/sqrtเดิม',FAMILY:'Mask/coverageใหม่'}
    lines=['# ผลทดลองเลือกแถว TCP/UDP ให้ครอบคลุมขึ้น — รุ่น15','','ขั้น1ทดลองครบ10โมเดล/20ชุดคะแนน/20ทิศทาง ในfold04/seed44 คง2,000แถวต่อtarget file เปลี่ยนเฉพาะrow selection ไม่แก้dataset/labels/AEหรือโมเดลเก่า','',
        '| รุ่น | FPRเฉลี่ยheld | FPRอุปกรณ์แย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | Type macroF1 |','|---|---:|---:|---:|---:|---:|---:|']
    for r in aggregate:lines.append(f"| {names[r['family']]} | {pct(r['mean_device_FPR'])} | {pct(r['maximum_device_FPR'])} | {pct(r['maximum_block_FPR'])} | {r['FP']:,} | {r['FN']:,} | {pct(r['type_macro_F1'])} |")
    lines+=['','*ผลรวมข้ามroutesนับแถวเดิมซ้ำ ไม่ใช่จำนวนincidentอิสระ TypeF1คือคุณภาพตั้งชื่อ ไม่ใช่F1แจ้งเตือนหรือเปอร์เซ็นต์พร้อมproduction','',
        f"เลือกแถวเพิ่ม/เอาออกแบบminimal swaps รวม {sum(r['added_rows'] for r in unique.values()):,} แถวเมื่อรวมแยก10sourcefiles และ {sum(r['added_rows'] for r in samples):,} ครั้งเมื่อรวมการใช้ซ้ำข้าม10fitsets ตัวเลขหลังไม่ใช่unique rows ทุกไฟล์targetยัง2,000แถวและครอบคลุมeffective patternsครบ",'',
        '## กลุ่มแถวเปรียบเทียบและความครอบคลุม','','Fixed rawเป็นกลุ่มเดิมของรุ่น10 แถวอาจตรงtrainใหม่แล้ว Joint effectiveเป็นแถวที่ยังไม่ตรงทั้งcontrolและcandidateหลังmaskจริง ต้องอ่านsupportด้วย ไม่ใช้N/Aแทน100%','',
        '| รุ่น | กลุ่ม | คลาส | แถวต้นทางไม่ซ้ำrotation | อุปกรณ์ที่support>=20 | Recallเฉลี่ย | AUCเฉลี่ย |','|---|---|---|---:|---:|---:|---:|']
    for r in common:
        if r['family']=='baseline' or r['subgroup'] not in ('fixed_raw_common','joint_effective_common'):continue
        lines.append(f"| {names[r['family']]} | {r['subgroup']} | {r['class_id']} | {r['source_rows_no_rotation_repeat']:,} | {r['eligible_devices_support20']} | {pct(r['mean_device_recall'])} | {r['mean_device_AUC'] if r['mean_device_AUC'] is not None else 'N/A'} |")
    lines+=['','## การตัดสินใจตามเกณฑ์ที่ตรึง','',f"- Preferred research family: {decision['preferred_research_family']}",f"- Qualified family: {decision['selected_qualified_family']}",f"- Joint novelty/preservation supported: {decision['joint_novelty_and_preservation_supported']}",'- ไม่เปลี่ยนCURRENT_RESEARCH_REFERENCE ไม่deployและไม่เริ่มขั้น2อัตโนมัติ','',
        'เกณฑ์deviceFPR<=1.2%,ทุกblock<=2%และRecall/typeF1/support guardsเดิมคงไว้ ผลดีบนfixed cohortไม่รับรองunseen-input generalizationเมื่อjoint cohortเล็กเกินไป','',
        '![FPR](./01_FPR.png)','','![Recall/support](./02_common_recall.png)','','![Sampling](./03_sampling.png)','',
        'หลักฐาน: [คู่ที่เปลี่ยน](./paired_changes.csv), [รายคลาส](./class_metrics.csv), [จำนวนแถว/รูปแบบรายไฟล์](./sampling_unique_sources.csv), [การเลือกทุกview](./decisions.json)','']
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text('\n'.join(lines),encoding='utf-8')
    write_json(OUT/'findings.json',dict(aggregate=aggregate,common=common,unique_target_sources=10,unique_source_rows_added=sum(r['added_rows'] for r in unique.values()),repeated_fitset_rows_added=sum(r['added_rows'] for r in samples),decision=decision))
    print('Reports written.',flush=True)


if __name__=='__main__':main()
