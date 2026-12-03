"""Reconcile extended deliverables and check local report structure."""
from pathlib import Path
import json, sqlite3, math, subprocess, sys
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; O=ROOT/'outputs'; D=ROOT/'data/derived'
load=lambda n:json.loads((O/(n+'.json')).read_text())
read=lambda n:pd.read_csv(O/(n+'.csv'))
# Base validator also validates the extended figure count when run here.
subprocess.run([sys.executable,str(ROOT/'scripts/validate.py')],check=True)
a=load('audit'); net=load('network_summary'); e=load('economics'); m=load('ml_results'); t=read('thresholds'); cal=read('calibration'); b=load('boat_coverage')
assert len(t)==101 and np.allclose(t.threshold,np.arange(101)/100)
assert (t[['tn','fp','fn','tp']].sum(axis=1)==m['test_n']).all()
assert (t.tp+t.fn).nunique()==1 and (t.fp+t.tn).nunique()==1
assert np.allclose(t.accuracy,(t.tp+t.tn)/m['test_n'])
assert t.tp.is_monotonic_decreasing and t.fp.is_monotonic_decreasing
assert t.iloc[50][['tn','fp','fn','tp']].tolist()==np.array(m['confusion_matrix']).ravel().tolist()
assert cal.n.sum()==m['test_n']
for _,v in read('subgroup_errors').groupby('dimension'):
 assert v.n.sum()==m['test_n'] and v.positives.sum()==sum(np.array(m['confusion_matrix'])[1])
 assert (v.n==v.positives+v.negatives).all()
assert net['component_holdout']['component_overlap']==0 and net['component_holdout']['train_n']+net['component_holdout']['test_n']==1309
assert read('historical_context').n.sum()==2201
assert read('boat_records').design_capacity_british_inquiry.sum()==1178
assert read('boat_records').single_label_records.sum()==b['records_with_label']-b['multi_label_records']
for ex in load('explanations'):
 assert math.isclose(1/(1+math.exp(-(ex['base_log_odds']+sum(ex['contributions'].values())))),ex['probability'],rel_tol=1e-10)
raw=ROOT/'data/raw/titanic.txt'
if raw.exists():
 p=pd.read_csv(raw,sep=';',decimal=',',dtype={'ticket':str}).dropna(how='all');assert math.isclose(p.fare.sum(),e['row_sum']);assert math.isclose(p.drop_duplicates(['ticket','fare']).fare.sum(),e['ticket_fare_sum'])
 c=pd.read_csv(D/'network_components.csv');assert c['size'].sum()==1309 and c.survived.sum()==500 and c.edges.sum()==net['edges'] and len(c)==net['components']
 graph=load('network_local'); ids={n['id'] for n in graph['nodes']};assert len(ids)==1309 and len(graph['edges'])==net['edges'];assert all(l['a'] in ids and l['b'] in ids and l['a']!=l['b'] for l in graph['edges'])
 with sqlite3.connect(D/'titanic_local.sqlite') as con:
  assert con.execute('select sum(size),sum(survived),sum(edges) from network_components').fetchone()==(1309,500,net['edges'])
  for stmt in (ROOT/'sql/extended.sql').read_text().split(';'):
   if stmt.strip():con.execute(stmt).fetchall()
 bi=ROOT/'powerbi/data'; fact=pd.read_csv(bi/'FactPassenger.csv');tickets=pd.read_csv(bi/'DimTicket.csv');assert len(fact)==1309 and fact.passenger_id.is_unique and fact.survived.sum()==500;assert tickets.ticket_group.is_unique and set(fact.ticket_group)==set(tickets.ticket_group);assert tickets.listed_members.sum()==1309
assert (ROOT/'index.html').read_text().count('<figure>')==26
print('PASS: threshold identities, subgroup denominators, calibration, graph, SHAP additivity, fare scenarios, historical references, SQL and BI model keys.')
