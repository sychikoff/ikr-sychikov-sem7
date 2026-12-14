"""Сравнение ошибок с учётом повторов и графики для защиты."""
from sim import ROOT, OUT, DATA
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

net=json.loads((ROOT/'models/networks.json').read_text())
name=net['selected']
test=pd.read_csv(OUT/'test_predictions.csv')
test['diff_min']=60*((test[name]-test.duration_h).abs()-(test.boosting-test.duration_h).abs())
pairs=test.groupby('scenario').diff_min.mean()
sample=np.random.default_rng(17).choice(pairs.values,(10000,len(pairs))).mean(axis=1)
lo,hi=np.percentile(sample,[2.5,97.5])
(OUT/'comparison.json').write_text(json.dumps(dict(selected=name,MAE_minus_boosting_min=pairs.mean(),
        bootstrap_95_min=[lo,hi],replicates=10000,scenarios=len(pairs)),indent=2))
data=pd.read_csv(DATA/'runs.csv')
load=data.groupby(['jobs','drivers']).duration_h.mean().unstack()
load.to_csv(OUT/'staffing.csv')
plt.rcParams.update({'font.family':'Times New Roman','font.size':11,'axes.spines.top':False,
    'axes.spines.right':False,'axes.axisbelow':True,'axes.grid':True,'grid.color':'#d9d9d9','grid.linewidth':.55})
def axes():
    fig,ax=plt.subplots(figsize=(6.42,2.55),layout='constrained')
    return fig,ax
def save(fig,key):
    fig.savefig(OUT/(key+'.png'),dpi=300)
    plt.close(fig)

fig,ax=axes()
ax.plot(load.index,load[1],color='black',label='Один водитель',lw=1.5)
ax.plot(load.index,load[2],color='black',ls='--',label='Два водителя',lw=1.5)
ax.set(xlabel='Число заявок за 225 ч',ylabel='Среднее время, ч',xticks=range(40,161,20),yticks=range(12,29,4))
ax.legend(frameon=False)
save(fig,'load')
fig,ax=axes()
for n,c,marker,label in [(1,'#272727','o','Один водитель'),(2,'#777777','x','Два водителя')]:
    rows=test[test.drivers==n]
    ax.scatter(rows.duration_h,rows[name],s=10,c=c,marker=marker,alpha=.72,label=label,linewidths=.7)
limit=np.ceil(test.duration_h.max()/5)*5
ax.plot([11,limit],[11,limit],color='black',lw=1,ls='--',label='Точное совпадение')
ax.set(xlabel='Среднее время по имитации, ч',ylabel='Прогноз сети, ч',xlim=(11,limit),ylim=(11,limit))
ax.legend(frameon=False,loc='upper left',fontsize=10)
save(fig,'prediction')
hist=pd.read_csv(OUT/'learning.csv')
fig,axs=plt.subplots(1,2,figsize=(8,3),sharey=True,layout='constrained')
for ax,(key,sub) in zip(axs,hist.groupby('model')):
    ax.plot(sub.epoch,sub.train_MAE_h,color='black',label='Обучение')
    ax.plot(sub.epoch,sub.validation_MAE_h,color='black',ls='--',label='Валидация')
    ep=net['networks'][key]['best_epoch']
    ax.axvline(ep,color='#777777',ls=':',label=f'Выбор эпохи {ep}')
    ax.set(xlabel='Эпоха',title=key.replace('_',' '))
    ax.legend(frameon=False,fontsize=9)
axs[0].set_ylabel('MAE, ч')
save(fig,'learning')
