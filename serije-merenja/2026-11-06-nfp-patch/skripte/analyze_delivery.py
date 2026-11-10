#!/usr/bin/env python3
# Po koraku: poslato, isporuceno na tenantu, CPU W, softirq, kartica. Isporuka se cita sa svcN rx_packets.
import csv, json, re, sys, statistics as st
W=65532610987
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
out=sys.argv[1]; allr=[]
for d in sys.argv[2:]:
    print('==',d)
    for r in run(d):
        r2=dict(konfiguracija=d,**r); allr.append(r2)
        print(f"{r['korak']:10s} {r['trajanje_s']:6} tx {r['poslato_kpps']:>6} svc {r['isporuceno_kpps']:>6} {r['isporuka_pct']:>5}% W {r['cpu_W']:>5} si {r['softirq_pct']:>5} max {r['softirq_max_jezgro_pct']:>4} [{r['jezgra']}] drop {r['rx_dropped']:>9} uJ {r['uJ_po_paketu']:>5} dW {r['kartica_dW']} dC {r['kartica_dC']}")
with open(out,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(allr[0])); w.writeheader(); w.writerows(allr)
