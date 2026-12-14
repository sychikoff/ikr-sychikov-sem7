"""Одна строка - один прогон. Выбор сети по MAE на отложенных сценариях."""
from copy import deepcopy
import json
import numpy as np
import pandas as pd
import joblib
from threadpoolctl import threadpool_limits
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.dummy import DummyRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sim import DATA, OUT, ROOT, FEATURES, BASE

MODELS=ROOT/'models'
def score(y,p):
    return dict(MAE_h=mean_absolute_error(y,p),RMSE_h=root_mean_squared_error(y,p),R2=r2_score(y,p))

def train():
    d=pd.read_csv(DATA/'runs.csv')
    assert d.seed.is_unique and d.groupby(FEATURES).split.nunique().max()==1
    a,b,c=[d[d.split==s] for s in ('train','validation','test')]
    sx=StandardScaler().fit(a[FEATURES].values)
    sy=StandardScaler().fit(a[['duration_h']].values)
    x,valid=[sx.transform(part[FEATURES].values) for part in (a,b)]
    y=a.duration_h.values
    ys=sy.transform(y[:,None]).ravel()
    def restore(values):
        return sy.inverse_transform(values.reshape(-1,1)).ravel()
    models={}
    history=[]
    epochs={}
    nets={}
    for name,layers in [('MLP_32',(32,)),('MLP_64_32',(64,32))]:
        model=MLPRegressor(hidden_layer_sizes=layers,activation='relu',solver='adam',
                    learning_rate_init=0.003,batch_size=128,random_state=151,
                    tol=0,n_iter_no_change=501)
        best=np.inf
        for epoch in range(1,401):
            model.partial_fit(x,ys)
            loss=mean_absolute_error(b.duration_h,restore(model.predict(valid)))
            history.append(dict(model=name,epoch=epoch,train_MAE_h=mean_absolute_error(y,restore(model.predict(x))),
                                validation_MAE_h=loss))
            if loss<best:
                best=loss
                epochs[name]=epoch
                models[name]=deepcopy(model)
            if epoch-epochs[name]>=50:
                break
        net=models[name]
        nets[name]=dict(weights=[m.tolist() for m in net.coefs_],bias=[v.tolist() for v in net.intercepts_],
                        best_epoch=epochs[name],validation_MAE_h=best)
    selected=min(nets,key=lambda k:nets[k]['validation_MAE_h'])
    benchmarks=dict(median=DummyRegressor(strategy='median'),linear=LinearRegression(),
                    tree=DecisionTreeRegressor(min_samples_leaf=12,random_state=151),
                    boosting=GradientBoostingRegressor(n_estimators=200,max_depth=3,
                        learning_rate=.05,min_samples_leaf=8,random_state=151))
    for name,m in benchmarks.items():
        models[name]=m.fit(x,y)
    bundle=dict(features=FEATURES,selected=selected,networks=nets,mean=sx.mean_.tolist(),
                scale=sx.scale_.tolist(),y_mean=sy.mean_[0],y_scale=sy.scale_[0],base=list(BASE))
    (MODELS/'networks.json').write_text(json.dumps(bundle,separators=(',',':')),encoding='utf8')
    joblib.dump(dict(models=models,features=FEATURES,selected=selected,sx=sx,sy=sy),MODELS/'models.joblib',compress=3)
    pd.DataFrame(history).to_csv(OUT/'learning.csv',index=False)
    print('selected',selected,epochs,'base',restore(models[selected].predict(sx.transform([BASE]))))
    rows=[]
    for split,part in [('validation',b),('test',c)]:
        pred=part[['run','scenario',*FEATURES,'duration_h']].copy()
        X=sx.transform(part[FEATURES].values)
        for name,m in models.items():
            p=m.predict(X)
            pred[name]=restore(p) if name in nets else p
            rows.append(dict(split=split,model=name,**score(part.duration_h,pred[name])))
        pred.to_csv(OUT/(split+'_predictions.csv'),index=False)
    result=pd.DataFrame(rows)
    result.to_csv(OUT/'metrics.csv',index=False)
    print(result.to_string(index=False))
    rows=[]
    for (drivers,load),sub in pred.groupby(['drivers',pd.cut(pred.jobs,[0,80,120,160])],observed=True):
        rows.append(dict(drivers=drivers,load=str(load),n=len(sub),**score(sub.duration_h,sub[selected])))
    pd.DataFrame(rows).to_csv(OUT/'by_load.csv',index=False)

if __name__=='__main__':
    with threadpool_limits(limits=1):
        train()
