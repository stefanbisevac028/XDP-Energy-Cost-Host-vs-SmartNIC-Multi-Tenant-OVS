#!/usr/bin/env python3
import csv, json, statistics as st, sys, re
LSB = 1 / 65536  # J
WRAP = 65532610987
def load(run):
    fast = list(csv.DictReader(open(f'{run}/fast_1hz.csv')))
    nfp = [r for r in csv.DictReader(open(f'{run}/nfp_1hz.csv'))]
    ev = list(csv.DictReader(open(f'{run}/events.csv')))
    tr = {}
    for l in open(f'{run}/trex_results.jsonl'):
        j = json.loads(l); tr.setdefault(j['step'], []).append(j['r'])
    F = []
    for a, b in zip(fast, fast[1:]):
        dt = float(b['t_epoch']) - float(a['t_epoch'])
        tot = sum(int(b[k]) - int(a[k]) for k in ['j_user', 'j_nice', 'j_sys', 'j_idle', 'j_iowait', 'j_irq', 'j_softirq', 'j_steal']) or 1
        d = lambda k: int(b[k]) - int(a[k])
        dp = (int(b['rapl_pkg_uj']) - int(a['rapl_pkg_uj']))
        if dp < 0: dp += WRAP
        cs = 0
        for c in range(8):
            x = int(b[f'msr_core{c}_raw']) - int(a[f'msr_core{c}_raw'])
            cs += (x + 2**32 if x < 0 else x) * LSB
        F.append({'t': float(b['t_epoch']), 'pkg_W': dp / 1e6 / dt, 'cores_W': cs / dt, 'tdie': int(b['tdie_mC']) / 1e3,
                  'si_pct': 100 * d('j_softirq') / tot, 'busy_pct': 100 * (1 - (d('j_idle') + d('j_iowait')) / tot),
                  'si_max': max(int(b[f'si_cpu{i}']) - int(a[f'si_cpu{i}']) for i in range(16)) / dt,
                  'rx_pps': d('rx_packets') / dt, 'rx_Mbps': d('rx_bytes') * 8 / dt / 1e6, 'rx_drop': d('rx_dropped'), 'rx_err': d('rx_errors'), 'rx_miss': d('rx_missed_errors'), 'tx_pps': d('tx_packets') / dt})
    N = []; miss = 0
    for r in nfp:
        if not r['nfp_p1_uW'] or not r['nfp_temp_mC']: miss += 1; continue
        N.append({'t': float(r['t_start']), 'p1': int(r['nfp_p1_uW']) / 1e6, 'p2': int(r['nfp_p2_uW'] or 0) / 1e6, 'p3': int(r['nfp_p3_uW'] or 0) / 1e6, 'temp': int(r['nfp_temp_mC']) / 1e3})
    return F, N, ev, tr, miss
