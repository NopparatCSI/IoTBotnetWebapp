import unittest
import numpy as np
from src.experiments.rf_binary_inner_v30.methods import targets,outputs
from src.experiments.rf_multisource_cal_v25.calibration import select

def cal():return {n:dict(role='calibration',scores=np.tile(np.linspace(0,.5,1000),5),blocks=np.repeat(np.arange(5),1000),classes=np.zeros(5000,int)) for n in ('a','b')}
class BinaryExperimentTests(unittest.TestCase):
    def test_targets_keep_all_attack_classes_and_original_labels(self):
        y=np.arange(11,dtype=np.uint8);np.testing.assert_array_equal(targets(y,'binary'),[0]+[1]*10);np.testing.assert_array_equal(y,np.arange(11));np.testing.assert_array_equal(targets(y,'rf11'),y)
    def test_invalid_training_labels_rejected(self):
        for y in (np.array([-1,0]),np.array([0,11]),np.array([0.,1.])):
            with self.assertRaises(ValueError):targets(y,'binary')
    def test_binary_class_order_respected(self):
        np.testing.assert_array_equal(outputs([[.8,.2]],np.array([1,0]),'binary')['scores'],[.8])
    def test_binary_cannot_invent_attack_type(self):
        self.assertEqual(set(outputs([[.8,.2]],np.array([0,1]),'binary')),{'scores'})
    def test_RF11_missing_class_is_zero_padded(self):
        r=outputs([[.2,.8]],np.array([0,5]),'rf11');self.assertEqual(r['candidate_class'][0],5);self.assertEqual(r['closed_set'][0],5);self.assertAlmostEqual(r['scores'][0],.8)
    def test_invalid_probabilities_rejected(self):
        for p,c in [([[.2,.2]],[0,1]),([[.2,.8]],[0,0]),([[float('nan'),1]],[0,1])]:
            with self.assertRaises(ValueError):outputs(p,np.array(c),'binary')
    def test_two_CAL_sources_integer_constraints(self):
        c=cal();r=select(c,'held',list(c))['block_max'];self.assertEqual(len(r['blocks']),10);self.assertTrue(all(x['FP']==10 for x in r['blocks']))
    def test_CAL_held_and_wrong_role_rejected(self):
        c=cal()
        with self.assertRaises(ValueError):select(c,'a',list(c))
        c['a']['role']='evaluation'
        with self.assertRaises(ValueError):select(c,'held',list(c))
    def test_CAL_minimum_cannot_be_relaxed(self):
        c=cal();c['a']={k:v[:-1] if isinstance(v,np.ndarray) else v for k,v in c['a'].items()}
        with self.assertRaises(ValueError):select(c,'held',list(c))
    def test_CAL_ties_excluded(self):
        c=cal()
        for v in c.values():v['scores'][:]=.1
        r=select(c,'held',list(c))['block_max'];self.assertEqual(r['pooled']['FP'],0);self.assertEqual(r['threshold'],np.nextafter(.1,np.inf))

if __name__=='__main__':unittest.main()
