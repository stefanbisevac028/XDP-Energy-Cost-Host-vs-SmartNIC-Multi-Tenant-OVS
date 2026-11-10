#!/usr/bin/env python3
# grafici_stari.py KOREN_FOLDERA IZLAZNI_FOLDER
# Ponovo crta dve starije slike iz odeljka 8 u zajednickoj paleti (paleta.py), iz sacuvanih podataka:
#   propustanje.png  <- data/obradjeno/2026-11-06-nfp-patch/agregat.csv (bez_programa, native, offload; 3 ponavljanja, crtica = min-max)
#   odbacivanje.png  <- data/raw/2026-11-05-nic-load/xdp-offload/analysis_run3.txt (kolona pkgW; koraci fw_64b_500k, nat_drop100_64b, of_drop100_64b)
import csv, os, sys
import matplotlib; matplotlib.use('Agg')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paleta as PAL
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
root = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'results', 'figures'); os.makedirs(out, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
Z = lambda x, d=0: f'{x:.{d}f}'.replace('.', ',')

# ---- propustanje
A = {(r['korak'], r['rezim']): r for r in csv.DictReader(open(os.path.join(root, 'data/obradjeno/2026-11-06-nfp-patch/agregat.csv')))}
K = [('1g_1518', '1 Gb/s'), ('2g5_1518', '2,5 Gb/s'), ('5g_1518', '5 Gb/s'), ('5g5_1518', '5,5 Gb/s'), ('64b_500k', '64 B'), ('3t_1518', '3 tenanta')]
R = [('bez_programa', 'none', 'bez programa'), ('native', 'B', 'B native (drajver)'), ('offload', 'C', 'C offload (kartica)')]
fig, axs = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True)
w = 0.26
for ax, col, yl, d in zip(axs, ['isporuceno_kpps', 'cpu_W'], ['Stiglo do tenanta [kpps]', 'Snaga CPU paketa [W]'], [0, 1]):
    for j, (rz, v, lab) in enumerate(R):
        xs = [i + (j - 1) * w for i in range(len(K))]
        ys = [float(A[(k, rz)][col + '_sr']) for k, _ in K]
        lo = [y - float(A[(k, rz)][col + '_min']) for (k, _), y in zip(K, ys)]
        hi = [float(A[(k, rz)][col + '_max']) - y for (k, _), y in zip(K, ys)]
        ax.bar(xs, ys, w * 0.92, color=PAL.VAR[v], label=lab, yerr=[lo, hi], capsize=2, error_kw=dict(lw=.8, ecolor='#222'))
        for x, y in zip(xs, ys): ax.text(x, y + max(ys) * 0.02, Z(y, d), ha='center', va='bottom', fontsize=7, color=PAL.TEXT)
    ax.set_ylabel(yl, fontsize=9); ax.grid(axis='y', alpha=.3, lw=.6); ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:g}'.replace('.', ',')))
axs[1].set_xticks(range(len(K))); axs[1].set_xticklabels([l for _, l in K])
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc='upper center', ncol=3, frameon=False, fontsize=9)
fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig(f'{out}/propustanje.png', dpi=200); plt.close(fig)

# ---- odbacivanje
pk = {}
for line in open(os.path.join(root, 'data/raw/2026-11-05-nic-load/xdp-offload/analysis_run3.txt')):
    t = line.split()
    if len(t) > 15 and t[0] in ('fw_64b_500k', 'nat_drop100_64b', 'of_drop100_64b'): pk[t[0]] = float(t[14])
rows = [('fw_64b_500k', 'none', 'bez programa (sve se prima)'), ('nat_drop100_64b', 'B', 'B native: odbacuje 100 %'), ('of_drop100_64b', 'C', 'C offload: odbacuje 100 %')]
fig, ax = plt.subplots(figsize=(9, 3.0))
for i, (k, v, lab) in enumerate(rows):
    y = len(rows) - 1 - i
    ax.barh(y, pk[k], 0.6, color=PAL.VAR[v])
    ax.text(max(pk[k], 11.9) + 0.6, y, Z(pk[k], 1) + ' W', va='center', fontsize=9, color=PAL.TEXT)
ax.axvline(11.9, color=PAL.MIROVANJE, ls=':', lw=1.6)
ax.text(11.9, -0.65, ' mirovanje 11,9 W', fontsize=8, color='#555', va='center')
ax.set_yticks(range(len(rows))); ax.set_yticklabels([l for _, _, l in rows][::-1])
ax.set_xlabel('Snaga CPU paketa [W]'); ax.set_xlim(0, max(pk.values()) * 1.15); ax.set_ylim(-0.9, len(rows) - 0.5)
ax.grid(axis='x', alpha=.3, lw=.6); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f'{out}/odbacivanje.png', dpi=200); plt.close(fig)
print('ok', out, pk)
