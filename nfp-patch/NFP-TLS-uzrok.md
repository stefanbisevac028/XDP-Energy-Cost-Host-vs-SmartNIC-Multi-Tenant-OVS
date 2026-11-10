# Zašto XDP_PASS iz offload-a ne stiže do tenanta (6. 11. 2026)

Izmena nije primenjena. Ovo je nalaz i predlog.

## Lanac
1. **Kartica:** kad offload program vrati `XDP_PASS`, RX deskriptor stiže sa postavljenim bitom 8.
2. **Drajver (`nfd3/dp.c`, red 1103, Linux 6.8):** bit 8 je `PCIE_DESC_RX_DECRYPTED`. Drajver ga proverava bez ikakvog uslova:
   ```c
   #ifdef CONFIG_TLS_DEVICE
   if (rxd->rxd.flags & PCIE_DESC_RX_DECRYPTED) {
       skb->decrypted = true;
       r_vec->hw_tls_rx++;
   }
   #endif
   ```
3. **Kernel (`include/net/sock.h`, red 2871):** pri slanju na sledeći uređaj, paket sa `skb->decrypted` i bez socketa se odbacuje uz poruku `unencrypted skb with no associated socket - dropping`. To se desi kad OVS šalje paket na `t0-ovs-1`.

## Dokazi
- Proba sa 164.691 paketom: `rx_tls_decrypted_packets` +164.692, `bpf_pass_pkts` +164.692, `t0-ovs-1` `tx_dropped` +164.649, `svc1` +43.
- Isti program u drajveru i rad bez programa: `rx_tls_decrypted_packets` +0, stižu svi paketi.
- `rx_tls_decrypted_packets` je `hw_tls_rx`, a on se uvećava samo u kodu iznad. Dakle bit 8 je stvarno postavljen u deskriptoru.
- `tls-hw-rx-offload` je `off [fixed]`, pa kartica u ovom režimu ne radi TLS.
- `CONFIG_TLS_DEVICE=y` u kernelu servera.

## Šta je zaključak, a šta pretpostavka
**Utvrđeno:** bit 8 je postavljen, drajver ga bezuslovno tumači kao TLS, a kernel zato odbacuje paket pri slanju.

**Pretpostavka (izvor firmware-a nije javan):** BPF firmware 2.0.6.124 je u `linux-firmware` dodat 8. 10. 2018, a TLS RX kod u drajver je dodat kasnije (po sećanju 2019). Moguće je da firmware taj bit koristi za nešto drugo, pa je drajver kasnije isti bit dobio novo značenje.

Isti kod je i u Linuxu 6.12, 6.18 i `master`, pa novi kernel ne bi pomogao.

Greška je verovatno ostala neprimećena jer paket koji ide lokalnom socketu ne prolazi ovu proveru; pogađa tek prosleđivanje. To je zaključak iz koda, nije testirano.

## Predlog popravke
Jedan uslov u `drivers/net/ethernet/netronome/nfp/nfd3/dp.c`, da se bit poštuje samo kad je TLS RX offload stvarno uključen:
```c
if ((rxd->rxd.flags & PCIE_DESC_RX_DECRYPTED) &&
    (netdev->features & NETIF_F_HW_TLS_RX)) {
```

**Postupak, ako bude odobren:**
1. Preuzeti Ubuntu izvor za `6.8.0-142` (ne upstream 6.8, zbog mogućih razlika) i izgraditi samo `nfp.ko` u `~/server-lab/mpc-host-smartnic/`. Headers i `build-essential` su već instalirani, Secure Boot je isključen.
2. Probno, bez trajne izmene: `modprobe -r nfp`, `insmod` izmenjenog modula, `infra/up.sh`. To je reset kartice i kratak prekid saobraćaja. Originalni modul ostaje na disku, a restart ili `modprobe -r nfp; modprobe nfp` ga vraća.
3. Provera: `svc1` prima sve pakete u offload režimu, `rx_tls_decrypted_packets` ne raste, `tx_dropped` na `t0-ovs-1` ne raste.
4. Tek onda ponoviti offload merenja, jer sadašnji rezultati za propuštanje ne važe.
5. Trajno postavljanje (`/lib/modules/.../updates`) je posebna odluka. Modul treba ponovo graditi posle svake nadogradnje kernela, a nepotpisan modul će označiti kernel kao `tainted`.

## Rizici
- Ako firmware bit koristi za nešto što drajver mora da poštuje, izmena to ne bi rešila, ali proba bi to pokazala.
- Rezultat bi važio za izmenjen drajver, što treba navesti u radu. Vredi prijaviti i upstream.
- Sa popravkom se može pokazati da offload propuštanje štedi malo ili ništa, jer paket i dalje prolazi OVS i veth.

## Bez izmene drajvera
Nisam našao način: oznaka se postavlja pre OVS-a, a `tls-hw-rx-offload` je fiksiran. Alternativa je da kartica samo odbacuje i broji, a propušteni saobraćaj ostane bez ove provere na kartici.
