#!/usr/bin/env python3
# agregat_merenje1.py [rezultati.csv] -> agregat.csv + tabela na stdout. Grupe: konfiguracija x drop x velicina, 5 ponavljanja.
# uJ_po_poslatom = cpu_W / poslato_pps (dodato jer TRex salje razlicito u zavisnosti od drop-a).
import csv, sys, os, statistics as st
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'rezultati.csv')
R = list(csv.DictReader(open(src)))
f = lambda x: float(x) if x not in ('', None) else None
for r in R:
    r['cfg'] = r['konfiguracija'].split('_', 1)[1]
    r['uJ_po_poslatom'] = round(f(r['cpu_W']) / (f(r['poslato_kpps']) * 1e3) * 1e6, 1) if f(r['poslato_kpps']) else ''
keys = ['poslato_kpps', 'isporuceno_kpps', 'isporuka_pct', 'cpu_W', 'softirq_pct', 'softirq_max_jezgro_pct', 'uJ_po_paketu', 'uJ_po_poslatom', 'kartica_dW', 'kartica_dC', 'trajanje_s']
grp = {}
for r in R: grp.setdefault((r['velicina_B'], r['cfg'], r['drop_pct']), []).append(r)
order = lambda k: (-int(k[0]), ['none', 'A', 'B', 'C'].index(k[1]), -1 if k[2] == 'na' else int(k[2]))
out = []
for k in sorted(grp, key=order):
    v = grp[k]; row = dict(velicina_B=k[0], konfiguracija=k[1], drop_pct=k[2], n=len(v))
    for c in keys:
        x = [f(a[c]) for a in v if f(a[c]) is not None]
        row[c + '_sr'] = round(st.mean(x), 3) if x else ''; row[c + '_sd'] = round(st.stdev(x), 3) if len(x) > 1 else ''
    out.append(row)
with open(os.path.join(os.path.dirname(os.path.abspath(src)), 'agregat.csv'), 'w', newline='') as o:
    w = csv.DictWriter(o, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
g = lambda r, c, d=1: '-' if r[c + '_sr'] == '' else f"{r[c + '_sr']:.{d}f}"
sd = lambda r, c: '-' if r[c + '_sd'] == '' else f"{r[c + '_sd']:.1f}"
print('vel cfg  drop  n  tx_kpps  isp_kpps  cpu_W(sd)    softirq%  uJ/isp  uJ/posl  NIC_dW  NIC_dC')
for r in out:
    print(f"{r['velicina_B']:>4} {r['konfiguracija']:4s} {r['drop_pct']:>4} {r['n']:2d} {g(r,'poslato_kpps'):>8} {g(r,'isporuceno_kpps'):>9} {g(r,'cpu_W'):>6}({sd(r,'cpu_W')}){g(r,'softirq_pct',2):>9} {g(r,'uJ_po_paketu',0):>7} {g(r,'uJ_po_poslatom',0):>8} {g(r,'kartica_dW',3):>7} {g(r,'kartica_dC',2):>7}")
