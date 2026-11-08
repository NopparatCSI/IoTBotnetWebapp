import argparse,json,shutil
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score,roc_curve
import sklearn.metrics._ranking as ranking_module
import scipy.stats._mannwhitneyu as mw_module
from src.common import ROOT,CLASSES,read_json,write_json,write_csv,digest
from src.benchmark_protocol import sha256,verify_record,runtime_versions
from src.experiments.rf_benign_weight_v18.common import OUT as V18,V16,V17,V10,ORIGINAL,FIELDS,verify as verify18,score_path,control_reference,reference,dataset_unchanged,verify_manifest
from .methods import budget_floor,block_floor,gate_floor,ceiling,counts,summary,ks,crossover

OUT=ROOT/'results/score_threshold_v19';SOURCE=ROOT/'src/diagnostics/score_threshold_v19';PROTOCOL=ROOT/'docs/protocols/SCORE_THRESHOLD_V19_PROTOCOL_TH.md'
FAMILIES=('mask_mih','mask_n10000','mask_benign2')
FOCUS=(('fit_07','Samsung_SNH_1011_N_Webcam'),('fit_06','SimpleHome_XCS7_1003_WHT_Security_Camera'))
GROUPS=('overall','fixed_raw_unmatched','fixed_raw_common','joint_effective_unmatched','joint_effective_common')
META=('fit_id','family','evaluation_device','calibration_device')

def selected():
    rs=read_json(V18/'route_metrics.json')
    return [next(r for r in rs if r['fit_id']==fid and r['evaluation_device']==dev and r['family']==family) for fid,dev in FOCUS for family in FAMILIES]

def save(name,rows):write_json(OUT/(name+'.json'),rows);write_csv(OUT/(name+'.csv'),rows)

