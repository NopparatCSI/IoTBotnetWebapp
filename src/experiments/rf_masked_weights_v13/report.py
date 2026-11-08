import json
import numpy as np
from src.common import CLASSES,read_json,write_json,write_csv
from src.benchmark_protocol import verify_record
from rf_rotation_v6.methods import metrics_summary
from fit_device_comparison_v1.methods import auc_sorted
from .common import OUT,PARENT,ORIGINAL,verify
from .methods import FAMILIES,RECALL_GUARDS

TARGETS=('gafgyt_tcp','gafgyt_udp','mirai_udpplain')
NAMES={'baseline':'baseline115','mask_mih':'mask / sqrt','mask_weighted':'mask / weighted'}
def mean_device(rows,field):
    rr=[r for r in rows if r[field] is not None]
    if not rr:return None
    return float(np.mean([np.mean([r[field] for r in rr if r['evaluation_device']==d]) for d in sorted({r['evaluation_device'] for r in rr})]))
def score_path(r):
    if r['family']=='mask_weighted':return OUT/'scores'/r['fit_id']/r['evaluation_device']/'scores.npz'
    return (PARENT if r['family']=='mask_mih' else ORIGINAL)/'scores'/r['fit_id']/f"multiclass_{r['family']}"/r['evaluation_device']/'scores.npz'

