from pathlib import Path
import io,json,unittest
root=Path(__file__).resolve().parents[3];out=root/'results/rf_xgb_v44/P1_implementation_001'
out.mkdir(exist_ok=True)
if (out/'synthetic_test_record.json').exists():
    (out/'synthetic_test_record.json').rename(out/'synthetic_test_record_001.json')
buf=io.StringIO();r=unittest.TextTestRunner(stream=buf,verbosity=2).run(unittest.defaultTestLoader.discover(str(root/'tests/experiments/rf_xgb_v44_p1')))
(out/'synthetic_test_output_002.txt').write_text(buf.getvalue(),encoding='utf-8')
with (out/'synthetic_test_record.json').open('x',encoding='utf-8') as f:json.dump(dict(tests_run=r.testsRun,successful=r.wasSuccessful(),failures=len(r.failures),errors=len(r.errors),synthetic_estimator_trees_or_rounds=10,real_FIT_features_CAL_EVAL_opened=False),f,indent=2)
print(buf.getvalue());raise SystemExit(not r.wasSuccessful())
