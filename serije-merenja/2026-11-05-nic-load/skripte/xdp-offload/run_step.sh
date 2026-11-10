#!/bin/bash
# run_step.sh NAME MBPS DUR FRAME TENANTS("1" ili "1 2 3")  -> TRex UDP preko postojece trex_bw.py; rezultat u trex_results.jsonl
D="$(cd "$(dirname "$0")" && pwd)"; name=$1; mbps=$2; dur=$3; frame=$4; tenants=$5
KEY="$HOME/.ssh/id_ed25519_nsovs"
snap() { { echo "### $1 $(date +%s.%N)"; sudo -n ethtool -S enp5s0np0 | grep -E 'rx|dev_' ; for n in $tenants; do echo "svc$n rx_packets=$(docker exec svc$n cat /sys/class/net/eth0/statistics/rx_packets) rx_dropped=$(docker exec svc$n cat /sys/class/net/eth0/statistics/rx_dropped)"; done; } >> "$D/raw/ethtool_snapshots.txt"; }
snap "$name start"
echo "$name,start,$(date +%s.%N),$mbps,$frame,$tenants" >> "$D/raw/events.csv"
cmd=""
for n in $tenants; do cmd+="docker exec trex$n python3 /opt/trex/trex_bw.py 10.10.$n.11 10.10.$n.101 $mbps $dur $frame & "; done
timeout $((dur+40)) ssh -n -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 stefan@192.168.0.61 "$cmd wait" 2>>"$D/raw/trex.err" | sed "s/^/{\"step\":\"$name\",\"r\":/; s/\$/}/" >> "$D/raw/trex_results.jsonl"
if ! grep -q "\"step\":\"$name\"" "$D/raw/trex_results.jsonl"; then sleep 5; echo "$name retry" >> "$D/raw/trex.err"; timeout $((dur+40)) ssh -n -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 stefan@192.168.0.61 "$cmd wait" 2>>"$D/raw/trex.err" | sed "s/^/{\"step\":\"$name\",\"r\":/; s/\$/}/" >> "$D/raw/trex_results.jsonl"; fi
for n in $tenants; do ssh -i "$KEY" -o BatchMode=yes stefan@192.168.0.61 "docker exec -i trex$n python3 -" < "$D/stop_trex.py" >/dev/null 2>>"$D/raw/trex.err"; done
echo "$name,end,$(date +%s.%N),$mbps,$frame,$tenants" >> "$D/raw/events.csv"
snap "$name end"
