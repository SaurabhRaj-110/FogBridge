"""Finite scenario model. All times are minutes after 22:00 IST."""
from itertools import product

# Relative to a group's entered ready time, a stale update carries a larger right tail.
FRESH = ((-2, .15), (0, .5), (2, .25), (5, .1))
STALE = ((0, .15), (5, .25), (12, .35), (22, .25))
MISS_COST = 40  # minutes of equivalent inconvenience per missed seat
GROUPS = ('At Gate 2', 'Lucknow Express', 'Delhi Express')


def initial():
    return dict(ready=[0, 9, 15], counts=[12, 4, 8], stale=[False]*3,
                capacity=24, limit=20, approved=None, seated=[], history=[])


def worlds(s):
    a, b = [STALE if s['stale'][i] else FRESH for i in (1, 2)]
    for (x, px), (y, py) in product(a, b):
        yield [0, max(0, s['ready'][1]+x), max(0, s['ready'][2]+y)], px*py


def evaluate(s, ready, d):
    seats = s['capacity']
    wait = 0
    for i in sorted(range(3), key=ready.__getitem__):
        if ready[i] <= d:
            n = min(seats, s['counts'][i])
            wait += n*(d-ready[i])
            seats -= n
    boarded = s['capacity'] - seats
    missed = sum(s['counts']) - boarded
    return boarded, wait, wait + missed*MISS_COST


def plan(s):
    cases = list(worlds(s))
    rows = []
    for d in range(s['limit']+1):
        samples = [(evaluate(s, times, d), p) for times, p in cases]
        boarded, wait, loss = [sum(v[j]*p for v, p in samples) for j in range(3)]
        rows.append(dict(d=d, boarded=round(boarded, 2), wait=round(wait, 2),
                         loss=round(loss, 3)))
    best = min(rows, key=lambda r: (r['loss'], r['d']))
    chance = [round(100*sum(p for times,p in cases if times[i] <= best['d']))
              for i in range(3)]
    return dict(best=best, chance=chance, curve=rows, penalty=MISS_COST)


def change(s, a):
    kind = a.get('action')
    if kind == 'reset':
        return initial()
    if kind == 'claim':
        seat = a.get('seat')
        if s['approved'] is None or type(seat) is not int or not 0 <= seat < sum(s['counts']):
            raise ValueError('Select a rider after approval.')
        if seat in s['seated']:
            raise ValueError('Already checked in.')
        if len(s['seated']) >= s['capacity']:
            raise ValueError('Shuttle full. Ask the campus desk for a transfer.')
        s['seated'].append(seat)
        event = f'Rider {seat+1:02} checked in'
    elif kind == 'approve':
        if s['approved'] is not None:
            raise ValueError('Already approved.')
        s['approved'] = plan(s)['best']['d']
        event = f"Departure approved for 22:{s['approved']:02}"
    elif kind == 'edit':
        if s['seated']:
            raise ValueError('Boarding has started. Reset to start another replay.')
        def number(k, lo, hi):
            v = a.get(k)
            if type(v) is not int or not lo <= v <= hi:
                raise ValueError(f'{k} must be an integer from {lo} to {hi}.')
            return v
        s['capacity'] = number('capacity', 1, 40)
        s['limit'] = number('limit', 0, 45)
        for i in (1, 2):
            s['ready'][i] = number(f'ready{i}', 0, 59)
            s['counts'][i] = number(f'count{i}', 1, 30)
            s['stale'][i] = a.get(f'stale{i}') is True
        s['approved'] = None
        event = 'Inputs changed · plan recomputed'
    else:
        raise ValueError('Unknown action.')
    s['history'] = ([event] + s['history'])[:5]
    return s
