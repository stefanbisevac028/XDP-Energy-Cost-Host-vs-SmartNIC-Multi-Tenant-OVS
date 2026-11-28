# XDP-Energy-Cost-Host-vs-SmartNIC-Multi-Tenant-OVS

## Struktura

```
data/
├── raw/
│   ├── tenanti-64B/
│   └── tenanti-1400B/
├── tenanti-64B/
└── tenanti-1400B/
```

### `data/raw/`

Celo snimanje sa servera za svaku kampanju (okviri od 64 B i od 1400 B), bez podele na merenja.

- `samples.csv`: jedan red u sekundi tokom cele kampanje: CPU, paketi, drop po tenantu, snaga i temperatura.
- `events.jsonl`: događaji, odnosno prebacivanje mesta obrade, promena procenta odbacivanja i početak i kraj svakog merenja.
- `meta.json`: stanje sistema na početku (kernel, firmware kartice, prstenovi, coalescing).
- `sampler.log`: log programa za snimanje.

### `data/tenanti-64B/` i `data/tenanti-1400B/`

Isto snimanje razdvojeno po merenjima, uz podatke sa generatora saobraćaja. Struktura je `<nivo>/<mesto>/`:

- `<nivo>`: procenat odbacivanja, isti za sva tri tenanta: `000_baseline`, `010_odbacivanje`, ..., `100_odbacivanje`.
- `<mesto>`: mesto obrade XDP programa: `1_kernel` (generic), `2_drajver` (native) ili `3_kartica` (offload).

U svakom `<nivo>/<mesto>/` nalaze se:

- `server.csv`: snimak sa servera od početka pauze (60 s bez saobraćaja) do kraja slanja, jedan red u sekundi.
- `generator.jsonl`: snimak sa generatora: početak i kraj slanja po tenantu i jedan red u sekundi (zadato po tenantu, poslao TRex, izašlo sa kartice generatora).
- `vreme.json`: početak pauze, početak slanja i kraj merenja.

U korenu kampanje su:

- `parametri.json`: parametri kampanje.
- `events.jsonl` i `meta.json`: kopije iz `data/raw/`.
- `raw_dir.txt`: putanja celog snimanja na serveru.
