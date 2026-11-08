import unittest
import numpy as np
from threshold_transfer_v2.selection import exact_sorted,fit,select,choose,FAMILIES,inner_splits,Curves,validate
from measurements_v1.metrics import measured
from multidevice_v1.data import subset,identity_digest


def example():
    fields={k:[] for k in ('rf','classes','devices','blocks','file_id','row_index','rank')}
    for d in range(2):
        for block in range(5):
            for c in range(11):
                n=100 if c==0 else 8;s=np.linspace(.01,.5,n) if c==0 else np.linspace(.85,.99,n)
                for k,v in [('rf',s),('classes',np.full(n,c)),('devices',np.full(n,d)),('blocks',np.full(n,block)),('file_id',np.full(n,d*11+c)),('row_index',np.arange(n)+block*n),('rank',np.arange(n)+block*n)]:fields[k].append(v)
    result={k:np.concatenate(v) for k,v in fields.items()};result['roles']=np.full(len(result['rf']),'validation_threshold',dtype='<U20');return result


class ThresholdSelection(unittest.TestCase):
    def test_ties_integer_budget(self):
        s=np.array([.1,.2,.5,.5]);cut=exact_sorted(s,.25);self.assertGreater(cut,.5);self.assertEqual(int(np.sum(s>=cut)),0)
        cut=exact_sorted(np.ones(100),.01);self.assertGreater(cut,1);self.assertEqual(int(np.sum(np.ones(100)>=cut)),0)
    def test_exact_minimum_boundary(self):
        s=np.arange(100)/100;cut=exact_sorted(s,.01);self.assertEqual(int(np.sum(s>=cut)),1)
        self.assertEqual(int(np.sum(s>=np.nextafter(cut,-np.inf))),2)
    def test_candidates_main_budget_and_guard(self):
        cal=example();points,c1,p=fit(cal,0,1)
        for f,r in points.items():self.assertTrue(all(v['FP']<=v['main_FP_budget'] for v in r['group_counts']))
        self.assertGreaterEqual(points[FAMILIES[-1]]['cutoff'],points[FAMILIES[0]]['cutoff'])
    def test_attack_scores_do_not_change_family_fit(self):
        cal=example();p,_,_=fit(cal,0,1);cal['rf'][cal['classes']!=0]=.05;q,_,_=fit(cal,0,1)
        self.assertEqual(p,q)
    def test_role_guard_before_fit(self):
        cal=example();cal['roles'][0]='validation_model'
        with self.assertRaises(PermissionError):fit(cal,0,1)
    def test_minimum_support_not_relaxed(self):
        with self.assertRaises(ValueError):fit(example(),0,101)
    def test_inner_held_gap_and_identities(self):
        cal=example()
        for record,train,ev in inner_splits(cal,10):
            self.assertFalse(np.any(train&ev));self.assertNotEqual(identity_digest(cal,train),identity_digest(cal,ev))
            if record['kind']=='LODO':self.assertEqual(len(np.unique(cal['devices'][train])),1)
            else:
                for file in np.unique(cal['file_id']):
                    sel=ev&(cal['file_id']==file);lo=cal['rank'][sel].min();hi=cal['rank'][sel].max()
                    self.assertFalse(np.any(train&(cal['file_id']==file)&(cal['rank']>=max(0,lo-10))&(cal['rank']<=hi+10)))
    def test_curve_counts_against_direct(self):
        cal=example();curves=Curves(cal)
        for cut in [.3,.5,np.nextafter(.5,np.inf),1.01]:
            for r in curves.evaluated(cut):
                mask=(cal['devices']==r['device'])&(cal['blocks']==r['block']);v=measured(cal['classes'][mask],cal['rf'][mask]>=cut)
                for field in ('TP','FP','TN','FN','per_class'):self.assertEqual(r[field],v[field])
    def test_fallback_and_deterministic_tie(self):
        gates={f:dict(passed=False,maximum_block_FPR=0.,macro_attack_recall=1.) for f in FAMILIES};sens={f:dict(maximum_FPR_change=0.) for f in FAMILIES}
        self.assertEqual(choose(gates,sens),(FAMILIES[0],'fallback_no_inner_candidate_passed'))
        for r in gates.values():r['passed']=True
        self.assertEqual(choose(gates,sens)[0],FAMILIES[0])
    def test_selection_deterministic_and_no_outer_argument(self):
        cal=example();a=select(cal,0,0,1);b=select(cal,0,0,1)
        self.assertEqual(a,b);self.assertFalse(a['outer_evaluation_used_for_selection']);self.assertEqual(len(a['inner_splits']),7)
    def test_unavailable_inner_blocks_recorded(self):
        cal=example();s=select(cal,0,70,40)
        self.assertTrue(any(r.get('status')=='skipped_insufficient_benign_support' for r in s['inner_splits']))


if __name__=='__main__':unittest.main()
