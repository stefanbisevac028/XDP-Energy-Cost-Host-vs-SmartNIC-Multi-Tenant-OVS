#!/usr/bin/env python3
"""Read-only sensor sampler. usage: sampler.py PERIOD_S DURATION_S [groups]  -> CSV on stdout
groups: comma list of all|rapl. Latency columns (ms) are per-read wall time."""
import os, struct, sys, time
period, duration = float(sys.argv[1]), float(sys.argv[2])
group = sys.argv[3] if len(sys.argv) > 3 else "all"
def hw(name):
    for h in sorted(os.listdir('/sys/class/hwmon')):
        p = f'/sys/class/hwmon/{h}'
        if open(p + '/name').read().strip() == name:
            return p
    raise SystemExit('no hwmon ' + name)
nfp, k10, acpi, gw, nv = map(hw, ['nfp', 'k10temp', 'acpitz', 'gigabyte_wmi', 'nouveau'])
R = '/sys/class/powercap/intel-rapl:0'
src = {'rapl_pkg_uj': R + '/energy_uj', 'rapl_core_uj': R + ':0/energy_uj'}
if group != 'rapl':
    src.update({'nfp_temp_mC': nfp + '/temp1_input', 'nfp_p1_uW': nfp + '/power1_input',
                'nfp_p2_uW': nfp + '/power2_input', 'nfp_p3_uW': nfp + '/power3_input',
                'tctl_mC': k10 + '/temp1_input', 'tdie_mC': k10 + '/temp2_input',
                'acpitz_mC': acpi + '/temp1_input', 'gpu_temp_mC': nv + '/temp1_input',
                'gpu_fan_rpm': nv + '/fan1_input'})
    for i in range(1, 7):
        src[f'gw{i}_mC'] = f'{gw}/temp{i}_input'
    for s in ['rx_bytes', 'tx_bytes', 'rx_packets']:
        src['nic_' + s] = '/sys/class/net/enp5s0np0/statistics/' + s
def rd(p):
    t = time.perf_counter()
    with open(p) as f:
        v = f.read().strip()
    return v, (time.perf_counter() - t) * 1e3
if group.startswith('only:'):
    keep = group[5:].split(',')
    src = {k: src[k] for k in keep}
msr = {}
if group == 'all':
    for c in range(8):
        msr[c] = os.open(f'/dev/cpu/{c}/msr', os.O_RDONLY)
def rdmsr(c, a):
    return struct.unpack('<Q', os.pread(msr[c], 8, a))[0] & 0xffffffff
def stat():
    v = list(map(int, open('/proc/stat').readline().split()[1:9]))
    return sum(v), v[3] + v[4]
names = list(src)
hdr = ['t_epoch', 't_s'] + names + ['lat_' + n for n in names]
if msr:
    hdr += ['msr_pkg_raw'] + [f'msr_core{c}_raw' for c in msr] + ['cpu_busy_pct']
print(','.join(hdr), flush=True)
t0 = time.time(); n = 0; pt, pi = stat()
while True:
    now = time.time()
    if now - t0 >= duration: break
    vals, lats = [], []
    t_s = time.time()
    for k in names:
        v, l = rd(src[k]); vals.append(v); lats.append(f'{l:.3f}')
    row = [f'{t_s:.6f}', f'{t_s - t0:.6f}'] + vals + lats
    if msr:
        tt, ii = stat()
        busy = 100.0 * (1 - (ii - pi) / (tt - pt)) if tt > pt else float('nan')
        pt, pi = tt, ii
        row += [str(rdmsr(0, 0xC001029B))] + [str(rdmsr(c, 0xC001029A)) for c in msr] + [f'{busy:.2f}']
    print(','.join(row), flush=True)
    n += 1
    time.sleep(max(0, t0 + n * period - time.time()))
