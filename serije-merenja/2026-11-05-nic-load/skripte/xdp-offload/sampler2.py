#!/usr/bin/env python3
"""1 Hz sampler: fast sources in main thread, nfp hwmon (slow, blocking) in its own thread.
usage: sampler2.py DURATION_S FAST_CSV NFP_CSV   (files are opened append-free, created beforehand by the caller)"""
import os, struct, sys, threading, time
dur, fast_p, nfp_p = float(sys.argv[1]), sys.argv[2], sys.argv[3]
def hw(name):
    for h in sorted(os.listdir('/sys/class/hwmon')):
        p = f'/sys/class/hwmon/{h}'
        if open(p + '/name').read().strip() == name: return p
    raise SystemExit('no hwmon ' + name)
nfp, k10 = hw('nfp'), hw('k10temp')
R = '/sys/class/powercap/intel-rapl:0'
NET = '/sys/class/net/enp5s0np0/statistics/'
netk = ['rx_bytes', 'rx_packets', 'rx_dropped', 'rx_errors', 'rx_missed_errors', 'tx_bytes', 'tx_packets', 'tx_dropped']
def rd(p):
    with open(p) as f: return f.read().strip()
msr = {c: os.open(f'/dev/cpu/{c}/msr', os.O_RDONLY) for c in range(8)}
def rm(c, a): return struct.unpack('<Q', os.pread(msr[c], 8, a))[0] & 0xffffffff
t0 = time.time()
def nfp_loop():
    with open(nfp_p, 'w') as f:
        f.write('t_start,t_end,nfp_p1_uW,nfp_p2_uW,nfp_p3_uW,nfp_temp_mC\n'); f.flush()
        n = 0
        while time.time() - t0 < dur:
            s = time.time()
            v = []
            for x in ('/power1_input', '/power2_input', '/power3_input', '/temp1_input'):
                try: v.append(rd(nfp + x))
                except OSError: v.append('')   # NSP povremeno vrati EBUSY; prazno polje = propusten uzorak
            f.write(f'{s:.6f},{time.time():.6f},' + ','.join(v) + '\n'); f.flush()
            n += 1; time.sleep(max(0, t0 + n - time.time()))
th = threading.Thread(target=nfp_loop); th.start()
with open(fast_p, 'w') as f:
    cpuh = [f'si_cpu{i}' for i in range(16)]
    f.write(','.join(['t_epoch', 'rapl_pkg_uj', 'rapl_core_uj', 'tdie_mC', 'msr_pkg_raw'] + [f'msr_core{c}_raw' for c in msr] +
                     ['j_user', 'j_nice', 'j_sys', 'j_idle', 'j_iowait', 'j_irq', 'j_softirq', 'j_steal'] + cpuh + netk) + '\n'); f.flush()
    n = 0
    while time.time() - t0 < dur:
        t = time.time()
        row = [f'{t:.6f}', rd(R + '/energy_uj'), rd(R + ':0/energy_uj'), rd(k10 + '/temp2_input'), str(rm(0, 0xC001029B))]
        row += [str(rm(c, 0xC001029A)) for c in msr]
        st = open('/proc/stat').read().splitlines()
        row += st[0].split()[1:9]
        row += [st[1 + i].split()[7] for i in range(16)]
        row += [rd(NET + k) for k in netk]
        f.write(','.join(row) + '\n'); f.flush()
        n += 1; time.sleep(max(0, t0 + n - time.time()))
th.join()
