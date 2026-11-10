#!/bin/bash
# Vraca originalni nfp modul iz /lib/modules i proverava infrastrukturu. Firmware ostaje bpf.
# Kopija iz nfp-patch-2026-11-06; jedina izmena: putanje relativno od korena ovog foldera.
N="$(cd "$(dirname "$0")/.." && pwd)"
$N/xdp/xdpctl.sh detach 2>/dev/null
sudo -n modprobe -r nfp; sudo -n modprobe nfp
for _ in $(seq 60); do ethtool -i enp5s0np0 >/dev/null 2>&1 && break; sleep 1; done
"$N/infra/up.sh" > /tmp/rb_up.txt 2>&1; echo up_rc=$?; sleep 12; timeout 70 "$N/infra/verify.sh" 2>&1 | tail -1
modinfo -F srcversion nfp; cat /sys/module/nfp/srcversion; ethtool -i enp5s0np0 | grep firmware
