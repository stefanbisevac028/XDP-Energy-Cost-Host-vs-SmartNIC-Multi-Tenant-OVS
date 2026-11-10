#!/bin/bash
# Kratka provera sampler4.py: 45 s mirovanja, 15 s jedno jezgro (CPU 7) 100 % zauzeto (provera F0 = brzina MPERF),
# zatim 60 s propustanja bez XDP programa (3 tenanta, 1518 B, 5 Gb/s). Ne menja drajver ni profil.
# Izlaz: data/raw/test-sampler4-<datum>/ i tabela na stdout.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$D/../.." && pwd)"
OUT=$ROOT/data/raw/$(date +%F)-test-sampler4-$(date +%H%M); mkdir -p "$OUT"
"$ROOT/xdp/xdpctl.sh" detach
: > "$OUT/trex_results.jsonl"; : > "$OUT/ethtool_snapshots.txt"; : > "$OUT/trex.err"
echo "step,event,t_epoch,mbps,frame,tenants" > "$OUT/events.csv"
sudo -n python3 "$D/sampler4.py" "$OUT/STOP" "$OUT/fast_1hz.csv" "$OUT/nfp_1hz.csv" & SP=$!
trap 'touch "$OUT/STOP"; wait $SP 2>/dev/null || true' EXIT
sleep 45
T_BUSY0=$(date +%s.%N); timeout 15 taskset -c 7 sh -c 'while :; do :; done' || true; T_BUSY1=$(date +%s.%N)
sleep 5
RAW=$OUT "$D/run_step.sh" 3t_5g_1518 1666.7 60 1518 "1 2 3"
touch "$OUT/STOP"; wait $SP; trap - EXIT
echo "$T_BUSY0 $T_BUSY1" > "$OUT/busy_cpu7.txt"
python3 - "$OUT" "$ROOT/scripts/analiza" <<'EOF'
import csv, sys; sys.path.insert(0, sys.argv[2]); import analyze_point4 as a
d = sys.argv[1]; F = list(csv.DictReader(open(d + '/fast_1hz.csv')))
t0 = float(F[0]['t_epoch']); b0, b1 = map(float, open(d + '/busy_cpu7.txt').read().split())
def win(lo, hi):
    R = [r for r in F if lo <= float(r['t_epoch']) < hi]; return R[0], R[-1], float(R[-1]['t_epoch']) - float(R[0]['t_epoch']), R
x, y, dt, R = win(t0 + 10, t0 + 42); print('MIROVANJE', a.cpu_stats(x, y, dt, R))
x, y, dt, R = win(b0 + 2, b1 - 1)
dM = int(y['mperf_cpu7']) - int(x['mperf_cpu7']); dA = int(y['aperf_cpu7']) - int(x['aperf_cpu7'])
print(f'CPU7 ZAUZET: MPERF {dM/dt/1e6:.0f} MHz (ocekivano oko F0={a.F0:.0f}), APERF {dA/dt/1e6:.0f} MHz, c0 {100*dM/(a.F0*1e6*dt):.1f} %')
r = a.run(d)[0]; print('PROPUSTANJE', {k: r[k] for k in ['poslato_kpps', 'isporuceno_kpps', 'cpu_W', 'softirq_pct', 'jezgra'] + a.NEW})
EOF
echo "izlaz: $OUT"
