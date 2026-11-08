"""Independent raw-range selection and header/order audit, with absolute label identities."""
import hashlib,re
from pathlib import Path
from raw_reference_reader import reference_records
from common42_reference import parse_reference
from independent_order import Reference
def reference_labels(path):
    with Path(path).open('rb') as f:
        header=f.readline(65)
        if header.startswith(b'\xef\xbb\xbf'):header=header[3:]
        if header.rstrip(b'\r\n')!=b'"","x"':raise ValueError('LABEL_HEADER')
        index=0
        while True:
            b=f.readline(65)
            if not b:return
            if len(b)>64:raise ValueError('LABEL_LINE_LIMIT')
            if b.endswith(b'\r\n'):b=b[:-2]
            elif b.endswith(b'\n'):b=b[:-1]
            m=re.fullmatch(rb'"([1-9][0-9]*)",([01])',b)
            if m is None:raise ValueError('LABEL_SCHEMA')
            index+=1
            if int(m[1])!=index:raise ValueError('LABEL_INDEX')
            yield int(m[2])


def read_window(capture,label_file,start,end,config,epoch,*,reader=reference_records,progress=None):
    reference=Reference(config);rows=[];labels={};source=reader(capture,maximum=16000000);values=reference_labels(label_file);position=0
    def emit(batch):
        for r in batch:
            v=r.copy();v['window_ordinal']=v['raw'];v['raw']=v['raw']+start-1;rows.append(v)
    try:
        while position<end:
            r=next(source,None)
            if r is None:raise ValueError('WINDOW_SHORT_SOURCE')
            position+=1
            if r['ordinal']!=position:raise ValueError('WINDOW_RAW_GAP')
            value=next(values,None)
            if value is None:raise ValueError('REFERENCE_SHORT_LABELS')
            if position<start:
                if progress and position%200000==0:progress('reference_skip',position)
                continue
            labels[position]=value
            packet={'raw':position-start+1,'time':str(r['time']),'packet_sha':hashlib.sha256(r['data']).hexdigest(),'caplen':r['caplen'],'origlen':r['origlen'],
                'offset':r['offset'],'receive_ns':None,'boot':None,'metadata':sorted([k,v] for k,v in parse_reference(r).items()),'domain':list(epoch[:4]),'capture':epoch[4]}
            emit(reference.apply({'kind':'PACKET','packet':packet}))
            if progress and (position-start+1)%10000==0:progress('reference',position-start+1)
        emit(reference.apply({'kind':'PREFIX_END','count':end-start+1,'labels_count':end-start+1}))
    finally:source.close();values.close()
    return rows,labels
