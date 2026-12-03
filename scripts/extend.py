"""Extended local research. Fixed holdout; sensitivity experiments use training only."""
from analyze import *
from sklearn.base import clone
from sklearn.calibration import calibration_curve
from sklearn.metrics import log_loss
from sklearn.model_selection import cross_val_predict
from collections import defaultdict
import networkx as nx
from scipy.special import expit
from scipy.stats import chi2_contingency

d,audit=clean(); y=d.survived.to_numpy(); g=d.ticket_group.to_numpy(); x=d[FEATURES].copy(); x['pclass']=x.pclass.astype(str)
tr,te=next(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(x,y,g))
cv=list(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED+1).split(x.iloc[tr],y[tr],g[tr]))
# Economics: compare explicit aggregation scenarios; no claim of revenue.
known=d.dropna(subset=['fare']); unique=known.drop_duplicates(['ticket','fare']); ticket=known.groupby('ticket_group').fare.agg(['min','max','nunique','size']);
summary={'row_sum':float(known.fare.sum()),'ticket_fare_sum':float(unique.fare.sum()),'ticket_min_sum':float(ticket['min'].sum()),'ticket_max_sum':float(ticket['max'].sum()),'conflicting_ticket_fares':int((ticket['nunique']>1).sum()),'known_fare_rows':len(known),'zero_fares':int((known.fare==0).sum())};dump('economics.json',summary)
known.groupby('pclass').fare.agg(n='size',median='median',mean='mean',row_sum='sum').reset_index().to_csv(OUT/'economics_class.csv',index=False)
# Missingness sensitivity: descriptive, not a missing-at-random assertion.
coverage=d.groupby('pclass').agg(n=('survived','size'),age_known=('age',lambda s:s.notna().mean()),cabin_known=('cabin_recorded','mean'),destination_known=('home.dest',lambda s:s.notna().mean())).reset_index();coverage.to_csv(OUT/'coverage_class.csv',index=False)
rates(d,['age_missing']).to_csv(OUT/'missing_age_outcome.csv',index=False)
# Imputation / feature sensitivity on training folds only; unchanged model selection.
base=estimator(LogisticRegression(max_iter=1500,C=1)); variants={'Median + missing indicator':base,'Mean + missing indicator':clone(base).set_params(preprocess__num__impute__strategy='mean'),'Median without indicators':clone(base).set_params(preprocess__num__impute__add_indicator=False),'Without age':None,'Without sex and class':None}
for label,nums,cats in [('Without age',[c for c in NUM if c!='age'],CAT),('Without sex and class',NUM,[c for c in CAT if c not in ['sex','pclass','class_sex']])]:
 p=clone(base); trans=p.named_steps['preprocess'].transformers; p.named_steps['preprocess'].transformers=[(trans[0][0],trans[0][1],nums),(trans[1][0],trans[1][1],cats)]; variants[label]=p
sens=[]
for label,p in variants.items():
 r=cross_validate(p,x.iloc[tr],y[tr],cv=cv,scoring={'auc':'roc_auc','brier':'neg_brier_score'},error_score='raise');sens.append({'variant':label,'cv_auc':r['test_auc'].mean(),'fold_sd':r['test_auc'].std(ddof=1),'cv_brier':-r['test_brier'].mean()})
pd.DataFrame(sens).to_csv(OUT/'imputation_sensitivity.csv',index=False)
# Network: separate observed co-ticket and cabin labels. No surname linkage asserted.
G=nx.Graph();G.add_nodes_from(d.passenger_id); edge_types=defaultdict(set)
for _,grp in d.groupby('ticket_group'):
 for a,b in itertools.combinations(grp.passenger_id,2):edge_types[(min(a,b),max(a,b))].add('ticket')
for cabin,grp in d.dropna(subset=['cabin']).assign(cabin_token=lambda t:t.cabin.str.split()).explode('cabin_token').groupby('cabin_token'):
 for a,b in itertools.combinations(sorted(set(grp.passenger_id)),2):edge_types[(a,b)].add('cabin')
for (a,b),types in edge_types.items():G.add_edge(a,b,types='+'.join(sorted(types)))
components=sorted(nx.connected_components(G),key=lambda c:(-len(c),min(c))); groups=[]; node_rows=[]
for i,c in enumerate(components,1):
 sub=d[d.passenger_id.isin(c)];groups.append({'component':i,'size':len(c),'survived':int(sub.survived.sum()),'edges':G.subgraph(c).number_of_edges(),'classes':','.join(map(str,sorted(sub.pclass.unique())))})
 for row in sub.itertuples():node_rows.append({'id':row.passenger_id,'component':i,'pclass':row.pclass,'sex':row.sex,'survived':row.survived})
