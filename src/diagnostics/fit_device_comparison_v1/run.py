import argparse,json
import numpy as np
from src.common import read_json,write_json
from rf_pattern_v3.common import check
from rf_inner_device_v4.common import verify as verify3
from rf_multical_v5.common import verify as verify2
from .common import OUT,FIT2,FIT3,JOBS,key,prepare,verify
from .methods import aligned,cohorts,model_metrics

FIELDS=('classes','devices','file_id','row_index','blocks')


def run():
    lock=verify();parents={2:verify2(),3:verify3()};results=[]
    if (OUT/'analysis_completion.json').exists():raise FileExistsError('Completed comparison preserved')
    for j in JOBS:
        k=key(j)
        for root3 in sorted((FIT3/'inner'/k).iterdir()):
            if not root3.is_dir():continue
            root2=FIT2/'jobs'/k/root3.name;s3=read_json(root3/'split.json');s2=read_json(root2/'split.json')
            assert s3['evaluation_device']==s2['evaluation_device'] and s3['calibration_device']==s2['calibration_devices'][0]
            assert set(s2['fit_devices'])<set(s3['fit_devices']) and set(s3['fit_devices'])-set(s2['fit_devices'])=={s2['calibration_devices'][1]}
            assert s3['evaluation_identity_sha256']==s2['evaluation_identity_sha256'] and s3['calibration_identity_sha256']==s2['calibration_identity_sha256'][0]
            for arm in ('binary','multiclass'):
                for family in ('baseline','weighted'):
                    unit3=root3/f'{arm}_{family}';unit2=root2/f'{arm}_{family}';check(unit3,parents[3]);check(unit2,parents[2]);r3=read_json(unit3/'evaluation.json');r2=read_json(unit2/'evaluation.json')
                    with np.load(unit2/'held_scores.npz',allow_pickle=False) as h2,np.load(unit3/'held_scores.npz',allow_pickle=False) as h3,np.load(unit2/'calibration_0.npz',allow_pickle=False) as c2,np.load(unit3/'calibration_scores.npz',allow_pickle=False) as c3:
                        aligned(h2,h3,FIELDS);aligned(c2,c3,('file_id','row_index','blocks'));masks=cohorts(h2['matched'],h3['matched']);classes=h2['classes'];blocks=h2['blocks']
                        models={}
                        for n,h,c,score_name,cal_name,cut in [(2,h2,c2,'scores','scores',r2['thresholds']['one']),(3,h3,c3,'rf_score','rf_score',r3['rf_threshold'])]:
                            models[str(n)]=model_metrics(h[score_name],classes,blocks,c[cal_name],c['blocks'],cut,masks)
                        record=dict(j,arm=arm,family=family,evaluation_device=root3.name,source_calibration_device=s3['calibration_device'],added_fit_device=s2['calibration_devices'][1],fit2_devices=s2['fit_devices'],fit3_devices=s3['fit_devices'],fit2_rows=s2['fit_rows'],fit3_rows=s3['fit_rows'],
                            source_paths=dict(fit2=str(unit2),fit3=str(unit3)),models=models,
                            fixed_cohort_rows={name:int(mask.sum()) for name,mask in masks.items()},
                            type_macro_F1_fit2=r2['policies']['one']['types']['present_class_macro_f1'] if arm=='multiclass' else None,
                            type_macro_F1_fit3=r3['metrics']['types']['present_class_macro_f1'] if arm=='multiclass' else None,
                            pairing=dict(held_rows_exact=True,calibration_rows_exact=True,fit_device_nested=True),analysis_sha256=lock['sha256'])
                        for name,old in [('2',r2['policies']['one']['overall']),('3',r3['metrics']['overall'])]:
                            actual=models[name]['operating_points']['source_one']['cohorts']['all']
                            for field in ('TP','FP','TN','FN','per_class'):assert actual[field]==old[field]
                    write_json(OUT/'pairs'/k/root3.name/(arm+'_'+family+'.json'),record);results.append(record)
                    print(json.dumps(dict(status='pair_compared',job=k,held=root3.name,arm=arm,family=family,common_unmatched_rows=record['fixed_cohort_rows']['common_unmatched'])),flush=True)
    assert len(results)==60;write_json(OUT/'paired_results.json',results);write_json(OUT/'analysis_completion.json',dict(status='complete',pairs=60,models_read=120,no_fit=True,new_inference=False,outer_test=False,analysis_sha256=lock['sha256']))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));a=p.parse_args();prepare() if a.command=='prepare' else run()
