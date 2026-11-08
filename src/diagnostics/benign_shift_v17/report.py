from src.common import read_json,write_json,write_csv
from .common import OUT,PRIMARY,verify

def primary(r):return r['fit_id']==PRIMARY['fit_id'] and r['held']==PRIMARY['evaluation_device']
def pct(v):return 'N/A' if v is None else f'{100*v:.3f}%'

def main():
    verify();trans=read_json(OUT/'paired_transitions.json');groups=read_json(OUT/'group_summary.json');dist=read_json(OUT/'score_distributions.json');cross=read_json(OUT/'crossover_counts.json');refs=read_json(OUT/'benign_references.json');contrast=read_json(OUT/'feature_contrasts.json');focus=next(r for r in trans if primary(r));pg=[r for r in groups if primary(r)];pd=[r for r in dist if primary(r) and r['block']==-1];pc=next(r for r in cross if primary(r) and r['cap']==10000)
    totals={name:sum(r[name] for r in trans) for name in ('normal_rows','old_FP','new_FP','added_FP','resolved_FP','persistent_FP','stable_TN')};assert totals['new_FP']-totals['old_FP']==totals['added_FP']-totals['resolved_FP']
    aggregate=[]
    fields=('selected_benign_effective','full_fit_benign_effective','attack_2000_effective','attack_10000_effective','selected_outside_minmax_any','full_outside_minmax_any')
    for group in ('added_FP','resolved_FP','persistent_FP','stable_TN'):
        rr=[r for r in groups if r['group']==group];n=sum(r['rows'] for r in rr);a=dict(group=group,rows=n)
        for field in fields:
            key=field+'_rows';a[key]=sum(r[key] for r in rr);a[field+'_fraction']=a[key]/n if n else None
        aggregate.append(a)
    write_json(OUT/'group_aggregate.json',aggregate);write_csv(OUT/'group_aggregate.csv',aggregate)
    lines=['# วินิจฉัยแถวปกติที่เตือนผิดเพิ่ม — รุ่น17','','27ตุลาคม2026 · post-hoc development · fold04/seed44 · 20ทิศทาง · ใช้scoresเดิม ไม่fit/inferenceโมเดลใหม่หรือเลือกcutoffใช้งาน','',
        '## กลุ่มแถวเมื่อเปลี่ยน2,000→10,000','','| กลุ่ม | จำนวนรวมข้ามroutes |','|---|---:|']
    for key in ('added_FP','resolved_FP','persistent_FP','stable_TN'):lines.append(f'| {key} | {totals[key]:,} |')
    lines+=['',f"FPเดิม {totals['old_FP']:,} → ใหม่ {totals['new_FP']:,}; เพิ่มสุทธิ {totals['added_FP']-totals['resolved_FP']:,} = เกิดใหม่ {totals['added_FP']:,} − แก้ได้ {totals['resolved_FP']:,} ไม่ใช่ทุกFPใหม่เกิดจากแถวเดิมที่เตือนผิดอยู่แล้ว ตัวเลขรวมมีการนับแถวเดิมซ้ำเมื่อหมุนcalibration ไม่ใช่incidentsอิสระ",'',
        '## คู่หลัก: Danmini calibration → Samsung held','',f"FP {focus['old_FP']:,} → {focus['new_FP']:,}; added {focus['added_FP']:,}, resolved {focus['resolved_FP']:,}, persistent {focus['persistent_FP']:,}, stable TN {focus['stable_TN']:,}",'',
        '| Cap | กลุ่ม | n | Cutเดิมของcapนั้น | FP | FPR | score median | q99 | KS source/held |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in pd:lines.append(f"| {r['cap']:,} | {r['role']} | {r['n']:,} | {r['threshold']:.6f} | {r['FP']:,} | {pct(r['FPR'])} | {r['q0.5']:.6f} | {r['q0.99']:.6f} | {r['KS']:.6f} |")
    lines+=['','KSรายงานขนาดความต่างของการกระจาย ไม่ใช้p-valueเพราะแถวทราฟฟิกสัมพันธ์กัน Source tailนับtiesแบบ>=และเป็นคำอธิบายตำแหน่งคะแนนเท่านั้น ไม่ใช่p-valueหรือscoreใช้งานใหม่','','## บัญชีคะแนนกับตัวเลขcutoffในคู่หลัก','',
        '| คะแนนจากโมเดล | Cutที่หยิบมาใช้เพื่อวินิจฉัยเท่านั้น | FP |','|---|---|---:|',f"| 2k | cut2k | {pc['old_score_old_cut']:,} |",f"| 10k | cut2k | {pc['new_score_old_cut']:,} |",f"| 2k | cut10k | {pc['old_score_new_cut']:,} |",f"| 10k | cut10k | {pc['new_score_new_cut']:,} |",'',
        f"เฉลี่ยบัญชีสองลำดับ: ส่วนเปลี่ยนคะแนน {pc['average_order_score_component']:+,.1f} และส่วนเปลี่ยนตัวเลขcut {pc['average_order_cut_component']:+,.1f} รวม {pc['FP_change']:+,} ตัวเลขนี้ขึ้นกับcrossoversของคะแนนต่างscale เป็นการแยกทางคณิตศาสตร์ ไม่ใช่causal attribution ไม่ใช่cutoffที่เลือกหรือเสนอdeploy ไม่ใช้heldข้อมูลเลือกเกณฑ์ใหม่",'',
        '## ความครอบคลุมbenignของคู่หลัก','','| กลุ่ม | n | ตรงselected benignหลังmask | ตรงfull fit benignหลังmask | ตรงtrain attack10kหลังmask | มีfeatureนอกselected min/max | มีfeatureนอกfull min/max |','|---|---:|---:|---:|---:|---:|---:|']
    for r in pg:lines.append(f"| {r['group']} | {r['rows']:,} | {pct(r['selected_benign_effective_fraction'])} | {pct(r['full_fit_benign_effective_fraction'])} | {pct(r['attack_10000_effective_fraction'])} | {pct(r['selected_outside_minmax_any_fraction'])} | {pct(r['full_outside_minmax_any_fraction'])} |")
    lines+=['','Full poolคือvalid benignทั้งหมดของfit3เท่านั้น ไม่รวมcalibration/held Selected benignตรงกันทุกcap Exact patternไม่ตรงไม่ได้แปลว่าอยู่นอกขอบเขตทุกfeatureหรือว่าโมเดลเรียนรู้ไม่ได้ ส่วนmin/maxเป็นmarginal envelope ไม่ใช่การพิสูจน์OOD/causality Feature statisticsใช้signed-logเพื่อแสดงผลอย่างเดียว ไม่เปลี่ยนinputRF','','## Featuresที่ต่างในadded FPกับstable TNของคู่หลัก','','| อันดับ | Featureที่RFอ่านจริง | n added / TN | median signed-log added | median signed-log TN | gap/scale |','|---|---|---:|---:|---:|']
    for r in [r for r in contrast if primary(r)][:10]:lines.append(f"| {r['rank']} | {r['feature']} | {r['added_FP_rows']:,}/{r['stable_TN_rows']:,} | {r['added_median_signed_log']:.6g} | {r['TN_median_signed_log']:.6g} | {r['absolute_median_gap_scaled']:.6g} |")
    lines+=['','จัดอันดับเมื่อทั้งสองกลุ่มn>=20 ใช้IQRของselected fit benign ถ้าIQRเป็นศูนย์ใช้q99−q01หรือ1ตามกติกาที่ตรึง ตัด30featuresที่maskออกจากranking/range counts ความต่างนี้เป็นassociation ไม่ใช่feature importanceของRFหรือสาเหตุที่พิสูจน์แล้ว','',
        '![คะแนน](./01_score_tails.png)','','![FPเข้าออก](./02_transitions.png)','','![ความครอบคลุม](./03_primary_coverage.png)','',
        '[แถวตัวอย่างพร้อม115features](./examples_primary.csv) · [ค่าCSVต้นฉบับและเลขบรรทัด](./examples_primary_raw_strings.csv) · [ทุกทิศทาง](./paired_transitions.csv) · [coverageรายกลุ่ม](./group_summary.csv) · [featuresรายกลุ่ม](./feature_profiles.csv) · [ผลตรวจรับ](./integrity.json)','']
    (OUT/'DIAGNOSTIC_REPORT_TH.md').write_text('\n'.join(lines),encoding='utf-8');write_json(OUT/'findings.json',dict(totals=totals,primary_transition=focus,primary_groups=pg,primary_distributions=pd,primary_crossover=pc,group_aggregate=aggregate,primary_top_features=[r for r in contrast if primary(r)][:10],routes=20,new_models=0,new_inference=False,new_deployable_cutoff=False));print('Diagnostic report written.',flush=True)

if __name__=='__main__':main()
