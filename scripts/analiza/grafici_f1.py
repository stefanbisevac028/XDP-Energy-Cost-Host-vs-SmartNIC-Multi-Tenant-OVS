#!/usr/bin/env python3
# grafici_f1.py data/final/F1_agregat.csv IZLAZNI_FOLDER (konacni skup F1; ranije grafici_merenje2.py)
# Slike za odeljke 5-8 rada iz konacnog skupa F1 (srednja vrednost i SD; snaga, isporuka i µJ: 8 ponavljanja; frekvencija i C0: 3):
#   f1-bez.png        5.1  bez programa: snaga, frekvencija, C0, µJ po paketu za 1518 B i 64 B, uz mirovanje
#   f1-var-A/B/C.png  6.1, 7.1, 8.1  varijanta u zavisnosti od udela odbacivanja (4 panela)
#   f1-sve.png        8.2  sve varijante zajedno: snaga i µJ po poslatom paketu
# Aktivna RX jezgra su CPU 0, 1 i 3 (kolone *_akt iz agregat_merenje2.py). Mirovanje: 11,9 W (provera senzora, 4. 11.).
import csv, sys, os
import matplotlib; matplotlib.use('Agg')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paleta as PAL
import matplotlib.pyplot as plt
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join('results', 'figures'); os.makedirs(out, exist_ok=True)
R = {(r['velicina_B'], r['konfiguracija'], r['drop_pct']): r for r in csv.DictReader(open(src))}
f = lambda x: float(x) if x not in ('', None) else float('nan')
DROPS = [0, 25, 50, 90, 100]; SIZES = ['1518', '64']
COL, LAB, LS, MK = PAL.VAR, PAL.LAB, PAL.LS, PAL.MK
SZL = {'1518': '1518 B (cilj 5 Gb/s)', '64': '64 B (cilj 500 kpps)'}
IDLE_W = 11.9
# metrika: (kolona, skala, oznaka ose)
M = {'snaga': ('cpu_W', 1, 'Snaga CPU paketa [W]'),
     'f': ('f_akt_MHz', 1e-3, 'Frekvencija aktivnih RX jezgara [GHz]'),
     'c0': ('c0_akt_pct', 1, 'Udeo vremena u C0 [%]'),
     'uj': ('uJ_po_poslatom', 1, 'Energija po poslatom paketu [µJ]')}
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
from matplotlib.ticker import FuncFormatter
ZAREZ = FuncFormatter(lambda x, _: f'{x:g}'.replace('.', ','))
def refline(ax, y, txt, levo=True):  # referentna linija sa natpisom na grafiku (ne u legendi)
    ax.axhline(y, color=PAL.MIROVANJE, ls=':', lw=1.6)
    ax.annotate(txt, xy=(0 if levo else 1, y), xycoords=('axes fraction', 'data'), xytext=(4 if levo else -2, 3), textcoords='offset points',
                ha='left' if levo else 'right', va='bottom', fontsize=8, color='#555')

def val(k, m):
    c, s, _ = M[m]; r = R[k]; return f(r[c + '_sr']) * s, (f(r[c + '_sd']) * s if r[c + '_sd'] else 0)

def style(ax, xl=True):
    ax.grid(alpha=.3, lw=.6); ax.set_axisbelow(True); ax.yaxis.set_major_formatter(ZAREZ)
    if xl: ax.set_xticks(DROPS); ax.set_xlabel('Udeo odbacivanja [%]')

def legend_top(fig, axs, ncol):
    h, l = [], []
    for ax in axs:
        for hh, ll in zip(*ax.get_legend_handles_labels()):
            if ll not in l: h.append(hh); l.append(ll)
    fig.legend(h, l, loc='upper center', ncol=ncol, frameon=False, fontsize=9)

# ---- 5.1 bez programa
fig, axs = plt.subplots(1, 4, figsize=(11, 3.2))
for ax, m in zip(axs, ['snaga', 'f', 'c0', 'uj']):
    ys = [val((sz, 'none', 'na'), m) for sz in SIZES]
    ax.bar([0, 1], [y for y, _ in ys], yerr=[e for _, e in ys], width=.55, color=[PAL.SIZE[z] for z in SIZES], capsize=3,
           error_kw=dict(lw=1, ecolor='#222'))
    for i, (y, _) in enumerate(ys):
        ax.text(i, y * 0.5, (f'{y:.1f}' if m != 'uj' else f'{y:.0f}').replace('.', ','), ha='center', va='center', fontsize=9, color='white', fontweight='bold')
    if m == 'snaga': refline(ax, IDLE_W, 'mirovanje 11,9 W', levo=False)
    if m == 'f': refline(ax, 2.2, 'najniže P-stanje 2,2 GHz', levo=False)
    ax.set_xticks([0, 1]); ax.set_xticklabels(['1518 B', '64 B']); ax.set_ylabel(M[m][2], fontsize=9); ax.set_ylim(0, None)
    style(ax, xl=False)
fig.tight_layout(); fig.savefig(f'{out}/f1-bez.png', dpi=200); plt.close(fig)

# ---- 6.1, 7.1, 8.1 po varijanti
for v in 'ABC':
    fig, axs = plt.subplots(2, 2, figsize=(10, 6.6), sharex=True); axs = axs.ravel()
    for ax, m in zip(axs, ['snaga', 'f', 'c0', 'uj']):
        for sz in SIZES:
            b, _ = val((sz, 'none', 'na'), m)
            ax.axhline(b, color=COL['none'], ls=LS[sz], lw=1.1, alpha=.8, label=f'bez programa, {sz} B')
            y = [val((sz, v, str(d)), m) for d in DROPS]
            ax.errorbar(DROPS, [a for a, _ in y], yerr=[e for _, e in y], color=COL[v], ls=LS[sz], ms=6, lw=2, capsize=3, label=f'{v}, {SZL[sz]}', **MK[sz])
        if m == 'snaga': refline(ax, IDLE_W, 'mirovanje 11,9 W')
        if m == 'f': refline(ax, 2.2, 'najniže P-stanje 2,2 GHz')
        ax.set_ylabel(M[m][2], fontsize=9); ax.set_ylim(0, 100 if m == 'c0' else None); style(ax)
    for ax in axs[:2]: ax.set_xlabel('')
    legend_top(fig, axs, 2); fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig(f'{out}/f1-var-{v}.png', dpi=200); plt.close(fig)

# ---- 8.2 sve varijante
fig, axs = plt.subplots(2, 2, figsize=(10, 6.8), sharex=True)
for j, sz in enumerate(SIZES):
    for i, m in enumerate(['snaga', 'uj']):
        ax = axs[i, j]
        b, _ = val((sz, 'none', 'na'), m)
        ax.axhline(b, color=COL['none'], ls='--', lw=1.4, label=LAB['none'])
        if m == 'snaga': refline(ax, IDLE_W, 'mirovanje 11,9 W')
        for v in 'ABC':
            y = [val((sz, v, str(d)), m) for d in DROPS]
            ax.errorbar(DROPS, [a for a, _ in y], yerr=[e for _, e in y], color=COL[v], ms=6, lw=2, capsize=3, label=LAB[v], **MK['1518'])
        ax.set_ylim(0, None); style(ax)
        if i == 0: ax.set_title(SZL[sz], fontsize=10); ax.set_xlabel('')
        if j == 0: ax.set_ylabel(M[m][2], fontsize=9)
legend_top(fig, axs.ravel(), 4); fig.tight_layout(rect=(0, 0, 1, .92)); fig.savefig(f'{out}/f1-sve.png', dpi=200); plt.close(fig)
print('ok', out)
