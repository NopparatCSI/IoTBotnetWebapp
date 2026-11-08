from src.common import CLASSES,read_json,write_json
from .main import OUT,verify


def pct(x):return 'N/A' if x is None else f'{100*x:.2f}%'


def main():
    lock=verify();a=read_json(OUT/'class_summary.json');files=read_json(OUT/'file_coverage.json');fit=read_json(OUT/'fit_class_coverage.json');summ=read_json(OUT/'fit_summary.json');bands=read_json(OUT/'frequency_coverage.json')
    lines=['# ความครอบคลุมของข้อมูลที่ใช้ฝึก — รุ่น14','',
        '**ตรวจข้อมูลเสร็จแล้ว ไม่มีการฝึกหรือทำนายใหม่** ใช้รุ่น RF11mask/sqrt รุ่น10เดิม ตรวจ45ไฟล์ของ5อุปกรณ์ outer-train รวม '+f"{lock['full_pool_rows']:,}"+' แถว ใน fold04/seed44 และตรวจ reference แยก10ชุดฝึกที่ใช้3อุปกรณ์ต่อชุด','',
        '## แถวฝึกครอบคลุมรูปแบบมากแค่ไหน','',
        'รูปแบบในตารางหมายถึงค่า float32 ตรงกันทุกคอลัมน์ที่โมเดลใช้ ก่อน mask คือ115คอลัมน์ หลัง mask คือ85คอลัมน์ที่ยังมีข้อมูล ตารางรวมจำนวนรูปแบบแบบแยก source file จึงไม่ได้รวมรูปแบบข้ามอุปกรณ์เป็นหนึ่งเดียว ตัวเลขไม่ใช่ Recall/FPR หรือความแม่นยำ','',
        '| คลาส | แถวฝึก / แถวทั้งหมด | รูปแบบที่พบก่อน mask | รูปแบบที่พบหลัง mask | แถวส่วนที่เหลือที่ตรงกับแถวฝึกหลัง mask |','|---|---:|---:|---:|---:|']
    for cls in CLASSES:
        raw=next(r for r in a if r['class_id']==cls and r['space']=='original115');r=next(r for r in a if r['class_id']==cls and r['space']=='masked85')
        lines.append(f"| {cls} | {r['selected_rows']:,} / {r['pool_rows']:,} | {pct(raw['pattern_coverage'])} | {pct(r['pattern_coverage'])} | {pct(r['remaining_row_coverage'])} |")
    lines+=['','อัตราครอบคลุมรูปแบบ = จำนวนรูปแบบที่มีตัวอย่างฝึก / รูปแบบทั้งหมด ส่วนอัตราครอบคลุมแถวที่เหลือไม่นับแถวที่ถูกใช้ฝึกแล้ว ข้อมูลส่วนที่เหลือยังเป็นข้อมูลของอุปกรณ์ฝึก ไม่ใช่ test อิสระ','',
        '## TCP/UDP รายอุปกรณ์หลัง mask','',
        '| อุปกรณ์ / คลาส | งบแถวเดิม | รูปแบบทั้งหมด | รูปแบบที่มีใน sample | รูปแบบที่ยังไม่มี | แถวที่เหลือซึ่งยังไม่ตรง | ครบทุกแบบได้ในงบเดิมหรือไม่* |','|---|---:|---:|---:|---:|---:|---|']
    targets=[r for r in files if r['space']=='masked85' and r['class_id'] in ('gafgyt_tcp','gafgyt_udp')]
    for r in targets:
        short=r['device_id'].split('_')[0];lines.append(f"| {short} / {r['class_id']} | {r['selected_rows']:,} | {r['pool_patterns']:,} | {r['selected_patterns']:,} | {r['missing_patterns']:,} | {r['remaining_missing_rows']:,} | {'ได้' if r['all_patterns_fit_same_budget'] else 'ไม่ได้'} |")
    lines+=['','*เป็นขอบเขตเชิงทฤษฎีของ exact-pattern coverage ภายในไฟล์ ไม่ได้เลือกแถวใหม่ และไม่รับรองว่าเลือกหนึ่งแถวต่อรูปแบบแล้วโมเดลจะดีขึ้น การเปลี่ยนสัดส่วนข้อมูลอาจเพิ่ม FP หรือทำให้ Recall เสียได้','',
        '## รวม3อุปกรณ์ฝึกแล้วช่วยครอบคลุมกันหรือไม่','',
        'แต่ละแถวต่อไปนี้เป็นจำนวนแถวส่วนที่เหลือของ3 fit devices ที่ยังไม่ตรงกับแถวฝึก class เดียวกัน หลัง mask ช่วงต่ำสุด–สูงสุดข้าม10 fitsets ไม่นับ calibration/held มาช่วย reference','',
        '| คลาส | แถวที่ยังไม่ตรง ต่ำสุด–สูงสุด | อัตราครอบคลุมแถวที่เหลือ ต่ำสุด–สูงสุด |','|---|---:|---:|']
    for cls in ('benign','gafgyt_tcp','gafgyt_udp','mirai_udpplain'):
        rr=[r for r in fit if r['space']=='masked85' and r['class_id']==cls]
        lines.append(f"| {cls} | {min(r['remaining_missing_rows'] for r in rr):,}–{max(r['remaining_missing_rows'] for r in rr):,} | {pct(min(r['remaining_row_coverage'] for r in rr))}–{pct(max(r['remaining_row_coverage'] for r in rr))} |")
    binary=max(r['full_pool_binary_conflicts']['conflicting_label_patterns'] for r in summ if r['space']=='masked85')
    multi=max(r['full_pool_conflicts']['conflicting_label_patterns'] for r in summ if r['space']=='masked85')
    lines+=['',f'หลัง mask พบ fingerprint ที่มีทั้ง benign/attack มากสุด {binary:,} รูปแบบต่อ fit pool และ fingerprint ที่มีหลาย class มากสุด {multi:,} รูปแบบต่อ fit pool รายละเอียดทุกชุดอยู่ใน fit_summary.json ไม่ตีความ fingerprint เท่ากันว่าเป็นเหตุการณ์เดียวกัน','',
        '## วิธีอ่านผลและขอบเขต','',
        '- ค่าไม่ตรงกันทุกคอลัมน์เกิดได้ตามปกติในข้อมูลต่อเนื่อง จึงไม่ใช่หลักฐานว่าโมเดลเรียนรู้ไม่ได้ ควรอ่านคู่กับขอบเขตค่าแต่ละ feature และผลจำแนกเดิม','- feature_range_coverage.csv ตรวจ min/max จาก sample แล้วนับแถวส่วนที่เหลือที่อยู่นอกช่วง แยก115คอลัมน์เดิมกับ85คอลัมน์หลัง mask แต่การอยู่ในช่วงทุกคอลัมน์ไม่ได้แปลว่าครอบคลุมความสัมพันธ์ร่วมทุกมิติ','- frequency_coverage.csv แยกรูปแบบที่พบครั้งเดียว/2–5/6–20/21–100/101–1000/>1000 ครั้ง ส่วน block_coverage.csv แบ่งตามลำดับ valid-row rank ไม่ใช่เวลาที่พิสูจน์แล้ว','- missing_examples.json มีค่าทั้ง115พร้อมไฟล์/เลขแถวต้นทาง (raw row index เริ่ม0; CSV line เริ่ม2สำหรับข้อมูลแถวแรก) เป็นตัวอย่างเชิงวินิจฉัย ไม่ใช่รายชื่อที่จะใช้เพิ่มเข้า training','- ไม่มีการเปิด outer validation/test features ไม่มีการเลือกโมเดล/จุดตัด/แถวฝึกใหม่ ไม่เปลี่ยนไฟล์ dataset หรือแผนแบ่งข้อมูลเดิม','',
        '![ความครอบคลุมรายคลาส](./01_class_coverage.png)','', '![ช่องว่าง TCP/UDP](./02_tcp_udp_patterns.png)','',
        'ข้อมูลละเอียด: [รายไฟล์](./file_coverage.csv), [รายคลาส](./class_summary.csv), [รายชุดฝึกและคลาส](./fit_class_coverage.csv), [ช่วงค่า feature](./feature_range_coverage.csv), [ตัวอย่าง](./missing_examples.csv)','']
    (OUT/'COVERAGE_REPORT_TH.md').write_text('\n'.join(lines),encoding='utf-8')
    findings=dict(protocol_sha256=lock['sha256'],class_summary=a,TCP_UDP_file_results=targets,maximum_masked_binary_conflicts=binary,maximum_masked_multiclass_conflicts=multi,models_fitted=0,new_inference=False,dataset_modified=False)
    write_json(OUT/'findings.json',findings);print('Coverage report written.')


if __name__=='__main__':main()