comp=pd.DataFrame(groups);comp['outcome']=np.select([comp.survived==0,comp.survived==comp['size']],['None survived','All survived'],default='Mixed');comp.to_csv(DER/'network_components.csv',index=False)
net={'nodes':G.number_of_nodes(),'edges':G.number_of_edges(),'ticket_edges':sum('ticket' in t for t in edge_types.values()),'cabin_edges':sum('cabin' in t for t in edge_types.values()),'components':len(components),'non_singletons':int((comp['size']>1).sum()),'largest':int(comp['size'].max()),'mixed_components':int(((comp['size']>1)&(comp.outcome=='Mixed')).sum()),'component_overlap_in_ticket_holdout':sum(bool(set(d.passenger_id.iloc[tr])&c) and bool(set(d.passenger_id.iloc[te])&c) for c in components)};dump('network_summary.json',net)
# More conservative validation grouping by connected components, same training cohort only.
component_id={n:i for i,c in enumerate(components) for n in c};cg=d.passenger_id.map(component_id).to_numpy(); csplit=list(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED+1).split(x.iloc[tr],y[tr],cg[tr]));r=cross_validate(base,x.iloc[tr],y[tr],cv=csplit,scoring='roc_auc',error_score='raise');net['component_group_cv_auc']=float(r['test_score'].mean());dump('network_summary.json',net)
# Fixed model: diagnostics on untouched holdout, thresholds are exploratory, never reselect.
assert json.loads((OUT/'ml_results.json').read_text())['selected_model']=='Logistic regression'
base.fit(x.iloc[tr],y[tr]);prob=base.predict_proba(x.iloc[te])[:,1]; yy=y[te]; pred=prob>=.5
m=json.loads((OUT/'ml_results.json').read_text());assert np.isclose(roc_auc_score(yy,prob),m['test_auc'])
thresholds=[]
for th in np.linspace(0,1,101):
 pp=prob>=th;tn,fp,fn,tp=confusion_matrix(yy,pp,labels=[0,1]).ravel();thresholds.append(dict(threshold=round(float(th),2),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),accuracy=float((tp+tn)/len(yy)),precision=float(tp/max(1,tp+fp)),recall=float(tp/max(1,tp+fn)),fpr=float(fp/max(1,fp+tn)),f1=float(2*tp/max(1,2*tp+fp+fn))))
pd.DataFrame(thresholds).to_csv(OUT/'thresholds.csv',index=False)
q=d.iloc[te][['pclass','sex','age_band']].copy();q['actual']=yy;q['pred']=pred;q['prob']=prob
fair=[]
for col in ['sex','pclass','age_band','class_sex']:
 if col=='class_sex':q[col]=q.pclass.astype(str)+' / '+q.sex
 for label,sub in q.groupby(col):
  tn,fp,fn,tp=confusion_matrix(sub.actual,sub.pred,labels=[0,1]).ravel();fair.append(dict(dimension=col,group=str(label),n=len(sub),positives=int(tp+fn),negatives=int(tn+fp),observed=float(sub.actual.mean()),mean_probability=float(sub.prob.mean()),accuracy=float((tp+tn)/len(sub)),tpr=float(tp/(tp+fn)) if tp+fn else None,fpr=float(fp/(fp+tn)) if fp+tn else None,brier=float(brier_score_loss(sub.actual,sub.prob))))
pd.DataFrame(fair).to_csv(OUT/'subgroup_errors.csv',index=False)
cal=q.assign(bin=pd.cut(q.prob,np.linspace(0,1,6),include_lowest=True)).groupby('bin',observed=False).agg(n=('actual','size'),observed=('actual','mean'),mean_probability=('prob','mean')).reset_index();cal.to_csv(OUT/'calibration.csv',index=False)
# Exact interventional linear SHAP in transformed log-odds space: beta*(x-E_train[x]).
prep=base.named_steps['preprocess']; ztr=prep.transform(x.iloc[tr]);zte=prep.transform(x.iloc[te]); coef=base.named_steps['model'].coef_[0]; mu=ztr.mean(axis=0); phi=(zte-mu)*coef; intercept=float(base.named_steps['model'].intercept_[0]+mu@coef);assert np.allclose(expit(intercept+phi.sum(axis=1)),prob)
names=prep.get_feature_names_out(); blocks=defaultdict(list)
for i,n in enumerate(names):
 label=n.split('__',1)[1]; b='Other'
 for block,prefixes in [('Sex and class',['class_sex','pclass','sex']),('Age',['age','missingindicator_age']),('Family',['sibsp','parch','family_band']),('Fare and ticket',['fare','ticket_size','missingindicator_fare']),('Embarkation',['embarked'])]:
  if any(label.startswith(p) for p in prefixes):b=block;break
 blocks[b].append(i)
