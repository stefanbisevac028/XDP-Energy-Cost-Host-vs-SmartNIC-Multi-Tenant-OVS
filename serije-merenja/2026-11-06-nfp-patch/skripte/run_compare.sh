#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
# Izmenjen nfp modul, profil 4096/RPS 0: bez programa, native i offload propustanje. Isporuka se cita na tenantu.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"; XC=~/server-lab/mpc-host-smartnic/03-implementacija/xdp/xdpctl.sh; REPS=${REPS:-3}
state() { { echo "### $1 $(date -u)"; ethtool -g enp5s0np0 | sed -n '/Current/,$p' | grep -E '^RX:'; cat /sys/class/net/enp5s0np0/queues/rx-0/rps_cpus; free -m | sed -n 2p; ip -d link show enp5s0np0 | grep -E 'prog/xdp|xdpoffload|xdp ' | head -1 | cut -c1-90; sudo -n bpftool net show dev enp5s0np0 | sed -n 2p; ethtool -S enp5s0np0 | grep -E 'rx_tls_decrypted'; } >> state_log.txt 2>&1; }
config() { name=$1; mode=$2
  mkdir -p raw; : > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err
  $XC detach; sleep 1
  LC_ALL=C mpstat -P ALL 1 660 > raw/mpstat.txt &
  sudo -n python3 sampler2.py 660 "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" &
  sleep 45
  if [ "$mode" != none ]; then free -m | sed -n 2p >> state_log.txt; $XC attach $mode >> raw/attach.txt 2>&1 || echo "ATTACH_FAIL $name" >> run_errors.txt; fi
  state $name; sleep 15
  for s in "1g_1518 1000 1518 1" "2g5_1518 2500 1518 1" "5g_1518 5000 1518 1" "5g5_1518 5500 1518 1" "64b_500k 256 64 1"; do set -- $s; ./run_step.sh $1 $2 60 $3 $4; sleep 25; done
  ./run_step.sh 3t_1518 1730 60 1518 "1 2 3"; sleep 25
  [ "$mode" != none ] && { $XC stats > raw/xdp_stats.txt 2>&1; }
  $XC detach; state ${name}_kraj; wait; mv raw "$name"
}
for r in $(seq 1 $REPS); do
  config r${r}_bez_programa none
  config r${r}_native native
  config r${r}_offload offload
done
echo DONE
