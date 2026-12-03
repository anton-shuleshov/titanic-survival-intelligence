"""Historical Titanic analysis with ticket-group-aware evaluation."""
from pathlib import Path
import hashlib, json, sqlite3, itertools
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold, cross_validate
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score, f1_score, brier_score_loss, confusion_matrix, roc_curve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/raw/titanic.txt'; OUT=ROOT/'outputs'; DER=ROOT/'data/derived'
OUT.mkdir(exist_ok=True); DER.mkdir(exist_ok=True)
SEED=1912

def clean():
    raw=pd.read_csv(RAW,sep=';',decimal=',',dtype={'ticket':str})
    d=raw.dropna(how='all').reset_index(drop=True).copy()
    assert len(d)==1309 and d.survived.sum()==500
    assert not d.duplicated().any()
    assert d.survived.isin([0,1]).all() and d.pclass.isin([1,2,3]).all()
    for c in ['pclass','survived','sibsp','parch']: d[c]=d[c].astype(int)
    d['passenger_id']=np.arange(1,len(d)+1)
    d['ticket_group']=pd.factorize(d.ticket,sort=True)[0]+1
    d['ticket_size']=d.groupby('ticket_group').ticket_group.transform('size')
    d['family_size']=d.sibsp+d.parch+1
    d['family_band']=pd.cut(d.family_size,[0,1,4,20],labels=['No listed relatives','2–4','5+']).astype(str)
    d['age_band']=pd.cut(d.age,[0,12,18,30,45,60,101],labels=['0–11','12–17','18–29','30–44','45–59','60+'],right=False).astype(object).fillna('Unknown')
    d['class_sex']=d.pclass.astype(str)+' / '+d.sex
    d['fare_per_listed_ticket_member']=d.fare/d.ticket_size
    d['cabin_recorded']=d.cabin.notna().astype(int)
    d['age_missing']=d.age.isna().astype(int)
    d['shared_ticket']=np.where(d.ticket_size>1,'Shared','Single record')
    audit={'input_sha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),'raw_rows':len(raw),'passengers':len(d),'blank_rows_removed':len(raw)-len(d),'full_duplicate_rows':int(d[list(raw.columns)].duplicated().sum()),'repeated_name_rows':int(d.name.duplicated(keep=False).sum()),'ticket_labels':int(d.ticket.nunique()),'missing':{c:int(d[c].isna().sum()) for c in raw.columns}}
    return d,audit

def rates(d,cols):
    t=d.groupby(cols,dropna=False,observed=True).survived.agg(n='size',survived='sum').reset_index()
    t['rate']=t.survived/t.n
    return t

def dump(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')

def group_dependence(d):
    # Conditional randomization preserves class, sex and age-band outcome totals.
    pairs=np.array([p for _,g in d.groupby('ticket_group') if len(g)>1 for p in itertools.combinations(g.index,2)])
    y=d.survived.to_numpy(); observed=float(np.mean(y[pairs[:,0]]==y[pairs[:,1]]))
    strata=[g.index.to_numpy() for _,g in d.groupby(['pclass','sex','age_band'])]
    rng=np.random.default_rng(SEED); sims=[]
    for _ in range(3000):
        yp=y.copy()
        for ix in strata: yp[ix]=rng.permutation(y[ix])
        sims.append(np.mean(yp[pairs[:,0]]==yp[pairs[:,1]]))
    sims=np.array(sims)
    return {'pairs':len(pairs),'shared_ticket_groups':int((d.groupby('ticket_group').size()>1).sum()),'observed_concordance':observed,'permutation_mean':float(sims.mean()),'null_95_low':float(np.quantile(sims,.025)),'null_95_high':float(np.quantile(sims,.975)),'p_one_sided':float((1+(sims>=observed).sum())/(len(sims)+1)),'permutations':len(sims)}

NUM=['age','sibsp','parch','fare','ticket_size','fare_per_listed_ticket_member']
CAT=['pclass','sex','embarked','class_sex','family_band']
FEATURES=NUM+CAT

def estimator(model):
    prep=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True)),('scale',StandardScaler())]),NUM),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),CAT)])
    return Pipeline([('preprocess',prep),('model',model)])

