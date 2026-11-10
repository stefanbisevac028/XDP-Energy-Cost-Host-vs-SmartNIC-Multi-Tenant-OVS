#!/usr/bin/env python3
import csv, sys, statistics as st
def load(p):
    r = list(csv.DictReader(open(p)))
    return r
def steps(v):
    d = sorted({abs(b - a) for a, b in zip(v, v[1:]) if b != a})
    return d[0] if d else 0
for p in sys.argv[1:]:
    r = load(p); print('==', p, 'n', len(r), 'span %.2f' % float(r[-1]['t_s']))
    t = [float(x['t_s']) for x in r]
    if len(t) > 1:
        dt = [b - a for a, b in zip(t, t[1:])]; print('dt mean %.4f max %.4f' % (st.mean(dt), max(dt)))
    print('%-14s %8s %8s %12s %12s %10s %8s %8s %8s' % ('src', 'distinct', 'changes', 'min', 'max', 'stdev', 'step', 'lat_med', 'lat_max'))
    for k in r[0]:
        if k.startswith('lat_') or k in ('t_epoch', 't_s'): continue
        v = [float(x[k]) for x in r]
        ch = sum(1 for a, b in zip(v, v[1:]) if a != b)
        lk = 'lat_' + k
        l = [float(x[lk]) for x in r] if lk in r[0] else [0]
        print('%-14s %8d %8d %12.0f %12.0f %10.1f %8.0f %8.2f %8.2f' % (k, len(set(v)), ch, min(v), max(v), st.pstdev(v), steps(v), st.median(l), max(l)))
