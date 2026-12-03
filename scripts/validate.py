"""Validate tracked aggregate results; optionally reconcile local data and SQLite."""
from pathlib import Path
import csv, json, sqlite3, hashlib, math
ROOT=Path(__file__).resolve().parents[1]; O=ROOT/'outputs'; D=ROOT/'data/derived'
def rows(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
a=json.loads((O/'audit.json').read_text());m=json.loads((O/'ml_results.json').read_text());dep=json.loads((O/'ticket_dependence.json').read_text())
c=rows(D/'aggregate_cube.csv');assert sum(int(r['n']) for r in c)==1309;assert sum(int(r['survived']) for r in c)==500
assert len({(r['pclass'],r['sex'],r['family_band'],r['age_band']) for r in c})==len(c)
assert all(0<=int(r['survived'])<=int(r['n']) for r in c)
for name in ['class_sex','family','family_class','age','port','ticket','age_coverage','cabin_coverage']:
    r=rows(O/(name+'.csv'));assert sum(int(x['n']) for x in r)==1309;assert sum(int(x['survived']) for x in r)==500
    assert all(math.isclose(float(x['rate']),int(x['survived'])/int(x['n'])) for x in r)
assert m['train_n']+m['test_n']==1309 and m['ticket_overlap']==0
assert sum(map(sum,m['confusion_matrix']))==m['test_n']
assert m['selected_model']==max(rows(O/'model_comparison.csv'),key=lambda r:float(r['cv_auc']))['model']
assert not set(m['predictors'])&{'boat','body','name','ticket','survived','home.dest','cabin'}
assert 0<=m['test_auc']<=1 and 0<dep['p_one_sided']<=1
assert (ROOT/'index.html').read_text().count('<figure>') in (14,26)
raw=ROOT/'data/raw/titanic.txt'
if raw.exists():
    assert hashlib.sha256(raw.read_bytes()).hexdigest()==a['input_sha256']
    p=rows(D/'passengers_local.csv');s={r['passenger_id']:r['split'] for r in rows(D/'split.csv')}
    train={r['ticket_group'] for r in p if s[r['passenger_id']]=='train'};test={r['ticket_group'] for r in p if s[r['passenger_id']]=='test'}
    assert not train&test and len(p)==1309
    with sqlite3.connect(D/'titanic_local.sqlite') as con:
        assert con.execute('SELECT COUNT(*), SUM(survived) FROM passengers').fetchone()==(1309,500)
        assert con.execute('SELECT COUNT(*) FROM tickets').fetchone()==(929,)
        assert con.execute('SELECT COUNT(*) FROM passengers p LEFT JOIN tickets t USING(ticket_group) WHERE t.ticket_group IS NULL').fetchone()==(0,)
        q=con.execute('SELECT COUNT(*), AVG(CASE WHEN a.survived=b.survived THEN 1.0 ELSE 0.0 END) FROM passengers a JOIN passengers b ON a.ticket_group=b.ticket_group AND a.passenger_id<b.passenger_id').fetchone()
        assert q[0]==dep['pairs'] and math.isclose(q[1],dep['observed_concordance'])
        for statement in (ROOT/'sql/analysis.sql').read_text().split(';'):
            if statement.strip():con.execute(statement).fetchall()
    print('PASS: input checksum, group isolation, SQLite joins and analytical queries.')
print('PASS: aggregate counts, rates, model selection, target exclusion, HTML chart count.')
