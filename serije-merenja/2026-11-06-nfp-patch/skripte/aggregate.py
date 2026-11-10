#!/usr/bin/env python3
import csv, statistics as st
R=list(csv.DictReader(open('rezultati.csv')))
modes=['bez_programa','native','offload']; order=['1g_1518','2g5_1518','5g_1518','5g5_1518','64b_500k','3t_1518']
def f(x): return float(x) if x not in ('',None) else None
agg={}
for r in R:
    m=r['konfiguracija'].split('_',1)[1]; agg.setdefault((r['korak'],m),[]).append(r)
keys=['poslato_kpps','isporuceno_kpps','isporuka_pct','cpu_W','softirq_pct','softirq_max_jezgro_pct','uJ_po_paketu','rx_dropped','kartica_dW','kartica_dC','trajanje_s']
out=[]
for s in order:
    for m in modes:
        v=agg.get((s,m),[]); row=dict(korak=s,rezim=m,n=len(v))
        for k in keys:
            x=[f(a[k]) for a in v if f(a[k]) is not None]
            row[k+'_sr']=round(st.mean(x),3) if x else ''; row[k+'_min']=min(x) if x else ''; row[k+'_max']=max(x) if x else ''
        out.append(row)
with open('agregat.csv','w',newline='') as o:
    w=csv.DictWriter(o,fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for r in out:
    g=lambda k,d=1:f"{r[k+'_sr']:.{d}f} ({r[k+'_min']:.{d}f}-{r[k+'_max']:.{d}f})"
    print(f"{r['korak']:9s} {r['rezim']:13s} n={r['n']} tx {r['poslato_kpps_sr']:.0f} svc {g('isporuceno_kpps')} pct {r['isporuka_pct_sr']:.1f} W {g('cpu_W')} si {g('softirq_pct',2)} max {r['softirq_max_jezgro_pct_sr']:.0f} uJ {g('uJ_po_paketu',0)} drop {r['rx_dropped_sr']/1e6:.2f}M dW {g('kartica_dW',3)} dC {r['kartica_dC_sr']:.2f} t {r['trajanje_s_sr']:.0f}")
