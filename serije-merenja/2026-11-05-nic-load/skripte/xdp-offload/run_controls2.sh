#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
# Uporediva merenja na bpf firmware-u, sa podesavanjima kao posle pokretanja sistema (RPS, prstenovi 262144, txqueuelen).
# Firmware se ovde ne menja.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"
XC=~/server-lab/mpc-host-smartnic/03-implementacija/xdp/xdpctl.sh
tune_log() { { echo "### $1 $(date -u)"; ethtool -i enp5s0np0 | grep firmware; ethtool -g enp5s0np0 | sed -n '/Current/,$p' | grep -E '^(RX|TX):'; ethtool -l enp5s0np0 | tail -4 | grep -E 'Combined|TX'; cat /sys/class/net/enp5s0np0/queues/rx-0/rps_cpus; ip link show enp5s0np0 | grep -oE 'qlen [0-9]+'; for i in $(grep -E 'enp5s0np0-rxtx-[0-3]$' /proc/interrupts | cut -d: -f1); do printf "%s " "$(cat /proc/irq/$i/smp_affinity_list)"; done; echo; ip -d link show enp5s0np0 | grep -E 'prog/xdp|xdp' | head -1 | cut -c1-90; } >> tuning_log.txt 2>&1; }
begin() { mkdir -p raw; : > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err; : > raw/xdp_stats.txt
  LC_ALL=C mpstat 1 "$1" > raw/mpstat.txt & sudo -n python3 sampler2.py "$1" "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" & }
finish() { wait; mv raw "$1"; }
stats() { { echo "### $1 $(date +%s.%N)"; $XC stats; } >> raw/xdp_stats.txt 2>&1; }
step() { ./run_step.sh "$@"; stats "$1"; sleep 30; }
all7() { step ${1}_1g_1518 1000 60 1518 1; step ${1}_2g5_1518 2500 60 1518 1; step ${1}_5g_1518 5000 60 1518 1; step ${1}_5g5_1518 5500 60 1518 1; step ${1}_64b_500k 256 60 64 1; step ${1}_3t_1518 1730 60 1518 "1 2 3"; step ${1}_3t_64b 128 60 64 "1 2 3"; }

# A: bpf firmware bez programa (osnova za poredjenje)
$XC detach; tune_log A_start
begin 800; sleep 120; all7 fw; tune_log A_end; finish ctl_A_bpf_noprog

# B: offload, odbacivanje na kartici, pa isti program u drajveru
begin 1600; sleep 60
$XC attach offload > raw/attach_offload.txt 2>&1; ip -d link show enp5s0np0 >> raw/attach_offload.txt; sudo -n bpftool net show dev enp5s0np0 >> raw/attach_offload.txt; sudo -n bpftool prog show pinned /sys/fs/bpf/mpc/prog >> raw/attach_offload.txt; tune_log B_offload
sleep 30
all7 of
$XC policy 1 50;  step of_drop50_1518 5500 60 1518 1
$XC policy 1 100; step of_drop100_1518 5500 60 1518 1; step of_drop100_64b 256 60 64 1
$XC policy 1 0
$XC attach native > raw/attach_native.txt 2>&1; ip -d link show enp5s0np0 >> raw/attach_native.txt; sudo -n bpftool net show dev enp5s0np0 >> raw/attach_native.txt; tune_log B_native; sleep 15
step nat_5g5_1518 5500 60 1518 1; step nat_64b_500k 256 60 64 1
$XC policy 1 100; step nat_drop100_1518 5500 60 1518 1; step nat_drop100_64b 256 60 64 1; $XC policy 1 0
$XC detach; tune_log end
finish ctl_B_bpf_xdp
echo DONE
