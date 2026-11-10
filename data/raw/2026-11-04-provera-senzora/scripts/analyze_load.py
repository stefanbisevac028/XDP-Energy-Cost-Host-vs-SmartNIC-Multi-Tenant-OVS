#!/usr/bin/env python3
import csv, statistics as st, re
LSB = 1e6 / 65536   # uJ, ESU=16
WRAP_PC = 65532610987
def wrapd(a, b, m): 
    d = b - a
    return d + m if d < 0 else d
def load(p, ev):
    r = list(csv.DictReader(open(p)))
    e = {x['event']: float(x['t_epoch']) for x in csv.DictReader(open(ev))}
    out = []
    for a, b in zip(r, r[1:]):
        dt = float(b['t_epoch']) - float(a['t_epoch'])
        o = {'t_epoch': float(b['t_epoch']), 't_s': float(b['t_s']), 'dt': dt}
        o['pkg_W'] = wrapd(int(a['rapl_pkg_uj']), int(b['rapl_pkg_uj']), WRAP_PC) / 1e6 / dt
        o['pc_core_W'] = wrapd(int(a['rapl_core_uj']), int(b['rapl_core_uj']), WRAP_PC) / 1e6 / dt
        cores = [wrapd(int(a[f'msr_core{c}_raw']), int(b[f'msr_core{c}_raw']), 2**32) * LSB / 1e6 / dt for c in range(8)]
        for c in range(8): o[f'core{c}_W'] = cores[c]
        o['cores_sum_W'] = sum(cores)
        o['nfp_temp_C'] = int(b['nfp_temp_mC']) / 1e3
        o['nfp_p1_W'] = int(b['nfp_p1_uW']) / 1e6
        o['nfp_p2_W'] = int(b['nfp_p2_uW']) / 1e6
        o['nfp_p3_W'] = int(b['nfp_p3_uW']) / 1e6
        o['tdie_C'] = int(b['tdie_mC']) / 1e3
        o['gw3_C'] = int(b['gw3_mC']) / 1e3
        for i in (1, 2, 4, 5, 6): o[f'gw{i}_C'] = int(b[f'gw{i}_mC']) / 1e3
        o['gpu_C'] = int(b['gpu_temp_mC']) / 1e3
        o['cpu_busy_pct'] = float(b['cpu_busy_pct'])
        o['nic_rx_bytes_delta'] = int(b['nic_rx_bytes']) - int(a['nic_rx_bytes'])
        o['nic_tx_bytes_delta'] = int(b['nic_tx_bytes']) - int(a['nic_tx_bytes'])
        out.append(o)
    return out, e
