from copy import deepcopy
from rf_masked_weights_v13.methods import select as existing_select
from .common import FAMILY


def renamed(value):
    if isinstance(value,str):return FAMILY if value=='mask_weighted' else value
    if isinstance(value,list):return [renamed(v) for v in value]
    if isinstance(value,dict):return {renamed(k):renamed(v) for k,v in value.items()}
    return value


def combine_views(fixed,joint_raw,joint_effective):
    supported=joint_raw['research_comparison']['admissible_for_research_advancement'] and joint_effective['research_comparison']['admissible_for_research_advancement']
    prefer=fixed['research_comparison']['preferred_research_family']==FAMILY and supported
    qualified=set(fixed['qualified_families'])&set(joint_raw['qualified_families'])&set(joint_effective['qualified_families'])
    preferred=FAMILY if prefer else 'mask_mih'
    chosen=preferred if preferred in qualified else next((f for f in ('mask_mih',FAMILY,'baseline') if f in qualified),None)
    return dict(fixed_reference_assessment=fixed,joint_raw_assessment=joint_raw,joint_effective_assessment=joint_effective,
        joint_novelty_and_preservation_supported=bool(supported),preferred_research_family=preferred,
        qualified_families=sorted(qualified),selected_qualified_family=chosen,no_unqualified_fallback=True,
        source_calibration_only=True,old_models_replaced=False,deployable_selection=False,
        reason='Advancement requires fixed-cohort improvement and supported joint raw/masked preservation; insufficient novelty support is not a pass')


def select(records):
    outcomes=[]
    for field in ('metrics','joint_raw_metrics','joint_effective_metrics'):
        rr=[dict(r,family='mask_weighted' if r['family']==FAMILY else r['family'],metrics=r[field]) for r in records]
        outcomes.append(renamed(existing_select(rr)))
    return combine_views(*outcomes)
