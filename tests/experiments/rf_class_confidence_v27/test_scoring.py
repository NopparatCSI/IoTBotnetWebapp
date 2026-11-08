import unittest
import numpy as np
from src.experiments.rf_class_confidence_v27.scoring import transform,transitions
from src.experiments.rf_multisource_cal_v25.calibration import select

class ScoreTests(unittest.TestCase):
    def bundle(self):return dict(scores=np.array([.6,.99,0.]),candidate_score=np.array([.31,.9,0.]),class_margin=np.array([.2,.8,0.]))

    def test_benign_dominant_but_sum_can_alert(self):
        b=self.bundle();x=transform(b);self.assertGreater(x['attack_sum'][0],.5633);self.assertEqual(x['benign_margin'][0],0.);self.assertEqual(x['max_attack'][0],.31)

    def test_class_confidence_product(self):
        x=transform(self.bundle());self.assertAlmostEqual(x['attack_confidence'][1],.72);self.assertAlmostEqual(x['benign_margin'][1],.89)

    def test_zero_one_boundaries(self):
        x=transform(dict(scores=np.array([0.,1.]),candidate_score=np.array([0.,1.]),class_margin=np.array([0.,1.])))
        for v in x.values():np.testing.assert_array_equal(v,[0.,1.])

    def test_attack_tie_has_zero_confidence(self):
        x=transform(dict(scores=np.array([.9]),candidate_score=np.array([.45]),class_margin=np.array([0.])))
        self.assertEqual(x['attack_confidence'][0],0.)

    def test_no_input_mutation_and_control_exact(self):
        b=self.bundle();old={k:v.copy() for k,v in b.items()};x=transform(b);np.testing.assert_array_equal(x['attack_sum'],old['scores'])
        for k in b:np.testing.assert_array_equal(b[k],old[k])
        x['attack_sum'][0]=0.;np.testing.assert_array_equal(b['scores'],old['scores'])

    def test_invalid_inputs_rejected(self):
        for key,value in [('scores',np.nan),('scores',1.1),('scores',-.1),('candidate_score',.8),('class_margin',.7)]:
            b=self.bundle();b[key][0]=value
            with self.assertRaises(ValueError):transform(b)
        b=self.bundle();b['class_margin']=np.zeros(1)
        with self.assertRaises(ValueError):transform(b)

    def test_transition_counts_distinguish_net_from_row_retention(self):
        r=transitions(np.array([0,0,4,4]),np.array([True,False,True,False]),np.array([False,True,False,True]))
        self.assertEqual(r[0]['old_alerts_removed'],1);self.assertEqual(r[0]['new_alerts_added'],1)
        self.assertEqual(r[4]['net_alert_change'],0);self.assertEqual(r[4]['old_alerts_removed'],1);self.assertEqual(r[4]['new_alerts_added'],1)

    def test_transition_shape_mismatch_rejected(self):
        with self.assertRaises(ValueError):transitions(np.array([0,4]),np.array([True]),np.array([True]))

    def test_CAL_threshold_uses_same_transformed_score(self):
        b=dict(scores=np.repeat(.6,5000),candidate_score=np.repeat(.31,5000),class_margin=np.repeat(.2,5000));x=transform(b)
        for m,v in x.items():
            r=select({'A':dict(role='calibration',scores=v,classes=np.zeros(5000,int),blocks=np.repeat(np.arange(5),1000))},'held',['A'])['block_max']
            self.assertGreater(r['threshold'],float(v[0]));self.assertEqual(r['pooled']['FP'],0)

    def test_held_CAL_rejected(self):
        with self.assertRaises(ValueError):select({'held':{}},'held',['held'])

if __name__=='__main__':unittest.main()
