"""Mapa de S (nm/RIU) e FOM (RIU⁻¹) da extinção no plano raio × altura (campanha, n = 1,36–1,46)."""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
saida = sys.argv[1]
t = pd.read_csv("docs/artigo/revisao_pnfa/metricas_geometria_campanha.csv"); e = t[t.sinal == "ext"].copy()
e["regular"] = (e.R2 >= 0.99) & (~e.troca_modo)
R = sorted(e.radius_nm.unique()); H = sorted(e.height_nm.unique())
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.9), constrained_layout=True)
for ax, (col, rot, fmt, tit) in zip(axs, [("S_nm_RIU", "S (nm/RIU)", "{:.0f}", "(a) Sensibilidade"),
                                         ("FOM", "FOM (RIU$^{-1}$)", "{:.2f}", "(b) Figura de mérito")]):
    reg = e[e.regular]; norm = plt.Normalize(reg[col].min(), reg[col].max()); cmap = plt.get_cmap("viridis")
    for _, r in e.iterrows():
        i, j = R.index(r.radius_nm), H.index(r.height_nm)
        if r.regular:
            v = r[col]; c = cmap(norm(v))
            ax.add_patch(Rectangle((i - .5, j - .5), 1, 1, fc=c, ec="w", lw=1))
            ax.text(i, j, fmt.format(v), ha="center", va="center", fontsize=8.5,
                    color="k" if norm(v) > 0.55 else "w")
        else:
            ax.add_patch(Rectangle((i - .5, j - .5), 1, 1, fc="0.9", ec="w", lw=1, hatch="///", hatch_linewidth=0.5)
                         if "hatch_linewidth" in Rectangle.__init__.__code__.co_varnames else
                         Rectangle((i - .5, j - .5), 1, 1, fc="0.9", ec="w", lw=1, hatch="///"))
            rot_c = "troca" if r.troca_modo else f"R²={r.R2:.3f}"
            ax.text(i, j, rot_c, ha="center", va="center", fontsize=7.5, color="0.25")
    ax.set_xticks(range(len(R)), [f"{x:g}" for x in R]); ax.set_yticks(range(len(H)), [f"{x:g}" for x in H])
    ax.set_xlim(-.5, len(R) - .5); ax.set_ylim(-.5, len(H) - .5)
    ax.set_xlabel("raio (nm)"); ax.set_ylabel("altura (nm)"); ax.set_title(tit)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, label=rot, shrink=0.9)
fig.savefig(f"{saida}/res_S_FOM.png", dpi=200)
print("ok")
