#!/usr/bin/env python3
# gubici_jedan_tok.py KOREN_FOLDERA IZLAZ.csv
# Bilans paketa po koraku, samo iz postojecih sirovih podataka (bez novog merenja):
#   poslato (TRex opackets) -> primila kartica (mac.rx_frames_received_ok) -> odbacila kartica (dev_rx_discards, prsten pun)
#   -> preuzeo drajver iz prstena (zbir rxq_N_pkts) -> isporuceno tenantu (svcN rx_packets na eth0 u kontejneru)
#   -> odbaceno na veth-u ka tenantu (svcN rx_dropped) ; ostatak = preuzeto - isporuceno - veth_drop (gubitak na putu
#   kroz host pre poslednjeg veth-a: OVS, prvi veth par, backlog; ti brojaci nisu beleženi).
# Uz to iz fast_1hz.csv (prozor start+8 .. end-2): softirq najopterecenijeg jezgra (zauzetost po jezgru sampler2 ne belezi).
# Kampanje: 2026-11-06-nfp-patch (r1-r3, bez_programa) i 2026-11-06-profil-poredjenje (oba profila).
import csv, json, os, re, sys, statistics as st
root, outp = sys.argv[1], sys.argv[2]
RAW = os.path.join(root, 'data', 'raw')
STEPS = ['1g_1518', '2g5_1518', '5g_1518', '5g5_1518', '64b_500k', '3t_1518']

def snaps(d):
    s, cur = {}, None
    for l in open(os.path.join(d, 'ethtool_snapshots.txt')):
        m = re.match(r'### (\S+) (start|end) ', l)
        if m: cur = (m.group(1), m.group(2)); s[cur] = {}; continue
        m = re.match(r'\s*(\S+): (\d+)$', l)
        if m and cur: s[cur][m.group(1)] = int(m.group(2)); continue
        for m in re.finditer(r'(svc\d) rx_packets=(\d+) rx_dropped=(\d+)', l):
            s[cur][m.group(1) + '_rx'] = int(m.group(2)); s[cur][m.group(1) + '_drop'] = int(m.group(3))
    return s

def point(d, label):
    S = snaps(d); ev = {}
    for e in csv.DictReader(open(os.path.join(d, 'events.csv'))): ev.setdefault(e['step'], {})[e['event']] = float(e['t_epoch'])
    tr = {}
    for l in open(os.path.join(d, 'trex_results.jsonl')):
        j = json.loads(l); tr.setdefault(j['step'], []).append(j['r'])
    F = list(csv.DictReader(open(os.path.join(d, 'fast_1hz.csv'))))
    rows = []
    for s in STEPS:
        if (s, 'start') not in S or (s, 'end') not in S or s not in ev or 'end' not in ev[s]: continue
        a, b = S[(s, 'start')], S[(s, 'end')]; D = lambda k: b.get(k, 0) - a.get(k, 0)
        el = ev[s]['end'] - ev[s]['start']
        sent = sum(r['opackets'] for r in tr.get(s, []))
        mac = D('mac.rx_frames_received_ok'); disc = D('dev_rx_discards')
        ring = sum(D(k) for k in b if re.match(r'rxq_\d+_pkts$', k))
        svc = sum(D(f'svc{n}_rx') for n in (1, 2, 3)); vdrop = sum(D(f'svc{n}_drop') for n in (1, 2, 3))
        R = [r for r in F if ev[s]['start'] + 8 <= float(r['t_epoch']) < ev[s]['end'] - 2]
        dt = float(R[-1]['t_epoch']) - float(R[0]['t_epoch'])
        si = [(int(R[-1][f'si_cpu{i}']) - int(R[0][f'si_cpu{i}'])) / dt for i in range(16)]
        c = max(range(16), key=lambda i: si[i])
        k = lambda x: round(x / el / 1e3, 1)
        rows.append(dict(serija=label, korak=s, trajanje_s=round(el, 1), poslato_kpps=k(sent) if sent else '',
                         kartica_primila_kpps=k(mac), kartica_odbacila_kpps=k(disc), host_preuzeo_kpps=k(ring),
                         isporuceno_kpps=k(svc), veth_odbacio_kpps=k(vdrop), ostatak_u_hostu_kpps=k(ring - svc - vdrop),
                         isporuceno_od_preuzetog_pct=round(100 * svc / ring, 1) if ring else '',
                         jezgro=c, softirq_jezgra_pct=round(si[c])))
    return rows

pts = []
for r in (1, 2, 3): pts.append((os.path.join(RAW, '2026-11-06-nfp-patch', f'r{r}_bez_programa'), f'nfp-patch r{r}'))
for p in ('profil_novi_4096_rps0', 'profil_stari_262144_rpsffff'): pts.append((os.path.join(RAW, '2026-11-06-profil-poredjenje', p), p))
rows = [x for d, l in pts if os.path.isdir(d) for x in point(d, l)]
with open(outp, 'w', newline='') as o:
    w = csv.DictWriter(o, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# srednja vrednost nfp-patch r1-r3 po koraku, na stdout
keys = ['poslato_kpps', 'kartica_primila_kpps', 'kartica_odbacila_kpps', 'host_preuzeo_kpps', 'isporuceno_kpps', 'veth_odbacio_kpps', 'ostatak_u_hostu_kpps', 'isporuceno_od_preuzetog_pct', 'softirq_jezgra_pct']
print('korak       ' + ' '.join(f'{x[:12]:>12}' for x in keys))
for s in STEPS:
    g = [r for r in rows if r['serija'].startswith('nfp-patch') and r['korak'] == s]
    if g: print(f'{s:11s} ' + ' '.join(f"{st.mean(float(r[x]) for r in g if r[x] != ''):12.1f}" for x in keys))
for r in rows:
    if r['serija'].startswith('profil'): print(r['serija'][:13], r['korak'], {x: r[x] for x in keys})
