#!/usr/bin/env python3
# analyze_point.py DIR KONFIGURACIJA DROP_PCT VELICINA_B [--header]
# Jedna tacka = jedan korak. Racun isti kao nfp-patch-2026-11-06/analyze_delivery.py (run() preuzet bez izmena racuna).
# Izlaz: jedan red CSV na stdout, kolone kao nfp-patch-2026-11-06/rezultati.csv + drop_pct, velicina_B.
import csv, json, re, sys, statistics as st
W=65532610987
COLS=['konfiguracija','korak','trajanje_s','poslato_kpps','isporuceno_kpps','isporuka_pct','cpu_W','softirq_pct','softirq_max_jezgro_pct','jezgra','rx_dropped','uJ_po_paketu','kartica_dW','kartica_dC','drop_pct','velicina_B']
def run(d):
    F=list(csv.DictReader(open(d+'/fast_1hz.csv'))); N=[r for r in csv.DictReader(open(d+'/nfp_1hz.csv')) if r['nfp_p1_uW'] and r['nfp_temp_mC']]
    ev={}
    for e in csv.DictReader(open(d+'/events.csv')): ev.setdefault(e['step'],{})[e['event']]=float(e['t_epoch'])
    tr={}
    for l in open(d+'/trex_results.jsonl'):
        j=json.loads(l); tr.setdefault(j['step'],[]).append(j['r'])
    snap={};cur=None
    for l in open(d+'/ethtool_snapshots.txt'):
        m=re.match(r'### (\S+) (start|end) ',l)
        if m: cur=(m.group(1),m.group(2)); snap.setdefault(cur,{}); continue
        m=re.match(r'svc(\d) rx_packets=(\d+)',l)
        if m and cur: snap[cur][m.group(1)]=int(m.group(2))
    first=min(v['start'] for v in ev.values()); t0=float(F[0]['t_epoch'])
    bn=[float(r['nfp_p1_uW'])/1e6 for r in N if t0+15<=float(r['t_start'])<first-3]
    bt=[float(r['nfp_temp_mC'])/1e3 for r in N if t0+15<=float(r['t_start'])<first-3]
    rows=[]
    for s,v in ev.items():
        if 'end' not in v: continue
        R=[r for r in F if v['start']+8<=float(r['t_epoch'])<v['end']-2]
        if len(R)<3: continue
        a,b=R[0],R[-1]; dt=float(b['t_epoch'])-float(a['t_epoch'])
        dp=int(b['rapl_pkg_uj'])-int(a['rapl_pkg_uj']); dp+=W if dp<0 else 0
        tot=sum(int(b[k])-int(a[k]) for k in ['j_user','j_nice','j_sys','j_idle','j_iowait','j_irq','j_softirq','j_steal'])
        si=[(int(b[f'si_cpu{i}'])-int(a[f'si_cpu{i}']))/dt for i in range(16)]
        st_,en=snap.get((s,'start'),{}),snap.get((s,'end'),{})
        svc=sum(en[k]-st_[k] for k in en if k in st_)
        tx=sum(r['opackets'] for r in tr.get(s,[]))
        el=v['end']-v['start']
        rxd=sum(int(y['rx_dropped'])-int(x['rx_dropped']) for x,y in zip(F,F[1:]) if v['start']<=float(y['t_epoch'])<v['end'])
        Nw=[float(r['nfp_p1_uW'])/1e6 for r in N if v['start']+8<=float(r['t_start'])<v['end']-2]
        Nt=[float(r['nfp_temp_mC'])/1e3 for r in N if v['end']-20<=float(r['t_start'])<v['end']-1]
        pw=dp/1e6/dt
        rows.append(dict(korak=s,trajanje_s=round(el,1),poslato_kpps=round(tx/el/1e3,1) if tx else '',isporuceno_kpps=round(svc/el/1e3,1),isporuka_pct=round(100*svc/tx,1) if tx else '',cpu_W=round(pw,1),softirq_pct=round(100*(int(b['j_softirq'])-int(a['j_softirq']))/tot,2),softirq_max_jezgro_pct=round(max(si)),jezgra=' '.join(f'{i}:{round(x)}' for i,x in enumerate(si) if x>=10),rx_dropped=rxd,uJ_po_paketu=round(pw/(svc/el)*1e6) if svc>1000 else '',kartica_dW=round(st.mean(Nw)-st.mean(bn),3) if Nw and bn else '',kartica_dC=round(st.mean(Nt)-st.mean(bt),2) if Nt and bt else ''))
    return rows
d,cfg,drop,size=sys.argv[1:5]
w=csv.DictWriter(sys.stdout,fieldnames=COLS,lineterminator='\n')
if '--header' in sys.argv: w.writeheader()
rows=run(d)
if len(rows)!=1: sys.exit(f'ocekivan 1 korak, nadjeno {len(rows)}')
w.writerow(dict(konfiguracija=cfg,drop_pct=drop,velicina_B=size,**rows[0]))
