"""Item F: mapas de |E|/|E0| no plano xz (y = 0) nas ressonâncias, n = 1,40."""
import json, sys, numpy as np, tidy3d as td, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import LogNorm
saida = sys.argv[1]
info = json.load(open("simulacoes/campos/tarefas.json"))
CASOS = [("r60_h170", 60, 170, 0, "(a) 60 nm × 170 nm"), ("r70_h170", 70, 170, 0, "(b) 70 nm × 170 nm"),
         ("r70_h110", 70, 110, 0, "(c) 70 nm × 110 nm"), ("r70_h110", 70, 110, 1, "(d) 70 nm × 110 nm"),
         ("r140_h130", 140, 130, 0, "(e) 140 nm × 130 nm"), ("r140_h130", 140, 130, 1, "(f) 140 nm × 130 nm")]
dados = {}
fig, axs = plt.subplots(2, 3, figsize=(11, 7.2), constrained_layout=True)
norm = LogNorm(vmin=0.2, vmax=20)
E0 = np.sqrt(2 / (1.40 * td.EPSILON_0 * td.C_0))  # TFSF com intensidade unitária no meio n = 1,40
for ax, (nome, r, h, k, tit) in zip(axs.ravel(), CASOS):
    if nome not in dados:
        dados[nome] = td.SimulationData.from_file(f"simulacoes/campos/hdf5/{info[nome]['task_id']}.hdf5")
    m = dados[nome]["campo_xz"]
    f = m.Ex.f.values[k]; lam = td.C_0 / f * 1e3
    E = np.sqrt(sum(np.abs(getattr(m, c).isel(f=k, y=0).values) ** 2 for c in ("Ex", "Ey", "Ez"))) / E0
    x = m.Ex.x.values * 1e3; z = m.Ex.z.values * 1e3
    # janela = caixa TFSF (campo total): |x| <= r + 100 nm, -100 <= z <= h + 150 nm
    sx = np.abs(x) <= r + 100; sz = (z >= -100) & (z <= h + 150)
    im = ax.pcolormesh(x[sx], z[sz], E[np.ix_(sx, sz)].T, norm=norm, cmap="inferno", shading="auto")
    ax.add_patch(Rectangle((-r, 0), 2 * r, h, fill=False, ec="w", lw=0.8, ls="--"))
    ax.axhline(0, color="w", lw=0.6, ls=":")
    ax.set_aspect("equal"); ax.set_title(f"{tit}\nλ = {lam:.0f} nm, máx. |E|/|E₀| = {E[np.ix_(sx, sz)].max():.1f}", fontsize=9)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("z (nm)")
fig.colorbar(im, ax=axs, shrink=0.8, label="|E|/|E₀|")
fig.savefig(f"{saida}/res_campos.png", dpi=200)
print("ok")
