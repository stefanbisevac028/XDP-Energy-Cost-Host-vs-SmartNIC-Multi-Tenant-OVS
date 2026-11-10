#!/bin/bash
# Provera sa servera: privremeni netns na br-tier0 po tenantu, ping i kratak iperf3 ka svcN. Sve se uklanja na kraju.
set -uo pipefail
rc=0
cleanup() { for n in 1 2 3; do sudo -n ovs-vsctl --if-exists del-port br-tier0 mpcv$n; sudo -n ip link del mpcv$n 2>/dev/null; sudo -n ip netns del mpcv$n 2>/dev/null; done; }
trap cleanup EXIT
for n in 1 2 3; do
  ip=10.10.$n.101; addr=$(docker exec svc$n ip -4 -br addr show eth0 | awk '{print $3}'); mac=$(docker exec svc$n cat /sys/class/net/eth0/address)
  sudo -n ip netns add mpcv$n; sudo -n ip link add mpcv$n type veth peer name mpcv$n-c netns mpcv$n
  sudo -n ip -n mpcv$n link set mpcv$n-c name eth0; sudo -n ip -n mpcv$n addr add 10.10.$n.200/24 dev eth0; sudo -n ip -n mpcv$n link set eth0 up; sudo -n ip -n mpcv$n link set lo up
  sudo -n ip link set mpcv$n up; sudo -n ovs-vsctl add-port br-tier0 mpcv$n
  sleep 1
  loss=$(sudo -n ip netns exec mpcv$n ping -c 3 -W 2 -q $ip | grep -oE '[0-9.]+% packet loss')
  gbps=$(sudo -n ip netns exec mpcv$n timeout 15 iperf3 -c $ip -t 2 -J 2>/dev/null | python3 -c 'import json,sys;print(round(json.load(sys.stdin)["end"]["sum_received"]["bits_per_second"]/1e9,1))' 2>/dev/null)
  x=$(( n % 3 + 1 ))
  cross=$(sudo -n ip netns exec mpcv$n ping -c 1 -W 1 -q 10.10.$x.101 2>&1 | tail -1 | cut -c1-40)
  echo "svc$n addr=$addr mac=$mac ping=[$loss] iperf3=${gbps:-FAIL} Gb/s | ka 10.10.$x.101: $cross"
  [ "$addr" = "$ip/24" ] && [ "$loss" = "0% packet loss" ] && [ -n "$gbps" ] || rc=1
done
[ $rc = 0 ] && echo "[OK] svi tenanti odgovaraju" || echo "[GRESKA] neki tenant ne odgovara"
exit $rc
