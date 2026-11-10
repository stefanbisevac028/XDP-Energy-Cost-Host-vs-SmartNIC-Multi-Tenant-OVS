#!/bin/bash
# Protokol: 120 s mirovanje; koraci 60 s sa 30 s pauze; 180 s hladjenje.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"
TOTAL=1060
: > raw/fast_1hz.csv; : > raw/nfp_1hz.csv; echo "step,event,t_epoch,mbps,frame,tenants" > raw/events.csv; : > raw/trex_results.jsonl; : > raw/ethtool_snapshots.txt; : > raw/trex.err
LC_ALL=C mpstat 1 $TOTAL > raw/mpstat.txt &
MP=$!
sudo -n python3 sampler2.py $TOTAL "$D/raw/fast_1hz.csv" "$D/raw/nfp_1hz.csv" &
SM=$!
sleep 120
for s in "s1g_1518 1000" "s2g5_1518 2500" "s5g_1518 5000" "s7g5_1518 7500" "s9g8_1518 9800"; do set -- $s
  ./run_step.sh $1 $2 60 1518 1; sleep 30
done
./run_step.sh s64b_max 5000 60 64 1; sleep 30
./run_step.sh s9g8_1518_rep 9800 60 1518 1; sleep 30
# ako jedan TRex nije dosao blizu linka, jos jedan korak sa sva tri tenanta
ach=$(python3 -c "
import json
m=0
for l in open('raw/trex_results.jsonl'):
    j=json.loads(l)
    if j['step']=='s9g8_1518': m=j['r']['avg_tx_mbps_obytes']
print(int(m))")
if [ "${ach:-0}" -lt 8500 ]; then ./run_step.sh s3t_1518 3260 60 1518 "1 2 3"; sleep 30; fi
echo "koraci gotovi $(date +%s.%N); hladjenje do kraja uzorkovanja" 
wait $SM; wait $MP
echo DONE
