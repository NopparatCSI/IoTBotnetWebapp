import unittest
import numpy as np
from src.experiments.rf_signed_margin_v29.scoring import transform,select

def sources():
    return {str(i):dict(role='calibration',scores=np.tile(np.linspace(-.9,-.1,1000),5),blocks=np.repeat(np.arange(5),1000),classes=np.zeros(5000,int)) for i in range(4)}

class SignedMarginSafety(unittest.TestCase):
    def test_negative_score_and_input_preserved(self):
        s=np.array([.6,.8]);a=np.array([.2,.3]);r=transform(dict(attack_sum=s,candidate_score=a))
        np.testing.assert_allclose(r['signed_margin'],[-.2,.1]);np.testing.assert_array_equal(s,[.6,.8]);self.assertFalse(np.shares_memory(r['attack_sum'],s))
    def test_extreme_valid_scores(self):
        np.testing.assert_array_equal(transform(dict(attack_sum=[0.,1.],candidate_score=[0.,1.]))['signed_margin'],[-1.,1.])
    def test_invalid_scores(self):
        for s,a in [([float('nan')],[0]),([.2],[.3]),([-.1],[0]),([1.1],[.3]),([.1,.2],[.1])]:
            with self.assertRaises(ValueError):transform(dict(attack_sum=s,candidate_score=a))
    def test_negative_cutoff_and_integer_budget(self):
        f=sources();r=select(f,'held',list(f));self.assertLess(r['threshold'],0);self.assertEqual(len(r['blocks']),20)
        self.assertTrue(all(x['FP']==10 and x['within_1pct_integer_budget'] for x in r['blocks']))
    def test_tied_boundary_excluded_using_nextafter(self):
        f=sources()
        for r in f.values():r['scores'][:]=-.2
        r=select(f,'held',list(f));self.assertEqual(r['threshold'],np.nextafter(-.2,np.inf));self.assertEqual(r['pooled']['FP'],0)
    def test_held_device_rejected(self):
        f=sources()
        with self.assertRaises(ValueError):select(f,'0',list(f))
    def test_attack_rows_rejected(self):
        f=sources();f['0']['classes'][0]=1
        with self.assertRaises(ValueError):select(f,'held',list(f))
    def test_wrong_role_rejected(self):
        f=sources();f['0']['role']='evaluation'
        with self.assertRaises(ValueError):select(f,'held',list(f))
    def test_small_block_rejected(self):
        f=sources();f['0']={k:(v[:-1] if isinstance(v,np.ndarray) else v) for k,v in f['0'].items()}
        with self.assertRaises(ValueError):select(f,'held',list(f))
    def test_strictest_block_controls_all_sources(self):
        f=sources();f['3']['scores'][-1000:]+=.3;r=select(f,'held',list(f))
        self.assertEqual(r['binding_constraints'][0]['device'],'3');self.assertEqual(r['binding_constraints'][0]['block'],4);self.assertTrue(r['all_source_blocks_within_1pct'])

if __name__=='__main__':unittest.main()