def win(R, a, b): return [r for r in R if a <= r['t'] < b]
def m(R, k): return st.mean(r[k] for r in R) if R else float('nan')
def sd(R, k): return st.pstdev([r[k] for r in R]) if len(R) > 1 else float('nan')
for run in sys.argv[1:]:
    F, N, ev, tr, miss = load(run)
    print(f'\n===== {run}: fast {len(F)}, nfp {len(N)}, nfp missed {miss}, nfp last t-offset {N[-1]["t"]-F[0]["t"]:.0f}s of {F[-1]["t"]-F[0]["t"]:.0f}s')
    t0 = F[0]['t']; first = float(ev[0]['t_epoch'])
    bF, bN = win(F, t0 + 20, first - 2), win(N, t0 + 20, first - 2)
    print(f'BASE ({len(bN)}s) p1 {m(bN,"p1"):.3f} sd {sd(bN,"p1"):.3f} | p2 {m(bN,"p2"):.3f} p3 {m(bN,"p3"):.3f} | T {m(bN,"temp"):.2f} sd {sd(bN,"temp"):.2f} | pkg {m(bF,"pkg_W"):.2f} cores {m(bF,"cores_W"):.2f} tdie {m(bF,"tdie"):.1f} busy {m(bF,"busy_pct"):.2f} si {m(bF,"si_pct"):.2f}')
    steps = {}
    for e in ev:
        steps.setdefault(e['step'], {})[e['event']] = float(e['t_epoch']); steps[e['step']]['meta'] = e
    hdr = '%-15s %6s %5s %6s %8s %8s %7s %6s %7s %7s %7s %7s %6s %6s %6s %6s %6s %6s' % ('step', 'offer', 'frame', 'dur', 'txMbps', 'rxMbps', 'rxkpps', 'n_nfp', 'P1', 'dP1', 'dP2', 'dP3', 'Tend', 'dT', 'pkgW', 'dPkg', 'si%', 'busy%')
    print(hdr)
    rows = []
    for s, v in steps.items():
        if 'end' not in v: end = None; continue
        a, b = v['start'], v['end']
        Fw, Nw = win(F, a + 8, b - 2), win(N, a + 8, b - 2)
        Fall = win(F, a + 3, b - 1)
        Nl = win(N, b - 20, b - 1)
        pre = win(N, a - 12, a - 1)
        trr = tr.get(s, [])
        tx = sum(r['avg_tx_mbps_obytes'] for r in trr); pps = sum(r['avg_tx_pps'] for r in trr)
        d = {k: m(Nw, k) - m(bN, k) for k in ('p1', 'p2', 'p3')}
        print('%-15s %6s %5s %6.1f %8.0f %8.0f %7.0f %6d %7.3f %+7.3f %+7.3f %+7.3f %6.2f %+6.2f %6.1f %+6.1f %6.2f %6.2f' % (s, v['meta']['mbps'], v['meta']['frame'], b - a, tx, m(Fw, 'rx_Mbps'), m(Fw, 'rx_pps') / 1e3, len(Nw), m(Nw, 'p1'), d['p1'], d['p2'], d['p3'], m(Nl, 'temp'), m(Nl, 'temp') - m(bN, 'temp'), m(Fw, 'pkg_W'), m(Fw, 'pkg_W') - m(bF, 'pkg_W'), m(Fw, 'si_pct'), m(Fw, 'busy_pct')))
        print('    drops rx_drop=%d err=%d miss=%d | oerr=%s | tdie %.1f | cores %.1f W | si_max %.0f%% | tx_pps %.0f | p1 sd %.3f | pre-p1 %.3f preT %.2f | achieved %s' % (sum(r['rx_drop'] for r in Fall), sum(r['rx_err'] for r in Fall), sum(r['rx_miss'] for r in Fall), [r['oerrors'] for r in trr], m(Fw, 'tdie'), m(Fw, 'cores_W'), max((r['si_max'] for r in Fw), default=float('nan')), m(Fw, 'tx_pps'), sd(Nw, 'p1'), m(pre, 'p1'), m(pre, 'temp'), [round(r['avg_tx_mbps_obytes']) for r in trr]))
        rows.append((s, m(Fw, 'rx_Mbps') / 1e3, m(Fw, 'rx_pps') / 1e6, d['p1'], m(Nl, 'temp') - m(bN, 'temp')))
    # linear fits
    if len(rows) >= 3:
        xs = [r[1] for r in rows]; ys = [r[3] for r in rows]
        if len(set(xs)) > 1:
            print('fit dP1 vs Gb/s: slope %.4f W/Gbps, r=%.3f' % (st.linear_regression(xs, ys).slope, st.correlation(xs, ys)))
        xs = [r[2] for r in rows]
        if len(set(xs)) > 1:
            print('fit dP1 vs Mpps: slope %.4f W/Mpps, r=%.3f' % (st.linear_regression(xs, ys).slope, st.correlation(xs, ys)))
    print('temp:', ' '.join('%.1f' % r['temp'] for r in N[::5]))
    print('p1:', ' '.join('%.2f' % r['p1'] for r in N[::5]))
    print('tail after last step:', [(round(r['t'] - N[-1]['t']), round(r['temp'], 1), round(r['p1'], 2)) for r in N[-180:][::30]])
