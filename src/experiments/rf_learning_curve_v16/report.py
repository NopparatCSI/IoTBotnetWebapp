from pathlib import Path
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from rf_rotation_v6.methods import metrics_summary
from fit_device_comparison_v1.methods import auc_sorted
from src.experiments.rf_coverage_v15.report import device_mean,pct
from .common import OUT,FAMILIES,CAPS,verify,reference,score_path

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')
def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
def median(values):return float(np.median(list(values)))

def main():
    lock=verify();records=read_json(OUT/'route_metrics.json');decision=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[];samples=[];paired=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','family','cap','evaluation_device','calibration_device','threshold')};m=r['metrics']
        points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],type_F1=m['types']['present_class_macro_f1']))
        groups={'overall':m['overall'],'fixed_raw_unmatched':m['unmatched'],'fixed_raw_common':m['common_unmatched'],'joint_raw_unmatched':r['joint_raw_metrics']['unmatched'],'joint_raw_common':r['joint_raw_metrics']['common_unmatched'],'joint_effective_unmatched':r['joint_effective_metrics']['unmatched'],'joint_effective_common':r['joint_effective_metrics']['common_unmatched'],'actual_raw_unmatched':r['actual_input_diagnostics']['raw']['unmatched'],'actual_effective_unmatched':r['actual_input_diagnostics']['effective']['unmatched']}
        for group,metric in groups.items():
            for c in CLASSES:
                q=metric['per_class'][c];classes.append(dict(meta,subgroup=group,class_id=c,support=q['support'],alerts=q['alerts'],recall=q['alert_rate']))
        with np.load(score_path(r['fit_id'],r['evaluation_device'],r['family']),allow_pickle=False) as a,np.load(OUT/'cohorts'/r['fit_id']/r['evaluation_device']/'masks.npz',allow_pickle=False) as masks:
            negative=np.sort(a['scores'][a['classes']==0]);pred=a['scores']>=r['threshold']
            for group in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
                for cls in TARGETS:
                    pos=masks[group]&(a['classes']==CLASSES.index(cls));n=int(pos.sum());ranking.append(dict(meta,subgroup=group,class_id=cls,support=n,alerts=int(np.sum(pos&pred)),recall=float(pred[pos].mean()) if n else None,auc=auc_sorted(negative,a['scores'][pos])))
    aggregate=[];common=[];costs=[];score_costs=[];fit_costs=[]
    for family in ('baseline',*FAMILIES.values()):
        rr=[r for r in records if r['family']==family];pp=[r for r in points if r['family']==family]
        aggregate.append(dict(family=family,cap=next((k for k,v in FAMILIES.items() if v==family),None),mean_device_FPR=device_mean(pp,'FPR'),type_macro_F1=device_mean(pp,'type_F1'),**metrics_summary(rr),device_FPR_failures=sum(r['FPR']>.012 for r in pp),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in pp),FPR_both_constraints_pass=sum(r['FPR']<=.012 and r['worst_block_FPR']<=.02 for r in pp)))
        for subgroup in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
            for cls in TARGETS:
                rows=[r for r in ranking if r['family']==family and r['subgroup']==subgroup and r['class_id']==cls];first={r['evaluation_device']:r for r in rows}
                for r in rows:assert r['support']==first[r['evaluation_device']]['support']
                common.append(dict(family=family,subgroup=subgroup,class_id=cls,source_rows_no_rotation_repeat=sum(r['support'] for r in first.values()),eligible_devices_support20=sum(r['support']>=20 for r in first.values()),mean_device_recall=device_mean(rows,'recall'),worst_route_recall=min((r['recall'] for r in rows if r['recall'] is not None),default=None),mean_device_AUC=device_mean(rows,'auc')))
    for cap in CAPS:
        refs=[reference(d['fit_id'],cap) for d in lock['fitsets']]
        for definition in lock['fitsets']:
            fid=definition['fit_id'];ref=reference(fid,cap);ident=next(r for r in read_json(OUT/'samples'/fid/'identities.json') if r['cap']==cap)
            fit_costs.append(dict(cap=cap,fit_id=fid,fit_rows=ident['fit_rows'],fit_seconds=ref['fit_seconds'],fit_seconds_source='historical_V10_not_retrained' if cap==2000 else 'measured_fresh_worker',fit_worker_peak_RSS_bytes=ref.get('fit_worker_peak_RSS_bytes'),model_bytes=Path(ref['model_path']).stat().st_size))
            for device in definition['excluded_devices']:
                folder=(OUT/'control_benchmarks' if cap==2000 else OUT/'scores')/fid/str(cap)/device;score_costs.append(read_json(folder/'performance.json'))
        fc=[r for r in fit_costs if r['cap']==cap];sc=[r for r in score_costs if r['cap']==cap]
        costs.append(dict(cap=cap,fit_rows_min=min(r['fit_rows'] for r in fc),fit_rows_max=max(r['fit_rows'] for r in fc),median_fit_seconds=median(r['fit_seconds'] for r in fc),fit_seconds_source=fc[0]['fit_seconds_source'],median_fit_worker_peak_RSS_MiB=median(r['fit_worker_peak_RSS_bytes']/2**20 for r in fc) if cap>2000 else None,maximum_fit_worker_peak_RSS_MiB=max(r['fit_worker_peak_RSS_bytes']/2**20 for r in fc) if cap>2000 else None,median_model_MiB=median(r['model_bytes']/2**20 for r in fc),median_score_seconds_per_100k_rows=median(r['score_seconds']*100000/r['rows'] for r in sc),median_score_rows_per_second=median(r['score_rows_per_second'] for r in sc),median_score_worker_peak_RSS_MiB=median(r['worker_peak_RSS_bytes']/2**20 for r in sc),maximum_score_worker_peak_RSS_MiB=max(r['worker_peak_RSS_bytes']/2**20 for r in sc)))
    for cand in [r for r in points if r['family'] in ('mask_n5000','mask_n10000')]:
        old=next(r for r in points if r['family']=='mask_mih' and all(r[k]==cand[k] for k in ('fit_id','evaluation_device','calibration_device')));paired.append(dict(fit_id=cand['fit_id'],cap=cand['cap'],held=cand['evaluation_device'],calibration=cand['calibration_device'],FPR_change_pp=100*(cand['FPR']-old['FPR']),FP_change=cand['FP']-old['FP'],FN_change=cand['FN']-old['FN'],type_F1_change_pp=100*(cand['type_F1']-old['type_F1'])))
    for definition in lock['fitsets']:samples.extend(dict(fit_id=definition['fit_id'],**r) for r in read_json(OUT/'samples'/definition['fit_id']/'file_rows.json'))
    for name,rows in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking),('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired),('sampling_summary',samples),('resource_summary',costs),('fit_costs',fit_costs),('score_costs',score_costs)]:save(name,rows)
    lines=['# ผลทดลองข้อ2 — จำนวนแถวฝึก RF11 รุ่น16','','27ตุลาคม2026 · fold04/seed44 · 10fitsets/20ทิศทางต่อขนาด · คงbenign rowsและค่าตั้งRF/mask/calibrationเดิม เพิ่มเฉพาะattack capด้วยnested random extensionจากแถวเดิม ไม่ใช้coverage samplingรุ่น15','','| แถวต่อไฟล์โจมตี | FPRเฉลี่ย | FPRdeviceแย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | Type macroF1 | ผ่านFPRทั้งคู่ |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in aggregate:
        if r['family']=='baseline':continue
        lines.append(f"| {r['cap']:,} | {pct(r['mean_device_FPR'])} | {pct(r['maximum_device_FPR'])} | {pct(r['maximum_block_FPR'])} | {r['FP']:,} | {r['FN']:,} | {pct(r['type_macro_F1'])} | {r['FPR_both_constraints_pass']}/20 |")
    lines+=['','*รวมFP/FNนับแถวเดิมซ้ำข้ามroutes ไม่ใช่incidentอิสระ F1นี้เป็นคะแนนตั้งชื่อคลาส ไม่ใช่เปอร์เซ็นต์พร้อมใช้งานจริง','','## ต้นทุนและจำนวนแถวจริง','','| Cap | แถวฝึกต่อfitset | เวลาfitมัธยฐานวินาที | peak RAM fit workerมัธยฐานMiB | โมเดลมัธยฐานMiB | scoreวินาที/100kแถวมัธยฐาน | peak RAM score workerมัธยฐานMiB |','|---|---:|---:|---:|---:|---:|---:|']
    for r in costs:lines.append(f"| {r['cap']:,} | {r['fit_rows_min']:,}–{r['fit_rows_max']:,} | {r['median_fit_seconds']:.2f}{' (historical)' if r['cap']==2000 else ''} | {r['median_fit_worker_peak_RSS_MiB'] if r['median_fit_worker_peak_RSS_MiB'] is not None else 'N/A'} | {r['median_model_MiB']:.3f} | {r['median_score_seconds_per_100k_rows']:.3f} | {r['median_score_worker_peak_RSS_MiB']:.1f} |")
    lines+=['','2,000reuseโมเดลเดิม จึงใช้เวลาfitที่วัดในรุ่น10 ไม่อ้างว่าเป็นbenchmarkพร้อมกัน และRAMfitเดิมไม่มีค่าจึงN/A Scoreทั้ง3ขนาดวัดใหม่ในworkerแยกเหมือนกัน บันทึกpeak working setก่อนserializeคะแนน/โหลดreferenceเพื่อเปรียบเทียบ RAMรวมimports/model/input; fit workerรวมการบันทึกและโหลดโมเดลกลับ ไม่ใช่RAMเฉพาะRF เวลาเครื่องจริงอาจแปรตามOS/cache ไม่มีการวัดpacket extraction','','## กลุ่มแถวเดิมและกลุ่มที่ยังไม่ตรงtrainทุกขนาด','','| Cap | Cohort | คลาส | แถวต้นทางไม่ซ้ำrotation | อุปกรณ์support>=20 | Recallเฉลี่ย | AUCเฉลี่ย |','|---|---|---|---:|---:|---:|---:|']
    for r in common:
        if r['family']=='baseline' or r['subgroup'] not in ('fixed_raw_common','joint_effective_common'):continue
        cap=next(k for k,v in FAMILIES.items() if v==r['family']);lines.append(f"| {cap:,} | {r['subgroup']} | {r['class_id']} | {r['source_rows_no_rotation_repeat']:,} | {r['eligible_devices_support20']} | {pct(r['mean_device_recall'])} | {r['mean_device_AUC']} |")
    lines+=['','Fixed rawเป็นกลุ่มรุ่น10เดิม แถวอาจตรงtrainของขนาดใหม่แล้ว Joint effectiveใช้uniontrainทุกขนาดหลังmaskจริงร่วมกันทั้ง3โมเดล ต้องดูsupport ไม่ใช้N/Aหรือcohortเล็กแทนหลักฐานเสถียรภาพ','','## การตัดสินใจตามกติกาที่ตรึง','',f"- Preferred research family: {decision['preferred_research_family']}",f"- Qualified family: {decision['selected_qualified_family']}",'- คงเกณฑ์FPRdevice<=1.2%,ทุกblock<=2%,Recall/type/coverage guardsเดิม ไม่เปลี่ยนCURRENT_RESEARCH_REFERENCEอัตโนมัติ ไม่เปิดouter validation/test','',
        '![FPR](./01_FPR.png)','','![Recall](./02_common_recall.png)','','![ต้นทุน](./03_resources.png)','','[รายคู่](./paired_changes.csv) · [รายคลาส](./class_metrics.csv) · [รายแหล่งข้อมูล](./sampling_summary.csv) · [รายละเอียดทรัพยากร](./resource_summary.csv) · [การเลือกทุกview](./decisions.json)','']
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text('\n'.join(lines),encoding='utf-8');write_json(OUT/'findings.json',dict(aggregate=aggregate,common=common,resources=costs,decision=decision));print('Reports written.',flush=True)

if __name__=='__main__':main()
