#!/bin/bash
# run_step.sh NAME MBPS DUR FRAME TENANTS: jedan TRex korak na sva tri tenanta. Kopija iz merenja-1; jedina izmena: stop_trex.py je u ../generator/
D="$(cd "$(dirname "$0")" && pwd)"; name=$1; mbps=$2; dur=$3; frame=$4; tenants=$5
RAW="${RAW:-$D/raw}"; KEY="${KEY:-$HOME/.ssh/id_ed25519_nsovs}"; TG="${TG:-stefan@192.168.0.61}"
snap() { { echo "### $1 $(date +%s.%N)"; sudo -n ethtool -S enp5s0np0 | grep -E 'rx|dev_' ; for n in $tenants; do echo "svc$n rx_packets=$(docker exec svc$n cat /sys/class/net/eth0/statistics/rx_packets) rx_dropped=$(docker exec svc$n cat /sys/class/net/eth0/statistics/rx_dropped)"; done; } >> "$RAW/ethtool_snapshots.txt"; }
snap "$name start"
echo "$name,start,$(date +%s.%N),$mbps,$frame,$tenants" >> "$RAW/events.csv"
T_START=$(date +%s)
cmd=""
for n in $tenants; do cmd+="docker exec trex$n python3 /opt/trex/trex_bw.py 10.10.$n.11 10.10.$n.101 $mbps $dur $frame & "; done
timeout $((dur+40)) ssh -n -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$TG" "$cmd wait" 2>>"$RAW/trex.err" | sed "s/^/{\"step\":\"$name\",\"r\":/; s/\$/}/" >> "$RAW/trex_results.jsonl"
if ! grep -q "\"step\":\"$name\"" "$RAW/trex_results.jsonl" && [ "$(( $(date +%s) - T_START ))" -lt 20 ]; then sleep 5; echo "$name retry" >> "$RAW/trex.err"; timeout $((dur+40)) ssh -n -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$TG" "$cmd wait" 2>>"$RAW/trex.err" | sed "s/^/{\"step\":\"$name\",\"r\":/; s/\$/}/" >> "$RAW/trex_results.jsonl"; fi
for n in $tenants; do ssh -i "$KEY" -o BatchMode=yes "$TG" "docker exec -i trex$n python3 -" < "$D/../generator/stop_trex.py" >/dev/null 2>>"$RAW/trex.err"; done
echo "$name,end,$(date +%s.%N),$mbps,$frame,$tenants" >> "$RAW/events.csv"
snap "$name end"