vals={b:phi[:,ix].sum(axis=1) for b,ix in blocks.items()}; pd.DataFrame([{'block':b,'mean_abs_log_odds':float(np.abs(v).mean())} for b,v in vals.items()]).to_csv(OUT/'linear_shap.csv',index=False)
# Deterministically choose low, middle, high score examples; omit direct identifiers.
order=np.argsort(prob); examples=[]
for rank in [len(order)//10,len(order)//2,9*len(order)//10]:
 i=order[rank];examples.append({'label':f'Holdout score percentile {round(rank/len(order)*100)}','probability':float(prob[i]),'base_log_odds':intercept,'contributions':{b:float(v[i]) for b,v in vals.items()}})
dump('explanations.json',examples)
# Historical operational context: recorded boat tokens, not launch occupancy. Separate source capacity.
capacity={str(i):40 if i<=2 else 65 for i in range(1,17)}|{k:47 for k in 'ABCD'}
boat_rows=[]
for k,cap in capacity.items():
 mask=d.boat.fillna('').str.split().map(lambda s:k in s); one=d.boat.fillna('').str.strip().eq(k);boat_rows.append({'boat':k,'design_capacity_british_inquiry':cap,'passenger_records_mentioning':int(mask.sum()),'single_label_records':int(one.sum()),'multi_label_records':int((mask&~one).sum())})
pd.DataFrame(boat_rows).to_csv(OUT/'boat_records.csv',index=False)
dump('boat_coverage.json',{'records_with_label':int(d.boat.notna().sum()),'multi_label_records':int(d.boat.fillna('').str.split().map(len).gt(1).sum()),'survivors_without_boat':int(((d.survived==1)&d.boat.isna()).sum()),'design_capacity_total':sum(capacity.values())})
# Named historical locations only when explicitly recorded; no automatic nationality inference.
rates(d,['embarked','pclass']).to_csv(OUT/'port_class.csv',index=False)
dump('network_local.json',{'nodes':node_rows,'edges':[{'a':a,'b':b,'type':'+'.join(sorted(t))} for (a,b),t in edge_types.items()]})
# Extend SQL local database and BI inputs.
with sqlite3.connect(DER/'titanic_local.sqlite') as con:
 comp.to_sql('network_components',con,index=False,if_exists='replace');pd.DataFrame(node_rows).to_sql('network_members',con,index=False,if_exists='replace');pd.DataFrame(boat_rows).to_sql('boat_records',con,index=False,if_exists='replace')
print(json.dumps({'economics':summary,'network':net,'calibration_brier':m['test_brier']},indent=2))
# Independent historical context, not appended to original rows.
# R datasets::Titanic class totals, reproduced in Friendly's historical survey.
context=pd.DataFrame({'group':['1st','2nd','3rd','Crew'],'n':[325,285,706,885],'survived':[203,118,178,212]});context['rate']=context.survived/context.n;context.to_csv(OUT/'historical_context.csv',index=False)
# Make a compact network view for the largest connected components.
examples=[]
for i,c in enumerate(components[:30],1):
 sub=G.subgraph(c);pos=nx.spring_layout(sub,seed=SEED);lookup=d.set_index('passenger_id');examples.append({'component':i,'nodes':[{'id':int(n),'x':float(pos[n][0]),'y':float(pos[n][1]),'class':int(lookup.loc[n,'pclass']),'outcome':int(lookup.loc[n,'survived'])} for n in sorted(c)],'edges':[{'a':int(a),'b':int(b),'type':sub[a][b]['types']} for a,b in sub.edges]})
dump('network_examples_local.json',examples)
# Alternative group split across the complete graph, kept as a separate experiment.
atr,ate=next(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(x,y,cg));assert not set(cg[atr])&set(cg[ate]);p=clone(base).fit(x.iloc[atr],y[atr]);pr=p.predict_proba(x.iloc[ate])[:,1];net['component_holdout']={'train_n':len(atr),'test_n':len(ate),'component_overlap':0,'roc_auc':float(roc_auc_score(y[ate],pr)),'accuracy':float(accuracy_score(y[ate],pr>=.5))};dump('network_summary.json',net)
# Independent normalized tables for BI. Local only; no name or raw ticket field.
bi=ROOT/'powerbi/data';bi.mkdir(parents=True,exist_ok=True)
cols=['passenger_id','pclass','sex','age','sibsp','parch','fare','embarked','survived','ticket_group','ticket_size','family_size','family_band','age_band','cabin_recorded','age_missing'];d[cols].to_csv(bi/'FactPassenger.csv',index=False)
d.groupby('ticket_group').agg(listed_members=('passenger_id','size'),fare_min=('fare','min'),fare_max=('fare','max'),distinct_fares=('fare','nunique')).reset_index().to_csv(bi/'DimTicket.csv',index=False)
pd.DataFrame({'pclass':[1,2,3],'class_name':['First','Second','Third']}).to_csv(bi/'DimClass.csv',index=False)
for name in ['thresholds','subgroup_errors','calibration','model_comparison','boat_records','historical_context','economics_class','imputation_sensitivity','linear_shap']:
 (bi/(name+'.csv')).write_bytes((OUT/(name+'.csv')).read_bytes())
print('Component split:',net['component_holdout'])
