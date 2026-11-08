import unittest
import numpy as np
from src.experiments.pattern_holdout_v23.partition import apportion,assign_roles,group_index,fit_positions,rank_blocks,eligibility

class PartitionTests(unittest.TestCase):
    def test_apportion_exact_counts(self):np.testing.assert_array_equal(apportion(100,(.2,.4,.4)),[20,40,40]);np.testing.assert_array_equal(apportion(100,(.75,0,.25)),[75,0,25])
    def test_rounding_is_deterministic_and_never_loses_groups(self):
        for n in range(30):self.assertEqual(int(apportion(n,(.2,.4,.4)).sum()),n)
        np.testing.assert_array_equal(apportion(1,(.2,.4,.4)),[0,1,0])
    def test_one_pattern_across_devices_and_labels_has_one_role(self):
        a=np.array([b'a',b'a',b'b',b'c'],dtype='S1');b=np.array([b'a',b'd',b'd',b'e'],dtype='S1');g=group_index([a,b],[0,4],[0,1]);i=int(np.flatnonzero(g['hashes']==b'a')[0]);self.assertEqual(int(g['label_masks'][i]),(1<<0)|(1<<4));self.assertEqual(int(g['device_masks'][i]),3);self.assertEqual(g['role'][g['inverse'][0]],g['role'][g['inverse'][4]])
    def test_most_frequent_group_is_anchored_in_fit(self):
        g=group_index([np.array([1,1,1,2,3]),np.array([4,4,5,6])],[0,4],[0,1])
        for r in g['source_anchors']:self.assertEqual(int(g['role'][r['group_id']]),0)
    def test_pure_attack_groups_do_not_use_calibration(self):
        roles,_=assign_roles(np.repeat(1<<4,100),np.zeros(100,bool));self.assertFalse(np.any(roles==1));self.assertEqual(int(np.sum(roles==2)),25)
    def test_benign_group_ratios_and_anchors(self):
        anchors=np.zeros(101,bool);anchors[0]=True;r,_=assign_roles(np.ones(101,int),anchors);np.testing.assert_array_equal(np.bincount(r,minlength=3),[21,40,40])
    def test_file_order_does_not_change_global_groups_or_roles(self):
        a=np.arange(100);b=np.r_[np.arange(40),np.repeat(150,30)];g=group_index([a,b],[0,4],[0,1]);h=group_index([b,a],[4,0],[1,0]);np.testing.assert_array_equal(g['hashes'],h['hashes']);np.testing.assert_array_equal(g['role'],h['role']);np.testing.assert_array_equal(g['label_masks'],h['label_masks'])
    def test_role_sets_are_disjoint(self):
        g=group_index([np.arange(100),np.arange(50,150)],[0,4],[0,1]);roles=g['role'][g['inverse']];sets=[set(g['inverse'][roles==r]) for r in range(3)];self.assertFalse(sets[0]&sets[1]);self.assertFalse(sets[0]&sets[2]);self.assertFalse(sets[1]&sets[2])
    def test_inputs_unchanged(self):
        a=np.arange(100);copy=a.copy();group_index([a],[0],[0]);np.testing.assert_array_equal(a,copy)
    def test_fit_eligibility_excludes_all_reserved_groups(self):
        roles=np.array([2,0,1,0,2],np.uint8);np.testing.assert_array_equal(fit_positions(roles),[1,3]);self.assertFalse(np.any(roles[fit_positions(roles)]!=0))
    def test_rank_blocks_recomputed_only_within_role(self):
        roles=np.r_[np.zeros(3,int),np.ones(5001,int),np.repeat(2,5003)];b=rank_blocks(roles);self.assertTrue(np.all(b[:3]==255));self.assertGreaterEqual(min(np.sum((roles==1)&(b==i)) for i in range(5)),1000);self.assertGreaterEqual(min(np.sum((roles==2)&(b==i)) for i in range(5)),1000)
    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):apportion(1,(.2,.2,.2))
        with self.assertRaises(ValueError):fit_positions(np.array([0,3]))
        with self.assertRaises(ValueError):assign_roles(np.array([0]),np.array([False]))
    def test_insufficient_benign_support_prevents_feasibility(self):
        r=dict(evaluation_device='a',evaluation_attack_rows=dict(gafgyt_tcp=20,gafgyt_udp=20,mirai_udpplain=20),calibration_min_benign_block_rows=1000,evaluation_min_benign_block_rows=1000,minimum_fit_file_budget=1000,all_attack_files_have_10k_budget=True);s=dict(r,evaluation_device='b');self.assertTrue(eligibility([r,s])['design_feasible']);s=dict(s,calibration_min_benign_block_rows=999);self.assertFalse(eligibility([r,s])['design_feasible']);self.assertFalse(eligibility([r,s])['fit_authorized'])

if __name__=='__main__':unittest.main()
