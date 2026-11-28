# XDP-Energy-Cost-Host-vs-SmartNIC-Multi-Tenant-OVS

Measurement data from the three-tenant campaign of 27/28 November 2026: the same per-tenant XDP program in three places (generic XDP in the kernel, native XDP in the `nfp` driver, XDP offload on a Netronome NFP SmartNIC), with the same drop ratio of 0, 10, ..., 100 % for all three tenants, at 64 B and 1400 B frames. The dataset is meant for building an MPC controller that places packet processing between the host and the SmartNIC.

The full plan, figures and conclusions are in [`docs/plan-i-rezultati-merenja.pdf`](docs/plan-i-rezultati-merenja.pdf) (Serbian). File names and column names are in Serbian.

    git clone https://github.com/stefanbisevac028/XDP-Energy-Cost-Host-vs-SmartNIC-Multi-Tenant-OVS.git

## Setup

| | |
|---|---|
| Server | Linux bridge `main-bridge` on a Netronome NFP (`enp5s0np0`, firmware `bpf-2.0.6.124`, patched `nfp.ko`), tenants svc1 (10.10.10.101), svc2 (10.10.10.102), svc3 (10.10.10.103) in containers; one RX queue and one core (CPU0) for networking |
| XDP program | classifies by destination IP and drops the configured percentage per tenant; modes `kernel` (generic), `driver` (native), `offload` |
| Generator | one TRex instance (`trex1`, one port), one UDP flow per tenant, direct 10G link |

## Protocol of one measurement

1. Switch the processing place and set the drop ratio (same for all tenants).
2. 60 s pause without traffic (recorded).
3. Traffic: the generator sends a 60 s flow to each service; svc1 starts at 0 s, svc2 at 10 s, svc3 at 20 s (80 s in total). Each flow ramps up by 10 kpps every 5 s to 100 kpps and stays there. The total peaks at 280 kpps at 55-60 s, above the single-core saturation (about 205-240 kpps).

11 drop levels x 3 places = 33 measurements per frame size, 66 in total.

## Layout

| Path | Content |
|---|---|
| `data/tenanti-64B/`, `data/tenanti-1400B/` | one campaign each, split per measurement: `<level>/<place>/` with `level` = `000_baseline`, `010_odbacivanje` ... `100_odbacivanje` and `place` = `1_kernel`, `2_drajver` (native), `3_kartica` (offload) |
| `.../<level>/<place>/server.csv` | server, 1 row per second from the start of the pause to the end of traffic (~144 s, 175 columns) |
| `.../<level>/<place>/generator.jsonl` | generator: `event` rows (start/stop per tenant) and 1 row per second with `svcN_target_pps`, `target_pps`, `trex_pps`, `wire_tx_pps` (~81 s) |
| `.../<level>/<place>/vreme.json` | epoch times: pause start, traffic start, end |
| `data/tenanti-*/README.md`, `parametri.json`, `events.jsonl`, `meta.json` | campaign parameters, all events, system snapshot (kernel, NIC firmware, rings, coalescing) |
| `data/raw/tenanti-64B/`, `data/raw/tenanti-1400B/` | the whole recording of each campaign (`samples.csv`, `events.jsonl`, `meta.json`, `sampler.log`) |
| `results/` | tables behind the figures in the PDF: `*_nivoi.dat` (per drop level, means in the saturation window 45-60 s and over the traffic 0-80 s), `*_tok_*.dat` (time series at 0, 30, 60 %), `*_tenanti.dat`, `*_pocetak.dat`, `*_generator.dat` (generator dips) |
| `docs/plan-i-rezultati-merenja.pdf` | plan, results and conclusions |

## Main columns in `server.csv`

| Column | Meaning |
|---|---|
| `t_epoch`, `mode`, `policy_drop_pct` | time, processing place, drop ratio |
| `wire_rx_pps` | packets that reached the server NIC |
| `svc_rx_all_pps`, `svcN_rx_pps` | packets delivered to all tenants / to tenant N |
| `drop_xdp_all_pps`, `xdp_svcN_drop_pps` | dropped on purpose by the XDP program |
| `drop_nic_pps`, `drop_host_all_pps`, `drop_all_pps`, `drop_rate_all_pct` | NIC ring drops, kernel/veth drops, all drops, drop rate |
| `busy_cpu0_pct`, `pkt_cpu0_pct`, `busy_total_pct` | real core utilisation (APERF/MPERF) and the packet-processing part |
| `cpu_pkg_W`, `cpu_core_W` | CPU package and core power (RAPL) |
| `nic_W`, `nic_temp_C` | NFP power and temperature (hwmon) |
| `tdie_C`, `freq_mean_MHz` | CPU temperature (k10temp) and mean frequency |
| `*_total` | raw counters, so rates can be recomputed |

Columns without a tenant suffix (`svc_rx_pps`, `drop_xdp_pps`, `drop_pps` ...) refer to svc1 only; the per-tenant and `_all` columns are at the end of each row.

## Known limitations

- One run per combination, no repetitions.
- The generator (TRex with `af_packet`) occasionally sends less than 90 % of the target for a few seconds (on average 4 of 78 s per measurement, at all rates). Use `wire_rx_pps` as the real input.
- Power is CPU package (RAPL) and NIC (hwmon); wall power was not measured.

## License

Data in `data/` and `results/`: CC BY 4.0 (`data/LICENSE`). Everything else: MIT (`LICENSE`).

The earlier content of this repository (phase 1 with OVS, scripts, driver patch) is still available in the git history (commit `78a57c3`).
