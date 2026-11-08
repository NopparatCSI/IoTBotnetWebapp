import unittest
import copy
import math
import numpy as np
from src.common import ROOT,read_json
from src.evaluate import predictions
from multidevice_v1.calibration import calibrate,groups,exact,axes
from multidevice_v1.data import subset,blocked_split
from .fixtures import synthetic_scores


def config():
    c=read_json(ROOT/'configs/multidevice_runner_v1.json')
    c.update(minimum_calibration_benign_rows=1,rf_grid=dict(steps=4),ae_quantiles=dict(start=.9,stop=1.,steps=2))
    return c


def brute(bundle,definition,policy,budget,method):
    g=groups(bundle,policy,0);best=None
    for r in map(float,definition['axes']['rf']):
        for a in map(float,definition['axes']['ae']):
            point=dict(method=method,rf_threshold=r,ae_threshold=a);pred=predictions(bundle['rf'],bundle['ae'],point)
            if any(np.sum(pred[mask])>math.floor(budget*int(mask.sum())+1e-12) for name,mask in g):continue
            other=predictions(bundle['rf'],bundle['ae'],dict(point,method='AND' if method=='OR' else 'OR'))
            def obj(p):return float(np.mean([np.mean([np.mean(p[(bundle['devices']==d)&(bundle['classes']==c)]) for c in range(1,11)]) for d in np.unique(bundle['devices'])]))
            worst=max(float(np.mean(pred[mask])) for name,mask in g);pooled=float(np.mean(pred[bundle['classes']==0]))
            key=(-round(obj(pred),12),worst,pooled,-round(obj(other),12),-r,-a)
            if best is None or key<best[0]:best=(key,(r,a))
    return best[1]


class CalibrationTests(unittest.TestCase):
    def test_vectorized_OR_AND_matches_exhaustive_candidates(self):
        for seed in [31,77]:
            bundle=synthetic_scores(seed);cfg=config();cfg['budgets']=[.01,.2]
            result=calibrate(bundle,0,cfg)
            for policy,definition in result.items():
                selected=subset(bundle,bundle['devices']==0) if policy=='C1_primary' else bundle
                for budget,points in definition['budgets'].items():
                    for method,key in [('OR','E3'),('AND','E5')]:
                        expected=brute(selected,definition,policy,float(budget),method)
                        self.assertEqual((float(points[key]['rf_threshold']),float(points[key]['ae_threshold'])),expected)

    def test_secondary_scores_cannot_change_C1(self):
        b=synthetic_scores();cfg=config();first=calibrate(b,0,cfg,['C1_primary'])
        b['rf'][b['devices']==1]=np.nan;b['ae'][b['devices']==1]=np.nan
        b['classes'][b['devices']==1]=0
        self.assertEqual(first,calibrate(b,0,cfg,['C1_primary']))

    def test_C2_C3_C4_use_identical_axes(self):
        result=calibrate(synthetic_scores(),0,config())
        self.assertEqual(result['C2_pooled']['axes'],result['C3_device_max']['axes'])
        self.assertEqual(result['C3_device_max']['axes'],result['C4_device_block_max']['axes'])

    def test_selected_points_directly_respect_integer_group_budgets(self):
        b=synthetic_scores();cfg=config();r=calibrate(b,0,cfg)
        for policy,definition in r.items():
            state=subset(b,b['devices']==0) if policy=='C1_primary' else b
            for budget,points in definition['budgets'].items():
                for p in points.values():
                    pred=predictions(state['rf'],state['ae'],p)
                    for name,mask in groups(state,policy,0):self.assertLessEqual(int(pred[mask].sum()),math.floor(float(budget)*int(mask.sum())+1e-12))

    def test_OR_does_not_assume_component_FPRs_add_to_same_budget(self):
        b=synthetic_scores();cfg=config();cfg['budgets']=[.1]
        b['rf'][:]=.95;b['ae'][:]=.95
        for d in [0,1]:
            at=np.flatnonzero((b['devices']==d)&(b['classes']==0));b['rf'][at]=0;b['ae'][at]=0;b['rf'][at[0]]=.9;b['ae'][at[1]]=.9
        r=calibrate(b,0,cfg,['C3_device_max'])['C3_device_max']['budgets']['0.1']['E3']
        self.assertLessEqual(r['worst_group_fpr'],.1)

    def test_exact_tie_and_monotonicity(self):
        scores=np.array([0.,.5,.5,.9,.9]);self.assertGreater(exact(scores,.2),.9)
        b=synthetic_scores();low=predictions(b['rf'],b['ae'],dict(method='RF',rf_threshold=.2,ae_threshold=None))
        high=predictions(b['rf'],b['ae'],dict(method='RF',rf_threshold=.8,ae_threshold=None))
        self.assertTrue(np.all(~high|low))

    def test_wrong_role_and_invalid_score_rejected(self):
        for role in ['test','validation_model','train']:
            b=synthetic_scores();b['roles'][:]=role
            with self.assertRaises(PermissionError):calibrate(b,0,config(),['C3_device_max'])
        b=synthetic_scores();b['rf'][0]=np.nan
        with self.assertRaises(ValueError):calibrate(b,0,config(),['C3_device_max'])

    def test_attack_labels_do_not_select_E1_E2(self):
        b=synthetic_scores();cfg=config();a=calibrate(b,0,cfg)
        # Permute attack class names, retaining complete support, benign, and row identities.
        mask=b['classes']!=0;b['classes'][mask]=11-b['classes'][mask]
        c=calibrate(b,0,cfg)
        for policy in a:
            for budget in a[policy]['budgets']:
                for key in ['E1','E2']:
                    self.assertEqual(a[policy]['budgets'][budget][key]['rf_threshold'],c[policy]['budgets'][budget][key]['rf_threshold'])
                    self.assertEqual(a[policy]['budgets'][budget][key]['ae_threshold'],c[policy]['budgets'][budget][key]['ae_threshold'])

    def test_never_alert_is_marked_not_useful(self):
        b=synthetic_scores();b['rf'][:]=0;b['ae'][:]=0
        r=calibrate(b,0,config())
        self.assertTrue(all(not p['useful'] for d in r.values() for points in d['budgets'].values() for p in points.values()))

    def test_gap_and_held_rows_are_disjoint_complete(self):
        b=synthetic_scores();seen=np.zeros(len(b['classes']),dtype=int)
        for held in range(5):
            cal,ev,r=blocked_split(b,held,1,1);seen+=ev
            self.assertFalse(np.any(cal&ev))
            self.assertEqual(r['calibration_rows']+r['held_rows']+r['gap_rows'],len(seen))
        np.testing.assert_array_equal(seen,np.ones(len(seen)))

    def test_held_score_changes_cannot_change_calibration(self):
        b=synthetic_scores();cal,held,_=blocked_split(b,2,1,1);cfg=config()
        before=calibrate(subset(b,cal),0,cfg)
        b['rf'][held]=1;b['ae'][held]=1e20
        self.assertEqual(before,calibrate(subset(b,cal),0,cfg))

    def test_insufficient_gap_support_stops(self):
        with self.assertRaises(ValueError):blocked_split(synthetic_scores(),2,1000,1)


if __name__=='__main__':unittest.main(verbosity=2)
