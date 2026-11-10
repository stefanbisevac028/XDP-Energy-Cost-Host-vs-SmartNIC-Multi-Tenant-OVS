#!/bin/bash
# Ucitava bpf firmware za AMDA0099-0001 2x10 i ponovo podize infrastrukturu.
set -euo pipefail
source "$(dirname "$0")/fw-common.sh"
[ -e "$FWDIR/bpf/nic_AMDA0099-0001_2x10.nffw.zst" ] || { echo "nema bpf firmware-a"; exit 1; }
sudo -n ln -sfn bpf/nic_AMDA0099-0001_2x10.nffw.zst "$LINK"
reload_driver
bring_up
