#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
# Isti protokol kao nic-load-2026-11-05, sa bpf firmware-om: mirovanje, offload koraci, ogranicavanje, native poredjenje.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"
XC=~/server-lab/mpc-host-smartnic/03-implementacija/xdp/xdpctl.sh
TOTAL=1660
mkdir -p raw; : > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err; : > raw/xdp_stats.txt
ev() { echo "$1,$2,$(date +%s.%N),0,0,0" >> raw/events.csv; }
stats() { { echo "### $1 $(date +%s.%N)"; $XC stats; } >> raw/xdp_stats.txt 2>&1; }
step() { ./run_step.sh "$@"; stats "$1"; sleep 30; }
$XC detach
LC_ALL=C mpstat 1 $TOTAL > raw/mpstat.txt &
sudo -n python3 sampler2.py $TOTAL "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" &
sleep 120
# offload, bez ogranicenja: cista obrada
ev idle_prog start; $XC attach offload > raw/attach_offload.txt 2>&1; ip -d link show enp5s0np0 >> raw/attach_offload.txt; sudo -n bpftool net show dev enp5s0np0 >> raw/attach_offload.txt; sudo -n bpftool prog show pinned /sys/fs/bpf/mpc/prog >> raw/attach_offload.txt
sleep 60; ev idle_prog end; stats idle_prog
step of_1g_1518 1000 60 1518 1
step of_2g5_1518 2500 60 1518 1
step of_5g_1518 5000 60 1518 1
step of_5g5_1518 5500 60 1518 1
step of_64b_500k 256 60 64 1
step of_3t_1518 1730 60 1518 "1 2 3"
step of_3t_64b 128 60 64 "1 2 3"
# ogranicavanje na kartici
$XC policy 1 50;  step of_drop50_1518 5500 60 1518 1
$XC policy 1 100; step of_drop100_1518 5500 60 1518 1
step of_drop100_64b 256 60 64 1
$XC policy 1 0
# isti program u drajveru
$XC attach native > raw/attach_native.txt 2>&1; ip -d link show enp5s0np0 >> raw/attach_native.txt; sudo -n bpftool net show dev enp5s0np0 >> raw/attach_native.txt
stats native_start; sleep 15
step nat_5g5_1518 5500 60 1518 1
step nat_64b_500k 256 60 64 1
$XC policy 1 100; step nat_drop100_64b 256 60 64 1
$XC policy 1 0
# bez programa, bpf firmware
$XC detach; sleep 15
step fw_5g5_1518 5500 60 1518 1
step fw_64b_500k 256 60 64 1
wait
$XC detach
echo DONE
