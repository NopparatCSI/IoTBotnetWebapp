from pathlib import Path
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from rf_rotation_v6.methods import metrics_summary
from fit_device_comparison_v1.methods import auc_sorted
from src.experiments.rf_coverage_v15.report import device_mean,pct
from .common import OUT,V16,V17,FAMILY,FAMILIES,verify,reference,control_reference,score_path

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')
NAMES={'baseline':'RF11เดิม115','mask_mih':'2kฐานรุ่น10','mask_n10000':'10kไม่เพิ่มน้ำหนัก',FAMILY:'10k benign×2'}
def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
def med(values):return float(np.median(list(values)))

def main():
    lock=verify();records=read_json(OUT/'route_metrics.json');decision=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[];paired=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','family','evaluation_device','calibration_device','threshold')};m=r['metrics'];points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],type_F1=m['types']['present_class_macro_f1']))
        groups={'overall':m['overall'],'fixed_raw_unmatched':m['unmatched'],'fixed_raw_common':m['common_unmatched'],'joint_raw_unmatched':r['joint_raw_metrics']['unmatched'],'joint_raw_common':r['joint_raw_metrics']['common_unmatched'],'joint_effective_unmatched':r['joint_effective_metrics']['unmatched'],'joint_effective_common':r['joint_effective_metrics']['common_unmatched']}
        for group,metric in groups.items():
            for cls in CLASSES:
                q=metric['per_class'][cls];classes.append(dict(meta,subgroup=group,class_id=cls,support=q['support'],alerts=q['alerts'],recall=q['alert_rate']))
        with np.load(score_path(r['fit_id'],r['evaluation_device'],r['family']),allow_pickle=False) as a,np.load(V16/'cohorts'/r['fit_id']/r['evaluation_device']/'masks.npz',allow_pickle=False) as masks:
            neg=np.sort(a['scores'][a['classes']==0]);pred=a['scores']>=r['threshold']
            for group in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
                for cls in TARGETS:
                    pos=masks[group]&(a['classes']==CLASSES.index(cls));n=int(pos.sum());ranking.append(dict(meta,subgroup=group,class_id=cls,support=n,alerts=int(np.sum(pos&pred)),recall=float(pred[pos].mean()) if n else None,auc=auc_sorted(neg,a['scores'][pos])))
    aggregate=[];common=[];costs=[];model_costs=[];score_costs=[]
    for family in FAMILIES:
        rr=[r for r in records if r['family']==family];pp=[r for r in points if r['family']==family];aggregate.append(dict(family=family,mean_device_FPR=device_mean(pp,'FPR'),type_macro_F1=device_mean(pp,'type_F1'),**metrics_summary(rr),FPR_both_constraints_pass=sum(r['FPR']<=.012 and r['worst_block_FPR']<=.02 for r in pp)))
        for subgroup in ('fixed_raw_common','fixed_effective_common','joint_raw_common','joint_effective_common'):
            for cls in TARGETS:
                rows=[r for r in ranking if r['family']==family and r['subgroup']==subgroup and r['class_id']==cls];first={r['evaluation_device']:r for r in rows}
                for r in rows:assert r['support']==first[r['evaluation_device']]['support']
                common.append(dict(family=family,subgroup=subgroup,class_id=cls,source_rows_no_rotation_repeat=sum(r['support'] for r in first.values()),eligible_devices_support20=sum(r['support']>=20 for r in first.values()),mean_device_recall=device_mean(rows,'recall'),worst_route_recall=min((r['recall'] for r in rows if r['recall'] is not None),default=None),mean_device_AUC=device_mean(rows,'auc')))
    for family,cap in [('mask_mih',2000),('mask_n10000',10000),(FAMILY,10000)]:
        for definition in lock['fitsets']:
            fid=definition['fit_id'];ref=reference(fid) if family==FAMILY else control_reference(fid,cap);model_costs.append(dict(family=family,fit_id=fid,rows=ref['fit_rows'],fit_seconds=ref['fit_seconds'],fit_peak_RSS_bytes=ref.get('fit_worker_peak_RSS_bytes'),model_bytes=Path(ref['model_path']).stat().st_size,measurement='fresh_V18' if family==FAMILY else 'historical_V16_or_V10'))
            for device in definition['excluded_devices']:
                folder=OUT/'scores'/fid/device if family==FAMILY else (V16/'control_benchmarks' if cap==2000 else V16/'scores')/fid/str(cap)/device;score_costs.append(dict(family=family,**read_json(folder/'performance.json')))
        fc=[r for r in model_costs if r['family']==family];sc=[r for r in score_costs if r['family']==family];costs.append(dict(family=family,fit_rows_min=min(r['rows'] for r in fc),fit_rows_max=max(r['rows'] for r in fc),median_fit_seconds=med(r['fit_seconds'] for r in fc),median_fit_worker_peak_RSS_MiB=med(r['fit_peak_RSS_bytes']/2**20 for r in fc) if cap>2000 else None,median_model_MiB=med(r['model_bytes']/2**20 for r in fc),median_score_seconds_per_100k_rows=med(r['score_seconds']*100000/r['rows'] for r in sc),median_score_worker_peak_RSS_MiB=med(r['worker_peak_RSS_bytes']/2**20 for r in sc),measurement=fc[0]['measurement']))
    for cand in [r for r in points if r['family']==FAMILY]:
        for control in ('mask_mih','mask_n10000'):
            old=next(r for r in points if r['family']==control and all(r[k]==cand[k] for k in ('fit_id','evaluation_device','calibration_device')));paired.append(dict(fit_id=cand['fit_id'],held=cand['evaluation_device'],calibration=cand['calibration_device'],reference=control,FPR_change_pp=100*(cand['FPR']-old['FPR']),FP_change=cand['FP']-old['FP'],FN_change=cand['FN']-old['FN'],type_F1_change_pp=100*(cand['type_F1']-old['type_F1'])))
    for name,rows in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking),('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired),('resource_summary',costs),('model_costs',model_costs),('score_costs',score_costs)]:save(name,rows)
    primary=[]
    r=next(r for r in records if r['family']==FAMILY and r['fit_id']=='fit_07' and r['evaluation_device']=='Samsung_SNH_1011_N_Webcam')
    with np.load(V17/'routes/fit_07/Samsung_SNH_1011_N_Webcam/benign_rows.npz',allow_pickle=False) as old,np.load(score_path('fit_07','Samsung_SNH_1011_N_Webcam',FAMILY),allow_pickle=False) as a:
        normal=a['classes']==0
        for name in FIELDS:np.testing.assert_array_equal(old[name],a[name][normal])
        pred=a['scores'][normal]>=r['threshold']
        for group in ('added_FP','resolved_FP','persistent_FP','stable_TN'):
            mask=old[group];primary.append(dict(group=group,rows=int(mask.sum()),weighted_FP=int(np.sum(mask&pred)),weighted_TN=int(np.sum(mask&~pred)),weighted_alert_fraction=float(pred[mask].mean()) if mask.any() else None))
    save('primary_previous_groups',primary)
    lines=['# ผลทดลองbenignน้ำหนัก2บนแถว10kเดิม — รุ่น18','','27ตุลาคม2026 · fold04/seed44 · 10RF11ใหม่/20score bundles/20ทิศทาง · ใช้rows/labels/ลำดับ/params/maskเหมือน10kทุกค่า เปลี่ยนเพียงsample_weight benign2 attack1 คงclass_weightbalanced_subsample','',
        '| รุ่น | FPRเฉลี่ย | FPRdeviceแย่สุด | FPRblockแย่สุด | FPรวม* | FNรวม* | Type macroF1 | ผ่านFPRทั้งคู่ |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for q in aggregate:
        if q['family']=='baseline':continue
        lines.append(f"| {NAMES[q['family']]} | {pct(q['mean_device_FPR'])} | {pct(q['maximum_device_FPR'])} | {pct(q['maximum_block_FPR'])} | {q['FP']:,} | {q['FN']:,} | {pct(q['type_macro_F1'])} | {q['FPR_both_constraints_pass']}/20 |")
    lines+=['','*FP/FNรวมข้ามroutesมีแถวเดิมซ้ำ ไม่ใช่จำนวนเหตุการณ์อิสระ FPR/Recallเฉลี่ยตามอุปกรณ์ TypeF1เป็นคะแนนตั้งชื่อคลาส ไม่ใช่เปอร์เซ็นต์พร้อมใช้งานจริง','','## กลุ่มแถวที่ยังไม่ตรงtrainทุกโมเดลหลังmask','','| รุ่น | คลาส | แถวไม่ซ้ำrotation | อุปกรณ์support>=20 | Recallเฉลี่ย | AUCเฉลี่ย |','|---|---|---:|---:|---:|---:|']
    for q in common:
        if q['family']=='baseline' or q['subgroup']!='joint_effective_common':continue
        lines.append(f"| {NAMES[q['family']]} | {q['class_id']} | {q['source_rows_no_rotation_repeat']:,} | {q['eligible_devices_support20']} | {pct(q['mean_device_recall'])} | {q['mean_device_AUC']} |")
    lines+=['','ใช้cohortsรุ่น16เดิมร่วมกันทุกfamily น้ำหนักไม่เปลี่ยนactualtrainingrowsหรือhashes ไม่เปลี่ยนตัวหารเพื่อทำให้Recallดูสูง','','## กลุ่มFPที่ตรวจในรุ่น17: Danmini→Samsung','','| กลุ่มตาม2k→10kเดิม | n | รุ่นbenign2ยังFP | รุ่นbenign2เป็นTN |','|---|---:|---:|---:|']
    for q in primary:lines.append(f"| {q['group']} | {q['rows']:,} | {q['weighted_FP']:,} | {q['weighted_TN']:,} |")
    lines+=['','## ต้นทุน','','| รุ่น | เวลาfitมัธยฐานวินาที | peakfitworkerMiB | โมเดลMiB | scoreวินาทีต่อ100kแถว |','|---|---:|---:|---:|---:|']
    for q in costs:lines.append(f"| {NAMES[q['family']]} | {q['median_fit_seconds']:.2f} | {q['median_fit_worker_peak_RSS_MiB'] if q['median_fit_worker_peak_RSS_MiB'] is not None else 'N/A'} | {q['median_model_MiB']:.3f} | {q['median_score_seconds_per_100k_rows']:.3f} |")
    lines+=['','2k/10kcontrolเป็นค่าประวัติจากรุ่น10/16 ไม่ได้fitหรือbenchmarkใหม่พร้อมกัน ส่วนcandidateใช้fresh workersนิยามเดียวกัน peakRSSรวมimports/input/model/ตรวจตามขั้นงาน ไม่ใช่RAMเฉพาะRF ไม่มีค่าRAMfit2kจึงN/A ไม่รวมpacket extraction','','## การเลือกตามเกณฑ์ที่ตรึง','',f"- Preferred research family: {decision['preferred_research_family']}",f"- Qualified candidate: {decision['selected_qualified_family']}",f"- รักษาRecall/typeของ10kทุกview: {decision['preserves_10k_recall_and_type_all_views']}",'- ต้องผ่านquality/preservationเทียบทั้ง2kและ10k คงFPRdevice<=1.2%,ทุกblock<=2%และmarginsเดิม ไม่เปลี่ยนreference/deployอัตโนมัติ ไม่ใช้outervalidation/test','',
        '![FPR](./01_FPR.png)','','![FP/FN](./02_FP_FN.png)','','![Recall](./03_common_recall.png)','','[รายคู่](./paired_changes.csv) · [รายคลาส](./class_metrics.csv) · [ทุกview/guards](./decisions.json) · [ทรัพยากร](./resource_summary.csv) · [FPเดิมรายกลุ่ม](./primary_previous_groups.csv)','']
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text('\n'.join(lines),encoding='utf-8');write_json(OUT/'findings.json',dict(aggregate=aggregate,common=common,resources=costs,primary_previous_groups=primary,decision=decision));print('Reports written.',flush=True)

if __name__=='__main__':main()
