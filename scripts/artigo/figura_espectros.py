"""Espectros de extinção do nanocilindro 60 nm × 170 nm entre n = 1,36 e 1,46 (campanha) e posição do pico."""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
virg = lambda d: FuncFormatter(lambda v, _: f"{v:.{d}f}".replace(".", ","))
from nanossensor.piloto import metricas_por_simulacao

saida = sys.argv[1]
R, H = 60.0, 170.0
df = pd.read_csv("dados/dataset_long_campanha_completa.csv")
df["env_label"] = "campanha"
g = df[(df.radius_nm == R) & (df.height_nm == H)].sort_values(["n_top", "lambda_nm"])
ms = metricas_por_simulacao(g)
if "--colunas" in sys.argv:
    print(ms.columns.tolist()); print(ms.head().to_string()); sys.exit()
ms = ms.sort_values("n_top")
n, lam = ms.n_top.values, ms["ext_pico_nm"].values
S, a = np.polyfit(n, lam, 1); r2 = 1 - np.sum((lam - (a + S * n)) ** 2) / np.sum((lam - lam.mean()) ** 2)
print(f"S = {S:.1f} nm/RIU, R2 = {r2:.4f}, picos {lam.min():.1f}-{lam.max():.1f} nm")

# concentração de etanol (Nita et al., 20 °C) para o eixo superior
A, B, C, D, T = 0.2108, 0.0567, 28.853, 1.9925, 293.15
cet = lambda nn: 100 * (1 - (np.log(nn) - A - C / T) / (B + D / T))

fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True, gridspec_kw=dict(width_ratios=[1.35, 1]))
cmap = plt.get_cmap("viridis"); norm = plt.Normalize(1.36, 1.46)
ax = axs[0]
for nn, s in g.groupby("n_top"):
    ax.plot(s.lambda_nm, s.sigma_ext_um2, color=cmap(norm(nn)), lw=1.3)
ax.set_xlim(450, 900); ax.set_xlabel("comprimento de onda (nm)"); ax.set_ylabel(r"$\sigma_{\mathrm{ext}}$ ($\mu$m$^2$)")
ax.set_title("(a) Extinção", loc="left")
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, pad=0.01); cb.set_label("índice do meio, $n$"); cb.ax.yaxis.set_major_formatter(virg(2)); ax.yaxis.set_major_formatter(virg(2))
ax = axs[1]
ax.plot(n, lam, "o", color=cmap(0.35), ms=6, label="FDTD")
nn = np.linspace(1.355, 1.465, 50); ax.plot(nn, a + S * nn, "-", color="0.4", lw=1,
                                            label=f"ajuste: $S$ = {S:.0f} nm/RIU\n$R^2$ = {r2:.3f}".replace(".", ","))
ax.set_xlabel("índice do meio, $n$"); ax.set_ylabel(r"$\lambda_{\mathrm{res}}$ (nm)"); ax.legend(frameon=False, loc="lower right"); ax.xaxis.set_major_formatter(virg(2))
ax.set_title("(b) Posição do pico", loc="left", pad=34)
top = ax.twiny(); top.set_xlim(ax.get_xlim())
tk = np.array([1.37, 1.39, 1.41, 1.43, 1.45]); top.set_xticks(tk, [f"{cet(t):.0f}" for t in tk])
top.set_xlabel("etanol (% vol., 20 °C)")
for a_ in list(axs) + [top]:
    for s in ("right",) + (("top",) if a_ is not axs[1] and a_ is not top else ()):
        a_.spines[s].set_visible(False)
fig.savefig(f"{saida}/res_espectros_60x170.png", dpi=200)
print("ok")
