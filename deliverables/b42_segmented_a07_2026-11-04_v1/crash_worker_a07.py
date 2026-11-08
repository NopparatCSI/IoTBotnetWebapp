"""Synthetic process-exit probe; never accepts a dataset or PCAP argument."""
import argparse,os
from pathlib import Path
from common_contract import HERE
from fixture_common import EPOCH,event,record
import segmented_ledger
p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('stage');a=p.parse_args()
work=Path(os.environ['PAIR_RECEIVER_TEST_WORK']).resolve();root=Path(a.root).resolve();assert root.is_relative_to(work)
spill=a.stage=='spill'
x=segmented_ledger.SegmentedLedger(root,EPOCH,**({}if spill else dict(part_rows=2,batch_limit=2)))
for n in range(x.last_seq+1,3):x.submit(event(record(n,n)))
def kill(point,wanted):
    if point==wanted:os._exit(83)
segmented_ledger.hit=kill
if spill:
    x.db.execute('PRAGMA cache_size=1')
    x.submit_many([(event(record(n,n)),None,None)for n in range(3,515)],crash='after_process_before_commit')
else:x.submit(event(record(3,3)),crash=a.stage)
raise RuntimeError('Expected process exit was not triggered')
