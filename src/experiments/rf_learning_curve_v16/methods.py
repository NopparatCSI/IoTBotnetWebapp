from rf_masked_weights_v13.methods import select as legacy_select
from rf_rotation_v6.methods import metrics_summary
from .common import FAMILIES

def rename(value,family):
    if isinstance(value,str):return family if value=='mask_weighted' else value
    if isinstance(value,list):return [rename(v,family) for v in value]
    if isinstance(value,dict):return {rename(k,family):rename(v,family) for k,v in value.items()}
    return value

def combine_views(family,views):
    supported=all(v['research_comparison']['admissible_for_research_advancement'] for v in views[1:])
    preference=views[0]['research_comparison']['preferred_research_family']==family and supported
    qualified=set.intersection(*(set(v['qualified_families']) for v in views))
    return dict(views=dict(zip(('fixed_raw','joint_raw','joint_effective'),views)),joint_preservation_and_coverage=bool(supported),admissible_research_improvement=bool(preference),qualified_candidate=family in qualified,qualified_control='mask_mih' in qualified)

def select(records):
    assert len(records)==80
    assessments={}
    for family in ('mask_n5000','mask_n10000'):
        views=[]
        for field in ('metrics','joint_raw_metrics','joint_effective_metrics'):
            mapped=[dict(r,family='mask_weighted' if r['family']==family else r['family'],metrics=r[field]) for r in records if r['family'] in ('baseline','mask_mih',family)]
            views.append(rename(legacy_select(mapped),family))
        assessments[family]=combine_views(family,views)
    caps={v:k for k,v in FAMILIES.items()};objective=lambda family:(lambda s:(s['worst_common_target_recall'],s['common_macro_recall'],-s['maximum_device_FPR'],-caps[family]))(metrics_summary([r for r in records if r['family']==family]))
    research=['mask_mih']+[f for f,a in assessments.items() if a['admissible_research_improvement']]
    qualified=[f for f,a in assessments.items() if a['qualified_candidate']]
    if all(a['qualified_control'] for a in assessments.values()):qualified.append('mask_mih')
    return dict(assessments=assessments,preferred_research_family=max(research,key=objective),qualified_families=qualified,selected_qualified_family=max(qualified,key=objective) if qualified else None,no_unqualified_fallback=True,old_models_replaced=False,deployable_selection=False,scope='Predeclared 2000/5000/10000 attack caps; fold04 seed44 original-train inner only')
