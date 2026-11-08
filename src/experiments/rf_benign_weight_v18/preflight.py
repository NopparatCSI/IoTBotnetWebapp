import json
import numpy as np
from src.common import read_json
from src.benchmark_protocol import sha256
from multidevice_v1.data import identity_digest
from .common import V16,FAMILY,control_reference
from .methods import select
from .weights import benign_weights

def main():
    old=[r for r in read_json(V16/'route_metrics.json') if r['family'] in ('baseline','mask_mih','mask_n10000')]
    candidate=[dict(r,family=FAMILY) for r in old if r['family']=='mask_n10000'];a=select(old+candidate);assert a['preferred_research_family']=='mask_mih' and a['preserves_10k_recall_and_type_all_views']
    candidate=[dict(r,family=FAMILY) for r in old if r['family']=='mask_mih'];a=select(old+candidate);assert not a['preserves_10k_recall_and_type_all_views'] and a['preferred_research_family']=='mask_mih'
    summary=[]
    for definition in read_json(V16/'experiment_lock.json')['fitsets']:
        fid=definition['fit_id'];path=V16/'samples'/fid/'rows_10000.npz'
        with np.load(path,allow_pickle=False) as a:frame={name:a[name] for name in ('classes','devices','file_id','row_index')}
        ident=next(r for r in read_json(V16/'samples'/fid/'identities.json') if r['cap']==10000);assert identity_digest(frame)==ident['fit_identity_sha256'];w=benign_weights(frame['classes']);assert np.unique(frame['classes']).tolist()==list(range(11)) and int((w==2).sum())==39339;ref=control_reference(fid,10000);assert sha256(ref['model_path'])==ref['model_sha256'];summary.append(dict(fit_id=fid,rows=len(w),benign_rows=int((w==2).sum())))
    print(json.dumps(dict(status='passed',fitsets=10,no_op_10k_not_advanced=True,rollback_2k_predictions_rejected_as_loss_against_10k=True,weights=summary)),flush=True)

if __name__=='__main__':main()
