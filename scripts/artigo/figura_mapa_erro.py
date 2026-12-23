"""Mapa do erro de concentração (MAE, pp) com um nanocilindro fora de cada vez, sem e com aumento sintético.
Uso: figura_mapa_erro.py <representacao> <saida.png>   (tabela da rodada oficial completa_completo)."""
import sys, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
rep, saida = sys.argv[1], sys.argv[2]
m = pd.read_csv("docs/resultados/completa_completo/tabelas/5_7_mapa_por_geometria.csv", header=[0, 1])
m.columns = ["r", "h", "v"] + [f"{a}|{b}" for a, b in m.columns[3:]]
R = sorted(m.r.unique()); H = sorted(m.h.unique())
norm = plt.Normalize(0, 7.5); cmap = plt.get_cmap("RdYlGn_r")
fig, axs = plt.subplots(1, 2, figsize=(10, 4.6), constrained_layout=True)
for ax, (a, tit) in zip(axs, [("sem", "(a) Sem aumento sintético"), ("com", "(b) Com aumento sintético")]):
    for _, r in m.iterrows():
        i, j, v = R.index(r.r), H.index(r.h), r[f"{rep}|{a}"]
        ax.add_patch(Rectangle((i - .5, j - .5), 1, 1, fc=cmap(norm(v)), ec="w", lw=1))
        ax.text(i, j, f"{v:.1f}", ha="center", va="center", fontsize=8.5)
    ax.set_xticks(range(len(R)), [f"{x:g}" for x in R]); ax.set_yticks(range(len(H)), [f"{x:g}" for x in H])
    ax.set_xlim(-.5, len(R) - .5); ax.set_ylim(-.5, len(H) - .5)
    ax.set_xlabel("raio (nm)"); ax.set_ylabel("altura (nm)"); ax.set_title(tit)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=axs, label="MAE (pp de etanol)", shrink=0.9, extend="max")
fig.savefig(saida, dpi=200); print("ok")
