import numpy as np
from src.experiments.rf_source_diversity_v34.methods import assess as paired_assess

META=('classes','devices','file_id','row_index','group_id','blocks')


def hybrid_rows(source2,source4):
    """Replace benign slots only; all attack rows and canonical targets stay exact."""
    for f in (source2,source4):
        if set(f)!=set(META) or not len(f['classes']) or any(len(v)!=len(f['classes']) for v in f.values()):
            raise ValueError('Aligned canonical metadata required')
    np.testing.assert_array_equal(source2['classes'],source4['classes'])
    benign=source2['classes']==0
    if not benign.any() or not np.any(~benign):raise ValueError('Both benign and attack slots required')
    result={k:v.copy() for k,v in source2.items()}
    for k in META:result[k][benign]=source4[k][benign]
    return result


def assess(records):
    if any(r['arm'] not in ('source2','hybrid') for r in records):raise ValueError('Context source4 cannot replace the predeclared control')
    result=paired_assess([dict(r,arm='source4' if r['arm']=='hybrid' else 'source2') for r in records])
    result['objectives']['hybrid']=result['objectives'].pop('source4')
    return result


def combine(primary,practical):
    return dict(primary_comparison='hybrid_CAL4_vs_source2_CAL4',practical_comparison='hybrid_CAL4_vs_RF11_V30_CAL2',
                primary_passed=bool(primary['passed']),practical_passed=bool(practical['passed']),
                candidate_eligible_for_multiseed_validation=bool(primary['passed'] and practical['passed']),
                context_full_source4_not_used_for_selection=True,current_reference_changed=False,
                new_method_promoted=False,production_ready=False)
