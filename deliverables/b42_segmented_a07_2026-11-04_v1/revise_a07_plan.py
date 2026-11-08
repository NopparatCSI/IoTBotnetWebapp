"""Freeze the regression added after review, keeping the first attempt intact."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=HERE/'A07_TEST_PLAN.json';v=json.loads(p.read_text('utf-8'));v['revision']=2;v['revision_reason']='S03 checks complete iter_rows export across all sealed/active parts; L03 records all7 actual process exit results; no change to formulas, case count or scope'
p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
