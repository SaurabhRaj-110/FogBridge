"""Reproducible, synthetic outturns. No measurements from train passengers."""
import random
import sys
from statistics import mean
sys.path.insert(0, 'app')
from engine import initial, plan, worlds, evaluate

def run():
    rng = random.Random(20261219)
    results = {k:[] for k in ('Leave now','Wait 15 (capped)','Wait to cutoff','FogBridge')}
    for _ in range(1000):
        s = initial()
        s.update(capacity=rng.randint(14,32), limit=rng.randint(12,35),
                 counts=[12,rng.randint(1,10),rng.randint(1,10)],
                 ready=[0,rng.randint(3,22),rng.randint(8,37)],
                 stale=[False,rng.random()<.2,rng.random()<.2])
        best=plan(s)['best']['d']
        cases, weights = zip(*worlds(s))
        actual = rng.choices(cases, weights)[0]
        for key,d in zip(results,[0,min(15,s['limit']),s['limit'],best]):
            b,w,c = evaluate(s,actual,d)
            assert 0 <= d <= s['limit'] and b <= s['capacity']
            results[key].append((d,b,w,c))
    print('| Policy | Departure offset (min) | Aboard | Wait (rider-min) | Cost |')
    print('|---|---:|---:|---:|---:|')
    for k,rows in results.items():
        print('| '+k+' | '+' | '.join(f'{mean(col):.2f}' for col in zip(*rows))+' |')
    print()
    print('Scenarios where FogBridge cost exceeded capped 15-minute cost:',
          sum(a[-1]>b[-1] for a,b in zip(results['FogBridge'],results['Wait 15 (capped)'])))
if __name__=='__main__':
    run()
