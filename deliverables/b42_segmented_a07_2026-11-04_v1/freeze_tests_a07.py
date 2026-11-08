"""Freeze the planned40 new cases and derive the inherited guarded runner."""
import ast,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
tree=ast.parse((HERE/'test_a07.py').read_text('utf-8'));cases=[n.name for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name.startswith('test_')];assert len(cases)==40,len(cases)
with(HERE/'A07_TEST_PLAN.json').open('x',encoding='utf-8')as f:json.dump(dict(new_cases=cases,new_count=40,inherited=162,total=202,long_ledger_cases=[150001,50001],long_oracle_comparison=100001,real_process_exit_points=7,role='SYNTHETIC_ONLY',output_budget=1073741824,real_data_reads=0),f,indent=2);f.write('\n')
s=(HERE/'run_continuous_tests.py').read_text('utf-8')
s=s.replace('154-case','202-case').replace("'BOUNDED_REPLAY_PROTOCOL_TH.md']:","'BOUNDED_REPLAY_PROTOCOL_TH.md','AUTHORIZATION_A07.json','A07_TEST_PLAN.json','A07_PROTOCOL_TH.md','PARENT_SOURCE_BINDINGS.json']:")
s=s.replace('import test_common42,test_order,test_a04,test_a05,test_continuous,test_continuous_bridge','import test_common42,test_order,test_a04,test_a05,test_continuous,test_continuous_bridge,test_a07')
s=s.replace('[test_common42,test_order,test_a04,test_a05,test_continuous_bridge,test_continuous]','[test_common42,test_order,test_a04,test_a05,test_continuous_bridge,test_continuous,test_a07]')
s=s.replace('result.testsRun==162','result.testsRun==202 and sum(name.startswith(\'test_a07.\')for name in result.outcomes)==40')
s=s.replace("tests_run=result.testsRun,bridge_cases=", "tests_run=result.testsRun,a07_cases=sum(name.startswith('test_a07.')for name in result.outcomes),bridge_cases=")
s=s.replace("' — B42 continuous '","' — A07 software only '")
s=s.replace("No real data, model or CAL.","A07 software-only; no full replay authorization, real data, model or CAL.")
with(HERE/'run_a07_tests.py').open('x',encoding='utf-8')as f:f.write(s)
print('Frozen40 new +162 inherited =202 synthetic cases')
