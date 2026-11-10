# nfp-patch

Ispravka nfp drajvera (Linux 6.8, Ubuntu `Ubuntu-6.8.0-142.142`) potrebna za varijantu C (XDP offload) sa `XDP_PASS`.

- `nfp-tls-rx-flag.patch`: jedan uslov u RX putu drajvera (`nfd3/dp.c`). Bez njega drajver bit 8 RX opisa, koji kartica postavi posle offload `XDP_PASS`, tumaci kao "TLS desifrovano", pa kernel paket odbaci na veth-u. Detalji u `NFP-TLS-uzrok.md`.
- `src/nfp/`: izvor nfp drajvera iz `Ubuntu-6.8.0-142.142` sa primenjenom zakrpom (licenca u zaglavljima: GPL-2.0-only OR BSD-2-Clause).
- `build.log`: izlaz prevodjenja modula korisćenog u merenjima.
- `rollback-nfp.sh`: vraca originalni modul iz `/lib/modules`, pokrece `infra/up.sh` i `infra/verify.sh`. Firmware se ne menja.
- `test_delivery.sh`: kratka provera isporuke pri offload `XDP_PASS`.

Modul korišćen u merenjima: kernel `6.8.0-142-generic`, `srcversion` `DF25530EE3653E76DB075B3`, md5 `nfp.ko` `0e2d9d0388f63a990286b110b8ab978a` (original iz `/lib/modules`: `srcversion` `06DC3CE26F4C3B51CE3F8DD`).

Prevodjenje (potrebni `linux-headers-$(uname -r)` i gcc):

    cd nfp-patch/src/nfp
    make -C /lib/modules/$(uname -r)/build M=$PWD modules
    modinfo -F srcversion nfp.ko

Privremeno ucitavanje (vraca se sa `rollback-nfp.sh`; kernel postaje `tainted`):

    xdp/xdpctl.sh detach
    sudo modprobe -r nfp && sudo modprobe tls && sudo insmod nfp-patch/src/nfp/nfp.ko
