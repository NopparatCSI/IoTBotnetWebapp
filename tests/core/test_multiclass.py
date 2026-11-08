import unittest
from unittest.mock import patch
import numpy as np

from src.common import CLASSES
from src.multiclass import (CachedPilotData, behavior_metrics, choose_multiclass_candidate,
    class_outputs, fingerprint_label_conflicts, gated_classes, multiclass_metrics, predict_class_probabilities)
from src.overlap import fingerprints


class MulticlassTests(unittest.TestCase):
    def test_actual_class_order_is_respected(self):
        order=np.array([5,3,0,10,1,7,2,4,8,9,6])
        canonical=np.array([.2,.1,.1,.05,.05,.1,.05,.05,.1,.1,.1])
        class Reordered:
            classes_=order
            def predict_proba(self,x):
                return np.tile(canonical[order],(len(x),1))
        p,outputs=predict_class_probabilities(Reordered(),np.zeros((3,115)),batch=2)
        np.testing.assert_allclose(p,np.tile(canonical,(3,1)))
        np.testing.assert_allclose(outputs["attack_score"],.8)

    def test_argmax_and_alert_gating_are_distinct(self):
        p=np.zeros((2,11))
        p[0,:3]=[.4,.35,.25]
        p[1,:3]=[.8,.1,.1]
        output=class_outputs(p)
        self.assertEqual(output["closed_set"].tolist(),[0,0])
        self.assertEqual(gated_classes(output,.5).tolist(),[1,0])
        np.testing.assert_allclose(output["class_margin"],[.1,0])

    def test_missing_classes_and_invalid_probabilities_rejected(self):
        class Missing:
            classes_=np.arange(10)
        with self.assertRaises(ValueError):
            predict_class_probabilities(Missing(),np.zeros((1,115)))
        with self.assertRaises(ValueError):
            class_outputs(np.zeros((1,11)))

    def test_confusion_support_and_absent_class_NA(self):
        metrics=multiclass_metrics(np.array([0,0,1,1]),np.array([0,1,1,2]))
        self.assertEqual(metrics["confusion_matrix"][0][1],1)
        self.assertEqual(metrics["per_class"][1]["recall"],.5)
        self.assertIsNone(metrics["per_class"][2]["recall"])
        self.assertEqual(metrics["per_class"][2]["FP"],1)
        self.assertAlmostEqual(metrics["accuracy"],.5)

    def test_behavior_group_reduces_family_confusion_without_claiming_type_correct(self):
        y=np.array([5,9,10,3,7])
        pred=np.array([9,10,5,7,3])
        self.assertEqual(multiclass_metrics(y,pred)["accuracy"],0)
        self.assertEqual(behavior_metrics(y,pred)["accuracy"],1)

    def test_selection_prioritizes_detection_then_macroF1_then_size(self):
        rows=[dict(candidate="low_f1",macro_attack_recall=.99,macro_f1_11=.7,size=10,candidate_order=0),
              dict(candidate="best",macro_attack_recall=.99,macro_f1_11=.8,size=20,candidate_order=1),
              dict(candidate="lower_detection",macro_attack_recall=.98,macro_f1_11=.99,size=5,candidate_order=2)]
        self.assertEqual(choose_multiclass_candidate(rows)["candidate"],"best")

    def test_label_conflict_ceiling_and_exact_input_examples(self):
        x=np.vstack([np.ones((4,115)),np.zeros((2,115))]).astype(np.float32)
        cache=dict(x=x,classes=np.array([1,1,1,2,0,3],dtype=np.uint8),hash32=fingerprints(x,"<f4"),
                   file_id=np.arange(6),row_index=np.arange(6))
        result=fingerprint_label_conflicts(cache,"hash32")
        self.assertEqual(result["conflicting_fingerprints"],2)
        self.assertEqual(result["unavoidable_row_errors_given_fingerprints"],2)
        self.assertAlmostEqual(result["oracle_row_accuracy_ceiling_given_fingerprints"],4/6)
        self.assertTrue(all(r["exact_float32_equality_checked"] for r in result["examples"]))

    def test_test_role_denied_before_cache_access(self):
        data=CachedPilotData.__new__(CachedPilotData)
        with self.assertRaises(PermissionError):
            data.validation_cache("test")
        data.manifest=dict(devices={"held_out":"test"})
        with patch("pathlib.Path.open",side_effect=AssertionError("No file access allowed")):
            with self.assertRaises(PermissionError):
                data.guard("held_out/benign_traffic.csv")

    def test_paired_pilot_end_to_end_on_synthetic_devices_only(self):
        from pathlib import Path
        from tests.test_data_protocol import workspace_temp
        from tests.test_benchmark import synthetic_fixture
        from src.common import ROOT,read_json,write_json
        from run_multiclass_pilot import prepare,run,verify
        with workspace_temp() as temp:
            folder=Path(temp)
            _,plan,base=synthetic_fixture(folder)
            config=read_json(ROOT/"configs/pilot_multiclass_v1.json")
            config.update(original_plan=str(folder/"experiment_plan.json"),audit_dir=str(folder/"audit"),
                manifest_dir=str(folder/"splits/multiclass/fold_01/seed_42"),recheck_dir=str(folder/"recheck"),
                preparation_output=str(folder/"multiclass_preparation"),output=str(folder/"multiclass_run"),
                rf_n_jobs=1,torch_threads=1,inference_batch=100,chunk_rows=50)
            path=folder/"multiclass_config.json"
            write_json(path,config)
            prepared=prepare(path)
            self.assertEqual(prepared["status"],"verified")
            with self.assertRaises(PermissionError):
                run(folder/"multiclass_preparation")
            result=run(folder/"multiclass_preparation",execute=True)
            self.assertEqual(result["status"],"complete")
            summary=read_json(folder/"multiclass_run/pilot_summary.json")
            self.assertFalse(summary["test_outcomes_opened_in_this_run"])
            self.assertEqual(summary["validation_counts"]["validation_model"],70)
            self.assertEqual(summary["classification"]["validation_model"]["closed_set_argmax"]["rows"],70)
            self.assertEqual(len(summary["classification"]["validation_threshold"]["closed_set_argmax"]["confusion_matrix"]),11)
            self.assertTrue(read_json(folder/"multiclass_run/shared_AE_identity.json")["shared_between_arms"])
            self.assertFalse(any(r["role"]=="test" for r in read_json(folder/"multiclass_run/data_access_log.json")["reads"]))
            self.assertEqual(verify(folder/"multiclass_preparation")["status"],"verified")


if __name__=="__main__":
    unittest.main()
