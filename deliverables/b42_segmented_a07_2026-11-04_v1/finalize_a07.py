"""Document the software-only decision without altering the sealed predecessor."""
import argparse,csv,json,re,shutil
from pathlib import Path
from common_contract import HERE,read,save,sha
ROOT=HERE.parents[1]
def write(name,value):
    with(HERE/name).open('x',encoding='utf-8')as f:f.write(value)
def main():
    p=argparse.ArgumentParser();p.add_argument('--tests',required=True);a=p.parse_args();assert re.fullmatch(r'attempt_\d{3}',a.tests)
    out=HERE/'test_evidence'/a.tests;r=read(out/'receipt.json');assert (r['status'],r['tests_run'],r['a07_cases'],r['failures'],r['errors'],r['skipped'])==('SYNTHETIC_SOFTWARE_PASS',202,40,0,0,0)
    assert not r['guard_denials']and not r['budget_exceeded']and r['source_unchanged']
    for group in ('source_bindings','frozen_bindings'):
        for name,h in r[group].items():assert sha(HERE/name)==h,name
    auth=read(HERE/'AUTHORIZATION_A07.json');assert auth['full_replay_authorized']is False and auth['expanded_15GiB_execution_authorized']is False
    long=read(out/'work/a07_test_L01_150001_multiple_parts_restart/LONG_RESULT.json');dense=read(out/'work/a07_test_L02_50001_dense_history_preserved/LONG_RESULT.json');reference=read(out/'work/a07_test_L04_100001_streaming_vs_indexed/ORACLE_RESULT.json')
    attempts=[]
    with(HERE/'case_results.csv').open('x',encoding='utf-8',newline='')as f:
        w=csv.writer(f);w.writerow(['attempt','case','status'])
        for path in sorted((HERE/'test_evidence').glob('attempt_*/receipt.json')):
            t=read(path);attempts.append(dict(attempt=path.parent.name,status=t['status'],cases=t['tests_run'],failures=t['failures'],errors=t['errors']))
            for case,status in t['outcomes'].items():w.writerow([path.parent.name,case,status])
    report=dict(status='A07_SYNTHETIC_SOFTWARE_PASS_ONLY',test_attempt=a.tests,tests=202,new_a07_cases=40,inherited_cases=162,attempts=attempts,long_segmented=long,long_dense=dense,long_oracle=reference,
        source_and_config_unchanged=True,formula_change=False,real_PCAPPacket_records_read=0,real_label_rows_read=0,dataset_downloads=0,new_models=0,new_predictions=0,new_CAL=0,live=False,production_ready=False,
        full_replay_authorized=False,expanded_15GiB_execution_authorized=False,user_new_data_evidence=False,qualified_data_records=0,free_bytes_now=shutil.disk_usage(HERE).free)
    save(HERE/'RESULT.json',report)
    tracker=read(HERE.parent/'b42_continuous_2026-11-04_v1/STAGE_TRACKER.json');tracker['stages'][0].update(status='A07_SOFTWARE_PASS_FULL_CAPTURE_NOT_AUTHORIZED',done='40new+162inherited synthetic cases; segmented ledger and independent bounded-state oracle',remaining='preregister source-bound admission/independent raw-header-order-label streaming bridge and budget before separately authorized full replay; then long-run/live validation')
    tracker['stages'][1]['user_confirmed_no_additional_evidence']=True;tracker['A07_approval']='software and synthetic tests only';tracker['full_replay_authorized']=False;save(HERE/'STAGE_TRACKER.json',tracker)
    small=long['audit']['oracle'];d=dense['audit']['oracle'];s=long['engine']
    text=f'''# ผล A07 — พัฒนาและทดสอบข้อมูลจำลองเท่านั้น

ผู้ใช้อนุมัติเฉพาะพัฒนาและทดสอบ ยืนยันยังไม่มีหลักฐานข้อมูลเพิ่ม รอบนี้ผ่าน software202/202กรณี เป็น40ใหม่+162เดิม ไม่ใช่ผล replayจริง/qualityโมเดล ไม่ได้รับอนุมัติใช้15GiBหรือเปิดเต็มcapture

## สิ่งที่พัฒนา

- ledgerแบ่งSQLiteเป็นส่วน บันทึกbatchในส่วนเดียวและACKหลังcommit ส่วนที่sealแล้วไม่เขียนอีก เชื่อมส่วนด้วยsequence/chain/SHAและbinding ไม่รีเซ็ตkernel/warmupเมื่อขึ้นส่วนใหม่
- ค้นretryจากdisk indexesของทุกส่วนที่rawrangeครอบคลุม ไม่สะสมผลทั้งงานในRAM ใช้single-writer OSlock ตรวจrollback journalหลังprocessถูกปิดก่อนอ่านข้อมูลแบบimmutable เก็บไฟล์ชั่วคราวจากcrashและนับงบ
- ตัวตรวจอิสระไม่importcandidate engine/ledger/parser ใช้prefix arrays+bisectและlastdestinationtime เก็บเฉพาะhistoryใน60วินาทีและcompactarrays ไม่เก็บlist/setของทุกแถวในrun ตรวจrawซ้ำข้ามส่วนผ่านdiskindex ตรวจexpected event/label/contextเป็นstreamและเทียบทุก42ค่า
- runtimeใหม่รับSYNTHETIC_ONLY และเพดานรวม≤1GiBในรอบนี้ ปฏิเสธFIT/DEV/CAL/CONFIRM/feasibilityก่อนสร้างไฟล์ ส่วนactualsource admission/streaming raw-reader bridgeยังไม่เปิดจากผลsoftwareนี้

## หลักฐานสำคัญ

| กรณี | ผล |
|---|---|
| ledgerต่อเนื่อง150001แถว | {s['parts']}ส่วน; checkpoint49999แล้วเดินผ่าน50000/100000/150001; stateหลังเปิดใหม่ตรงเดิม |
| numeric audit150001แถว | {long['audit']['scalars']:,}ค่า; maxerror{long['audit']['max_absolute_error']}; peak history{small['peak_retained_events']:,}แทน150001แถวทั้งงาน |
| 50001แถวที่ยังอยู่ใน60วินาที | เก็บactive history{dense['engine']['active_events']:,}ครบ; เทียบ{dense['audit']['scalars']:,}ค่า ไม่ล้างwindowเพื่อหลบเพดาน |
| oracleเทียบindexed100001แถว | {reference['scalars']:,}ค่าตรงกัน; ท้ายrun retained{reference['oracle']['retained_events']:,}; allocated context entriesสูงสุด{reference['oracle']['peak_allocated_context_events']:,} |
| ปิดโปรเซสจริง | 7จุด รวมก่อน/หลังcommit ระหว่างseal/header/publish และSQLitecache spill; เปิดใหม่ได้prefixที่commitแล้ว retryไม่เพิ่มแถวซ้ำ |
| faultและtamper | quota/SQLiteFULL/partlimit/recordlimit/chain/labels/checkpoint/duplicate raw/binding/lock ผ่านกรณีทดสอบ |

ประวัติattemptทั้งหมด: {json.dumps(attempts,ensure_ascii=False)} รายละเอียด [RESULT.json](RESULT.json), [case_results.csv](case_results.csv), [logล่าสุด](test_evidence/{a.tests}/unittest.txt)

## ขอบเขตที่ยังไม่ได้พิสูจน์

Checkpointยังเป็นexternal hash anchor กู้โดยreplayprefixทั้งหมด O(N) การลบtailล่าสุดทั้งส่วนอาจตรวจไม่ได้ถ้าไม่มีanchor/cursorภายนอกหรือexpected count จึงต้องเก็บanchorแยกและตรึงจำนวนจากsourceเมื่อรับข้อมูลจริง ตัวตรวจnumericอิสระยืนยันchain/valuesตามrepresentationของตน ไม่อ้างว่าคำนวณhashสถานะภายในcandidateแทนตัวcandidateเอง

การทดสอบเป็นprocess-crash ไม่ใช่ไฟดับ/เสียหายฮาร์ดแวร์ ไม่มีlatency/throughput/packet-loss/live-ACK SLA ขีดจำกัดactive1M/keys100kเดิมคงอยู่ ตัวตรวจdistinctdestinationอาจใช้เวลาตามจำนวนdestinationต่อsource แม้หน่วยความจำถูกจำกัดตามwindow จึงยังต้องวัดต้นทุนกับข้อมูลจริง

ยังไม่มีreplayเต็ม3captureในA07นี้ ไม่มีอ่านPCAP/labelsจริง ไม่มีดาวน์โหลด ฝึก ทำนาย ตั้งCAL เปิดCONFIRM เว็บหรือระบบจริง B42ยังเป็นextractor ไม่มีโมเดลB42 รุ่นฝึกล่าสุด53/Full-FIT44/diagnostic54/reference10คงเดิม RF36เป็นoffline prototype

## ลำดับต่อไป

ส่วนพัฒนาและทดสอบตามที่อนุมัติ A07 เสร็จแล้ว หากภายหลังอนุมัติreplayเต็มไฟล์ ต้องตรึงsource-bound admissionและตัวตรวจraw/header/order/labelsแบบstreaming ทดสอบก่อน แล้วใช้captureเดิม3ชุดจากraw1ถึงEOFภายใต้งบ/พื้นที่ที่อนุมัติ คงผลเก่าทั้งหมด การมีพื้นที่ว่างเพิ่มไม่ถือเป็นการอนุมัติรันเอง

ข้อมูลอิสระยังqualified0 ผู้ใช้ยืนยันว่ายังไม่มีหลักฐานเพิ่ม ข้อ2ยังรอสิทธิ์/release/physicaldevice-session/label mapping ข้อ3–6ไม่เริ่มจากsoftwarePASSนี้ ไม่บังคับใช้CIC ดู [สถานะ6ข้อ](STAGE_TRACKER.json)
'''
    write('REPORT_TH.md',text)
    short=f'A07เฉพาะsoftwareผ่าน202/202 (40ใหม่+162เดิม); ledger150001แถว{ s["parts"] }ส่วนผ่านcheckpoint/retryและnumeric audit; oracleเก็บhistoryสูงสุด{small["peak_retained_events"]}แถวในกรณีเวลาเดิน ไม่เก็บทั้งrun กรณีหนาแน่น50001แถวยังคงประวัติครบ ไม่มีreal/full replayหรือฝึกโมเดล ข้อมูลอิสระยังqualified0'
    write('HISTORYCHAT_TH.md','# Historychat — A07 software only\n\nผู้ใช้ตอบ “อนุมัติเฉพาะพัฒนาและทดสอบ” และ “ยังไม่มีหลักฐานเพิ่ม”\n\n'+short+'\n\nAttempts: '+json.dumps(attempts,ensure_ascii=False)+'\n\n[รายงาน](REPORT_TH.md)\n')
    write('SUMMARY_SIMPLE_TH.md','# SummarySimple — A07 software only\n\n'+short+'\n\nส่วนที่อนุมัติรอบนี้เสร็จแล้ว ยังไม่อนุมัติreplayเต็มไฟล์/งบ15GiB และยังไม่พร้อมฝึกB42หรือเปิดใช้งานจริง\n\n[รายงาน](REPORT_TH.md)\n')
    write('USAGE_TH.md',f'''# ใช้ผล A07

หลักฐานล่าสุด: test_evidence/{a.tests}/receipt.json พร้อมsource/frozen snapshot, unittest log และHistorychat/SummarySimple ห้ามเขียนทับattemptเก่า

ทดสอบซ้ำเมื่อมีการแก้โปรแกรมด้วย Python nongpla -B -X utf8 run_a07_tests.py --attempt attempt_NNN โดยใช้เลขใหม่ ผลรวม≤1GiB/attempt ไม่ต้องฝึกหรือเปิดข้อมูลจริง

SegmentedLedger(path, epoch, role='SYNTHETIC_ONLY') รับEventที่จัดลำดับแล้ว ใช้submit/submit_many/checkpoint/summary/close ก่อนauditต้องปิดwriterและส่งbindingที่ตรึงไว้ให้stream_audit.audit พร้อมexpectedstreamเพื่อยืนยันevent/labels/context การผ่านauditที่ไม่มีexpectedstreamพิสูจน์ได้เฉพาะledger consistency/numeric semantics ไม่พิสูจน์source provenance

Checkpoint(path,SHA)เป็นexternalprefixanchorต้องรักษาไว้แยกจากledger การrestoreอ่านprefixทุกส่วน O(N) อย่าเรียกfast recoveryหรือunlimited storage runtimeA07นี้ไม่รับบทบาทข้อมูลจริง อย่าใช้copied legacy actual runnersในสาขาsoftware-only ไม่รันprepare/freezeซ้ำบนartifactที่sealแล้ว

การใช้งานจริงและเว็บต้องผ่านdata/model quality gatesแยก ไม่ส่ง42ช่องเข้าชุดRF36ที่รับ115ช่อง
''')
    before=read(HERE/'PRESERVATION_BASELINE.json')['shared_docs_before'];current={};link=(HERE/'REPORT_TH.md').as_posix()
    for name,h in before.items():
        p=ROOT/name;assert sha(p)==h,name;old=p.read_text('utf-8-sig');i=old.find('\n');new=old[:i+1]+'\n## A07 — อนุมัติเฉพาะพัฒนาและทดสอบ (4พ.ย.2026)\n\n'+short+'\n\n[ผล A07 และขอบเขตที่ยังค้าง]('+link+')\n\n'+old[i+1:];p.write_text(new,encoding='utf-8');current[name]=sha(p)
    save(HERE/'DOCUMENT_BINDINGS.json',dict(before=before,current=current));print(json.dumps(dict(status='A07_REPORTS_WRITTEN',tests=202,long_rows=150001,parts=s['parts'],peak_oracle_history=small['peak_retained_events'],full_replay_authorized=False),ensure_ascii=False))
if __name__=='__main__':main()
