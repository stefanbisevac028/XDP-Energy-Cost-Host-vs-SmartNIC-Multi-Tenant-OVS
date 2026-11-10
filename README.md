# XDP-Energy-Cost-Host-vs-SmartNIC-Multi-Tenant-OVS

Raw measurements, XDP program, patched Netronome `nfp` driver and analysis scripts for phase 1 of the study on MPC-based placement of per-tenant packet processing between the host and a SmartNIC. Phase 1 measures the same per-tenant XDP program in three places: **A** generic XDP (kernel stack), **B** native XDP (`nfp` driver) and **C** XDP offload (Netronome NFP), against a run without a program, with three tenants and per-tenant drop ratios of 0–100 %.

Comments and file names in the scripts are in Serbian.

    git clone https://github.com/stefanbisevac028/XDP-Energy-Cost-Host-vs-SmartNIC-Multi-Tenant-OVS.git

## Repository layout

| Path | Content |
|---|---|
| `xdp/` | XDP program `xdp_tenant.c`, `Makefile`, `xdpctl.sh` (attach generic/native/offload, per-tenant drop policy, counters, detach) |
| `nfp-patch/` | driver fix `nfp-tls-rx-flag.patch`, patched driver source `src/nfp/`, root-cause analysis, rollback script |
| `firmware/` | scripts that select the NFP `bpf` firmware (the firmware itself is not included) |
| `infra/` | server topology (`up.sh`, `verify.sh`, `down.sh`, `lab.env`), measurement profile (`PROFILE.md`), source of the OVS container image (`ovs-image/`) |
| `scripts/merenje/` | measurement series drivers (`run_merenje-1.sh`, `run_merenje-2.sh`, `run_step.sh`) and 1 Hz samplers (`sampler3.py`, `sampler4.py`) |
| `scripts/generator/` | TRex scripts run inside the generator containers (`trex_bw.py`, `stop_trex.py`, `trex_udp.py`); `trex-lab/` sets up the generator (image, OVS bridge, containers) |
| `scripts/analiza/` | per-point analysis, aggregation, final datasets, tables and figures |
| `serije-merenja/` | parameters (`PARAMETRI.md`) and scripts of each measurement series |
| `data/raw/` | raw data per series (1 Hz CSV, TRex JSON, ethtool and XDP counters, logs) |
| `data/obradjeno/` | per-series processed results (`rezultati.csv`, `agregat.csv`) |
| `data/final/` | final datasets F1 and F2 (see `data/final/README.md`) |
| `hw/` | hardware inventory and configuration dump of the server (serial numbers removed) |

Overview of all series and their validity: `data/README.md`.

## Platform

| | Server | Traffic generator |
|---|---|---|
| CPU, RAM | AMD Ryzen 7 2700X (8 cores / 16 threads), 7.7 GiB | Intel Core i3-9100F (4 cores) |
| NIC | Netronome Agilio CX 2x10GbE (AMDA0099-0001), `nfp` driver | Mellanox ConnectX EN 10GigE (MT26448), `mlx4_en` |
| OS | Ubuntu 24.04.4 LTS, kernel 6.8.0-142-generic | Ubuntu 22.04.5 LTS, kernel 5.15.0-198-generic |
| Software | clang 18.1.3, bpftool 7.4.0, gcc 13.3.0, Open vSwitch 3.3.9, Docker 29.1.3, Python 3.12.3, matplotlib 3.6.3 | TRex v3.06 (af_packet) in Docker, Open vSwitch 2.17.12 |

Direct 10 Gb/s link. Server: `enp5s0np0` → OVS `br-tier0` → veth → per-tenant OVS `ovs-N` → `svcN` (10.10.N.101/24), N = 1..3. Generator: `trexN` (10.10.N.11) → veth → OVS `br-trex` → `enp1s0`.

Measurement profile: 4 RX queues, rings 4096, RPS off, IRQ `rxtx-N` on CPU N, fixed coalescing 50 µs / 64 frames (`infra/PROFILE.md`).

## Reproducing the datasets, tables and figures (no hardware needed)

