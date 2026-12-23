"""Concentração de etanol estimada × verdadeira com o par prático (extinção + ΔT), nos três protocolos, e o MAE
do sensor calibrado em função da temperatura não compensada. Usa as mesmas funções e divisões da seção 8.2.
Uso: figura_concentracao.py <saida.png>"""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from nanossensor.config import carregar_config
from nanossensor.contexto import Contexto
from nanossensor.combustivel import CalibracaoNita
from nanossensor.etapa_b import inv_calibrado, inv_loo, inv_combinado

REP = "esp_ext_dT"
cfg = carregar_config("config/combustivel_completa_completo.yaml")
ctx = Contexto(cfg, nome_rodada="figura_artigo_concentracao")
cal = CalibracaoNita.do_csv(); n_lo, n_hi = float(cal.indice(1.0, 20)), float(cal.indice(0.0, 20))
PROT = [("(a) Sensor calibrado", inv_loo), ("(b) Dimensões novas", inv_calibrado), ("(c) Dimensões e concentração novas", inv_combinado)]
fig, axs = plt.subplots(1, 4, figsize=(17, 4.4), constrained_layout=True)
for ax, (tit, f) in zip(axs, PROT):
    out = f(ctx, REP, "SVR", secao="8.2")
    d = out[(out.y_true >= n_lo - 1e-9) & (out.y_true <= n_hi + 1e-9)]
    ct, cp = 100 * cal.concentracao(d.y_true.to_numpy(), 20), 100 * cal.concentracao(d.y_pred.to_numpy(), 20)
    mae = np.mean(np.abs(cp - ct)); print(f"{tit}: MAE {mae:.2f} pp (n = {len(ct)})")
    ax.scatter(ct, cp, s=9, alpha=.45, color="#1f6f8b", edgecolor="none")
    ax.plot([0, 95], [0, 95], "k--", lw=1)
    lo, hi = min(-5, cp.min() - 2), max(100, cp.max() + 2); print(f"   faixa estimada {cp.min():.1f} a {cp.max():.1f}")
    ax.set(xlim=(lo, hi), ylim=(lo, hi), xlabel="etanol verdadeiro (%)", ylabel="etanol estimado (%)",
           title=f"{tit}\nMAE = {mae:.2f} pp".replace(".", ","))
    ax.set_aspect("equal")
# (d) temperatura não compensada, sensor calibrado (rodada oficial)
t = pd.read_csv("docs/resultados/completa_completo/tabelas/8_2_concentracao_etanol.csv")
t = t[t.protocolo == "concentracao_loo_nivel"].set_index("representacao")
dT = [0, 0.5, 1, 2, 5]
for rep, rot, est in [("esp_ext_dT", "extinção + ΔT (par prático)", "o-"), ("esp_5", "cinco sinais", "s--")]:
    r = t.loc[rep]; y = [r.MAE] + [r[f"MAE_pp_com_{x:g}C"] for x in dT[1:]]
    axs[3].plot(dT, y, est, label=rot, ms=5)
axs[3].set(xlabel="temperatura não compensada, δT (°C)", ylabel="MAE (pp de etanol)", title="(d) Sensor calibrado e temperatura")
axs[3].legend(frameon=False); axs[3].grid(alpha=.3)
for a in axs: [a.spines[s].set_visible(False) for s in ("top", "right")]
fig.savefig(sys.argv[1], dpi=200); print("ok")
