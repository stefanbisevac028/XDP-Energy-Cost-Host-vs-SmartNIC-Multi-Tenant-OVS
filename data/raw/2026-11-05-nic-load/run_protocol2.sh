#!/bin/bash
# Nastavak: brzine koje TRex stvarno postize, da trajanje koraka ostane 60 s.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"
TOTAL=720
mkdir -p raw; : > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err
LC_ALL=C mpstat 1 $TOTAL > raw/mpstat.txt &
sudo -n python3 sampler2.py $TOTAL "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" &
sleep 120
./run_step.sh r2_5g5_1518 5500 60 1518 1; sleep 30
./run_step.sh r2_64b_500k 256 60 64 1; sleep 30
./run_step.sh r2_3t_1518 3260 60 1518 "1 2 3"; sleep 30
./run_step.sh r2_3t_64b 256 60 64 "1 2 3"; sleep 30
wait
echo DONE
