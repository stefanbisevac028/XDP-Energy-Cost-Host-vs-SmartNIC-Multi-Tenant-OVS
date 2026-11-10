# Parametri serije merenja merenje-2 (ranije iteracija 1b, 8. 11. 2026)

Ponavljanje merenja-1 (`../merenje-1/PARAMETRI.md`) sa novim samplerom, da bi se proverilo da li se nagli pad snage izmedju 25 i 50 % odbacivanja poklapa sa promenom frekvencije ili C-stanja jezgara.

**Isto kao merenje-1:** firmware `bpf-2.0.6.124`, merni profil iz `docs/PROFILE.md` (prstenovi 4096/4096, RPS `0000`, 4 reda, IRQ `rxtx-N` na CPU N, coalescing 50 µs / 64 bez adaptivnog rezima, `txqueuelen` 1000), isti XDP objekat (`xdp/xdp_tenant.o`, md5 `32162a5c48c493819ee70e57392befaf`), iste brzine (1518 B: 3 x 1666.7 Mb/s; 64 B: 3 x 85.33 Mb/s), 3 tenanta, 25 s mirovanja i 60 s koraka, isti prozor analize. Drajver: none, A i B sa originalnim `nfp` (`06DC3CE26F4C3B51CE3F8DD`); blok C sa izmenjenim `nfp-patch/build/nfp.ko` (`DF25530EE3653E76DB075B3`), posle bloka `nfp-patch/rollback-nfp.sh`, uz `trap` na EXIT, INT, TERM i HUP.

**Razlike:**
- 3 ponavljanja umesto 5 (96 tacaka, oko 3 h).
- Seme redosleda `2000 + r` (merenje-1: `1000 + r`), redosled u `redosled_rN.txt`.
- `scripts/merenje/sampler4.py`: sve kolone `sampler3.py` (isti redosled), plus po logickom jezgru APERF i MPERF (MSR 0xE8 i 0xE7), `scaling_cur_freq` i za svako cpuidle stanje (POLL, C1, C2) kumulativno vreme i broj ulazaka.
- `scripts/analiza/analyze_point4.py`: kolone `analyze_point.py` plus `f_eff_rx_MHz`, `f_eff_sva_MHz`, `f_cur_rx_MHz`, `c0_rx_pct`, `c0_sva_pct`, `c1_rx_pct`, `c2_rx_pct`, `c2_sva_pct`, `c2_ulazaka_rx_po_s` i `po_jezgru` (za CPU 0-3: frekvencija MHz / C0 % / C2 %). RX jezgra su CPU 0-3. f_eff = 3700 MHz x dAPERF/dMPERF; C0 = dMPERF / (3700 MHz x dt).

**Provera samplera** (`scripts/merenje/test_sampler4.sh`, 8. 11. 08:40 UTC, `data/raw/2026-11-08-test-sampler4/`): u mirovanju RX jezgra su 98 % u C2, C0 oko 1 %; jedno zauzeto jezgro daje MPERF 3693 MHz (potvrdjuje F0 = 3700 MHz) i APERF 4211 MHz (boost); propustanje bez programa (1518 B, 5 Gb/s) 37,6 W, aktivna RX jezgra oko 60 % u C0 na oko 3,3 GHz.

**Izlaz:** `data/raw/merenje-2/<rN>_<cfg>_<drop>_<velicina>/`, `rezultati.csv`, `campaign.log`, `state_log.txt`, `verify.log`, `rollback.log`. Agregat: `scripts/analiza/agregat_merenje2.py`.

**Zaustavljanje i ogranicenja:** kao merenje-1 (RAM < 1 GB, attach/policy, TRex, verify/up, profil, firmware, analiza). Firmware, `/etc/sysctl.d`, servisi, `lab.env`, `common.sh`, ns-ovs-isolation i NIP se ne menjaju. Na .61 se TRex samo pokrece.

**Napomena:** `infra/up.sh` iz ovog foldera ponovo pravi kontejnere, pa OvS kontejneri posle serije merenja citaju `flows.txt` iz `mpc-host-smartnic-new/infra/2 - Setup Lab/` (sadrzaj isti kao u starom folderu).

**Izvrsenje:** 8. 11. 2026, 08:44-12:01 UTC, 96/96 tacaka, `rc=0`, na kraju originalni drajver i firmware `bpf-2.0.6.124`. Jedan prekid u 09:12 (pre prvog bloka C): `firmware/irq-affinity-before.txt` nije bio kopiran u novi folder, pa je `up.sh` pao posle ucitavanja izmenjenog drajvera; kampanja je vratila original (verify OK), fajl je kopiran, kampanja je nastavljena u 09:14, a 14 gotovih tacaka je zadrzano. Zapisano u `campaign.log`.

**Aktivna RX jezgra:** u svim tackama sa saobracajem softirq je na CPU 0, 1 i 3 (red 2 nema tok), pa `agregat_merenje2.py` racuna i `f_akt_MHz`, `c0_akt_pct`, `c2_akt_pct` za ta tri jezgra (iz `po_jezgru`).

**Rezultat ukratko:** snaga se poklapa sa iteracijom 1 u okviru 0,5 W (osim C pri 100 %: 11,4 prema 10,3 W). Pad snage izmedju 25 i 50 % odbacivanja (B i C) poklapa se sa prelaskom aktivnih RX jezgara na najnize P-stanje (2,2 GHz; P-stanja su 3,7 / 3,2 / 2,2 GHz). Od 50 do 90 % frekvencija ostaje 2,2 GHz, a smanjuje se samo C0. Samo C pri 100 % pusta jezgra u C2 bez budjenja (98,5 %), pa snaga pada na mirovanje.
