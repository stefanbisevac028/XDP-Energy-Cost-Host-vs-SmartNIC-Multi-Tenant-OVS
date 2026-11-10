# Zajednicko za izbor firmware-a. Bira se symlink-om koji drajver trazi pre podrazumevanog imena;
# fajlovi iz paketa linux-firmware se ne menjaju.
DEV=enp5s0np0; PCI=0000:05:00.0; FWDIR=/lib/firmware/netronome
LINK="$FWDIR/pci-$PCI.nffw.zst"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA="$HERE/../infra"
reload_driver() {
    for m in xdpoffload xdpdrv xdpgeneric; do sudo -n ip link set dev $DEV $m off 2>/dev/null || true; done
    sudo -n modprobe -r nfp
    sudo -n modprobe nfp
    for _ in $(seq 60); do ip link show $DEV >/dev/null 2>&1 && ethtool -i $DEV >/dev/null 2>&1 && break; sleep 1; done
    ethtool -i $DEV | grep -E 'firmware-version'
}
apply_tuning() { # merni profil, vidi ../infra/PROFILE.md
    sudo -n ethtool -L $DEV combined 4 tx 12 2>&1 | grep -v 'no channel parameters changed' || true
    sudo -n ethtool -G $DEV rx 4096 tx 4096 2>&1 | grep -v 'no ring parameters changed' || true
    sudo -n ethtool -C $DEV adaptive-rx off adaptive-tx off rx-usecs 50 rx-frames 64 tx-usecs 50 tx-frames 64 2>&1 | grep -v 'no coalesce parameters changed' || true
    sudo -n ip link set dev $DEV txqueuelen 1000 up
    for q in /sys/class/net/$DEV/queues/rx-*/rps_cpus; do echo 0 | sudo -n tee "$q" >/dev/null; done
    while read -r name cpus; do
        irq=$(grep -E " $name\$" /proc/interrupts | cut -d: -f1 | tr -d ' ')
        [ -n "$irq" ] && echo "$cpus" | sudo -n tee /proc/irq/$irq/smp_affinity_list >/dev/null
    done < "$HERE/irq-affinity-before.txt"
}
bring_up() {
    apply_tuning
    "$INFRA/up.sh" | tail -6
    sleep 12
    "$INFRA/verify.sh"
}
