#!/bin/bash
# xdpctl.sh attach offload|native|generic [objekat] | detach | stats | policy TENANT PROCENAT
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; DEV=enp5s0np0; P=/sys/fs/bpf/mpc; OBJ="$D/xdp_tenant.o"
hex32() { printf '%02x %02x %02x %02x' $(( $1 & 255 )) $(( ($1>>8) & 255 )) $(( ($1>>16) & 255 )) $(( ($1>>24) & 255 )); }
detach() { for m in xdpoffload xdpdrv xdpgeneric; do sudo -n ip link set dev $DEV $m off 2>/dev/null || true; done; sudo -n rm -rf $P; }
case "$1" in
attach)
    mode=$2; OBJ=${3:-$OBJ}
    rx=$(ethtool -g $DEV | sed -n '/Current/,$p' | awk '/^RX:/{print $2; exit}')
    if [ "$mode" != offload ] && [ "${rx:-0}" -gt 32768 ]; then
        echo "ODBIJENO: $mode sa RX prstenom $rx izaziva OOM na ovom serveru (5. 11. 2026). Prvo smanji prstenove." >&2; exit 3
    fi
    detach; sudo -n mkdir -p $P
    case $mode in
      offload) sudo -n bpftool prog load "$OBJ" $P/prog type xdp dev $DEV pinmaps $P; m=xdpoffload ;;
      native)  sudo -n bpftool prog load "$OBJ" $P/prog type xdp pinmaps $P; m=xdpdrv ;;
      generic) sudo -n bpftool prog load "$OBJ" $P/prog type xdp pinmaps $P; m=xdpgeneric ;;
    esac
    for n in 1 2 3; do sudo -n bpftool map update pinned $P/tenant_map key 10 10 $n 0 value $n 0 0 0; done
    sudo -n ip link set dev $DEV $m pinned $P/prog
    ip -d link show $DEV | grep -E 'prog/xdp|xdp' | head -3
    ;;
detach) detach ;;
stats) sudo -n bpftool map dump pinned $P/tenant_stats -j | python3 -c '
import json,sys
for e in json.load(sys.stdin):
    k=int(e["key"][0],16); v=[int(x,16) for x in e["value"]]
    w=[int.from_bytes(bytes(v[i:i+8]),"little") for i in range(0,32,8)]
    if any(w): print("tenant",k,"pass_pkts",w[0],"pass_bytes",w[1],"drop_pkts",w[2],"drop_bytes",w[3])' ;;
policy) # procenat odbacivanja za tenanta
    p=$(python3 -c "print(int(min($3,100)/100*0xffffffff))")
    sudo -n bpftool map update pinned $P/tenant_policy key $2 0 0 0 value hex $(hex32 $p) ;;
esac