def fit_models(d):
    x=d[FEATURES].copy();x['pclass']=x.pclass.astype(str);y=d.survived.to_numpy();g=d.ticket_group.to_numpy()
    tr,te=next(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(x,y,g))
    assert not set(g[tr])&set(g[te]); assert not {'boat','body','survived','name','ticket','cabin','home.dest'}&set(FEATURES)
    models={'Majority baseline':DummyClassifier(strategy='prior'),'Logistic regression':LogisticRegression(max_iter=1500,C=1),'Decision tree':DecisionTreeClassifier(max_depth=4,min_samples_leaf=15,random_state=SEED),'Random forest':RandomForestClassifier(n_estimators=120,max_depth=6,min_samples_leaf=5,random_state=SEED,n_jobs=1),'Gradient boosting':HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,min_samples_leaf=20,l2_regularization=1,random_state=SEED)}
    score={'roc_auc':'roc_auc','accuracy':'accuracy','f1':'f1','brier':'neg_brier_score'}
    cv=StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED+1)
    split=list(cv.split(x.iloc[tr],y[tr],g[tr])); assert all(not set(g[tr][a])&set(g[tr][b]) for a,b in split)
    rows=[]; pipes={}
    for name,m in models.items():
        p=estimator(m); res=cross_validate(p,x.iloc[tr],y[tr],cv=split,scoring=score,error_score='raise');pipes[name]=p
        rows.append({'model':name,'cv_auc':float(np.mean(res['test_roc_auc'])),'cv_auc_sd':float(np.std(res['test_roc_auc'],ddof=1)),'cv_accuracy':float(np.mean(res['test_accuracy'])),'cv_f1':float(np.mean(res['test_f1'])),'cv_brier':float(-np.mean(res['test_brier']))})
    winner=max(rows,key=lambda a:a['cv_auc'])['model']; p=pipes[winner];p.fit(x.iloc[tr],y[tr]);prob=p.predict_proba(x.iloc[te])[:,1];pred=(prob>=.5).astype(int);yy=y[te]
    rng=np.random.default_rng(SEED);groups=np.unique(g[te]);by={k:np.flatnonzero(g[te]==k) for k in groups};boots=[]
    for _ in range(1000):
        ix=np.concatenate([by[k] for k in rng.choice(groups,len(groups),replace=True)])
        if len(np.unique(yy[ix]))==2:boots.append(roc_auc_score(yy[ix],prob[ix]))
    cm=confusion_matrix(yy,pred,labels=[0,1]); fpr,tpr,_=roc_curve(yy,prob)
    pd.DataFrame({'fpr':fpr,'tpr':tpr}).to_csv(OUT/'roc.csv',index=False)
    base=roc_auc_score(yy,prob); imp=[]
    for label,cols in {'Sex and class':['sex','pclass','class_sex'],'Age':['age'],'Family':['sibsp','parch','family_band'],'Fare and ticket size':['fare','ticket_size','fare_per_listed_ticket_member'],'Embarkation':['embarked']}.items():
        drops=[]
        for _ in range(20):
            v=x.iloc[te].copy();v[cols]=v[cols].to_numpy()[rng.permutation(len(v))]; drops.append(base-roc_auc_score(yy,p.predict_proba(v)[:,1]))
        imp.append({'feature_block':label,'mean_auc_drop':float(np.mean(drops)),'sd':float(np.std(drops,ddof=1))})
    pd.DataFrame(imp).to_csv(OUT/'importance.csv',index=False)
    rv=cross_validate(p,x.iloc[tr],y[tr],cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED+1),scoring='roc_auc',error_score='raise')['test_score']
    result={'selected_model':winner,'selection_metric':'training group CV mean ROC-AUC','train_n':len(tr),'test_n':len(te),'train_ticket_groups':len(set(g[tr])),'test_ticket_groups':len(groups),'ticket_overlap':0,'random_cv_auc_selected':float(rv.mean()),'test_auc':float(base),'test_auc_cluster_bootstrap_95':[float(q) for q in np.quantile(boots,[.025,.975])],'test_accuracy':float(accuracy_score(yy,pred)),'test_precision':float(precision_score(yy,pred,zero_division=0)),'test_recall':float(recall_score(yy,pred)),'test_f1':float(f1_score(yy,pred)),'test_brier':float(brier_score_loss(yy,prob)),'confusion_matrix':cm.tolist(),'threshold':.5,'cv_folds':5,'predictors':FEATURES}
    pd.DataFrame(rows).to_csv(OUT/'model_comparison.csv',index=False)
    pd.DataFrame({'passenger_id':d.passenger_id,'split':np.where(np.isin(np.arange(len(d)),te),'test','train')}).to_csv(DER/'split.csv',index=False)
    return result

def main():
    d,audit=clean();dump('audit.json',audit)
    tables={k:rates(d,c) for k,c in {'class_sex':['pclass','sex'],'family':['family_band'],'family_class':['pclass','family_band'],'age':['age_band'],'port':['embarked'],'ticket':['shared_ticket'],'age_coverage':['pclass','age_missing'],'cabin_coverage':['pclass','cabin_recorded']}.items()}
    for k,t in tables.items():t.to_csv(OUT/(k+'.csv'),index=False)
    dep=group_dependence(d);dump('ticket_dependence.json',dep)
    z=d.dropna(subset=['age']).copy();z['age10']=z.age/10
    m=smf.logit('survived ~ C(pclass)*C(sex) + age10 + C(family_band, Treatment(reference="No listed relatives"))',data=z).fit(disp=False,cov_type='cluster',cov_kwds={'groups':z.ticket_group})
    ci=m.conf_int();pd.DataFrame({'term':m.params.index,'odds_ratio':np.exp(m.params.values),'ci_low':np.exp(ci[0].values),'ci_high':np.exp(ci[1].values),'p_value':m.pvalues.values}).to_csv(OUT/'adjusted_odds.csv',index=False)
    dump('adjusted_model.json',{'n':len(z),'groups':z.ticket_group.nunique(),'formula':m.model.formula,'converged':bool(m.mle_retvals['converged'])})
    ml=fit_models(d);dump('ml_results.json',ml)
    cube=d.groupby(['pclass','sex','family_band','age_band'],observed=True).survived.agg(n='size',survived='sum').reset_index();cube.to_csv(DER/'aggregate_cube.csv',index=False)
    cols=['passenger_id','pclass','sex','age','sibsp','parch','fare','embarked','survived','ticket_group','ticket_size','family_size','family_band','age_band','fare_per_listed_ticket_member','cabin_recorded','age_missing']
    d[cols].to_csv(DER/'passengers_local.csv',index=False)
    db=DER/'titanic_local.sqlite';db.unlink(missing_ok=True)
    with sqlite3.connect(db) as con:
        d[cols].drop(columns='ticket_size').to_sql('passengers',con,index=False);d.groupby('ticket_group').size().rename('ticket_size').reset_index().to_sql('tickets',con,index=False);con.executescript('CREATE UNIQUE INDEX passenger_pk ON passengers(passenger_id); CREATE UNIQUE INDEX ticket_pk ON tickets(ticket_group); CREATE INDEX passenger_ticket ON passengers(ticket_group);')
    print(json.dumps({'audit':audit,'dependence':dep,'model':ml},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
