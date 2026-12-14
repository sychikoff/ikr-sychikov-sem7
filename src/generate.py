"""Калибровка очереди A1, контроль и независимый эксперимент."""
from sim import simulate, BASE, OPS, OUT, DATA, REF, FEATURES
from itertools import product
import csv, gzip, json, random, statistics

def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def calibration():
    a1=int(OPS[0]['reference_queue_s'])
    internal=[simulate(BASE,s,a1)[0]['a1_s']-a1 for s in range(10000,10500)]
    gate=round(a1-statistics.mean(internal))
    # Контрольные зерна не участвуют ни в оценке задержки, ни в обучении.
    control=[]
    waits=[0]*15
    visits=[0]*15
    for s in range(20000,20500):
        row,w,v=simulate(BASE,s,gate)
        control.append(dict(seed=s,**row))
        for j in range(15):
            visits[j]+=v[j]
            waits[j]+=w[j]
    write(OUT/'control.csv',control)
    checks=[]
    for j,op in enumerate(OPS):
        ref=int(op['reference_queue_s'])
        q=waits[j]/visits[j]
        checks.append(dict(id=op['id'],operation=op['name'],bs_wait_s=ref,python_wait_s=q,
                           delta_s=q-ref,bs_visits=int(op['visits']),python_visits=visits[j]/len(control)))
    write(OUT/'operations_check.csv',checks)
    reference=dict(closed_225h=63,completed=63,inspected=16,cost_rub=REF['cost_rub'],
                   work_s=REF['weighted_service_s'],queue_s=REF['weighted_queue_s'],
                   a1_s=a1,duration_h=REF['duration_s']/3600)
    rows=[]
    for k,val in reference.items():
        x=[r[k] for r in control]
        avg=statistics.mean(x)
        lo,hi=statistics.quantiles(x,n=40,method='inclusive')[::38]
        rows.append(dict(metric=k,reference=val,python_mean=avg,delta=avg-val,
                         delta_pct=100*(avg-val)/val,p025=lo,p975=hi))
    write(OUT/'calibration.csv',rows)
    (DATA/'gate.json').write_text(json.dumps(dict(gate_s=gate,reference_a1_s=a1,
        calibration_seeds=[10000,10499],check_seeds=[20000,20499]),indent=2))
    print('gate_s',gate,'control',rows[-1],flush=True)
    return gate

def experiment(gate):
    grid=list(product(sorted([63]+list(range(40,161,5))),[1,2],[1,2],[1,2],[10,20,BASE[-1],30,40,50]))
    random.Random(7351).shuffle(grid)
    rows=[]
    with gzip.open(DATA/'events.csv.gz','wt',encoding='ascii',newline='',compresslevel=1) as e, \
         gzip.open(DATA/'cases.csv.gz','wt',encoding='ascii',newline='',compresslevel=1) as c:
        events=csv.writer(e)
        cases=csv.writer(c)
        events.writerow('run,case,operation,entered_s,ready_s,start_s,end_s,worker'.split(','))
        cases.writerow('run,case,arrival_s,finish_s,inspected,work_s,queue_s,duration_s'.split(','))
        for scenario,p in enumerate(grid,1):
            split='train' if scenario<=874 else 'validation' if scenario<=1061 else 'test'
            for rep in range(4):
                run=len(rows)+1
                seed=100000+run
                result,_,_=simulate(p,seed,gate,run,events,cases)
                rows.append(dict(run=run,scenario=scenario,seed=seed,split=split,**dict(zip(FEATURES,p)),**result))
    write(DATA/'runs.csv',rows)
    print('runs',len(rows),flush=True)

if __name__=='__main__':
    experiment(calibration())
