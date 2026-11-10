# data

Sva merenja ovog rada. `raw/<serija>/` su sirovi podaci kako ih je serija merenja zapisala (sa skriptama kojima je pokrenuta), a `obradjeno/<serija>/` su izvedeni rezultati (`rezultati.csv`, `agregat.csv`, analize). Skripte svake kampanje su i u `../serije-merenja/<kampanja>/`. Izmenjen izvor nfp drajvera je u `../nfp-patch/src/`.

Profil: **novi** = prstenovi 4096, RPS `0000`, fiksni coalescing 50 µs / 64 (`../docs/PROFILE.md`); **stari** = prstenovi 262144, RPS `ffff`, adaptivni coalescing.

| Kampanja | Datum | Sta je mereno | Firmware / profil | nfp drajver | Vazi | Gde u radu |
|---|---|---|---|---|---|---|
| `2026-11-04-provera-senzora` | 4. 11. | izvori energije i temperature (RAPL, MSR, k10temp, nfp hwmon) u mirovanju i pod CPU opterecenjem, bez saobracaja kroz karticu | nic-2.1.16.1, pre profila | original | da, kao provera senzora; odziv kartice na saobracaj nije meren | 2.7, 3.2 (merni ulazi), mirovanje 11,9 W u 5 |
| `2026-11-05-nic-load` | 5. 11. | odziv kartice i CPU-a na saobracaj bez programa (`run1`, `run2`, nic firmware); u `xdp-offload/`: bpf firmware, offload odbacivanje 50 i 100 %, `run3_default_tuning` (bez programa, native, offload) | nic-2.1.16.1 i bpf-2.0.6.124; stari profil, osim `run3_default_tuning` (4096, bez RPS-a, adaptivni coalescing) | original | **delimicno**: odbacivanje (offload 50/100 %, native 100 % pri 64 B) i snaga kartice vaze. **Ne vaze** svi offload koraci sa propustanjem (`of_*` bez 100 % odbacivanja, u svim prolazima): zbog greske u drajveru paketi nisu stizali do tenanta (bit 8 RX opisa drajver pogresno tumaci kao TLS, pa kernel paket odbaci na veth-u; uzrok u `../nfp-patch/NFP-TLS-uzrok.md`). Stari profil nije direktno uporediv sa novim | 7 (B, odbacivanje 100 % pri 64 B), 8 (slika odbacivanje), snaga kartice u 5 i 8 |
| `2026-11-06-profil-poredjenje` | 6. 11. | stari i novi profil, bez programa, jedan prolaz | bpf-2.0.6.124, oba profila | original | da (jedan prolaz, bez ponavljanja) | 2.8 (slika profil), 3.1 (izbor profila) |
| `2026-11-06-nfp-patch` | 6. 11. | ispravka drajvera; propustanje bez programa, native i offload, 3 ponavljanja | bpf-2.0.6.124, novi | izmenjen (offload), original (ostalo) | da | 5 (uzorak baseline), 7 (B propustanje), 8 (slika propustanje, uzrok greske) |
| `merenje-1` | 7. 11. | udeo odbacivanja 0-100 %, none/A/B/C, 1518 i 64 B, 5 ponavljanja (160 tacaka), `sampler3.py` | bpf-2.0.6.124, novi | original; izmenjen samo za blok C | da | 5.1, 6.1, 7.1, 8.1 |
| `merenje-2` | 8. 11. | isto kao merenje-1, 3 ponavljanja, `sampler4.py` (frekvencija i C-stanja jezgara) | bpf-2.0.6.124, novi | original; izmenjen samo za blok C | da (96 tacaka, bez neuspelih) | 5.1-8.1 (dopuna) |
| `2026-11-08-test-sampler4` | 8. 11. | provera `sampler4.py`: mirovanje, jedno zauzeto jezgro, propustanje bez programa | bpf-2.0.6.124, novi | original | da, kao provera | `../serije-merenja/merenje-2/PARAMETRI.md` |


