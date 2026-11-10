#!/usr/bin/env python3
# fig_f1.py data/final/F1_agregat.csv IZLAZNI_FOLDER (konacni skup F1; ranije fig_merenje2.py)
# Slike skupa F1 (frekvencija i C0 iz 3 ponavljanja): (1) snaga CPU paketa, (2) stvarna frekvencija aktivnih RX jezgara (CPU 0, 1, 3), (3) udeo C0 tih jezgara,
# u zavisnosti od udela odbacivanja, za A, B i C; levo 1518 B, desno 64 B. Linija "bez programa" je isprekidana.
import csv, sys, os
import matplotlib; matplotlib.use('Agg')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paleta as PAL
import matplotlib.pyplot as plt
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join('results', 'figures'); os.makedirs(out, exist_ok=True)
R = list(csv.DictReader(open(src)))
f = lambda x: float(x) if x not in ('', None) else None
drops = [0, 25, 50, 90, 100]
col, lab = PAL.VAR, PAL.LAB
def get(sz, cfg, key):
    if cfg == 'none':
        r = [x for x in R if x['velicina_B'] == sz and x['konfiguracija'] == 'none']
        return f(r[0][key + '_sr']) if r else None
    m = {int(x['drop_pct']): f(x[key + '_sr']) for x in R if x['velicina_B'] == sz and x['konfiguracija'] == cfg}
    return [m.get(d) for d in drops]
def panel(name, keys, ylab, ylim=None, styles=('-',)):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, sz, t in zip(axs, ['1518', '64'], ['1518 B (cilj 5 Gb/s)', '64 B (cilj 500 kpps)']):
        for key, ls in zip(keys, styles):
            n = get(sz, 'none', key)
            if n is not None: ax.axhline(n, color=PAL.VAR['none'], ls='--', lw=1.2, label='bez programa' if key == keys[0] else None)
            for v in 'ABC':
                ys = get(sz, v, key)
                ax.plot(drops, ys, 'o' + ls, color=col[v], lw=2, ms=5, label=lab[v] if key == keys[0] else None)
        ax.set_title(t, fontsize=11); ax.set_xticks(drops); ax.set_xlabel('Udeo odbacivanja [%]')
        ax.grid(alpha=.3); ax.spines[['top', 'right']].set_visible(False)
    axs[0].set_ylabel(ylab)
    if ylim: axs[0].set_ylim(*ylim)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig(f'{out}/{name}.png', dpi=200); plt.close(fig)
panel('f1-snaga', ['cpu_W'], 'Snaga CPU paketa [W]', (0, None))
panel('f1-frekvencija', ['f_akt_MHz'], 'Stvarna frekvencija aktivnih RX jezgara [MHz]', (0, None))
panel('f1-c0', ['c0_akt_pct'], 'Udeo vremena u C0, aktivna RX jezgra [%]', (0, 100))
print('ok', out)
