#!/usr/bin/env python3
import csv, statistics as st
r = list(csv.DictReader(open('raw/idle_1hz_60s.csv')))
pk = [(int(b['rapl_pkg_uj']) - int(a['rapl_pkg_uj'])) / 1e6 / (float(b['t_epoch']) - float(a['t_epoch'])) for a, b in zip(r, r[1:])]
roll = lambda v, n: [st.mean(v[i:i + n]) for i in range(len(v) - n + 1)]
print('IDLE pkg W (60 s), rolling-window spread')
for n in (1, 2, 3, 5, 10, 15):
    w = roll(pk, n); print(f' window {n:>2}s: mean {st.mean(w):.2f} sd {st.pstdev(w):.3f} range {max(w)-min(w):.3f}')
for k in ('nfp_p1_uW', 'nfp_p2_uW', 'nfp_p3_uW', 'nfp_temp_mC'):
    v = [int(x[k]) / 1e6 if 'uW' in k else int(x[k]) / 1e3 for x in r]
    print(k, ' '.join(f'{n}s sd {st.pstdev(roll(v, n)):.4f}' for n in (1, 5, 10, 15)))
b = [float(x['cpu_busy_pct']) for x in r][1:]
print(f'corr(pkg_W,busy_pct)={st.correlation(pk, b):.3f}')
sp = [i for i, x in enumerate(pk) if x > 14]
print('idle spikes >14 W at s:', sp, 'gaps', [j - i for i, j in zip(sp, sp[1:])])
d = list(csv.DictReader(open('load1_derived.csv')))
l = [float(x['pkg_W']) for x in d if x['phase'] == 'load'][2:]
for n in (1, 5, 10): print(f'LOAD pkg window {n}s sd {st.pstdev(roll(l, n)):.3f}')
