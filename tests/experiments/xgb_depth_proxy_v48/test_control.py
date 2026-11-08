from pathlib import Path
import unittest
import numpy as np
from src.experiments.xgb_depth_proxy_v48 import control


class ControlTests(unittest.TestCase):
    def test_real_fit_flag_is_not_implicit(self):self.assertRaises(PermissionError,control.freeze_real,'results/xgb_depth_proxy_v999',False)
    def test_old_results_version_may_not_be_target(self):self.assertRaises(PermissionError,control.future_directory,'results/xgb_depth_proxy_v48')
    def test_run_path_may_not_escape_results(self):self.assertRaises(PermissionError,control.future_directory,'../../xgb_depth_proxy_v999')
    def test_future_target_resolution_is_only_a_path_check(self):
        p=control.future_directory('results/xgb_depth_proxy_v999');self.assertEqual(p.parent,control.ROOT/'results');self.assertFalse(p.exists())
    def test_numeric_test_scope_blocks_project_data_before_open(self):
        self.assertRaises(PermissionError,np.load,control.ROOT/'results/__synthetic_scope_denied_probe__.npy')
    def test_frozen_test_receipts_cannot_be_overwritten(self):
        folder=control.BASE/'synthetic_tests/current/frozen_receipt_fixture';folder.mkdir();(folder/'implementation_lock.json').write_text('{}',encoding='utf-8')
        p=folder/'synthetic_test_record.json';p.write_text('preserved',encoding='utf-8');self.assertRaises(FileExistsError,control.assert_test_workspace_unsealed,folder);self.assertEqual(p.read_text(encoding='utf-8'),'preserved')
    def test_unsealed_test_workspace_does_not_create_executionlock(self):
        folder=control.BASE/'synthetic_tests/current/unsealed_fixture';folder.mkdir();control.assert_test_workspace_unsealed(folder);self.assertFalse((folder/'implementation_lock.json').exists())


if __name__=='__main__':unittest.main()
