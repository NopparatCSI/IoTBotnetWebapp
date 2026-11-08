import csv
from pathlib import Path
import numpy as np
from src.common import ROOT,CLASSES,read_json,write_json,write_csv
from src.data_inventory import audit
from src.analyze_duplicate_extent import load_manifest


def synthetic_fixture(folder):
    folder=Path(folder);data=folder/'synthetic_data';rng=np.random.default_rng(912)
    features=[f'f{i}' for i in range(115)];devices=[f'Device_{i:02d}' for i in range(9)]
    for device in devices:
        for cls,name in enumerate(CLASSES):
            source=Path(device)/'benign_traffic.csv' if not cls else Path(device)/('gafgyt_attacks' if name.startswith('gafgyt') else 'mirai_attacks')/(name.split('_',1)[1]+'.csv')
            target=data/source;target.parent.mkdir(parents=True,exist_ok=True)
            values=rng.normal(cls*.8,.25,size=(60 if cls==0 else 10,115))
            # Exercise quarantine without changing raw row identity conventions.
            if device=='Device_04' and cls==0:values[7,0]=np.nan
            with target.open('w',newline='') as stream:
                writer=csv.writer(stream);writer.writerow(features);writer.writerows(values)
    summary=audit(data,folder/'audit',chunk_rows=100,buckets=4)
    plan=read_json(ROOT/'experiment_plan.json')
    plan['ae_early_stopping_split'].update(excluded_rows_before_boundary=2,minimum_fit_rows_after_gap=4,minimum_stop_rows=2)
    plan['pilot_sampling_caps'].update(rf_train_benign_per_device=8,rf_train_attack_per_file=2,ae_fit_benign_per_device=8,ae_stop_benign_per_device=4)
    plan['rf']['n_estimators']=3;plan['ae'].update(max_epochs=1,patience=1,batch_size=16)
    write_json(folder/'experiment_plan.json',plan)
    rows=[]
    for i,test in enumerate(devices):
        for j,device in enumerate(devices):
            role='test' if j==i else 'validation_threshold' if j in ((i+1)%9,(i+3)%9) else 'validation_model' if j==(i+2)%9 else 'train'
            slot='primary' if j==(i+1)%9 else 'secondary' if j==(i+3)%9 else ''
            rows.append(dict(fold_id=f'fold_{i+1:02d}',device_id=device,role=role,threshold_slot=slot))
    write_csv(folder/'split.csv',rows)
    write_json(folder/'recheck/recheck_summary.json',dict(previous_manifest_sha256=summary['manifest_sha256'],byte_identical_csv_files=99,extracted_inspection_root=str(data)))
    cfg=read_json(ROOT/'configs/multidevice_runner_v1.json')
    cfg.update(profile='synthetic',original_plan=str(folder/'experiment_plan.json'),parent_preparation=None,
        audit_dir=str(folder/'audit'),split_table=str(folder/'split.csv'),recheck_dir=str(folder/'recheck'),
        preparation_output=str(folder/'preparation'),pilot_output=str(folder/'pilot'),calibration_gap=1,minimum_calibration_benign_rows=3,
        rf_fit_threads=1,torch_threads=1,inference_batch=100,chunk_rows=100,rf_grid=dict(steps=10),ae_quantiles=dict(start=.9,stop=1.,steps=5))
    path=folder/'config.json';write_json(path,cfg)
    return path,cfg,plan


def synthetic_scores(seed=31):
    rng=np.random.default_rng(seed);labels=np.tile(np.repeat(np.arange(11),10),2).astype(np.uint8)
    device=np.repeat(np.arange(2),110).astype(np.uint8);file=device.astype(np.uint16)*11+labels
    row=np.tile(np.arange(10),22).astype(np.int64);blocks=(row*5//10).astype(np.uint8)
    return dict(rf=rng.choice([0.,.2,.4,.7,1.],len(labels)),ae=rng.choice([0.,.1,.3,1.,3.],len(labels)),
        classes=labels,devices=device,blocks=blocks,roles=np.full(len(labels),'validation_threshold'),file_id=file,row_index=row,rank=row.copy())