Requires Python 3 and matplotlib. From the repository root:

    python3 scripts/analiza/gubici_jedan_tok.py . data/obradjeno/2026-11-06-nfp-patch/gubici_jedan_tok.csv
    python3 scripts/analiza/final_dataset.py .                       # data/final/*.csv
    python3 scripts/analiza/tabele_f1.py .                           # results/tables/tabele_f1.tex
    python3 scripts/analiza/grafici_f1.py data/final/F1_agregat.csv  # results/figures/
    python3 scripts/analiza/fig_f1.py data/final/F1_agregat.csv      # results/figures/
    python3 scripts/analiza/grafici_stari.py .                       # results/figures/

Per-point results are computed from raw data with `scripts/analiza/analyze_point.py` (merenje-1) and `analyze_point4.py` (merenje-2), e.g.

    python3 scripts/analiza/analyze_point4.py data/raw/merenje-2/r1_B_25_1518 r1_B 25 1518

## Building the XDP program

    cd xdp && make        # clang -O2 -g -target bpf -I/usr/include/$(uname -m)-linux-gnu

## Patched `nfp` driver

The offload variant C with `XDP_PASS` needs a one-line fix in the `nfp` RX path (`nfp-patch/NFP-TLS-uzrok.md`). The patched source is in `nfp-patch/src/nfp/` (Ubuntu tag `Ubuntu-6.8.0-142.142`):

    cd nfp-patch/src/nfp && make -C /lib/modules/$(uname -r)/build M=$PWD modules

Module used in the measurements: kernel 6.8.0-142-generic, `srcversion` `DF25530EE3653E76DB075B3`, `nfp.ko` md5 `0e2d9d0388f63a990286b110b8ab978a`. The module is loaded only temporarily and replaced by the original afterwards (`nfp-patch/rollback-nfp.sh`).

## NIC firmware

Unmodified `bpf-2.0.6.124` from the Ubuntu package `linux-firmware` 20240318.git3b128b60-0ubuntu2.27: `/lib/firmware/netronome/bpf/nic_AMDA0099-0001_2x10.nffw.zst`, sha256 `be970e76ed1b81c0f5131ca7472d57abe169d7db4d4f2ff5e0e16e8df427815e`. It is selected with `firmware/use-bpf-firmware.sh` (symlink `pci-0000:05:00.0.nffw.zst`). The firmware is not redistributed here (Netronome Agilio firmware license).

## Traffic generator

TRex: project and source https://github.com/cisco-system-traffic-generator/trex-core (Cisco, TRex server under Apache-2.0 per the `LICENSE` file), version **v3.06** (tag `v3.06`, commit `46be64bedbe9d505dfb55099c38119d6e86267ca`). Binary archive used in this work: `https://trex-tgn.cisco.com/trex/release/v3.06.tar.gz`, md5 `5bf6f0b04ae846159f918e01943c0dfb` (official TRex release download, not included here).

`scripts/generator/trex-lab/` is the generator setup (run as root on the generator): `1 - Installation/install.sh` downloads that archive (if missing) and builds the image `trex-lab:v3.06`, `2 - Setup Lab/setup.sh` creates the OVS bridge `br-trex` with the 10G port, and `3 - Start Lab/start.sh` starts `trex1`–`trex3` (addresses and cores in `lab.env`). After `start.sh`, copy the traffic scripts into the containers:

    for n in 1 2 3; do docker cp scripts/generator/trex_bw.py trex$n:/opt/trex/; docker cp scripts/generator/trex_udp.py trex$n:/opt/trex/; done

## Running measurements (hardware needed)

    infra/up.sh && infra/verify.sh
    scripts/merenje/test_sampler4.sh
    cd scripts/merenje && tmux new -d -s merenje2 ./run_merenje-2.sh

The server topology uses the Docker images `server-lab/ovs:latest` (built from `infra/ovs-image/`) and `nicolaka/netshoot:latest`:

    docker build -t server-lab/ovs:latest infra/ovs-image

The generator is reached over SSH (`TG`, `KEY` environment variables in `scripts/merenje/run_step.sh`). `run_merenje-1.sh` and the scripts in `serije-merenja/` are kept as they were run and use the paths of an earlier working folder.

## License

Code: MIT (`LICENSE`). Data (`data/`, `hw/`): CC BY 4.0. `xdp/xdp_tenant.c`: GPL-2.0. Patched `nfp` driver (`nfp-patch/src/`, patch): GPL-2.0-only OR BSD-2-Clause, as upstream. Overview in `LICENSE.md`.
