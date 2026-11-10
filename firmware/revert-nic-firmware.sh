#!/bin/bash
# Vraca nic firmware (uklanja symlink, ponovo ucitava drajver) i podize mpc-host-smartnic infrastrukturu.
#   ./revert-nic-firmware.sh --dry-run   samo prikaze sta bi uradio
set -euo pipefail
source "$(dirname "$0")/fw-common.sh"
if [ "${1:-}" = "--dry-run" ]; then
    echo "uklonio bih: $(ls -la "$LINK" 2>/dev/null || echo "$LINK (ne postoji)")"
    echo "drajver bi tada nasao: $(ls -la "$FWDIR/nic_AMDA0099-0001_2x10.nffw.zst")"
    echo "infrastruktura: $(ls "$INFRA/up.sh" "$INFRA/verify.sh" | tr '\n' ' ')"
    echo "IRQ afinitet: $(wc -l < "$HERE/irq-affinity-before.txt") redova"
    exit 0
fi
sudo -n rm -f "$LINK"
reload_driver
bring_up
