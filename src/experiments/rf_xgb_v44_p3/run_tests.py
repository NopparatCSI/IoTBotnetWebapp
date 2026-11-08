from pathlib import Path
import io,json,unittest
root=Path(__file__).resolve().parents[3];out=root/'results/rf_xgb_v44'
buf=io.StringIO();r=unittest.TextTestRunner(stream=buf,verbosity=2).run(unittest.defaultTestLoader.discover(str(root/'tests/experiments/rf_xgb_v44_p3')))
(out/'P3_synthetic_test_output_001.txt').write_text(buf.getvalue(),encoding='utf-8')
with (out/'P3_synthetic_test_record.json').open('x',encoding='utf-8') as f:json.dump(dict(tests_run=r.testsRun,successful=r.wasSuccessful(),failures=len(r.failures),errors=len(r.errors),real_CAL_EVAL_arrays_opened=False),f,indent=2)
print(buf.getvalue());raise SystemExit(not r.wasSuccessful())
