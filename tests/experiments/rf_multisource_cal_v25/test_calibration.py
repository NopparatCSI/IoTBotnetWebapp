import inspect
import unittest
import numpy as np
from src.experiments.rf_multisource_cal_v25.calibration import select
from rf_inner_device_v4.methods import calibration_cutoff

class CalibrationTests(unittest.TestCase):
    def source(self, high=.9, count=20):
        return dict(role='calibration', classes=np.zeros(5000,np.uint8),
                    blocks=np.repeat(np.arange(5),1000),
                    scores=np.r_[np.full(1000-count,.1),np.full(count,high),np.full(4000,.1)])

    def test_each_primary_source_block_satisfies_integer_budget(self):
        a=select({'A':self.source(),'B':self.source(.8)},'held',['A','B'])
        self.assertTrue(a['block_max']['all_source_blocks_within_1pct'])
        self.assertEqual(len(a['block_max']['blocks']),10)
        self.assertGreater(a['block_max']['threshold'],.9)

    def test_pooled_cannot_claim_block_guarantee(self):
        a=select({'A':self.source(),'B':self.source(.8)},'held',['A','B'])
        self.assertFalse(a['pooled']['all_source_blocks_within_1pct'])
        self.assertTrue(a['pooled']['pooled']['within_1pct_integer_budget'])

    def test_primary_dominates_single_source_old_rule(self):
        a=self.source(); b=self.source(.95)
        old,_=calibration_cutoff(a['scores'],a['blocks'])
        result=select({'A':a,'B':b},'held',['A','B'])
        self.assertGreaterEqual(result['block_max']['threshold'],old)
        single=select({'A':a},'held',['A'])
        self.assertEqual(single['block_max']['threshold'],old)

    def test_deterministic_order_and_inputs_unchanged(self):
        a=self.source(); before=a['scores'].copy(); b=self.source(.8)
        first=select({'A':a,'B':b},'held',['A','B'])
        second=select({'B':b,'A':a},'held',['B','A'])
        self.assertEqual(first,second);np.testing.assert_array_equal(before,a['scores'])

    def test_held_device_rejected(self):
        with self.assertRaises(ValueError): select({'held':self.source()},'held',['held'])

    def test_exact_source_inventory_required(self):
        with self.assertRaises(ValueError):select({'A':self.source()},'held',['A','B'])
        with self.assertRaises(ValueError):select({'A':self.source()},'held',['A','A'])

    def test_attack_CAL_rows_rejected(self):
        a=self.source();a['classes'][0]=4
        with self.assertRaises(ValueError):select({'A':a},'held',['A'])

    def test_EVAL_role_rejected(self):
        a=self.source();a['role']='evaluation'
        with self.assertRaises(ValueError):select({'A':a},'held',['A'])

    def test_invalid_score_and_block_rejected(self):
        for value in (np.nan,np.inf,-.1,1.1):
            a=self.source();a['scores'][0]=value
            with self.assertRaises(ValueError):select({'A':a},'held',['A'])
        a=self.source();a['blocks'][0]=5
        with self.assertRaises(ValueError):select({'A':a},'held',['A'])

    def test_no_relaxation_when_block_too_small(self):
        a=self.source();a={k:v[1:] if isinstance(v,np.ndarray) else v for k,v in a.items()}
        with self.assertRaises(ValueError):select({'A':a},'held',['A'])

    def test_tie_at_one_allows_finite_cut_above_one(self):
        a=self.source(1.)
        r=select({'A':a},'held',['A'])['block_max']
        self.assertGreater(r['threshold'],1.);self.assertTrue(np.isfinite(r['threshold']))
        self.assertEqual(r['pooled']['FP'],0)

    def test_CAL_only_function_signature(self):
        self.assertEqual(list(inspect.signature(select).parameters),['sources','held_device','expected_sources','minimum'])

if __name__=='__main__':unittest.main()
