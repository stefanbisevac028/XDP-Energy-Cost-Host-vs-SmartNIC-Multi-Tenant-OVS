# data/final: konačni skupovi podataka

Sve tabele, slike i zaključci u odeljcima 5–10 rada prave se iz ovih fajlova. Napravljeni su skriptom `scripts/analiza/final_dataset.py`; tabele pravi `scripts/analiza/tabele_f1.py`, a slike `scripts/analiza/grafici_f1.py` i `fig_f1.py` (slike u radu su iste kao u `slike/`).

## F1: tri tenanta (konačni skup)

- Matrica: bez programa, A (generic), B (native), C (offload); odbacivanje 0, 25, 50, 90 i 100 % po tenantu; 1518 B (3 × 1666,7 Mb/s) i 64 B (3 × 85,33 Mb/s); 32 ćelije.
- 8 ponavljanja po ćeliji, 256 tačaka, bez neuspelih:
  - 5 ponavljanja: `data/raw/merenje-1/` (7. 11. 2026, `sampler3.py`, `analyze_point.py`, seme redosleda 1000 + r);
  - 3 ponavljanja: `data/raw/merenje-2/` (8. 11. 2026, `sampler4.py`, `analyze_point4.py`, seme 2000 + r).
- Isti protokol (`serije-merenja/merenje-1/PARAMETRI.md`, `serije-merenja/merenje-2/PARAMETRI.md`), profil, firmware, XDP objekat i drajveri (originalni nfp; izmenjen samo u blokovima C).
- Frekvencija i C-stanja (`f_akt_MHz`, `c0_akt_pct`, `c2_akt_pct`, `c0_rx_pct`, ...) postoje samo u 3 ponavljanja; u `F1_agregat.csv` su srednja vrednost i SD tih 3 (`n_m2`), sve ostale kolone su iz 8 (`n`).
- `F1_tacke.csv`: jedan red po tački (kolona `izvor_serija` = merenje-1 ili merenje-2).
- `F1_agregat.csv`: po veličina × konfiguracija × drop: `n`, `n_m1`, `n_m2`, `<metrika>_sr`, `<metrika>_sd`.
- `F1_provera.csv`: razlika dva dela po ćeliji za snagu, isporuku, softirq, µJ po poslatom i NIC dW; `odstupa = DA` kad je |razlika| > 2 × veće SD (i > 0,3 W za snagu). Odstupa samo C pri 100 %: snaga +1,09 W (1518 B) i +1,23 W (64 B), µJ po poslatom +3,1 (1518 B).

## F2: jedan tok

- Bez programa, B (native) i C (offload) sa propuštanjem svih paketa; koraci 1, 2,5, 5 i 5,5 Gb/s pri 1518 B (jedan tok), 500 kpps pri 64 B (jedan tok) i 3 tenanta pri 1518 B; 3 ponavljanja; izmenjen nfp drajver, novi profil, `sampler2.py`.
- Izvor: `data/raw/2026-11-06-nfp-patch/r1..r3_*` (6. 11. 2026).
- `F2_agregat.csv`: kopija `data/obradjeno/2026-11-06-nfp-patch/agregat.csv` (sr, min, max po koraku i režimu).
- `F2_bilans.csv`: bilans paketa (poslato, kartica odbacila, host preuzeo, isporučeno, veth odbacio, ostatak u hostu) za `r*_bez_programa`, iz `scripts/analiza/gubici_jedan_tok.py`.

## Preliminarna merenja

Provera senzora (4. 11.), opterećenje kartice (5. 11.) i poređenje profila (6. 11.) nisu deo F1/F2; služe samo za izbor postavke (dodatak A u radu). Spisak i napomene o važenju su u `data/README.md`.
