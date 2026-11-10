#!/usr/bin/env python3
# analyze_point4.py DIR KONFIGURACIJA DROP_PCT VELICINA_B [--header]
# Kolone i racun kao analyze_point.py (merenje-1), plus frekvencija i C-stanja iz sampler4.py,
# u istom prozoru (pocetak koraka + 8 s do kraja - 2 s).
#   f_eff = F0 * dAPERF / dMPERF   (stvarna frekvencija dok je jezgro u C0; F0 = P0 frekvencija, MPERF broji na F0)
#   c0    = dMPERF / (F0 * dt)     (udeo vremena u C0)
#   idle_<stanje> = d(cpuidle time) / dt
# RX jezgra su CPU 0-3 (IRQ rxtx-N na CPU N, PROFILE.md); "rx" kolone su srednja vrednost za ta 4 jezgra,
# "sva" za svih 16 logickih jezgara. f_eff jezgra koje skoro ne radi (c0 < 0,5 %) se ne racuna u srednju vrednost.
import csv, json, re, sys, statistics as st
W = 65532610987
F0 = float(__import__('os').environ.get('F0_MHZ', '3700'))  # Ryzen 7 2700X, P0
NCPU = 16; RX = [0, 1, 2, 3]
COLS = ['konfiguracija', 'korak', 'trajanje_s', 'poslato_kpps', 'isporuceno_kpps', 'isporuka_pct', 'cpu_W', 'softirq_pct', 'softirq_max_jezgro_pct', 'jezgra', 'rx_dropped', 'uJ_po_paketu', 'kartica_dW', 'kartica_dC', 'drop_pct', 'velicina_B']
NEW = ['f_eff_rx_MHz', 'f_eff_sva_MHz', 'f_cur_rx_MHz', 'c0_rx_pct', 'c0_sva_pct', 'c1_rx_pct', 'c2_rx_pct', 'c2_sva_pct', 'c2_ulazaka_rx_po_s', 'po_jezgru']

def run(d):
    F = list(csv.DictReader(open(d + '/fast_1hz.csv'))); N = [r for r in csv.DictReader(open(d + '/nfp_1hz.csv')) if r['nfp_p1_uW'] and r['nfp_temp_mC']]
    ev = {}
    for e in csv.DictReader(open(d + '/events.csv')): ev.setdefault(e['step'], {})[e['event']] = float(e['t_epoch'])
    tr = {}
    for l in open(d + '/trex_results.jsonl'):
        j = json.loads(l); tr.setdefault(j['step'], []).append(j['r'])
    snap = {}; cur = None
    for l in open(d + '/ethtool_snapshots.txt'):
        m = re.match(r'### (\S+) (start|end) ', l)
        if m: cur = (m.group(1), m.group(2)); snap.setdefault(cur, {}); continue
        m = re.match(r'svc(\d) rx_packets=(\d+)', l)
        if m and cur: snap[cur][m.group(1)] = int(m.group(2))
    first = min(v['start'] for v in ev.values()); t0 = float(F[0]['t_epoch'])
    bn = [float(r['nfp_p1_uW']) / 1e6 for r in N if t0 + 15 <= float(r['t_start']) < first - 3]
    bt = [float(r['nfp_temp_mC']) / 1e3 for r in N if t0 + 15 <= float(r['t_start']) < first - 3]
    rows = []
    for s, v in ev.items():
        if 'end' not in v: continue
        R = [r for r in F if v['start'] + 8 <= float(r['t_epoch']) < v['end'] - 2]
        if len(R) < 3: continue
        a, b = R[0], R[-1]; dt = float(b['t_epoch']) - float(a['t_epoch'])
        dp = int(b['rapl_pkg_uj']) - int(a['rapl_pkg_uj']); dp += W if dp < 0 else 0
        tot = sum(int(b[k]) - int(a[k]) for k in ['j_user', 'j_nice', 'j_sys', 'j_idle', 'j_iowait', 'j_irq', 'j_softirq', 'j_steal'])
        si = [(int(b[f'si_cpu{i}']) - int(a[f'si_cpu{i}'])) / dt for i in range(16)]
        st_, en = snap.get((s, 'start'), {}), snap.get((s, 'end'), {})
        svc = sum(en[k] - st_[k] for k in en if k in st_)
        tx = sum(r['opackets'] for r in tr.get(s, []))
        el = v['end'] - v['start']
        rxd = sum(int(y['rx_dropped']) - int(x['rx_dropped']) for x, y in zip(F, F[1:]) if v['start'] <= float(y['t_epoch']) < v['end'])
        Nw = [float(r['nfp_p1_uW']) / 1e6 for r in N if v['start'] + 8 <= float(r['t_start']) < v['end'] - 2]
        Nt = [float(r['nfp_temp_mC']) / 1e3 for r in N if v['end'] - 20 <= float(r['t_start']) < v['end'] - 1]
        pw = dp / 1e6 / dt
        row = dict(korak=s, trajanje_s=round(el, 1), poslato_kpps=round(tx / el / 1e3, 1) if tx else '', isporuceno_kpps=round(svc / el / 1e3, 1), isporuka_pct=round(100 * svc / tx, 1) if tx else '', cpu_W=round(pw, 1), softirq_pct=round(100 * (int(b['j_softirq']) - int(a['j_softirq'])) / tot, 2), softirq_max_jezgro_pct=round(max(si)), jezgra=' '.join(f'{i}:{round(x)}' for i, x in enumerate(si) if x >= 10), rx_dropped=rxd, uJ_po_paketu=round(pw / (svc / el) * 1e6) if svc > 1000 else '', kartica_dW=round(st.mean(Nw) - st.mean(bn), 3) if Nw and bn else '', kartica_dC=round(st.mean(Nt) - st.mean(bt), 2) if Nt and bt else '')
        row.update(cpu_stats(a, b, dt, R))
        rows.append(row)
    return rows