def prepare():
    if OUT.exists():raise FileExistsError('Preserve previous diagnostic')
    verify18(deep=True)
    for folder in (V18,V16,V17,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();rs=selected();assert len(rs)==6 and all(r['calibration_device']=='Danmini_Doorbell' for r in rs)
    files=[*sorted(SOURCE.glob('*.py')),*sorted((ROOT/'tests/experiments/score_threshold_v19').glob('*.py')),PROTOCOL,V18/'REPORT_MANIFEST.json',V16/'REPORT_MANIFEST.json',V17/'REPORT_MANIFEST.json',V18/'route_metrics.json',V18/'delivery_verdict.json',ROOT/'models/research_reference/CURRENT_RESEARCH_REFERENCE.json',ROOT/'configs/compat/runtime_layout.json',ROOT/'docs/organization/migration_v2/DOCUMENT_LOCATIONS.json']
    for r in rs:
        fid=r['fit_id'];family=r['family'];files.extend([score_path(fid,r['calibration_device'],family),score_path(fid,r['evaluation_device'],family),V16/'cohorts'/fid/r['evaluation_device']/'masks.npz',V16/'cohorts'/fid/r['evaluation_device']/'completion.json'])
        ref=reference(fid) if family=='mask_benign2' else control_reference(fid,2000 if family=='mask_mih' else 10000)
        files.append(Path(ref['model_path']))
    OUT.mkdir()
    for p in files:
        if p.suffix in ('.py','.md'):
            q=OUT/'source_snapshot'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    lock=dict(runtime=runtime_versions(),focus=[list(x) for x in FOCUS],families=FAMILIES,cases=6,unique_score_bundles=12,bindings={str(p):sha256(p) for p in files},dependencies={str(Path(m.__file__).resolve()):sha256(m.__file__) for m in (ranking_module,mw_module)},new_models=0,new_inference=False,new_deployable_threshold=False,target_gate_rates=dict(device=.012,block=.02),source_block_rate=.01,recall_losses=[0.,.01],novel_minimum_support=20,post_hoc_development=True,outer_validation_or_test=False,dataset_modified=False,old_models_replaced=False,current_reference_changed=False)
    lock['sha256']=digest(lock);write_json(OUT/'diagnostic_lock.json',lock);print(json.dumps(dict(status='prepared',sha256=lock['sha256'])),flush=True)

def verify():
    lock=verify_record(read_json(OUT/'diagnostic_lock.json'));assert lock['runtime']==runtime_versions()
    for p,h in {**lock['bindings'],**lock['dependencies']}.items():assert sha256(p)==h,p
    verify18();return lock

def load(fid,device,family):
    with np.load(score_path(fid,device,family),allow_pickle=False) as a:return {k:a[k] for k in (*FIELDS,'scores')}

def masks(fid,device,n):
    with np.load(V16/'cohorts'/fid/device/'masks.npz',allow_pickle=False) as a:return dict(overall=np.ones(n,bool),**{k:a[k] for k in GROUPS[1:]})

def parent_group(r,group):
    if group=='overall':return r['metrics']['overall']
    field='metrics' if group.startswith('fixed_raw') else 'joint_effective_metrics'
    return r[field]['common_unmatched' if group.endswith('_common') else 'unmatched']

def policies_for(r,c,e,mm):
    normal=e['classes']==0;sn=c['classes']==0;source=r['threshold'];t=gate_floor(e['scores'][normal],e['blocks'][normal])
    ts=dict(source=source,target_gate_oracle=t,source_and_target_gate_oracle=max(t,source))
    return [dict(policy=name,threshold=float(cut),source_FP=int(np.sum(c['scores'][sn]>=cut)),source_FPR=float(np.mean(c['scores'][sn]>=cut)),source_blocks=[dict(block=b,normal_rows=int(np.sum(sn&(c['blocks']==b))),FP=int(np.sum(sn&(c['blocks']==b)&(c['scores']>=cut)))) for b in range(5)],target_blocks=[dict(block=b,normal_rows=int(np.sum(normal&(e['blocks']==b))),FP=int(np.sum(normal&(e['blocks']==b)&(e['scores']>=cut)))) for b in range(5)],groups={g:counts(e['classes'],e['scores'],mask,cut) for g,mask in mm.items()}) for name,cut in ts.items()]

def analyze():
    lock=verify()
    if (OUT/'analysis_complete.json').exists():raise FileExistsError('Completed analysis preserved')
    rs=selected();cases=[];class_rows=[];rank=[];bounds=[];constraints=[];distributions=[];plots=[];examples=[];transitions=[];cross=[]
    for fid,device in FOCUS:
        rr=[r for r in rs if r['fit_id']==fid];frames={f:load(fid,device,f) for f in FAMILIES};sources={f:load(fid,'Danmini_Doorbell',f) for f in FAMILIES};mm=masks(fid,device,len(frames[FAMILIES[0]]['scores']))
        for f in FAMILIES:
            for field in FIELDS:
                np.testing.assert_array_equal(frames[f][field],frames[FAMILIES[0]][field]);np.testing.assert_array_equal(sources[f][field],sources[FAMILIES[0]][field])
        for r in rr:
            meta={k:r[k] for k in META};f=r['family'];c=sources[f];e=frames[f];sn=c['classes']==0;en=e['classes']==0;src=c['scores'][sn];held=e['scores'][en];cb=c['blocks'][sn]
            assert set(r['fit_devices']).isdisjoint({device,'Danmini_Doorbell'}) and len(r['fit_devices'])==3
            assert min(np.sum(cb==b) for b in range(5))>=1000 and block_floor(src,cb)==r['threshold']
            pp=policies_for(r,c,e,mm);assert pp[0]['groups']['overall']['FP']==r['metrics']['overall']['FP'] and pp[0]['groups']['overall']['FN']==r['metrics']['overall']['FN']
            for role,group,a in [('source','benign',src),('held','benign',held)]+[('held',cls,e['scores'][e['classes']==idx]) for idx,cls in enumerate(CLASSES[1:],1)]:
                if len(a):distributions.append(dict(meta,role=role,subgroup='overall',class_id=group,**summary(a)))
            for p in pp:
                for g,metric in p['groups'].items():
                    for q in metric['per_class']:class_rows.append(dict(meta,policy=p['policy'],threshold=p['threshold'],subgroup=g,class_id=CLASSES[q['class_index']],**q))
            case=dict(meta,source_threshold=r['threshold'],target_gate_floor=pp[1]['threshold'],joint_floor=pp[2]['threshold'],benign_shift=ks(src,held),source_distribution=summary(src),held_distribution=summary(held),policies=pp,diagnostic_only=True)
            cases.append(case)
            for g,mask in mm.items():
                normal_sorted=np.sort(held)
                for idx,cls in enumerate(CLASSES[1:],1):
                    pos=mask&(e['classes']==idx);values=e['scores'][pos];n=int(pos.sum())
                    if not n:continue
                    # Probability attack outranks a held benign, with ties at half weight.
                    left=np.searchsorted(normal_sorted,values,'left');right=np.searchsorted(normal_sorted,values,'right');auc=float(np.mean((left+right)/(2*len(normal_sorted))))
                    rank.append(dict(meta,subgroup=g,class_id=cls,support=n,negative_rows=len(held),AUC=auc,source_alerts=int(np.sum(values>=r['threshold'])),target_gate_alerts=int(np.sum(values>=case['target_gate_floor'])),**summary(values)))
                    if g=='joint_effective_common' and cls in ('gafgyt_tcp','gafgyt_udp'):
                        fpr,tpr,_=roc_curve(np.r_[np.zeros(len(held)),np.ones(n)],np.r_[held,values],drop_intermediate=True);at=np.unique(np.r_[np.arange(min(len(fpr),5)),np.linspace(0,len(fpr)-1,min(1500,len(fpr))).astype(int),np.flatnonzero(fpr<=.15)])
                        plots.append(dict(meta,kind='ROC',class_id=cls,support=n,FPR=fpr[at].tolist(),recall=tpr[at].tolist()))
            for ref_family in ('mask_mih','mask_n10000'):
                baseline=next(q for q in rr if q['family']==ref_family)
                for loss in (0.,.01):
                    current=[]
                    for g,mask in mm.items():
                        metric=parent_group(baseline,g)
                        for idx,cls in enumerate(CLASSES[1:],1):
                            sel=mask&(e['classes']==idx);n=int(sel.sum());q=metric['per_class'][cls];assert n==q['support']
                            if not n or (g!='overall' and n<20):continue
                            current.append(dict(meta,reference=ref_family,loss_rate=loss,subgroup=g,class_id=cls,**ceiling(e['scores'][sel],q['alerts'],loss)))
                    constraints.extend(current);upper=min((q['ceiling'] for q in current if q['ceiling'] is not None),default=None)
                    bounds.append(dict(meta,reference=ref_family,loss_rate=loss,target_gate_floor=case['target_gate_floor'],joint_floor=case['joint_floor'],recall_ceiling=upper,target_component_feasible=upper is None or case['target_gate_floor']<=upper,joint_component_feasible=upper is None or case['joint_floor']<=upper,binding_constraints=[dict(subgroup=q['subgroup'],class_id=q['class_id'],support=q['support'],reference_alerts=q['reference_alerts'],required=q['required']) for q in current if q['ceiling']==upper],global_quality_not_implied=True))
            for role,v in [('source benign',src),('held benign',held)]:
                grid=np.unique(v)
                if len(grid)>1800:grid=grid[np.unique(np.linspace(0,len(grid)-1,1800).astype(int))]
                plots.append(dict(meta,kind='CDF',role=role,scores=grid.tolist(),CDF=(np.searchsorted(np.sort(v),grid,'right')/len(v)).tolist()))
            print(json.dumps(dict(status='diagnosed',**meta,FP=pp[0]['groups']['overall']['FP'],oracle_FP=pp[1]['groups']['overall']['FP'],FN=pp[0]['groups']['overall']['FN'],oracle_FN=pp[1]['groups']['overall']['FN'])),flush=True)
        for oldf,newf in [('mask_mih','mask_n10000'),('mask_n10000','mask_benign2')]:
            old=frames[oldf];new=frames[newf];t0=next(r['threshold'] for r in rr if r['family']==oldf);t1=next(r['threshold'] for r in rr if r['family']==newf);p0=old['scores']>=t0;p1=new['scores']>=t1
            for cls in range(11):
                for group,mask in [('new_alert',~p0&p1),('lost_alert',p0&~p1),('persistent_alert',p0&p1),('persistent_no_alert',~p0&~p1)]:
                    sel=mask&(old['classes']==cls);at=np.flatnonzero(sel);transitions.append(dict(fit_id=fid,evaluation_device=device,old_family=oldf,new_family=newf,class_id=CLASSES[cls],transition=group,rows=len(at),joint_effective_common_rows=int(np.sum(sel&mm['joint_effective_common']))))
                    for index in (at[np.unique(np.linspace(0,len(at)-1,min(8,len(at))).astype(int))] if len(at) else []):
                        examples.append(dict(fit_id=fid,evaluation_device=device,old_family=oldf,new_family=newf,class_id=CLASSES[cls],transition=group,file_id=int(old['file_id'][index]),row_index=int(old['row_index'][index]),data_row_1based=int(old['row_index'][index])+1,csv_line_1based=int(old['row_index'][index])+2,block=int(old['blocks'][index]),old_score=float(old['scores'][index]),new_score=float(new['scores'][index]),old_threshold=t0,new_threshold=t1,joint_effective_common=bool(mm['joint_effective_common'][index])))
            normal=old['classes']==0;cross.append(dict(fit_id=fid,evaluation_device=device,old_family=oldf,new_family=newf,not_causal=True,**crossover(old['scores'][normal],new['scores'][normal],t0,t1)))
    write_json(OUT/'case_diagnostics.json',cases);write_json(OUT/'plot_curves.json',plots)
    for name,rows in [('class_metrics',class_rows),('ranking_metrics',rank),('threshold_bounds',bounds),('recall_constraints',constraints),('distributions',distributions),('transitions',transitions),('examples',examples),('crossover',cross)]:save(name,rows)
    write_json(OUT/'analysis_complete.json',dict(diagnostic_sha256=lock['sha256'],cases=6,new_fit=False,new_inference=False,new_deployable_threshold=False))

def audit():
    from scipy.stats import mannwhitneyu,ks_2samp
    lock=verify();cases=read_json(OUT/'case_diagnostics.json');rank=read_json(OUT/'ranking_metrics.json');flat=read_json(OUT/'class_metrics.json');bounds=read_json(OUT/'threshold_bounds.json');constraints=read_json(OUT/'recall_constraints.json');nc=na=nb=ne=0
    for r,a in zip(selected(),cases):
        assert all(r[k]==a[k] for k in META);fid=r['fit_id'];dev=r['evaluation_device'];f=r['family'];c=load(fid,'Danmini_Doorbell',f);e=load(fid,dev,f);mm=masks(fid,dev,len(e['scores']));normal=e['classes']==0;sn=c['classes']==0;v=e['scores'][normal];blocks=e['blocks'][normal];sv=c['scores'][sn];sb=c['blocks'][sn]
        matches=lambda q:all(q[k]==r[k] for k in META)
        for b in range(5):
            z=np.sort(sv[sb==b]);budget=int(np.floor(.01*len(z)+1e-12));assert np.sum(z>=r['threshold'])<=budget and r['calibration_groups'][b]==dict(block=b,normal_rows=len(z),FP=int(np.sum(z>=r['threshold'])),FP_budget=budget);nb+=1
        source_ok=lambda t:all(np.sum(sv[sb==b]>=t)<=int(np.floor(.01*np.sum(sb==b)+1e-12)) for b in range(5))
        target_ok=lambda t:np.sum(v>=t)<=int(np.floor(.012*len(v)+1e-12)) and all(np.sum(v[blocks==b]>=t)<=int(np.floor(.02*np.sum(blocks==b)+1e-12)) for b in range(5))
        assert source_ok(a['source_threshold']) and not source_ok(np.nextafter(a['source_threshold'],-np.inf))
        assert target_ok(a['target_gate_floor']) and not target_ok(np.nextafter(a['target_gate_floor'],-np.inf))
        assert a['joint_floor']==max(a['source_threshold'],a['target_gate_floor']) and source_ok(a['joint_floor']) and target_ok(a['joint_floor']);nb+=3
        assert abs(ks_2samp(sv,v,method='asymp').statistic-a['benign_shift']['KS'])<1e-12
        assert policies_for(r,c,e,mm)==a['policies']
        for p in a['policies']:
            pp=e['scores']>=p['threshold'];cc=c['scores']>=p['threshold']
            for role,frame,pred,rows in [('source',c,cc,p['source_blocks']),('target',e,pp,p['target_blocks'])]:
                for q in rows:
                    sel=(frame['classes']==0)&(frame['blocks']==q['block']);assert q['normal_rows']==int(sel.sum()) and q['FP']==int(np.sum(sel&pred))
            for g,mask in mm.items():
                for idx,cls in enumerate(CLASSES):
                    sel=mask&(e['classes']==idx);q=next(q for q in flat if matches(q) and q['policy']==p['policy'] and q['subgroup']==g and q['class_id']==cls);assert q['support']==int(sel.sum()) and q['alerts']==int(np.sum(sel&pp));nc+=1
                    if p['policy']=='source':parent=parent_group(r,g)['per_class'][cls];assert q['support']==parent['support'] and q['alerts']==parent['alerts']
        for q in [q for q in rank if matches(q)]:
            pos=mm[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']));z=e['scores'][pos];assert len(z)==q['support']
            actual=mannwhitneyu(z,v,method='asymptotic').statistic/(len(z)*len(v));sk=roc_auc_score(np.r_[np.zeros(len(v)),np.ones(len(z))],np.r_[v,z]);assert abs(actual-q['AUC'])<1e-12 and abs(sk-q['AUC'])<1e-12;na+=1
        for q in [q for q in constraints if matches(q)]:
            sel=mm[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']));z=e['scores'][sel];br=next(br for br in selected() if br['fit_id']==fid and br['family']==q['reference']);old=parent_group(br,q['subgroup'])['per_class'][q['class_id']];assert len(z)==old['support']==q['support'] and q['reference_alerts']==old['alerts'] and q['required']==max(0,old['alerts']-int(np.floor(q['loss_rate']*len(z)+1e-12)))
            if q['ceiling'] is not None:assert np.sum(z>=q['ceiling'])>=q['required'] and np.sum(z>=np.nextafter(q['ceiling'],np.inf))<q['required']
            nb+=1
        for b in [q for q in bounds if matches(q)]:
            qs=[q for q in constraints if matches(q) and q['reference']==b['reference'] and q['loss_rate']==b['loss_rate']];expected=min((q['ceiling'] for q in qs if q['ceiling'] is not None),default=None);assert expected==b['recall_ceiling']
            for field,floor in [('target_component_feasible',a['target_gate_floor']),('joint_component_feasible',a['joint_floor'])]:
                passed=all(int(np.sum(e['scores'][mm[q['subgroup']]&(e['classes']==CLASSES.index(q['class_id']))]>=floor))>=q['required'] for q in qs);assert passed==b[field]==(expected is None or floor<=expected);nb+=1
    # Independently locate exported metadata/flags and count all transition groups.
    rs=selected()
    for fid,device in FOCUS:
        frames={f:load(fid,device,f) for f in FAMILIES};mm=masks(fid,device,len(frames['mask_mih']['scores']))
        for oldf,newf in [('mask_mih','mask_n10000'),('mask_n10000','mask_benign2')]:
            old=frames[oldf];new=frames[newf];t0=next(r['threshold'] for r in rs if r['fit_id']==fid and r['family']==oldf);t1=next(r['threshold'] for r in rs if r['fit_id']==fid and r['family']==newf);p0=old['scores']>=t0;p1=new['scores']>=t1
            for q in [q for q in read_json(OUT/'transitions.json') if q['fit_id']==fid and q['old_family']==oldf and q['new_family']==newf]:
                sel=(old['classes']==CLASSES.index(q['class_id']))&dict(new_alert=~p0&p1,lost_alert=p0&~p1,persistent_alert=p0&p1,persistent_no_alert=~p0&~p1)[q['transition']];assert q['rows']==int(sel.sum()) and q['joint_effective_common_rows']==int(np.sum(sel&mm['joint_effective_common']));ne+=1
            for q in [q for q in read_json(OUT/'examples.json') if q['fit_id']==fid and q['old_family']==oldf and q['new_family']==newf]:
                at=np.flatnonzero((old['file_id']==q['file_id'])&(old['row_index']==q['row_index']));assert len(at)==1;i=int(at[0]);assert float(old['scores'][i])==q['old_score'] and float(new['scores'][i])==q['new_score'] and CLASSES[int(old['classes'][i])]==q['class_id'] and bool(mm['joint_effective_common'][i])==q['joint_effective_common'];ne+=1
    for folder in (V18,V16,V17,V10,ORIGINAL):verify_manifest(folder/'REPORT_MANIFEST.json')
    dataset_unchanged();verify();result=dict(status='passed',cases=6,score_bundles_reused=12,source_cutoffs_reproduced=6,source_calibration_blocks=30,independent_class_counts=nc,AUC_scipy_and_sklearn_checks=na,KS_scipy_checks=6,boundary_and_feasibility_checks=nb,transition_and_example_checks=ne,parent_artifacts_sources_models_dataset_unchanged=True,new_models=0,new_inference=False,new_deployable_threshold=False,outer_validation_or_test=False,diagnostic_sha256=lock['sha256']);write_json(OUT/'integrity.json',result);print(json.dumps(result),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','analyze','audit'));a=p.parse_args();dict(prepare=prepare,analyze=analyze,audit=audit)[a.command]()
