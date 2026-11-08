import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from src.experiments.rf_group_mask_v10.pipeline import MaskMIH
from src.experiments.rf_benign_density_coverage_v42.contracts import calibrate
from src.experiments.rf_group_holdout_v24.metrics import summarize,bootstrap as legacy_bootstrap
from src.experiments.rf_benign_coverage_v37.methods import assess
from src.experiments.rf_benign_density_coverage_v42_p3.access import authorize
from src.experiments.rf_benign_density_coverage_v42_p3.audit import calibration_audit,metric_audit,guard_audit
from src.experiments.rf_benign_density_coverage_v42_p3.bootstrap import bootstrap
from src.experiments.rf_benign_density_coverage_v42_p3 import run


def fixture(device):
    y=np.r_[np.zeros(500,int),np.repeat(np.arange(1,11),20)]
    scores=np.where(y==0,0.,.9);old=scores.copy();old[:10]=.8
    f=dict(classes=y,devices=np.full(len(y),device),file_id=np.full(len(y),device),row_index=np.arange(len(y)),
           group_id=np.arange(len(y))+device*10000,blocks=np.r_[np.repeat(np.arange(5),100),np.full(200,255)])
    return f,scores,old,y.copy(),np.where(y>0,y,1)


class TrainingTests(unittest.TestCase):
    def temporary(self):
        parent=Path(__file__).resolve().parents[3]/"tools/_runtime/rf42_p3_synthetic"
        parent.mkdir(parents=True,exist_ok=True);temp=tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(temp.cleanup);return Path(temp.name)

    def test_01_EVAL_before_cut_forbidden(self):
        fold=dict(calibration_devices=["source"],evaluation_devices=["held"])
        with self.assertRaises(PermissionError):authorize("EVAL","held",fold,False)
        authorize("EVAL","held",fold,True)

    def test_02_device_role_exclusion(self):
        fold=dict(calibration_devices=["source"],evaluation_devices=["held"])
        for role,device in [("CAL","held"),("EVAL","source"),("FIT","source")]:
            with self.assertRaises(PermissionError):authorize(role,device,fold,True)
        authorize("CAL","source",fold,False)

    def test_03_cut_proof_hash_and_stage(self):
        temp=self.temporary();lock=dict(sha256="synthetic-lock")
        with patch.object(run,"OUT",temp):
            self.assertFalse(run.cuts_ready(lock))
            run.put(temp/"cutoffs.json",[])
            run.save_record(temp/"all_models_CAL_scores_frozen.json",dict(synthetic=True))
            run.save_record(temp/"all_cutoffs_frozen.json",dict(execution_lock_digest=lock["sha256"],
                cutoffs_sha256=run.sha(temp/"cutoffs.json"),models_CAL_freeze_sha256=run.sha(temp/"all_models_CAL_scores_frozen.json"),
                CAL_only=True,cuts=3,before_any_EVAL_feature_access=True))
            self.assertTrue(run.cuts_ready(lock))
            (temp/"cutoffs.json").write_text("changed",encoding="utf-8")
            with self.assertRaises(ValueError):run.cuts_ready(lock)

    def test_04_cut_audit_independent_order_statistics(self):
        blocks=np.repeat(np.arange(20),1000);values=np.tile(np.r_[np.zeros(989),.4,np.full(10,.9)],20)
        cut,records=calibrate(values,blocks)
        self.assertEqual(calibration_audit(values,blocks,cut,records)["status"],"passed")
        changed=copy.deepcopy(records);changed[0]["cutoff"]=.3
        with self.assertRaises(ValueError):calibration_audit(values,blocks,cut,changed)

    def test_05_training_smoke_roundtrip_mask_and_roots(self):
        x=np.random.default_rng(42).normal(size=(44,115)).astype(np.float32);y=np.repeat(np.arange(11),4)
        pipe=Pipeline([("mask",MaskMIH(tuple(range(30)))),("rf",RandomForestClassifier(n_estimators=7,max_depth=3,
            max_features="sqrt",class_weight="balanced_subsample",random_state=44,n_jobs=1))])
        pipe.fit(x,y);stats=run.bootstrap_identity(pipe,y,list(range(30)))
        self.assertEqual(stats["roots_and_masks_checked"],7)
        temp=self.temporary();run.joblib.dump(pipe,temp/"synthetic.joblib");restored=run.joblib.load(temp/"synthetic.joblib")
        np.testing.assert_array_equal(pipe.predict_proba(x),restored.predict_proba(x))
        changed=x.copy();changed[:,:30]=999
        np.testing.assert_array_equal(pipe.predict_proba(x),pipe.predict_proba(changed))

    def test_06_full_prediction_formula_and_reproduction(self):
        x=np.random.default_rng(43).normal(size=(44,115)).astype(np.float32);y=np.repeat(np.arange(11),4)
        pipe=Pipeline([("mask",MaskMIH(tuple(range(30)))),("rf",RandomForestClassifier(n_estimators=3,random_state=44,n_jobs=1))])
        pipe.fit(x,y);out=run.predict_verified(pipe,x)
        np.testing.assert_array_equal(out["scores"],1-pipe.predict_proba(x)[:,0])
        self.assertEqual(len(out["candidate_class"]),44)

    def test_07_confusion_F1_and_group_audit(self):
        f,s,old,closed,candidate=fixture(0);metrics=summarize(f,s,closed,candidate,.5)
        self.assertEqual(metric_audit(f,s,closed,candidate,.5,metrics)["status"],"passed")
        changed=copy.deepcopy(metrics);changed["row_weighted"]["detection"]["FP"]+=1
        with self.assertRaises(ValueError):metric_audit(f,s,closed,candidate,.5,changed)

    def test_08_three_control_guard_audit(self):
        pairs=[]
        for device in (0,1):
            f,s,old,closed,candidate=fixture(device)
            for arm,score in [("control",old),("coverage",s)]:
                pairs.append(dict(evaluation_device=str(device),arm=arm,metrics=summarize(f,score,closed,candidate,.5)))
        assessment=assess(pairs);self.assertTrue(assessment["passed"])
        self.assertTrue(guard_audit(pairs,assessment)["passed"])
        assessment["passed"]=False
        with self.assertRaises(ValueError):guard_audit(pairs,assessment)

    def test_09_bootstrap_reproduces_frozen_reference(self):
        bundles=[]
        for device in (0,1):
            f,s,old,_,_=fixture(device);bundles.append(dict(device=str(device),frame=f,scores=[old,s],cutoffs=[.5,.5]))
        rows,draws=bootstrap(bundles,64);legacy_rows,legacy_draws=legacy_bootstrap(bundles,64)
        for key in draws:np.testing.assert_array_equal(draws[key],legacy_draws[key])
        for a,b in zip(rows,legacy_rows):
            self.assertEqual(a["CI95_lower"],b["CI95_lower"]);self.assertEqual(a["CI95_upper"],b["CI95_upper"])

    def test_10_empty_bootstrap_interval_retained(self):
        found=False
        for size in range(2,8):
            bundles=[dict(device=str(i),frame=dict(classes=np.array([0]),group_id=np.array([i])),
                scores=[np.array([0.]),np.array([0.])],cutoffs=[.5,.5]) for i in range(size)]
            rows,_=bootstrap(bundles,1)
            missing=[r for r in rows if r["valid_replicates"]==0]
            if missing:
                found=True
                self.assertTrue(all(r["CI95_lower"] is None and r["CI95_upper"] is None and r["invalid_replicates"]==1 for r in missing))
        self.assertTrue(found)


if __name__=="__main__":unittest.main()
