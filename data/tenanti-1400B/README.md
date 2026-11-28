# Kampanja tenanti-1400B

Nivoi odbacivanja: 0 10 20 30 40 50 60 70 80 90 100 % (0 = baseline), na tenantu: all (all = svi isto).
Mesta obrade: kernel driver offload. Okvir 1400 B, tokova po tenantu 1. Salje trex1, po jedan tok za svaki tenant.

Protokol jednog merenja: 60 s pauze bez saobracaja, pa smaknuto slanje: svc1 do 100000 pps od 0. s, svc2 do 100000 pps od 10. s, svc3 do 100000 pps od 20. s; svaki tenant salje 60 s.
Rampa: broj paketa svakog tenanta raste za 10000 pps svakih 5 s do zadatog (0 = odmah pun broj).

Struktura: <nivo>/<mesto>/
- server.csv: snimak sa servera (1 red u sekundi, od pocetka pauze do kraja slanja). Kolone po tenantu su na kraju reda:
  svcN_rx_pps (primio kontejner), xdp_svcN_drop_pps (odbacio XDP), svcN_drop_host_pps, svcN_policy_pct, i zbirne
  svc_rx_all_pps, drop_all_pps, drop_rate_all_pct. Ranije kolone (svc_rx_pps, drop_xdp_pps, drop_pps...) odnose se samo na svc1.
- generator.jsonl: redovi "event" (start/stop po tenantu) i 1 red u sekundi: svcN_target_pps, target_pps, trex_pps, wire_tx_pps.
- vreme.json: pocetak pauze, pocetak slanja, kraj.

events.jsonl i meta.json su iz celog snimanja (/home/stefan/mpc-paket-processing-placement/data/raw/20261127T232036_kampanja-tenanti-1400B).

Pregled:
- 000_baseline/1_kernel: server 144 s, generator 82 s
- 000_baseline/2_drajver: server 144 s, generator 82 s
- 000_baseline/3_kartica: server 144 s, generator 82 s
- 010_odbacivanje/1_kernel: server 144 s, generator 82 s
- 010_odbacivanje/2_drajver: server 144 s, generator 81 s
- 010_odbacivanje/3_kartica: server 144 s, generator 81 s
- 020_odbacivanje/1_kernel: server 144 s, generator 81 s
- 020_odbacivanje/2_drajver: server 144 s, generator 82 s
- 020_odbacivanje/3_kartica: server 144 s, generator 81 s
- 030_odbacivanje/1_kernel: server 144 s, generator 81 s
- 030_odbacivanje/2_drajver: server 144 s, generator 81 s
- 030_odbacivanje/3_kartica: server 144 s, generator 81 s
- 040_odbacivanje/1_kernel: server 144 s, generator 81 s
- 040_odbacivanje/2_drajver: server 144 s, generator 82 s
- 040_odbacivanje/3_kartica: server 144 s, generator 81 s
- 050_odbacivanje/1_kernel: server 144 s, generator 81 s
- 050_odbacivanje/2_drajver: server 144 s, generator 82 s
- 050_odbacivanje/3_kartica: server 144 s, generator 82 s
- 060_odbacivanje/1_kernel: server 144 s, generator 81 s
- 060_odbacivanje/2_drajver: server 144 s, generator 81 s
- 060_odbacivanje/3_kartica: server 145 s, generator 81 s
- 070_odbacivanje/1_kernel: server 145 s, generator 81 s
- 070_odbacivanje/2_drajver: server 144 s, generator 81 s
- 070_odbacivanje/3_kartica: server 144 s, generator 81 s
- 080_odbacivanje/1_kernel: server 144 s, generator 81 s
- 080_odbacivanje/2_drajver: server 144 s, generator 82 s
- 080_odbacivanje/3_kartica: server 144 s, generator 82 s
- 090_odbacivanje/1_kernel: server 144 s, generator 81 s
- 090_odbacivanje/2_drajver: server 144 s, generator 82 s
- 090_odbacivanje/3_kartica: server 144 s, generator 81 s
- 100_odbacivanje/1_kernel: server 144 s, generator 81 s
- 100_odbacivanje/2_drajver: server 144 s, generator 81 s
- 100_odbacivanje/3_kartica: server 145 s, generator 81 s
