import copy,hashlib,tempfile,unittest
from pathlib import Path
import numpy as np
from src.experiments.xgb_depth_proxy_v46.split import assign,bucket,partition_indices,subset_weights,summarize,NAMES
from src.experiments.xgb_depth_proxy_v46.run import MetadataReader,ROOT,sha


def supported():
    y=[];d=[];roles=[]
    for role in range(3):
        for dev in range(4):
            y.extend([0]*150);d.extend([dev]*150);roles.extend([role]*150)
        for cls in range(1,11):y.extend([cls]*20);d.extend([0]*20);roles.extend([role]*20)
    return dict(classes=np.array(y),devices=np.array(d),group_id=np.arange(len(y))),np.array(roles,np.uint8)


class Tests(unittest.TestCase):
    def test_hash_matches_declared_scalar(self):
        for g in range(40):
            n=int(hashlib.sha256(('v46|seed44|group|'+str(g)).encode()).hexdigest(),16)%5
            self.assertEqual(bucket(g),n if n<2 else 2)
    def test_same_group_never_split(self):
        g=np.array([1,2,1,3,2,1]);r=assign(g);self.assertEqual(len(set(r[g==1])),1)
    def test_independent_of_row_order_and_fold(self):
        g=np.arange(100);r=assign(g);np.testing.assert_array_equal(assign(g[::-1]),r[::-1]);np.testing.assert_array_equal(assign(g[:40]),r[:40])
    def test_negative_group_refused(self):self.assertRaises(ValueError,assign,np.array([-1]))
    def test_float_group_refused(self):self.assertRaises(ValueError,assign,np.array([1.5]))
    def test_empty_groups_refused(self):self.assertRaises(ValueError,assign,np.array([],int))
    def test_indices_partition_all_rows_once(self):
        r=assign(np.arange(1000));p=partition_indices(r);allidx=np.concatenate(list(p.values()));np.testing.assert_array_equal(np.sort(allidx),np.arange(1000))
    def test_unknown_local_role_refused(self):self.assertRaises(ValueError,partition_indices,np.array([3]))
    def test_exact_weights_subset_without_normalization(self):
        w=np.array([2.5,.125,3.,.3],np.float64);np.testing.assert_array_equal(subset_weights(w,np.array([1,3])),np.array([.125,.3]))
    def test_float32_weights_refused(self):self.assertRaises(ValueError,subset_weights,np.ones(3,np.float32),np.array([0]))
    def test_nonpositive_weights_refused(self):self.assertRaises(ValueError,subset_weights,np.array([0.]),np.array([0]))
    def test_out_of_range_indices_refused(self):self.assertRaises(ValueError,subset_weights,np.ones(2),np.array([2]))
    def test_full_support_feasible(self):
        f,r=supported();self.assertTrue(summarize(f,r,range(4))['feasible'])
    def test_rare_class_groups_reported(self):
        f,r=supported();f['classes'][(r==1)&(f['classes']==10)]=9;x=summarize(f,r,range(4));self.assertFalse(x['feasible']);self.assertTrue(any('mirai_udpplain' in s for s in x['failures']))
    def test_source_support_cannot_be_replaced_by_total_rows(self):
        f,r=supported();f['devices'][(r==0)&(f['devices']==3)]=2;x=summarize(f,r,range(4));self.assertFalse(x['feasible']);self.assertTrue(any('device3' in s for s in x['failures']))
    def test_mixed_label_group_fails_closed(self):
        f,r=supported();f['group_id'][600]=f['group_id'][0];x=summarize(f,r,range(4));self.assertFalse(x['feasible']);self.assertEqual(x['mixed_label_groups'],1)
    def test_repeated_groups_cross_local_roles_refused(self):
        f,r=supported();f['group_id'][800]=f['group_id'][0];self.assertIn('Cross-role group overlap',summarize(f,r,range(4))['failures'])
    def test_reader_feature_or_CAL_denied(self):
        q=MetadataReader({});self.assertRaises(PermissionError,q.load,'feature.npy',['values'],'FIT_identity');self.assertRaises(PermissionError,q.load,'rows.npz',['classes'],'EVAL')
    def test_reader_SHA_before_numpy(self):
        base=Path(__file__).resolve().parent;t=tempfile.TemporaryDirectory(dir=base)
        try:
            p=Path(t.name)/'rows.npz';p.write_bytes(b'not numpy');rel=p.relative_to(ROOT).as_posix()
            self.assertRaises(ValueError,MetadataReader({rel:'0'*64}).load,rel,['role'],'FIT_role')
        finally:assert Path(t.name).resolve().is_relative_to(base);t.cleanup()


if __name__=='__main__':unittest.main()
