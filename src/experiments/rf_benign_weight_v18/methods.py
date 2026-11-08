from rf_masked_weights_v13.methods import select as old_select,assess,RECALL_GUARDS
from .common import FAMILY,FAMILIES

def rename(value):
    if isinstance(value,str):return FAMILY if value=='mask_weighted' else value
    if isinstance(value,list):return [rename(v) for v in value]
    if isinstance(value,dict):return {rename(k):rename(v) for k,v in value.items()}
    return value

def combine_views(views):
    preserved=all(v['preserves_10k_recall_and_type'] for v in views.values())
    jointly_supported=all(v['comparison_to_current_2k']['research_comparison']['admissible_for_research_advancement'] for v in views.values())
    preferred=views['fixed_raw']['comparison_to_current_2k']['research_comparison']['preferred_research_family']==FAMILY and jointly_supported and preserved
    qualified=preserved and all(FAMILY in v['comparison_to_current_2k']['qualified_families'] for v in views.values())
    return dict(views=views,preserves_10k_recall_and_type_all_views=bool(preserved),joint_preservation_and_coverage_against_current_2k=bool(jointly_supported),preferred_research_family=FAMILY if preferred else 'mask_mih',selected_qualified_family=FAMILY if qualified else None,no_unqualified_fallback=True,old_models_replaced=False,deployable_selection=False,scope='Fixed benign weight2 on frozen 10k rows; fold04 seed44')

def select(records):
    assert len(records)==80 and all(sum(r['family']==f for r in records)==20 for f in FAMILIES)
    views={}
    for name,field in [('fixed_raw','metrics'),('joint_raw','joint_raw_metrics'),('joint_effective','joint_effective_metrics')]:
        mapped=[dict(r,family='mask_weighted' if r['family']==FAMILY else r['family'],metrics=r[field]) for r in records if r['family']!='mask_n10000']
        comparison=rename(old_select(mapped));ten=[dict(r,metrics=r[field]) for r in records if r['family']=='mask_n10000'];candidate=[dict(r,metrics=r[field]) for r in records if r['family']==FAMILY];relative=assess(ten,candidate)
        views[name]=dict(comparison_to_current_2k=comparison,relative_to_10k_control=relative,preserves_10k_recall_and_type=bool(all(relative['guards'][g] for g in RECALL_GUARDS)))
    return combine_views(views)