def save(rows, p):
    with open(p, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader()
        for r in rows: w.writerow({k: (f'{v:.4f}' if isinstance(v, float) else v) for k, v in r.items()})
KEYS = ['pkg_W', 'pc_core_W', 'cores_sum_W', 'nfp_p1_W', 'nfp_p2_W', 'nfp_p3_W', 'nfp_temp_C', 'tdie_C', 'gw3_C', 'gw1_C', 'gw2_C', 'gw4_C', 'gw5_C', 'gw6_C', 'gpu_C', 'cpu_busy_pct']
def seg(rows, a, b): return [r for r in rows if a <= r['t_epoch'] < b]
def stats(rows, keys=KEYS):
    return {k: (st.mean(r[k] for r in rows), st.pstdev([r[k] for r in rows])) for k in keys}
rows, e = load('raw/load1_1hz.csv', 'raw/load1_events.csv')
for r in rows:
    r['phase'] = 'idle' if r['t_epoch'] < e['load_start'] else ('load' if r['t_epoch'] < e['load_end'] else 'cooldown')
save(rows, 'load1_derived.csv')
idle = seg(rows, e['start'] + 1, e['load_start'])
loads = seg(rows, e['load_start'] + 2, e['load_end'])
last = seg(rows, e['load_end'] - 20, e['load_end'])
cool = seg(rows, e['load_end'] + 2, e['end'])
c_end = seg(rows, e['end'] - 20, e['end'])
print('TEST1 n idle/load/cool', len(idle), len(loads), len(cool))
print('%-13s %9s %7s %9s %7s %9s %9s %9s %7s' % ('src', 'idle', 'sd', 'load', 'sd', 'last20', 'cool_end', 'delta', 'SNR'))
si, sl, s20, sc = stats(idle), stats(loads), stats(last), stats(c_end)
for k in KEYS:
    d = sl[k][0] - si[k][0]; n = si[k][1]
    print('%-13s %9.3f %7.3f %9.3f %7.3f %9.3f %9.3f %+9.3f %7s' % (k, si[k][0], si[k][1], sl[k][0], sl[k][1], s20[k][0], sc[k][0], d, ('%.1f' % (abs(d) / n)) if n else 'inf'))
print('perf in load check: see raw/load1_perf_in_load.txt; RAPL in same 30s window mean:', round(st.mean(r['pkg_W'] for r in seg(rows, e['load_start'] + 15, e['load_start'] + 45)), 2))
print('p1 - (p2+p3) over all W: mean %.4f sd %.4f' % (st.mean(r['nfp_p1_W'] - r['nfp_p2_W'] - r['nfp_p3_W'] for r in rows), st.pstdev([r['nfp_p1_W'] - r['nfp_p2_W'] - r['nfp_p3_W'] for r in rows])))
print('nic rx/tx delta total', sum(r['nic_rx_bytes_delta'] for r in rows), sum(r['nic_tx_bytes_delta'] for r in rows))
def tseries(k, a=-5, b=None):
    s = [r for r in rows]
    return [(round(r['t_epoch'] - e['load_start'], 0), round(r[k], 3)) for r in s]
for k, fmt in [('nfp_temp_C', '%.1f'), ('tdie_C', '%.1f'), ('pkg_W', '%.1f'), ('nfp_p1_W', '%.3f')]:
    print(k, ':', ' '.join(fmt % r[k] for r in rows))
# rise: 63% / 90% of (last20-idle) for tdie, nfp_temp, pkg
def rise(k, frac):
    t = si[k][0] + frac * (s20[k][0] - si[k][0])
    for r in seg(rows, e['load_start'], e['load_end']):
        if (r[k] - t) * (s20[k][0] - si[k][0]) >= 0: return round(r['t_epoch'] - e['load_start'], 1)
def fall(k, frac):
    t = s20[k][0] - frac * (s20[k][0] - sc[k][0])
    for r in seg(rows, e['load_end'], e['end']):
        if (t - r[k]) * (s20[k][0] - sc[k][0]) >= 0: return round(r['t_epoch'] - e['load_end'], 1)
for k in ['pkg_W', 'tdie_C', 'gw3_C', 'nfp_temp_C', 'nfp_p1_W']:
    print(k, 'rise t63', rise(k, .63), 't90', rise(k, .9), '| fall t63', fall(k, .63), 't90', fall(k, .9))
# mpstat cross-check
m = [l.split() for l in open('raw/load1_mpstat.txt') if re.match(r'^\d\d:\d\d:\d\d.*\ball\b', l) and not l.startswith('Average')]
busy = [100 - float(x[-1]) for x in m]
print('mpstat: n', len(busy), 'first30 mean %.2f load(35-85) mean %.2f last40 mean %.2f' % (st.mean(busy[2:29]), st.mean(busy[35:85]), st.mean(busy[-40:])))
print('per-core W in load:', {c: round(st.mean(r[f'core{c}_W'] for r in loads), 2) for c in range(8)})
print('pc_core vs core0 W, abs diff mean in load: %.4f' % st.mean(abs(r['pc_core_W'] - r['core0_W']) for r in rows))
print('energy check pkg-cores idle %.2f load %.2f' % (si['pkg_W'][0] - si['cores_sum_W'][0], sl['pkg_W'][0] - sl['cores_sum_W'][0]))
# TEST 2
rows2, e2 = load('raw/load2_pinned_1hz.csv', 'raw/load2_events.csv')
save(rows2, 'load2_pinned_derived.csv')
print('\nTEST2 pinned')
phases = [('idle0', e2['start'] + 1, e2['pin_core0_start']), ('core0', e2['pin_core0_start'] + 2, e2['pin_core0_end']), ('idle1', e2['pin_core0_end'] + 2, e2['pin_core4_start']), ('core4', e2['pin_core4_start'] + 2, e2['pin_core4_end']), ('idle2', e2['pin_core4_end'] + 2, e2['end'])]
print('%-6s %7s %8s %8s %8s %8s %8s %6s %7s %7s' % ('phase', 'pkgW', 'pc_coreW', 'core0W', 'core4W', 'sumW', 'busy%', 'tdie', 'nfpC', 'nfpP1'))
for n, a, b in phases:
    s = seg(rows2, a, b)
    if not s: continue
    f = lambda k: st.mean(r[k] for r in s)
    print('%-6s %7.2f %8.3f %8.3f %8.3f %8.2f %8.2f %6.1f %7.2f %7.3f' % (n, f('pkg_W'), f('pc_core_W'), f('core0_W'), f('core4_W'), f('cores_sum_W'), f('cpu_busy_pct'), f('tdie_C'), f('nfp_temp_C'), f('nfp_p1_W')))
# powercap core vs msr core0 raw identity (kernel truncates unit 15.2587.. -> 15.258)
r = list(csv.DictReader(open('raw/load1_1hz.csv')))
for x in (r[0], r[-1]):
    print('core: powercap', int(x['rapl_core_uj']), 'msr_core0*15.258', int(int(x['msr_core0_raw']) * 15.258), 'diff_uJ', int(x['rapl_core_uj']) - int(int(x['msr_core0_raw']) * 15.258))
    print('pkg : powercap', int(x['rapl_pkg_uj']), 'msr_pkg *15.258', int(int(x['msr_pkg_raw']) * 15.258), 'wrapdiff_uJ', (int(x['rapl_pkg_uj']) - int(int(x['msr_pkg_raw']) * 15.258)))