def cpu_stats(a, b, dt, R):
    if 'aperf_cpu0' not in a: return {k: '' for k in NEW}
    d = lambda k: int(b[k]) - int(a[k])
    states = sorted({k.split('_')[1] for k in a if k.startswith('idle_') and k.endswith('_us_cpu0')})
    per = []
    for c in range(NCPU):
        dA, dM = d(f'aperf_cpu{c}'), d(f'mperf_cpu{c}')
        c0 = 100 * dM / (F0 * 1e6 * dt)
        fe = F0 * dA / dM if dM > 0 else None
        idle = {s: 100 * d(f'idle_{s}_us_cpu{c}') / (dt * 1e6) for s in states}
        n2 = d(f'idle_c2_n_cpu{c}') / dt if 'c2' in states else 0
        fc = [float(r[f'curfreq_kHz_cpu{c}']) / 1e3 for r in R if r.get(f'curfreq_kHz_cpu{c}')]
        per.append(dict(c0=c0, fe=fe if c0 >= 0.5 else None, idle=idle, n2=n2, fc=st.mean(fc) if fc else None))
    m = lambda xs: round(st.mean(xs), 1) if xs else ''
    rx = [per[c] for c in RX]
    return dict(
        f_eff_rx_MHz=m([p['fe'] for p in rx if p['fe']]), f_eff_sva_MHz=m([p['fe'] for p in per if p['fe']]),
        f_cur_rx_MHz=m([p['fc'] for p in rx if p['fc']]),
        c0_rx_pct=m([p['c0'] for p in rx]), c0_sva_pct=m([p['c0'] for p in per]),
        c1_rx_pct=m([p['idle'].get('c1', 0) for p in rx]), c2_rx_pct=m([p['idle'].get('c2', 0) for p in rx]),
        c2_sva_pct=m([p['idle'].get('c2', 0) for p in per]), c2_ulazaka_rx_po_s=m([p['n2'] for p in rx]),
        po_jezgru=' '.join(f"{c}:{round(per[c]['fe']) if per[c]['fe'] else 0}/{round(per[c]['c0'])}/{round(per[c]['idle'].get('c2', 0))}" for c in RX))

if __name__ == '__main__':
    d, cfg, drop, size = sys.argv[1:5]
    w = csv.DictWriter(sys.stdout, fieldnames=COLS + NEW, lineterminator='\n')
    if '--header' in sys.argv: w.writeheader(); sys.exit(0)
    rows = run(d)
    if len(rows) != 1: sys.exit(f'ocekivan 1 korak, nadjeno {len(rows)}')
    w.writerow(dict(konfiguracija=cfg, drop_pct=drop, velicina_B=size, **rows[0]))
