#!/usr/bin/env python3
# tabele_f1.py KOREN_FOLDERA [IZLAZ.tex]   (podrazumevano KOREN_FOLDERA/results/tables/tabele_f1.tex)
# LaTeX tabele konacnih skupova (tabele u odeljcima 5-8 rada):
#   tab:f1-bez, tab:f1-a, tab:f1-b, tab:f1-c  <- data/final/F1_agregat.csv (8 ponavljanja; kolone sa * iz 3 ponavljanja)
#   tab:f2-bez, tab:f2-b                      <- data/final/F2_agregat.csv (jedan tok, 3 ponavljanja)
import csv, os, sys
root = sys.argv[1]
fin = lambda n: os.path.join(root, 'data', 'final', n)

def c(x, d=1):
    t = f"{float(x):.{d}f}"
    if float(t) == 0: t = t.lstrip('-')
    return t.replace('.', ',')

F1 = {(r['velicina_B'], r['konfiguracija'], r['drop_pct']): r for r in csv.DictReader(open(fin('F1_agregat.csv')))}
F2 = {(r['korak'], r['rezim']): r for r in csv.DictReader(open(fin('F2_agregat.csv')))}

H1 = r"""\textbf{Vel.} & \textbf{Drop} & \textbf{Posl.} & \textbf{Isp.} & \textbf{CPU} & \textbf{SD} & \textbf{softirq} & \textbf{µJ/} & \textbf{µJ/} & \textbf{NIC} & \textbf{f akt.*} & \textbf{C0*} & \textbf{C2*} \\
\textbf{B} & \textbf{\%} & \textbf{kpps} & \textbf{kpps} & \textbf{W} & \textbf{W} & \textbf{\%} & \textbf{isp.} & \textbf{posl.} & \textbf{dW} & \textbf{MHz} & \textbf{\%} & \textbf{\%} \\
\hline"""

def f1_rows(var):
    rows = []
    for sz in ('1518', '64'):
        keys = [(sz, 'none', 'na')] + ([] if var == 'none' else [(sz, var, d) for d in ('0', '25', '50', '90', '100')])
        for k in keys:
            r = F1[k]; d = ('--' if var == 'none' else 'bez') if k[1] == 'none' else k[2]
            isp = '--' if float(r['isporuceno_kpps_sr']) < 1 else c(r['uJ_po_paketu_sr'], 0)
            rows.append(f"{sz} & {d} & {c(r['poslato_kpps_sr'], 0)} & {c(r['isporuceno_kpps_sr'], 0)} & {c(r['cpu_W_sr'])} & {c(r['cpu_W_sd'])} & {c(r['softirq_pct_sr'], 2)} & {isp} & {c(r['uJ_po_poslatom_sr'], 0)} & {c(r['kartica_dW_sr'], 2)} & {c(r['f_akt_MHz_sr'], 0)} & {c(r['c0_akt_pct_sr'])} & {c(r['c2_akt_pct_sr'])} \\\\")
        rows.append(r"\hline")
    return rows

def f1_table(var, caption, label):
    return "\n".join([r"{\scriptsize\setlength{\tabcolsep}{2.2pt}", r"\begin{longtable}{|l|r|r|r|r|r|r|r|r|r|r|r|r|}",
                      r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\hline", H1, r"\endfirsthead", r"\hline", H1, r"\endhead"]
                     + f1_rows(var) + [r"\end{longtable}", "}"])

KOR = [('1g_1518', '1518 B, 1 Gb/s'), ('2g5_1518', '1518 B, 2,5 Gb/s'), ('5g_1518', '1518 B, 5 Gb/s'), ('5g5_1518', '1518 B, 5,5 Gb/s'), ('64b_500k', '64 B, 500 kpps'), ('3t_1518', '1518 B, 3 tenanta')]
H2 = r"""\textbf{Korak} & \textbf{Poslato kpps} & \textbf{Isporučeno kpps (\%)} & \textbf{CPU W} & \textbf{µJ/isp.} \\
\hline"""
def f2_rows_bez():
    out = [r"mirovanje & -- & -- & 11,9 & -- \\", r"\hline"]
    for k, n in KOR:
        r = F2[(k, 'bez_programa')]
        out.append(f"{n} & {c(r['poslato_kpps_sr'], 0)} & {c(r['isporuceno_kpps_sr'], 0)} ({c(r['isporuka_pct_sr'], 0)}) & {c(r['cpu_W_sr'])} & {c(r['uJ_po_paketu_sr'], 0)} \\\\")
    return out + [r"\hline"]
H3 = r"""\textbf{Korak} & \textbf{Bez programa: isp. kpps / W} & \textbf{B native: isp. kpps / W} \\
\hline"""
def f2_rows_b():
    out = []
    for k, n in KOR:
        a, b = F2[(k, 'bez_programa')], F2[(k, 'native')]
        out.append(f"{n} & {c(a['isporuceno_kpps_sr'], 0)} / {c(a['cpu_W_sr'])} & {c(b['isporuceno_kpps_sr'], 0)} / {c(b['cpu_W_sr'])} \\\\")
    return out + [r"\hline"]
def f2_table(kind, caption, label):
    H, rows, spec = (H2, f2_rows_bez(), "|l|r|r|r|r|") if kind == 'bez' else (H3, f2_rows_b(), "|l|r|r|")
    return "\n".join([r"{\footnotesize", r"\begin{longtable}{" + spec + "}", r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\hline", H, r"\endfirsthead", r"\hline", H, r"\endhead"] + rows + [r"\end{longtable}", "}"])

CAP = "srednja vrednost 8 ponavljanja; kolone označene * su srednja vrednost 3 ponavljanja."
TABLES = {
    'tab:f1-bez': lambda: f1_table('none', "Skup F1, bez programa (referenca za A, B i C), " + CAP, 'tab:f1-bez'),
    'tab:f1-a': lambda: f1_table('A', "Skup F1, varijanta A (generic), sa redom bez programa za poređenje; " + CAP, 'tab:f1-a'),
    'tab:f1-b': lambda: f1_table('B', "Skup F1, varijanta B (native), sa redom bez programa za poređenje; " + CAP, 'tab:f1-b'),
    'tab:f1-c': lambda: f1_table('C', "Skup F1, varijanta C (offload), sa redom bez programa za poređenje; " + CAP, 'tab:f1-c'),
    'tab:f2-bez': lambda: f2_table('bez', "Skup F2, bez programa: jedan tok (osim poslednjeg reda), srednja vrednost 3 ponavljanja; mirovanje iz provere senzora.", 'tab:f2-bez'),
    'tab:f2-b': lambda: f2_table('b', "Skup F2, propuštanje svih paketa: bez programa i B (native), srednja vrednost 3 ponavljanja.", 'tab:f2-b'),
}
ROWS = {'tab:f1-bez': lambda: f1_rows('none'), 'tab:f1-a': lambda: f1_rows('A'), 'tab:f1-b': lambda: f1_rows('B'), 'tab:f1-c': lambda: f1_rows('C'),
        'tab:f2-bez': f2_rows_bez, 'tab:f2-b': f2_rows_b}

if __name__ == '__main__':
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'results', 'tables', 'tabele_f1.tex')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as fh:
        for lab, f in TABLES.items(): fh.write(f"% {lab}\n" + f() + "\n")
    print('zapisano:', out)
