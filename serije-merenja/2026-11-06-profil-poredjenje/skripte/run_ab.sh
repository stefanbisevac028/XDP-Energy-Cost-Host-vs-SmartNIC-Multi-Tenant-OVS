#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
# A/B bez XDP programa: novi profil (4096, RPS 0000), pa stari (262144, RPS ffff, adaptivni coalescing), pa povratak na novi.
# Native i offload propustanje se ovde ne pokrecu.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"; N=~/server-lab/mpc-host-smartnic; DEV=enp5s0np0
restore() { "$N/infra/up.sh" > restore_up.txt 2>&1; echo "up_rc=$?" >> restore_up.txt; sleep 12; timeout 70 "$N/infra/verify.sh" > restore_verify.txt 2>&1; echo "verify_rc=$?" >> restore_verify.txt; }
trap restore EXIT
state() { { echo "### $1 $(date -u)"; ethtool -i $DEV | grep firmware; ethtool -g $DEV | sed -n '/Current/,$p' | grep -E '^(RX|TX):'; ethtool -c $DEV | grep -E 'Adaptive|^rx-usecs:|^rx-frames:'; cat /sys/class/net/$DEV/queues/rx-0/rps_cpus; ip link show $DEV | grep -oE 'qlen [0-9]+'; free -m | sed -n 2p; echo "xdp=$(ip -d link show $DEV | grep -c prog/xdp)"; } >> state_log.txt 2>&1; }
config() { name=$1
  mkdir -p raw; : > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err
  state ${name}_pocetak
  LC_ALL=C mpstat -P ALL 1 700 > raw/mpstat.txt &
  sudo -n python3 sampler2.py 700 "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" &
  sleep 60
  for s in "1g_1518 1000 1518 1" "2g5_1518 2500 1518 1" "5g_1518 5000 1518 1" "5g5_1518 5500 1518 1" "64b_500k 256 64 1"; do set -- $s; ./run_step.sh $1 $2 60 $3 $4; sleep 30; done
  ./run_step.sh 3t_1518 1730 60 1518 "1 2 3"; sleep 30
  state ${name}_kraj
  wait; mv raw "$name"
}
config profil_novi_4096_rps0
sudo -n systemctl restart network-interface-optimization.service
sudo -n ethtool -C $DEV adaptive-rx on adaptive-tx on 2>&1 | grep -v 'no coalesce' ; sleep 5
config profil_stari_262144_rpsffff
echo DONE
