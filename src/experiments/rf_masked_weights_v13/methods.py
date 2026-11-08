from copy import deepcopy
from rf_rotation_v6.methods import select as legacy_select,metrics_summary

FAMILIES=('baseline','mask_mih','mask_weighted')
RECALL_GUARDS=('macro_recall','class_recall','actual_unmatched_recall','common_unmatched_recall','type_F1','target_coverage','useful')

def assess(reference,candidate):
    mapped=[dict(r,family='baseline') for r in reference]+[dict(r,family='weighted') for r in candidate]
    return deepcopy(legacy_select(mapped)['candidates']['weighted'])

def research_choice(current_stats,candidate_stats,relative_guards):
    preservation=all(relative_guards[k] for k in RECALL_GUARDS)
    no_worse_FPR=candidate_stats['maximum_device_FPR']<=current_stats['maximum_device_FPR']+1e-12 and candidate_stats['maximum_block_FPR']<=current_stats['maximum_block_FPR']+1e-12
    objective=lambda s:(s['worst_common_target_recall'],s['common_macro_recall'],-s['maximum_device_FPR'])
    admissible=bool(preservation and no_worse_FPR)
    prefer=admissible and objective(candidate_stats)>objective(current_stats)
    return dict(preserves_current_recall_and_type=bool(preservation),no_worse_worst_device_and_block_FPR=bool(no_worse_FPR),
        admissible_for_research_advancement=admissible,preferred_research_family='mask_weighted' if prefer else 'mask_mih',
        strict_objective_improvement=bool(objective(candidate_stats)>objective(current_stats)),deployable_selection=False)

def select(records):
    by={f:[r for r in records if r['family']==f] for f in FAMILIES}
    if len(records)!=60 or any(len(rr)!=20 for rr in by.values()):raise ValueError('Three paired families, 20 routes each required')
    original={f:assess(by['baseline'],by[f]) for f in FAMILIES}
    relative=assess(by['mask_mih'],by['mask_weighted']);choice=research_choice(original['mask_mih']['summary'],original['mask_weighted']['summary'],relative['guards'])
    eligible={f:d['eligible'] for f,d in original.items()}
    eligible['mask_weighted']=bool(eligible['mask_weighted'] and choice['admissible_for_research_advancement'])
    objective=lambda f:(original[f]['summary']['worst_common_target_recall'],original[f]['summary']['common_macro_recall'],-original[f]['summary']['maximum_device_FPR'],-FAMILIES.index(f))
    qualified=[f for f in FAMILIES if eligible[f]]
    return dict(original_quality_assessments=original,relative_to_current_mask=relative,research_comparison=choice,
        qualified_families=qualified,selected_qualified_family=max(qualified,key=objective) if qualified else None,
        no_unqualified_fallback=True,old_models_replaced=False,scope='RF11 only, fold04 seed44 development pilot')
