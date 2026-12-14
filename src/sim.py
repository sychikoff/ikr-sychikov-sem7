"""Дискретно-событийная имитация. Внутренняя единица времени - секунда."""
from pathlib import Path
from heapq import heappush, heappop, heapreplace, heapify
import random, csv, json

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
OUT=ROOT/'results'
REF=json.loads((DATA/'reference.json').read_text(encoding='utf8'))
with (DATA/'operations.csv').open(encoding='utf-8-sig') as f:
    OPS=list(csv.DictReader(f))
SERVICE=[int(o['service_s']) for o in OPS]
ROLE=[int(o['role_id']) for o in OPS]
COST=[s*int(o['rub_per_h'])/3600 for s,o in zip(SERVICE,OPS)]
HORIZON=REF['hours']*3600
FEATURES=['jobs','dispatchers','storekeepers','drivers','inspection_pct']
BASE=(63,1,1,1,100*16/63)

def simulate(params,seed,gate,run=0,events=None,cases=None):
    jobs,dispatchers,storekeepers,drivers,pct=params
    rng=random.Random(seed)
    pools=[[(0,k+1) for k in range(n)] for n in (dispatchers,storekeepers,1,drivers)]
    # Оставляем 20 часов до конца периода для обработки последних заявок.
    arrivals=sorted(rng.randrange(HORIZON-20*3600) for _ in range(jobs))
    inspected=[rng.random()<pct/100 for _ in arrivals]
    release=[round(rng.triangular(0.7*gate,1.3*gate,gate)) for _ in arrivals]
    pending=[(t+release[i],i,0) for i,t in enumerate(arrivals)]
    heapify(pending)
    waits=[0]*15
    visits=[0]*15
    duration=[0]*jobs
    work=[0]*jobs
    closed=0
    while pending:
        ready,i,j=heappop(pending)
        pool=pools[ROLE[j]]
        free,worker=pool[0]
        # Нулевая операция A8 только фиксирует статус, ресурс не блокирует.
        start=max(free,ready) if SERVICE[j] else ready
        end=start+SERVICE[j]
        if SERVICE[j]:
            heapreplace(pool,(end,worker))
        entered=ready if j else arrivals[i]
        waits[j]+=start-entered
        visits[j]+=1
        work[i]+=SERVICE[j]
        if events:
            events.writerow((run,i+1,j+1,entered,ready,start,end,worker if SERVICE[j] else 0))
        if j==14:
            duration[i]=end-arrivals[i]
            closed+=int(end<=HORIZON)
            if cases:
                cases.writerow((run,i+1,arrivals[i],end,int(inspected[i]),work[i],duration[i]-work[i],duration[i]))
        else:
            nxt=7 if j==5 and not inspected[i] else j+1
            heappush(pending,(end,i,nxt))
    assert sum(duration)==sum(work)+sum(waits) and visits[14]==jobs
    return dict(closed_225h=closed,completed=visits[14],inspected=visits[6],
                cost_rub=sum(c*v for c,v in zip(COST,visits))/jobs,
                work_s=sum(work)/jobs,queue_s=sum(waits)/jobs,a1_s=waits[0]/jobs,
                duration_h=sum(duration)/jobs/3600),waits,visits
