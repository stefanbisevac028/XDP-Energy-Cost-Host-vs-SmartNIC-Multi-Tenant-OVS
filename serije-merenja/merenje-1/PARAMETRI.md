# Parametri serije merenja merenje-1 (ranije iteracija 1, faza 1, 7. 11. 2026)

**Sistem:** firmware `bpf-2.0.6.124` (ne menja se). Merni profil iz `infra/PROFILE.md`: prstenovi 4096/4096, RPS `0000`, 4 reda, IRQ `rxtx-N` na CPU N, coalescing fiksno 50 µs / 64 okvira, `txqueuelen` 1000. Profil i firmware se proveravaju pre svake tacke; ako nisu ispravni, kampanja staje.

**Drajver:** tacke none, A i B rade sa originalnim `nfp` (srcversion `06DC3CE26F4C3B51CE3F8DD`). Sve C tacke jednog ponavljanja su jedan blok, a za njega se ucitava izmenjen `nfp-patch-2026-11-06/src/nfp/nfp.ko` (`DF25530EE3653E76DB075B3`, potreban za XDP_PASS u offload-u). Posle bloka se vraca original preko `rollback-nfp.sh`. Posle svake promene drajvera se pokrecu `up.sh` i `verify.sh`. Na kraju i posle greske (`trap` na EXIT, INT, TERM i HUP, `die` na svakoj proveri) ucitava se original.

**Matrica:**

| Osa | Vrednosti |
|---|---|
| Konfiguracija | `none` (bez programa), A = generic XDP, B = native XDP, C = XDP offload |
| Odbacivanje (po tenantu, isto za sva 3) | 0, 25, 50, 90, 100 % (`xdpctl.sh policy`); `none` nema ovu osu (`na`) |
| Velicina | 1518 B: 3 x 1666.7 Mb/s (5 Gb/s ukupno, kao `5g_1518`); 64 B: 3 x 85.33 Mb/s (500 kpps ukupno, kao `64b_500k`) |
| Tenanti | 3 (svc1-3, 10.10.N.101), TRex trex1-3 istovremeno |
| Ponavljanja | 5 |

To je 32 tacke po ponavljanju (2 none + 30 XDP), ukupno 160.

**Redosled:** u svakom ponavljanju su 22 tacke bez C izmesane, a blok od 10 C tacaka (i on izmesan) ubacen je na slucajno mesto. Seme je `1000 + r`, a redosled je u `redosled_rN.txt`.

**Tacka:** XDP se odvaja, pokrece se `sampler3.py` (1 Hz), zatim attach i policy. Sledi 25 s mirovanja, koje sluzi i kao osnova snage i temperature kartice. Korak traje 60 s (`run_step.sh`, kopija iz `kampanja-faza1-2026-11-06` sa promenljivim izlaznim folderom). Brojaci programa se citaju pre i posle koraka, posle cega se XDP odvaja i sampler zaustavlja. Tacka traje oko 100 s. Ukupno je oko 4,5 h, ukljucujuci 10 promena drajvera.

**Izlaz:** (u starom folderu; sada `data/raw/merenje-1/`) `04-merenja/podaci/iteracija1-2026-11-07/<rN>_<cfg>_<drop>_<velicina>/` sa fajlovima `fast_1hz.csv`, `nfp_1hz.csv`, `events.csv`, `trex_results.jsonl`, `xdp_stats.txt`, `ethtool_snapshots.txt` (i `attach.txt`, `trex.err`, `DONE`). Posle svake tacke se dodaje red u `rezultati.csv`. Kolone su kao u `nfp-patch-2026-11-06/rezultati.csv`, plus `drop_pct` i `velicina_B`. Racun je isti kao u `analyze_delivery.py` (`analyze_point.py`). Isporuka se cita sa `svcN rx_packets`. `campaign.log`, `state_log.txt`, `verify.log`, `rollback.log`.

**Nastavak:** tacka sa `DONE` se preskace, a nedovrsena se brise i ponavlja.

**Zaustavljanje:** serija merenja staje i vraca original ako je `MemAvailable` < 1 GB, ako attach ili policy ne uspe, ako TRex vrati manje od 3 rezultata, ako `verify.sh` ili `up.sh` ne uspe, ako je profil ili firmware pogresan, ili ako analiza tacke ne uspe.

**Ne menja se:** firmware, `/etc/sysctl.d`, servisi, `lab.env`, `common.sh`, ns-ovs-isolation i NIP skripte. Na .61 se TRex samo pokrece.