def main():
    verify();verify_record(read_json(OUT/'all_decisions_frozen.json'));records=read_json(OUT/'route_metrics.json');d=read_json(OUT/'decisions.json');points=[];classes=[];ranking=[]
    for r in records:
        meta={k:r[k] for k in ('fit_id','family','evaluation_device','calibration_device','threshold')};m=r['metrics'];points.append(dict(meta,FPR=m['overall']['fpr'],worst_block_FPR=max(q['FPR'] for q in m['normal_blocks']),FP=m['overall']['FP'],FN=m['overall']['FN'],type_F1=m['types']['present_class_macro_f1']))
        for group in ('overall','unmatched','common_unmatched'):
            for cls,p in m[group]['per_class'].items():classes.append(dict(meta,subgroup=group,class_id=cls,support=p['support'],alerts=p['alerts'],recall=p['alert_rate']))
        path=score_path(r);ep=PARENT/'scores'/r['fit_id']/'multiclass_mask_mih'/r['evaluation_device']/'scores.npz'
        with np.load(path,allow_pickle=False) as a,np.load(ep,allow_pickle=False) as effective:
            for field in ('classes','devices','file_id','row_index','blocks'):np.testing.assert_array_equal(a[field],effective[field])
            neg=np.sort(a['scores'][a['classes']==0]);proj=effective['effective_common_unmatched'];pred=a['scores']>=r['threshold']
            for idx,cls in enumerate(CLASSES):
                sel=proj&(a['classes']==idx);n=int(sel.sum());alerts=int(np.sum(sel&pred));classes.append(dict(meta,subgroup='effective_common_unmatched',class_id=cls,support=n,alerts=alerts,recall=alerts/n if n else None))
            for group,mask in [('common_unmatched',a['common_unmatched']),('effective_common_unmatched',proj)]:
                for cls in TARGETS:
                    pos=mask&(a['classes']==CLASSES.index(cls));ranking.append(dict(meta,subgroup=group,class_id=cls,support=int(pos.sum()),auc=auc_sorted(neg,a['scores'][pos]),score_path=str(path),effective_mask_path=str(ep)))
    aggregate=[];common=[];paired=[]
    for family in FAMILIES:
        rs=[r for r in records if r['family']==family];flat=[r for r in points if r['family']==family]
        aggregate.append(dict(family=family,mean_device_FPR=mean_device(flat,'FPR'),type_macro_F1=mean_device(flat,'type_F1'),**metrics_summary(rs),device_FPR_failures=sum(r['FPR']>.012 for r in flat),block_FPR_failures=sum(r['worst_block_FPR']>.02 for r in flat)))
        for group in ('common_unmatched','effective_common_unmatched'):
            for cls in TARGETS:
                cr=[r for r in classes if (r['family'],r['subgroup'],r['class_id'])==(family,group,cls) and r['support']>=20];rr=[r for r in ranking if (r['family'],r['subgroup'],r['class_id'])==(family,group,cls) and r['support']>=20];supports={dev:{r['support'] for r in cr if r['evaluation_device']==dev} for dev in {r['evaluation_device'] for r in cr}};assert all(len(v)==1 for v in supports.values())
                common.append(dict(family=family,subgroup=group,class_id=cls,eligible_unique_held=len(supports),source_rows_no_rotation_repeat=sum(next(iter(v)) for v in supports.values()),mean_device_recall=mean_device(cr,'recall'),worst_route_recall=min((r['recall'] for r in cr),default=None),mean_device_auc=mean_device(rr,'auc')))
    for r in points:
        if r['family']!='mask_weighted':continue
        for reference in ('baseline','mask_mih'):
            b=next(q for q in points if q['family']==reference and all(q[k]==r[k] for k in ('fit_id','evaluation_device','calibration_device')))
            paired.append(dict(fit_id=r['fit_id'],evaluation_device=r['evaluation_device'],calibration_device=r['calibration_device'],reference_family=reference,FPR_change_pp=100*(r['FPR']-b['FPR']),FP_change=r['FP']-b['FP'],FN_change=r['FN']-b['FN'],type_F1_change_pp=100*(r['type_F1']-b['type_F1'])))
    for name,rows in [('route_summary',points),('class_metrics',classes),('ranking_metrics',ranking),('aggregate_summary',aggregate),('common_summary',common),('paired_changes',paired)]:write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)
    current=next(r for r in aggregate if r['family']=='mask_mih');new=next(r for r in aggregate if r['family']=='mask_weighted');change=dict(mean_FPR_change_pp=100*(new['mean_device_FPR']-current['mean_device_FPR']),FP_change=new['FP']-current['FP'],FN_change=new['FN']-current['FN'],type_F1_change_pp=100*(new['type_macro_F1']-current['type_macro_F1']))
    preferred=d['research_comparison']['preferred_research_family'];qualified=d['selected_qualified_family'];relative=d['relative_to_current_mask']['guards']
    weights=[read_json(OUT/'weights'/f'fit_{i:02d}'/'identity.json') for i in range(10)]
    write_json(OUT/'weight_vector_summary.json',weights);write_csv(OUT/'weight_vector_summary.csv',weights)
    write_json(OUT/'findings.json',dict(pilot_complete=True,topic_resolved=False,fold='fold_04',seed=44,new_models=10,new_score_bundles=20,total_route_evaluations=60,training_factor='masked-input pattern sample weights',RF_parameters_unchanged=True,max_features='sqrt',selected_qualified_family=qualified,preferred_research_family=preferred,research_comparison=d['research_comparison'],changes_vs_current_mask=change,outer_test=False,AE_modified=False,dataset_modified=False,old_models_replaced=False,expand_jobs=False))
    table='\n'.join(f"| {NAMES[r['family']]} | {r['mean_device_FPR']*100:.3f}% | {r['maximum_device_FPR']*100:.2f}% | {r['maximum_block_FPR']*100:.2f}% | {r['FP']:,} | {r['FN']:,} | {r['type_macro_F1']*100:.3f}% |" for r in aggregate)
    ctable='\n'.join(f"| {NAMES[r['family']]} | {r['subgroup']} | {r['class_id']} | {r['mean_device_recall']*100:.2f}% | {r['worst_route_recall']*100:.2f}% | {r['mean_device_auc']:.4f} |" for r in common if r['mean_device_recall'] is not None)
    gate='\n'.join(f"| {NAMES[f]} | {'ผ่าน' if q['eligible'] else 'ไม่ผ่าน'} | {', '.join(k for k,v in q['guards'].items() if not v) or 'ผ่านทุกข้อ'} |" for f,q in d['original_quality_assessments'].items())
    preserve=', '.join(k for k in RECALL_GUARDS if not relative[k]) or 'ผ่านRecall/type/coverage/usefulทุกข้อ'
    recommend=('เก็บRF11maskแบบweightedเป็นcandidateวิจัยต่อ ตามpreservationและobjectiveที่ตรึงก่อนfit' if preferred=='mask_weighted' else 'คงRF11mask/sqrtรุ่น10แบบunweightedเป็นcandidateวิจัยหลัก เพราะweightedยังไม่ดีกว่าตามเกณฑ์advancementที่ตรึงก่อนfit')
    qualification=(f'มีfamilyผ่านเกณฑ์pilotที่ตรึงไว้: {NAMES[qualified]} ยังต้องยืนยันหลายfolds/seedsก่อนใช้งาน' if qualified else 'ยังไม่มีfamilyผ่านเกณฑ์ครบ จึงไม่มีqualified/deployedmodelใหม่และไม่ขยายfolds/seedsในรอบนี้')
    simple=f'''# ผลทดลอง RF11mask/sqrt + masked-pattern weights — รุ่น13

**ขั้น1ทดลองเสร็จแล้ว** fold04/seed44 ฝึก10newRF11/20scoresครบ20directions เทียบcurrentmask/sqrtและbaseline115เดิม รวม60routeevaluations {recommend} {qualification}

คงRFparamsทั้งหมด/seed/actualrows/labels/115schema/MaskMIH30เดิม เปลี่ยนเฉพาะsample_weightจากfrequencyของeffectiveinputหลังmaskภายในsourcefileแต่ละfit3 ใช้1/sqrt(freq),clip0.25–4,mean1ต่อfile weightsทั้ง10vectorsตรึงก่อนmodelfitแรก class_weightbalanced_subsampleเดิมยังคูณร่วมตามแต่ละbootstrap

| รุ่น | FPRเฉลี่ยheld | FPRแย่สุดdevice | แย่สุดblock | FPรวม* | FNรวม* | present-classmacroF1 |
|---|---:|---:|---:|---:|---:|---:|
{table}

*FP/FNรวมเป็นrepeatedevaluationsข้ามcalrotations ไม่ใช่uniqueincidents MacroF1เป็นการตั้งชื่อclassที่มีข้อมูล ไม่ใช่detectionF1และไม่แทนFPR/Recall

เทียบcurrentmask: FPRเฉลี่ยเปลี่ยน{change['mean_FPR_change_pp']:+.3f}pp, FP{change['FP_change']:+,}, FN{change['FN_change']:+,}, typeF1{change['type_F1_change_pp']:+.3f}pp

## กลุ่ม input ไม่ซ้ำ

common_unmatched=cohort115float32เดิม; effective_common_unmatched=กลุ่มที่ยังไม่ตรงreferenceหลังmaskจริง ใช้effectivecohortเดียวกันเทียบทั้งสามfamily baseline115ไม่ได้รับmaskในinference

| รุ่น | cohort | class | Recallเฉลี่ยheld | แย่สุดroute | AUCเฉลี่ยheld |
|---|---|---|---:|---:|---:|
{ctable}

## การเลือก

Originalqualityguardsเทียบbaseline115เดิม:

| รุ่น | originaleligible | guardsที่ยังไม่ผ่าน |
|---|---|---|
{gate}

Preservationเทียบcurrentmask: {preserve}; worstdevice/blockFPRไม่แย่ลงทั้งสองข้อ={'ผ่าน' if d['research_comparison']['no_worse_worst_device_and_block_FPR'] else 'ไม่ผ่าน'}; strictobjectiveimprovement={'มี' if d['research_comparison']['strict_objective_improvement'] else 'ไม่มี'}

{recommend} researchpreferenceแยกจากqualified/deployedmodel ไม่ได้หมายถึงดีกว่าทุกmetricหรือทุกคู่ ดูpaired_changes.csvและclass_metrics.csv รวมMiraiUDPทุกrouteก่อนเลือก

**รอบทดลองนี้เสร็จแล้ว แต่หัวข้อความเสถียรยังไม่ปิด** ไม่ลบ/แก้datasetหรือlabels ไม่เปลี่ยนfeaturecache/AE/โมเดลหรือcutoffใช้งานเดิม โมเดลทดลองแยกoutput ไม่เปิดoutertest ไม่เริ่มcandidateอื่นหรือขยายseedsอัตโนมัติ

อ่าน [รายงานพร้อมกราฟ](./EXPERIMENT_REPORT_TH.md), [การตัดสินใจ](./DECISION_TH.md), [weights](./weight_vector_summary.csv), [ผลรายคู่](./route_summary.csv), [ตรวจรับ](./integrity.json)
'''
    (OUT/'SUMMARY_SIMPLE_TH.md').write_text(simple,encoding='utf-8')
    decision=f'''# การตัดสินใจจากรุ่น13

**candidateวิจัยที่แนะนำ: {NAMES[preferred]}**

{recommend}

**โมเดลที่ผ่านเกณฑ์pilotครบ: {NAMES[qualified] if qualified else 'ไม่มี'}**

{qualification}

เกณฑ์originalV6/V10และpreservationรุ่น12คงเดิม เปลี่ยนfamilycandidateเป็นweightedเท่านั้น คัดadmissibleจากRecall/macro/type/coverage/usefulmarginsเดิมเทียบcurrentmaskและworstdevice/blockFPRห้ามสูงขึ้น แล้วใช้worstcommontargetRecall,commonmacroRecall,-worstdeviceFPRตามลำดับ เสมอเก็บcontrol ไม่มีfallbackอ้างผ่าน ไม่มีdeployอัตโนมัติ

ผลpreservation: {preserve}; admissible={d['research_comparison']['admissible_for_research_advancement']}
'''
    (OUT/'DECISION_TH.md').write_text(decision,encoding='utf-8')
    full=simple+'''
## วิธีและตรวจรับ

actualRFtrainfit3เดิม,sourcecal1/held1ไม่ทับกันต่อroute ทั้งหมดoriginaloutertrain ไม่ใช้metadataเป็นmodelinput การgroupweightsด้วยfile_idอ้างเฉพาะdevice/classที่อยู่ในfit3 Weightsspaceเป็น115float32หลังmaskจริง ไม่ใช่hashก่อนmaskของการทดลองรุ่น3/6 สูตรน้ำหนักเดิมแต่representation/controlต่างกัน จึงไม่อ้างผลweightingก่อนmaskว่าทดสอบcandidateนี้แล้ว

คงmax_features=sqrt/tree.max_features_=10/300trees/depth20/leaf1/seed44/classweightbalanced_subsample/RFparamsอื่น คงทุกtrainingrow Sampleweightsไฟล์mean1จึงคงมวลsampleweightต่อfileก่อนbootstrap/classweight ไม่ได้หมายถึงeffectiveclassmassในแต่ละbootstrapจะเท่ากันพอดี ต้องตรวจproductsampleweight×bootstrapcounts×balanced_subsampleจริง

weights/rowidentity/effectivehashes/summaryทั้ง10fitsetsตรึงในall_weights_frozen.jsonก่อนfitแรก ก่อนนั้นไม่สร้างmodelหรือใช้held/calibrationrowsคำนวณweights ตรวจclip/normalization/monotonefrequency/fileisolationเป็นอีกชั้น

ตรึงmodels/scoresทั้งหมดก่อนเลือกsourcebenigncutoffของแต่ละmodelเอง max5blocks/n>=1000/floor1%/>=/nextafter ไม่ยืมcutoffcontrol ไม่ใช้oracleจากรุ่น11หรือheldเลือกcutoff/weights/rows Blocksเป็นvalid-row-rankไม่ใช่timewindows

เกณฑ์deviceFPR1.2%/block2%/macroRecallloss0.1pp/classและnovelRecallloss1pp/typeF1loss1pp/coverage/usefulเหมือนเดิม Novelguardsใช้n>=20และintegerfloor meanFPR/Recall/AUC/F1เฉลี่ยcalrotationsภายในheldแล้วให้น้ำหนักheldเท่ากัน macroRecallhierarchyเดิม AUCdescriptiveไม่ใช้เลือกfamily

ตรวจรับจริงในintegrity.json: weightsfit3-only10vectors/filegroupsตรง,10pipelinesRFparams/mask/rawrows/labelsเหมือนcontrol,3000treesmaxfeatures10ไม่มีmaskedfeature split,30bootstraprootmassesตรงeffectiveweightproduct,full20scoresreproduced,100sourcecalblocks/counts/typeF1/AUC/selectorตรง ตรวจSHAparentV4/V6/V10/V11/V12และ25supplied+89extractedก่อนหลัง ไม่มีการdeployหรือoutertest

## กราฟ

![FPR](./01_FPR.png)

![Common recall](./02_common_recall.png)

![Paired changes](./03_paired_changes.png)

![Guards](./04_guards.png)
'''
    (OUT/'EXPERIMENT_REPORT_TH.md').write_text(full,encoding='utf-8');print(json.dumps(dict(status='reports_ready',research_preferred=preferred,qualified=qualified,changes=change)),flush=True)

if __name__=='__main__':main()
