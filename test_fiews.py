"""Offline regression checks for core score and export functions (no network or API key)."""
import ast, math, io, zipfile, json
from pathlib import Path
from urllib.parse import urlparse
from typing import Any, Optional
import pandas as pd
source=ast.parse(Path(__file__).with_name('app.py').read_text(encoding='utf-8'))
funcs={'safe_float','grade_value','benchmark_text','calculate_fiews','news_records','evidence_zip'}
nodes=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in funcs or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SCORE_RULES' for t in n.targets)]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'app_core','exec'))
assert sum(r[3] for r in SCORE_RULES)==100
healthy={'current_ratio':2,'quick_ratio':1.2,'debt_to_equity':.5,'interest_coverage':5,'net_margin':12,'ocf_to_net_income':1.2,'receivables_growth_gap':-2,'total_equity':100}
assert calculate_fiews(healthy,-3,4)['score']==100
bad=dict(current_ratio=.5,quick_ratio=.4,debt_to_equity=3,interest_coverage=.5,net_margin=-1,ocf_to_net_income=.4,receivables_growth_gap=20,total_equity=100)
assert calculate_fiews(bad,0,0)['score']==0
mixed=healthy|{'current_ratio':1.2,'debt_to_equity':3}
assert calculate_fiews(mixed,-3,4)['score']==80
missing=calculate_fiews(healthy|{'quick_ratio':None},None,4)
assert missing['coverage']==82.5 and missing['score']==100 and missing['lower']==82.5 and missing['upper']==100
assert calculate_fiews(healthy,None,None)['score'] is None
assert calculate_fiews({},None,None)['score'] is None
assert calculate_fiews(healthy,-3,4,False)['coverage']==0
assert calculate_fiews(healthy|{'total_equity':-5,'debt_to_equity':None},-3,4)['score']==85
assert grade_value(1.5,'high',1.5,1)==100 and grade_value(1,'high',1.5,1)==50 and grade_value(.99,'high',1.5,1)==0
assert grade_value(-1.78,'low',-1.78,-1.78)==100
items=[{'title':'Old','providerPublishTime':1700000000,'publisher':'X','link':'https://example.com/old'},{'content':{'title':'New','pubDate':'2025-01-01T00:00:00Z','provider':{'displayName':'Y'},'canonicalUrl':{'url':'https://example.com/new'}}},{'title':'New'},{'title':'Bad link','link':'javascript:alert(1)'}]
news=news_records(items)
assert len(news)==3 and news[0]['title']=='New' and news[0]['publisher']=='Y' and news[-1]['link'] is None
sample={'income':pd.DataFrame({'2025':[1]}),'news':items}
result=calculate_fiews(healthy,-3,4)
with zipfile.ZipFile(io.BytesIO(evidence_zip(sample,pd.DataFrame([{'Period':'2025-03-31'}]),result,[],-3,4,{},'TEST.NS'))) as z:
    assert z.testzip() is None and 'fiews_calculations.csv' in z.namelist() and json.loads(z.read('metadata.json'))['fiews']['score']==100
print('PASS: weights, healthy/adverse/mixed, missing/sector/negative equity, benchmark boundaries, news order and evidence ZIP')
