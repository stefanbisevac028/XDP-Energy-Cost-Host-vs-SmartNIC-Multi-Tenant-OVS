#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
# Proba isporuke: 500 Mb/s, 4 s, tri rezima. Izlaz: poslato, svc1, t0 tx_dropped, TLS brojac.
XC=~/server-lab/mpc-host-smartnic/03-implementacija/xdp/xdpctl.sh; KEY=~/.ssh/id_ed25519_nsovs
c() { echo "$(docker exec svc1 cat /sys/class/net/eth0/statistics/rx_packets) $(cat /sys/class/net/t0-ovs-1/statistics/tx_dropped) $(ethtool -S enp5s0np0 | awk '/rx_tls_decrypted_packets/{print $2}')"; }
send() { for a in 1 2 3 4 5 6; do o=$(ssh -n -i $KEY -o BatchMode=yes stefan@192.168.0.61 "docker exec trex1 python3 /opt/trex/trex_bw.py 10.10.1.11 10.10.1.101 500 4 1518" 2>/dev/null | tail -1); if echo "$o" | grep -q opackets; then echo "$o" | python3 -c 'import sys,json;print(json.load(sys.stdin)["opackets"])'; return 0; fi; sleep 3; done; echo 0; return 1; }
one() { n=$1; read a1 a2 a3 < <(c); s=$(send); read b1 b2 b3 < <(c); echo "$n poslato=$s svc1=$((b1-a1)) t0_drop=$((b2-a2)) tls=$((b3-a3))"; }
$XC detach; sleep 1; one bez_programa
$XC attach native >/dev/null 2>&1; sleep 2; one native; $XC detach; sleep 1
$XC attach offload >/dev/null 2>&1; sleep 2; one offload; $XC stats; $XC detach
