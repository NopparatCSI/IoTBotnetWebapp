import copy,unittest
import numpy as np
from src.experiments.xgb_group_stratified_v47.selector import select,assess,normal_role
from src.experiments.xgb_group_stratified_v47.audit import verify_assignment
from src.experiments.xgb_depth_proxy_v46.split import assign,partition_indices,subset_weights


def sample(groups_per_class=80,mixed=True):
    g=[];y=[];d=[]
    for source in range(4):
        for i in range(800):g.append(1000000+800*source+i);y.append(0);d.append(source)
    for cls in range(1,11):
        for i in range(groups_per_class):g.append(10000*cls+i);y.append(cls);d.append(cls%4)
    if mixed:
        for gid,counts in [(999001,{4:1,5:1}),(999002,{4:1,5:1}),(999003,{4:50,5:10000})]:
            for cls,n in counts.items():g.extend([gid]*n);y.extend([cls]*n);d.extend([0]*n)
    return dict(group_id=np.array(g,np.int64),classes=np.array(y,np.int64),devices=np.array(d,np.int64))


class Tests(unittest.TestCase):
    def test_quota_min20_groups(self):
        f=sample(mixed=False);r,a=select(f)
        for cls in range(1,11):self.assertEqual(len(np.unique(f['group_id'][(f['classes']==cls)&(r==1)])),20)
    def test_mixed_groups_one_role(self):
        f=sample();r,a=select(f)
        for gid in (999001,999002,999003):self.assertEqual(len(set(r[f['group_id']==gid])),1)
    def test_anchor_preserves_dominant_mass(self):
        f=sample();r,a=select(f);self.assertIn(999003,a['anchor_groups']);self.assertTrue(np.all(r[f['group_id']==999003]==2))
    def test_multilabel_fills_both_quotas(self):
        f=sample();r,a=select(f);self.assertTrue(any(x['gain']==2 for x in a['trace']));self.assertEqual(a['actual_attack_DEV_groups'][4],20);self.assertEqual(a['actual_attack_DEV_groups'][5],20)
    def test_normal_membership_identical_to46(self):
        f=sample();r,a=select(f);n=f['classes']==0;np.testing.assert_array_equal(r[n],assign(f['group_id'][n]))
    def test_no_attack_in_PROXY_CAL(self):
        f=sample();r,a=select(f);self.assertFalse(np.any((f['classes']>0)&(r==0)))
    def test_row_reorder_invariant(self):
        f=sample();r,a=select(f);reverse={k:v[::-1] for k,v in f.items()};rr,aa=select(reverse);np.testing.assert_array_equal(rr,r[::-1]);self.assertEqual(a['trace'],aa['trace'])
    def test_independent_list_reference(self):
        f=sample();r,a=select(f);self.assertEqual(verify_assignment(f,r,a)['status'],'passed')
    def test_corrupted_assignment_detected(self):
        f=sample();r,a=select(f);r[0]=(r[0]+1)%3;self.assertRaises(AssertionError,verify_assignment,f,r,a)
    def test_too_few_groups_fails_no_reroll(self):
        f=sample(groups_per_class=30,mixed=False);r,a=select(f);self.assertTrue(a['failures']);self.assertEqual(len(a['trace']),0);rr,aa=select(f);np.testing.assert_array_equal(r,rr)
    def test_normal_attack_mixed_fails(self):
        f=sample();f['group_id'][0]=999003;r,a=select(f);self.assertTrue(any('Normal/attack' in s for s in a['failures']))
    def test_all_rows_and_weights_preserved(self):
        f=sample();r,a=select(f);w=np.linspace(.1,2,len(r));parts=partition_indices(r)
        np.testing.assert_array_equal(np.sort(np.concatenate(list(parts.values()))),np.arange(len(r)))
        for idx in parts.values():np.testing.assert_array_equal(subset_weights(w,idx),w[idx])
    def test_mixed_type_error_bound_reported_not_ignored(self):
        f=sample();r,a=select(f);report=assess(f,r,a,range(4));self.assertTrue(report['feasible']);self.assertEqual(sum(report['type_error_rows_lower_bound'].values()),52)
    def test_minimum_training_mass_is_guarded(self):
        f=sample();r,a=select(f);r[f['classes']==1]=1;self.assertTrue(any('classmass' in s for s in assess(f,r,a,range(4))['failures']))
    def test_bad_class_refused(self):
        f=sample();f['classes'][0]=11;self.assertRaises(ValueError,select,f)
    def test_float_identity_refused(self):
        f=sample();f['group_id']=f['group_id'].astype(float);self.assertRaises(ValueError,select,f)
    def test_missing_source_normal_support_fails(self):
        f=sample();f['devices'][f['devices']==3]=2;r,a=select(f);self.assertTrue(any('sourcegroups' in s for s in assess(f,r,a,range(4))['failures']))


if __name__=='__main__':unittest.main()
