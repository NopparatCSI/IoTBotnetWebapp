"""Explicit, frozen-artifact-only outer evaluation; never called by preparation."""
from pathlib import Path
import numpy as np
from sklearn.metrics import confusion_matrix,f1_score
from src.common import CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record
from src.pilot_data import PilotData,create_cache,load_cache
from src.evaluate import predictions
from src.multiclass import gated_classes,multiclass_metrics
from src.overlap import overlap_counts
from multidevice_v1.pipeline import score_role,evaluate_calibration
from multidevice_v1.data import check_models


def make_seal(output,manifest,batch_sha):
    output=Path(output)
    checked=read_json(output/'development_verification.json')
    if checked['status']!='passed' or checked['test_features_read']:raise PermissionError('Development verification required before outer test')
    check_models(output/'artifacts',read_json(output/'models_frozen_before_calibration.json'))
    names=['thresholds.json','run_config.json','split_manifest.json','row_manifest.npz','binary_C1_frozen.json','multiclass_C1_frozen.json','development_verification.json','models_frozen_before_calibration.json']
    names += [p.relative_to(output).as_posix() for p in sorted((output/'artifacts').glob('*')) if p.is_file()]
    record=dict(version='multidevice-outer-seal-v1',batch_protocol_sha256=batch_sha,row_manifest_sha256=manifest['sha256'],files={n:sha256(output/n) for n in names})
    record['sha256']=digest(record)
    return record


def check_seal(output,seal):
    verify_record(seal)
    for name,expected in seal['files'].items():
        if sha256(Path(output)/name)!=expected:raise ValueError('Frozen outer-test input changed')


class OuterData(PilotData):
    def __init__(self,*args,authorized=False,job=None,seal=None,**kwargs):
        if not authorized or seal is None:raise PermissionError('Explicit outer-test authorization and freeze required')
        self.job=Path(job);self.seal=seal;check_seal(self.job,seal)
        super().__init__(*args,**kwargs)
        if self.manifest['sha256']!=seal['row_manifest_sha256']:raise ValueError('Outer row identities differ')

    def guard(self,source):
        if source not in self.inventory or self.manifest['devices'].get(source.split('/')[0])!='test':raise PermissionError('Outer reader only accepts the frozen test device')
        if not (self.root/source).resolve().is_relative_to(self.root.resolve()):raise PermissionError('Source escaped root')
        check_seal(self.job,self.seal)

    def test_cache(self):
        entries=[e for e in self.manifest['entries'] if e['role']=='test']
        if not entries:raise ValueError('No outer test entries')
        for e in entries:self.guard(e['source_file'])
        cache=create_cache(self.output/'cache/test',sum(e['count'] for e in entries));offset=0
        for e in entries:
            for rows,values in self.chunks(e['source_file']):
                offset=self.append(cache,offset,values,rows,e,self.inventory[e['source_file']]['file_id'],self.devices.index(e['device_id']))
        if offset!=len(cache['x']):raise ValueError('Outer row coverage changed')
        for a in cache.values():a.flush()
        return load_cache(self.output/'cache/test')


def supported_metrics(truth,predicted):
    value=multiclass_metrics(truth,predicted);supported=np.flatnonzero(np.bincount(truth,minlength=11))
    value.update(macro_f1_supported=float(f1_score(truth,predicted,labels=supported,average='macro',zero_division=0)),
        supported_classes=[CLASSES[i] for i in supported],absent_classes=[c for i,c in enumerate(CLASSES) if i not in supported],
        absent_class_recall='N/A; excluded from supported-class mean; fixed-11 macro is retained')
    return value


def evaluate_outer(output,lock,train,models,config,manifest,batch_sha,authorized=False):
    if not authorized:raise PermissionError('Outer evaluation requires explicit authorization')
    output=Path(output);seal=make_seal(output,manifest,batch_sha);write_json(output/'frozen_before_outer_test.json',seal)
    outer=output/'outer_test';outer.mkdir()
    schema=read_json(output/'artifacts/feature_schema.json')
    data=OuterData(lock['data_root'],manifest,output/'row_manifest.npz',lock['inventory'],schema['feature_names'],outer,config['chunk_rows'],authorized=True,job=output,seal=seal)
    try:
        cache=data.test_cache();bundles,types=score_role(cache,models,outer/'scores','test',config)
        thresholds=read_json(output/'thresholds.json');records=evaluate_calibration(outer/'metrics.json',bundles,thresholds,config,'outer_test')
        # Recount saved points independently of the shared metric helper.
        for r in records:
            b=bundles[r['arm']];point=thresholds[r['arm']][r['policy']]['budgets'][str(r['budget'])][r['method']]
            alert=predictions(b['rf'],b['ae'],point);truth=b['classes']!=0
            counts=dict(TP=int(np.sum(truth&alert)),FP=int(np.sum(~truth&alert)),TN=int(np.sum(~truth&~alert)),FN=int(np.sum(truth&~alert)))
            if any(r[k]!=v for k,v in counts.items()):raise ValueError('Outer detection recount differs')
        class_records=[]
        for policy,definition in thresholds['multiclass'].items():
            for budget,points in definition['budgets'].items():
                pred=gated_classes(types,float(points['E1']['rf_threshold']))
                value=supported_metrics(cache['classes'],pred)
                if value['confusion_matrix']!=confusion_matrix(cache['classes'],pred,labels=np.arange(11)).tolist():raise ValueError('Outer type recount differs')
                class_records.append(dict(policy=policy,budget=float(budget),**value))
        write_json(outer/'gated_type_metrics.json',class_records)
        write_json(outer/'argmax_supported_metrics.json',supported_metrics(cache['classes'],types['closed_set']))
        overlap=[]
        for precision in ['hash64','hash32']:
            for reference in ['rf_train','ae_fit','ae_stop']:
                _,counts=overlap_counts(cache[precision],cache['classes'],train[reference][precision],CLASSES)
                overlap.extend(dict(precision=precision,reference=reference,**r) for r in counts)
        write_csv(outer/'overlap.csv',overlap);check_seal(output,seal)
        result=dict(status='passed',rows=len(cache['classes']),detection_points_recounted=len(records),type_confusions_recounted=len(class_records),
            test_features_read=True,models_and_thresholds_unchanged=True,refit_performed=False,prior_test_results_seen=True,provenance_unresolved=True,
            interpretation='Exploratory outer-device results; earlier binary test outcomes have already been seen; recording independence unverified')
        write_json(outer/'verification.json',result)
        return result
    finally:data.arrays.close()
