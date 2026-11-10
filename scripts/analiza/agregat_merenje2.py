#!/usr/bin/env python3
# agregat_merenje2.py REZULTATI.csv -> agregat.csv (pored ulaza) + tabela na stdout.
# Isto kao agregat_merenje1.py, plus kolone frekvencije i C-stanja iz analyze_point4.py.
import csv, sys, os, statistics as st
src = sys.argv[1]
R = list(csv.DictReader(open(src)))
AKT = [0, 1, 3]
f = lambda x: float(x) if x not in ('', None) else None
for r in R:
    r['cfg'] = r['konfiguracija'].split('_', 1)[1]
    r['uJ_po_poslatom'] = round(f(r['cpu_W']) / (f(r['poslato_kpps']) * 1e3) * 1e6, 1) if f(r['poslato_kpps']) else ''
    # aktivna RX jezgra: CPU 0, 1 i 3 (u svim tackama sa saobracajem softirq je samo na njima; red 2 nema tok)
    pj = {int(c): [float(x) for x in v.split('/')] for c, v in (t.split(':') for t in r.get('po_jezgru', '').split())}
    akt = [pj[c] for c in AKT if c in pj]
    fe = [x[0] for x in akt if x[0] > 0]
    r['f_akt_MHz'] = round(sum(fe) / len(fe), 1) if fe else ''
    r['c0_akt_pct'] = round(sum(x[1] for x in akt) / len(akt), 1) if akt else ''
    r['c2_akt_pct'] = round(sum(x[2] for x in akt) / len(akt), 1) if akt else ''
keys = ['poslato_kpps', 'isporuceno_kpps', 'isporuka_pct', 'cpu_W', 'softirq_pct', 'softirq_max_jezgro_pct', 'uJ_po_paketu', 'uJ_po_poslatom', 'kartica_dW', 'kartica_dC', 'trajanje_s',
        'f_eff_rx_MHz', 'f_eff_sva_MHz', 'f_cur_rx_MHz', 'f_akt_MHz', 'c0_akt_pct', 'c2_akt_pct', 'c0_rx_pct', 'c0_sva_pct', 'c1_rx_pct', 'c2_rx_pct', 'c2_sva_pct', 'c2_ulazaka_rx_po_s']
grp = {}
for r in R: grp.setdefault((r['velicina_B'], r['cfg'], r['drop_pct']), []).append(r)
order = lambda k: (-int(k[0]), ['none', 'A', 'B', 'C'].index(k[1]), -1 if k[2] == 'na' else int(k[2]))
out = []
for k in sorted(grp, key=order):
    v = grp[k]; row = dict(velicina_B=k[0], konfiguracija=k[1], drop_pct=k[2], n=len(v))
    for c in keys:
        x = [f(a.get(c)) for a in v if f(a.get(c)) is not None]
        row[c + '_sr'] = round(st.mean(x), 3) if x else ''; row[c + '_sd'] = round(st.stdev(x), 3) if len(x) > 1 else ''
    out.append(row)
with open(os.path.join(os.path.dirname(os.path.abspath(src)), 'agregat.csv'), 'w', newline='') as o:
    w = csv.DictWriter(o, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
g = lambda r, c, d=1: '-' if r[c + '_sr'] == '' else f"{r[c + '_sr']:.{d}f}"
sd = lambda r, c: '-' if r[c + '_sd'] == '' else f"{r[c + '_sd']:.1f}"
print('vel  cfg  drop n  tx_kpps isp_kpps cpu_W(sd)  softirq uJ/posl | f_akt_MHz C0_akt% C2_akt% | f_rx_MHz C0_rx% C2_rx% C2/s_rx C2_sva%')
for r in out:
    print(f"{r['velicina_B']:>4} {r['konfiguracija']:4s} {r['drop_pct']:>4} {r['n']:1d} {g(r,'poslato_kpps'):>8} {g(r,'isporuceno_kpps'):>8} {g(r,'cpu_W'):>5}({sd(r,'cpu_W')}) {g(r,'softirq_pct',2):>7} {g(r,'uJ_po_poslatom',0):>7} | {g(r,'f_akt_MHz',0):>9} {g(r,'c0_akt_pct'):>7} {g(r,'c2_akt_pct'):>7} | {g(r,'f_eff_rx_MHz',0):>8} {g(r,'c0_rx_pct'):>6} {g(r,'c2_rx_pct'):>6} {g(r,'c2_ulazaka_rx_po_s',0):>7} {g(r,'c2_sva_pct'):>7}")
