from time import perf_counter
import gc,json
import joblib,numpy as np
from sklearn.base import clone
from src.common import read_json,write_json,digest
from src.benchmark_protocol import sha256
from src.train_rf import attack_score
from src.multiclass import predict_class_probabilities,multiclass_metrics
from src.overlap import match_rows
from measurements_v1.run import load_frame
from measurements_v1.hashes import HashIndex
from .common import OUT,BASE,INPUTS,JOBS,key,verify,seal,check
from .data import Features,train_frame,evaluation_x,ROOT_MEASURED
from .methods import pattern_weights,selection_metrics,choose_model


def score(model,x,arm):
    model.n_jobs=1
    if arm=='binary':return np.concatenate([attack_score(model,x[a:a+5000]) for a in range(0,len(x),5000)]),None
    p,types=predict_class_probabilities(model,x,5000);del p;return types['attack_score'],types


def main():
    lock=verify();check(OUT/'features/train_vm',lock);inventory=read_json(BASE/'implementation_lock.json')['inventory'];features=Features('train_vm');index=HashIndex(ROOT_MEASURED/'fingerprint_index')
    if (OUT/'all_models_frozen.json').exists():raise FileExistsError('Models already frozen')
    try:
        for j in JOBS:
            k=key(j);dst=OUT/'models'/k
            if (dst/'completion.json').exists():check(dst,lock);continue
            if dst.exists():raise FileExistsError('Incomplete training job retained')
            dst.mkdir(parents=True);folder=INPUTS/k;m=read_json(folder/'split_manifest.json');train,identity=train_frame(j,features,inventory);hashes=index.query(train,'hash32');weights,summary=pattern_weights(hashes,train['file_id']);np.save(dst/'sample_weights.npy',weights);write_json(dst/'weights_summary.json',summary)
            refs=np.unique(hashes);vm=load_frame(folder,'validation_model',m,inventory);vm_x=evaluation_x(j,vm,features,inventory,'validation_model');matches=match_rows(index.query(vm,'hash32'),refs);weighted={};decisions={};all_metrics={};old_selection=read_json(folder/'model_selection.json')
            for arm in ('binary','multiclass'):
                old_path=folder/'artifacts'/('rf_binary.joblib' if arm=='binary' else 'rf_multiclass.joblib');baseline=joblib.load(old_path);model=clone(baseline);model.set_params(n_jobs=2);labels=(train['classes']!=0).astype(np.uint8) if arm=='binary' else train['classes'];began=perf_counter()
                print(json.dumps(dict(status='RF_fit_started',job=k,arm=arm,rows=len(labels),trees=model.n_estimators)),flush=True)
                model.fit(train['x'],labels,sample_weight=weights);model.n_jobs=1;fit_seconds=perf_counter()-began
                model_path=dst/f'rf_{arm}_weighted.joblib';joblib.dump(model,model_path,compress=3)
                reference=train['x'][np.linspace(0,len(train['x'])-1,min(1000,len(train['x'])),dtype=int)];restored=joblib.load(model_path);restored.n_jobs=1;np.testing.assert_array_equal(model.predict_proba(reference),restored.predict_proba(reference))
                weighted_score,types=score(restored,vm_x,arm);weighted['rf_'+arm]=weighted_score
                if types is not None:
                    f1=multiclass_metrics(vm['classes'],types['closed_set'])['macro_f1'];np.savez_compressed(dst/'VM_multiclass_types.npz',**types);baseline_f1=read_json(folder/'scores/validation_model/classification_argmax.json')['classes']['macro_f1']
                else:f1=baseline_f1=None
                b=selection_metrics(vm['rf_'+arm],vm['classes'],matches,baseline_f1);w=selection_metrics(weighted_score,vm['classes'],matches,f1)
                if float(b['provisional_threshold'])!=float(old_selection['selected'][arm]['threshold']):raise ValueError('Baseline provisional model-selection cutoff changed')
                decision=choose_model(b,w);decisions[arm]=decision;all_metrics[arm]=dict(baseline=b,weighted=w,decision=decision,fit_seconds=fit_seconds,model_size=sum(t.tree_.node_count for t in restored.estimators_),baseline_size=sum(t.tree_.node_count for t in baseline.estimators_),baseline_model_sha256=sha256(old_path),weighted_model_sha256=sha256(model_path),RF_parameters=baseline.get_params())
                print(json.dumps(dict(status='RF_fit_selected',job=k,arm=arm,fit_seconds=fit_seconds,selected=decision['selected_variant'],guards=decision['guards'])),flush=True);del baseline,model,restored,types;gc.collect()
            common={n:vm[n] for n in ('classes','devices','file_id','row_index','rank','blocks')};np.savez_compressed(dst/'VM_weighted_scores.npz',**common,**weighted)
            write_json(dst/'model_selection.json',all_metrics);write_json(dst/'training_identity.json',dict(actual_RF_train_identity_sha256=identity,RF_binary_and_multiclass_same_rows=True,rows=len(train['classes']),weights_sha256=sha256(dst/'sample_weights.npy'),original_RF_parameters_preserved_except_runtime_threads=True,threshold_devices_used=False,metadata_as_features=False))
            seal(dst,lock);del train,vm,vm_x,weighted,weights,hashes;gc.collect()
    finally:features.close();index.close()
    record=dict(experiment_sha256=lock['sha256'],jobs=9,models=18,model_stages={key(j):sha256(OUT/'models'/key(j)/'completion.json') for j in JOBS},selection_role='validation_model_only',threshold_devices_used_for_training_or_selection=False)
    record['sha256']=digest(record);write_json(OUT/'all_models_frozen.json',record);print(json.dumps(dict(status='all_9_model_stages_frozen',new_models=18)),flush=True)


if __name__=='__main__':main()
