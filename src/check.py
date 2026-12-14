"""Проверяет журналы по каждой заявке, все прогнозы и границы выборок."""
from sim import DATA, FEATURES, OUT, ROOT, OPS, ROLE, SERVICE, HORIZON, simulate, BASE
import gzip, json, csv
import numpy as np
import pandas as pd
import joblib

def verify():
    d=pd.read_csv(DATA/'runs.csv')
    assert d.seed.is_unique and d.run.is_unique and not d.isna().any().any()
    assert d.groupby(FEATURES).size().eq(4).all() and d.groupby(FEATURES).split.nunique().eq(1).all()
    assert d.groupby('split').size().to_dict()==dict(train=3496,validation=748,test=748)
    assert d.seed.min()>20499
    gate=json.loads((DATA/'gate.json').read_text())['gate_s']
    for prob in [0,100]:
        res,w,v=simulate((*BASE[:4],prob),151,gate)
        assert v[6]==63*prob//100 and v[:6]+v[7:]==[63]*14
        assert abs(3600*res['duration_h']-res['work_s']-res['queue_s'])<1e-6
    with gzip.open(DATA/'events.csv.gz','rt') as e,gzip.open(DATA/'cases.csv.gz','rt') as c:
        next(e)
        next(c)
        count=0
        for r in d.itertuples():
            last={}
            free={}
            elapsed=finished=checks=0
            capacity=[r.dispatchers,r.storekeepers,1,r.drivers]
            for _ in range(14*r.jobs+r.inspected):
                run,i,j,t,ready,start,end,k=map(int,next(e).split(','))
                assert r.run==run and t<=ready<=start<=end and end-start==SERVICE[j-1]
                role=ROLE[j-1]
                if k:
                    assert 1<=k<=capacity[role] and free.get((role,k),0)<=start
                    free[role,k]=end
                else:
                    assert j==8
                if j==1:
                    assert i not in last and 0<=t<205*3600
                    last[i]=(0,t,t,0,0)
                prev,arr,at,ins,work=last[i]
                assert t==at and (prev+1==j or (prev,j)==(6,8))
                last[i]=(j,arr,end,ins+(j==7),work+end-start)
                count+=1
            assert len(last)==r.jobs
            for _ in range(r.jobs):
                run,i,arr,end,ins,work,q,dur=map(int,next(c).split(','))
                assert run==r.run and last.pop(i)==(15,arr,end,ins,work)
                assert work+q==dur==end-arr
                elapsed+=dur
                checks+=ins
                finished+=end<=HORIZON
            assert finished==r.closed_225h and checks==r.inspected and not last
            assert abs(elapsed/r.jobs/3600-r.duration_h)<1e-10
        assert not e.readline() and not c.readline()
    saved=joblib.load(ROOT/'models/models.joblib')
    for part in ['validation','test']:
        actual=d[d.split==part]
        expected=pd.read_csv(OUT/(part+'_predictions.csv'))
        assert np.array_equal(actual.run,expected.run)
        x=saved['sx'].transform(actual[FEATURES].values)
        for name,model in saved['models'].items():
            pred=model.predict(x)
            if name.startswith('MLP'):
                pred=saved['sy'].inverse_transform(pred[:,None]).ravel()
            assert np.allclose(pred,expected[name],atol=1e-10,rtol=0)
            err=pred-actual.duration_h.values
            scores=[np.abs(err).mean(),np.sqrt((err**2).mean()),1-np.mean(err**2)/np.var(actual.duration_h)]
            ref=pd.read_csv(OUT/'metrics.csv').query('split==@part and model==@name')
            assert np.allclose(scores,ref[['MAE_h','RMSE_h','R2']].values[0])
    print('OK:',len(d),'runs,',d.jobs.sum(),'cases,',count,'operations, 6 models')
if __name__=='__main__':
    verify()
