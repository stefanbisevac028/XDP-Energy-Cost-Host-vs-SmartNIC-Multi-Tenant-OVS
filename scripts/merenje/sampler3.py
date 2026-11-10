#!/usr/bin/env python3
"""1 Hz sampler dok ne postoji STOP fajl. Glavna nit: brzi izvori; posebna nit: nfp hwmon (spor, blokira).
usage: sampler3.py STOP_FILE FAST_CSV NFP_CSV"""
import json, os, struct, subprocess, sys, threading, time
stop, fast_p, nfp_p = sys.argv[1:4]
def hw(name):
    for h in sorted(os.listdir('/sys/class/hwmon')):
        p = f'/sys/class/hwmon/{h}'
        if open(p + '/name').read().strip() == name: return p
    raise SystemExit('no hwmon ' + name)
nfp, k10 = hw('nfp'), hw('k10temp')
R = '/sys/class/powercap/intel-rapl:0'
NET = '/sys/class/net/enp5s0np0/statistics/'
netk = ['rx_bytes', 'rx_packets', 'rx_dropped', 'rx_errors', 'tx_packets']
def rd(p):
    with open(p) as f: return f.read().strip()
msr = {c: os.open(f'/dev/cpu/{c}/msr', os.O_RDONLY) for c in range(8)}
def rm(c, a): return struct.unpack('<Q', os.pread(msr[c], 8, a))[0] & 0xffffffff
names = ['svc1', 'svc2', 'svc3', 'ovs-1', 'ovs-2', 'ovs-3']
info = {}
for n in names:
    i = subprocess.check_output(['docker', 'inspect', '-f', '{{.Id}} {{.State.Pid}}', n], text=True).split()
    info[n] = (f'/sys/fs/cgroup/system.slice/docker-{i[0]}.scope/cpu.stat', int(i[1]))
def cg(n):
    try:
        for l in open(info[n][0]):
            if l.startswith('usage_usec'): return l.split()[1]
    except OSError: pass
    return ''
def svc_rx(n):
    try:
        for l in open(f'/proc/{info[n][1]}/net/dev'):
            if l.strip().startswith('eth0:'): return l.split(':')[1].split()[1]
    except OSError: pass
    return ''
t0 = time.time()
def nfp_loop():
    with open(nfp_p, 'w') as f:
        f.write('t_start,t_end,nfp_p1_uW,nfp_p2_uW,nfp_p3_uW,nfp_temp_mC\n'); f.flush()
        n = 0
        while not os.path.exists(stop):
            s = time.time(); v = []
            for x in ('/power1_input', '/power2_input', '/power3_input', '/temp1_input'):
                try: v.append(rd(nfp + x))
                except OSError: v.append('')
            f.write(f'{s:.6f},{time.time():.6f},' + ','.join(v) + '\n'); f.flush()
            n += 1; time.sleep(max(0, t0 + n - time.time()))
th = threading.Thread(target=nfp_loop); th.start()
with open(fast_p, 'w') as f:
    hdr = ['t_epoch', 'rapl_pkg_uj', 'rapl_core_uj', 'tdie_mC', 'mem_avail_kB', 'msr_pkg_raw'] + [f'msr_core{c}_raw' for c in msr] + ['j_user', 'j_nice', 'j_sys', 'j_idle', 'j_iowait', 'j_irq', 'j_softirq', 'j_steal']
    hdr += [f'si_cpu{i}' for i in range(16)] + [f'busy_cpu{i}' for i in range(16)] + netk + [f'cg_{n}_us' for n in names] + [f'{n}_rx' for n in names[:3]]
    f.write(','.join(hdr) + '\n'); f.flush(); n = 0
    while not os.path.exists(stop):
        t = time.time()
        mem = next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemAvailable'))
        row = [f'{t:.6f}', rd(R + '/energy_uj'), rd(R + ':0/energy_uj'), rd(k10 + '/temp2_input'), mem, str(rm(0, 0xC001029B))]
        row += [str(rm(c, 0xC001029A)) for c in msr]
        st = open('/proc/stat').read().splitlines()
        row += st[0].split()[1:9]
        cpus = [st[1 + i].split() for i in range(16)]
        row += [c[7] for c in cpus]
        row += [str(sum(map(int, c[1:9])) - int(c[4]) - int(c[5])) for c in cpus]
        row += [rd(NET + k) for k in netk] + [cg(x) for x in names] + [svc_rx(x) for x in names[:3]]
        f.write(','.join(row) + '\n'); f.flush()
        n += 1; time.sleep(max(0, t0 + n - time.time()))
th.join()
