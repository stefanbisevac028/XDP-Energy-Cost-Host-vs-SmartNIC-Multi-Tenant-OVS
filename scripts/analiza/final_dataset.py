#!/usr/bin/env python3
# final_dataset.py KOREN_FOLDERA
# Pravi konacne skupove podataka u data/final/:
#   F1 "tri tenanta": spoj serija merenja merenje-1 (5 ponavljanja) i merenje-2 (3 ponavljanja), ista matrica, profil i XDP objekat.
#      F1_tacke.csv   jedan red po tacki (kolona izvor_serija), kolone merenja-1 + frekvencija/C-stanja (prazno za merenje-1)
#      F1_agregat.csv po konfiguracija x drop x velicina: n, sr, sd; frekvencija i C-stanja samo iz merenja-2 (n_m2)
#      F1_provera.csv razlika merenja-1 i merenja-2 po celiji, oznaka kad je |razlika| > 2 x vece SD
#   F2 "jedan tok": bilans paketa i propustanje sa jednim tokom (izmenjen drajver, bez programa / native / offload)
#      F2_bilans.csv  (iz data/obradjeno/2026-11-06-nfp-patch/gubici_jedan_tok.csv, samo nfp-patch r1-r3)
#      F2_agregat.csv (kopija data/obradjeno/2026-11-06-nfp-patch/agregat.csv)
import csv, os, sys, shutil, statistics as st
root = sys.argv[1]; ob = lambda *p: os.path.join(root, 'data', 'obradjeno', *p)
out = os.path.join(root, 'data', 'final'); os.makedirs(out, exist_ok=True)
f = lambda x: float(x) if x not in ('', None) else None
AKT = [0, 1, 3]
def akt(r):
    pj = {int(c): [float(x) for x in v.split('/')] for c, v in (t.split(':') for t in r.get('po_jezgru', '').split())}
    a = [pj[c] for c in AKT if c in pj]; fe = [x[0] for x in a if x[0] > 0]
    return (round(st.mean(fe), 1) if fe else '', round(st.mean(x[1] for x in a), 1) if a else '', round(st.mean(x[2] for x in a), 1) if a else '')

R1 = list(csv.DictReader(open(ob('merenje-1', 'rezultati.csv'))))
R2 = list(csv.DictReader(open(ob('merenje-2', 'rezultati.csv'))))
zaj = [c for c in R1[0] if c in R2[0]]; samo1b = [c for c in R2[0] if c not in R1[0]]
FREQ = ['f_akt_MHz', 'c0_akt_pct', 'c2_akt_pct', 'c0_rx_pct', 'f_eff_rx_MHz', 'c2_rx_pct', 'c2_ulazaka_rx_po_s']
rows = []
for it, R in (('merenje-1', R1), ('merenje-2', R2)):
    for r in R:
        x = {c: r[c] for c in zaj}; x['izvor_serija'] = it
        x['ponavljanje'], x['konfiguracija'] = r['konfiguracija'].split('_', 1)
        x['uJ_po_poslatom'] = round(f(r['cpu_W']) / (f(r['poslato_kpps']) * 1e3) * 1e6, 1) if f(r['poslato_kpps']) else ''
        if it == 'merenje-2':
            x['f_akt_MHz'], x['c0_akt_pct'], x['c2_akt_pct'] = akt(r)
            for c in FREQ[3:]: x[c] = r[c]
        else:
            for c in FREQ: x[c] = ''
        rows.append(x)
cols = ['izvor_serija', 'ponavljanje', 'konfiguracija', 'drop_pct', 'velicina_B'] + [c for c in zaj if c not in ('konfiguracija', 'drop_pct', 'velicina_B')] + ['uJ_po_poslatom'] + FREQ
with open(os.path.join(out, 'F1_tacke.csv'), 'w', newline='') as o:
    w = csv.DictWriter(o, fieldnames=cols); w.writeheader(); w.writerows(rows)

M = ['poslato_kpps', 'isporuceno_kpps', 'isporuka_pct', 'cpu_W', 'softirq_pct', 'uJ_po_paketu', 'uJ_po_poslatom', 'kartica_dW', 'kartica_dC']
key = lambda r: (r['velicina_B'], r['konfiguracija'], r['drop_pct'])
order = lambda k: (-int(k[0]), ['none', 'A', 'B', 'C'].index(k[1]), -1 if k[2] == 'na' else int(k[2]))
G = {}
for r in rows: G.setdefault(key(r), []).append(r)
agg, chk = [], []
for k in sorted(G, key=order):
    g = G[k]; a = dict(velicina_B=k[0], konfiguracija=k[1], drop_pct=k[2], n=len(g), n_m1=sum(r['izvor_serija'] == 'merenje-1' for r in g), n_m2=sum(r['izvor_serija'] == 'merenje-2' for r in g))
    for c in M + FREQ:
        v = [f(r[c]) for r in g if f(r[c]) is not None]
        a[c + '_sr'] = round(st.mean(v), 3) if v else ''; a[c + '_sd'] = round(st.stdev(v), 3) if len(v) > 1 else ''
    agg.append(a)
    for c in ['cpu_W', 'isporuceno_kpps', 'softirq_pct', 'uJ_po_poslatom', 'kartica_dW']:
        v1 = [f(r[c]) for r in g if r['izvor_serija'] == 'merenje-1' and f(r[c]) is not None]
        v2 = [f(r[c]) for r in g if r['izvor_serija'] == 'merenje-2' and f(r[c]) is not None]
        if len(v1) > 1 and len(v2) > 1:
            d = st.mean(v2) - st.mean(v1); sd = max(st.stdev(v1), st.stdev(v2))
            chk.append(dict(velicina_B=k[0], konfiguracija=k[1], drop_pct=k[2], metrika=c, sr_m1=round(st.mean(v1), 3), sr_m2=round(st.mean(v2), 3),
                            razlika=round(d, 3), vece_sd=round(sd, 3), odstupa=('DA' if abs(d) > 2 * sd and abs(d) > (0.3 if c == 'cpu_W' else 0) else '')))
for name, data in (('F1_agregat.csv', agg), ('F1_provera.csv', chk)):
    with open(os.path.join(out, name), 'w', newline='') as o:
        w = csv.DictWriter(o, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)

B = [r for r in csv.DictReader(open(ob('2026-11-06-nfp-patch', 'gubici_jedan_tok.csv'))) if r['serija'].startswith('nfp-patch')]
with open(os.path.join(out, 'F2_bilans.csv'), 'w', newline='') as o:
    w = csv.DictWriter(o, fieldnames=list(B[0])); w.writeheader(); w.writerows(B)
shutil.copy(ob('2026-11-06-nfp-patch', 'agregat.csv'), os.path.join(out, 'F2_agregat.csv'))

print('zajednicke kolone:', len(zaj), '| samo u merenju-2:', samo1b)
print('tacke: merenje-1 =', len(R1), ', merenje-2 =', len(R2), ', ukupno', len(rows))
print('n po celiji:', sorted({(a['n_m1'], a['n_m2']) for a in agg}))
for c in chk:
    if c['odstupa']: print('ODSTUPA', c['velicina_B'], c['konfiguracija'], c['drop_pct'], c['metrika'], 'merenje-1', c['sr_m1'], 'merenje-2', c['sr_m2'], 'razlika', c['razlika'], 'SD', c['vece_sd'])
