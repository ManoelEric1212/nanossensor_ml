"""Seção 8.2 — Aplicação: do índice estimado à concentração de etanol (hipótese H5).

Para cada representação e protocolo do modelo inverso (SVR), converte o índice verdadeiro e o estimado em fração
volumétrica de etanol pela Eq. 5 de Nita et al. (2017), a 20 °C, e mede o erro em pontos percentuais (pp). Também
simula uma temperatura não compensada: a amostra a 20 + ΔT °C, interpretada com a calibração de 20 °C.

Só entram na conversão os índices dentro da faixa calibrada (etanol puro 1,3624 … gasolina de Nita 1,4517, a 20 °C).
Índices acima (por exemplo 1,46) continuam no treino, mas não são convertidos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .combustivel import CalibracaoNita, pp_por_grau
from .etapa_b import inv_calibrado, inv_loo, inv_combinado
from .registro import Cronometro

REPS_APLICACAO = ["esp_ext_abs", "esp_ext_abs_norm", "esp_ext_dT", "esp_5"]
PROTOCOLOS = [("geometria_nova", inv_calibrado), ("loo_nivel", inv_loo), ("combinado", inv_combinado)]
DT_TEMPERATURA = [0.5, 1.0, 2.0, 5.0]


def _metricas_pp(erro: np.ndarray, c_true: np.ndarray) -> dict:
    ss = np.sum((c_true - c_true.mean()) ** 2)
    return {"MAE": float(np.mean(np.abs(erro))), "RMSE": float(np.sqrt(np.mean(erro ** 2))),
            "R2": float(1 - np.sum(erro ** 2) / ss) if ss > 0 else np.nan, "vies": float(np.mean(erro)), "n": int(len(erro)),
            "p95_pp": float(np.quantile(np.abs(erro), 0.95))}


def secao_8_2(ctx):
    """8.2 — Erro de concentração de etanol (pp) nos três protocolos, com e sem erro de temperatura."""
    cal = CalibracaoNita.do_csv()
    n_lo, n_hi = float(cal.indice(1.0, 20)), float(cal.indice(0.0, 20))
    if not np.any((ctx.n_true >= n_lo - 1e-9) & (ctx.n_true <= n_hi + 1e-9)):
        print(f"Nenhum índice da base na faixa calibrada de Nita et al. ({n_lo:.4f}–{n_hi:.4f}): seção 8.2 não se aplica."); return
    reps = [r for r in ctx.p.get("REPS_APLICACAO", REPS_APLICACAO) if r in ctx.REPS]
    prev = {}
    with Cronometro(ctx.reg, "8.2 concentração de etanol"):
        for rep in reps:
            for prot, func in PROTOCOLOS:
                out = func(ctx, rep, "SVR", secao="8.2")
                ok = (out["y_true"] >= n_lo - 1e-9) & (out["y_true"] <= n_hi + 1e-9)
                d = out[ok].copy()
                d["c_true_pp"] = 100 * cal.concentracao(d["y_true"].to_numpy(), 20)
                d["c_pred_pp"] = 100 * cal.concentracao(d["y_pred"].to_numpy(), 20)
                erro = (d["c_pred_pp"] - d["c_true_pp"]).to_numpy()
                extra = {"unidade": "pontos percentuais de etanol", "indices_convertidos": int(ok.sum()), "indices_fora_da_faixa": int((~ok).sum())}
                for dT in DT_TEMPERATURA:
                    vies_T = pp_por_grau(cal, d["c_true_pp"].to_numpy() / 100, 20) * dT   # amostra mais quente → índice menor → mais etanol aparente
                    extra[f"MAE_pp_com_{dT:g}C"] = float(np.mean(np.abs(erro + vies_T)))
                ctx.reg.registrar("APP", "8.2", f"concentracao_{prot}", rep, "SVR", -1, _metricas_pp(erro, d["c_true_pp"].to_numpy()), **extra)
                prev[(rep, prot)] = d
    df = ctx.reg.salvar_secao("8.2")
    app = df[df["etapa"] == "APP"]
    cols = ["representacao", "protocolo", "MAE", "RMSE", "p95_pp", "vies", "R2"] + [f"MAE_pp_com_{dT:g}C" for dT in DT_TEMPERATURA]
    tab = app[cols].sort_values(["protocolo", "MAE"])
    ctx.reg.salvar_tabela(tab, "8_2_concentracao_etanol")
    print(tab.round(3).to_string(index=False))
    melhor = app.loc[app.groupby("protocolo")["MAE"].idxmin()]
    fig, axs = plt.subplots(1, len(melhor), figsize=(5.5 * len(melhor), 4.6), squeeze=False)
    for ax, (_, r) in zip(axs[0], melhor.iterrows()):
        d = prev[(r["representacao"], r["protocolo"].replace("concentracao_", ""))]
        ax.scatter(d["c_true_pp"], d["c_pred_pp"], s=10, alpha=.5)
        lim = [min(d["c_true_pp"].min(), d["c_pred_pp"].min()) - 2, max(d["c_true_pp"].max(), d["c_pred_pp"].max()) + 2]
        ax.plot(lim, lim, "k--", lw=1)
        ax.set(xlabel="etanol verdadeiro (%)", ylabel="etanol estimado (%)",
               title=f"{r['protocolo'].replace('concentracao_', '')}\n{r['representacao']} | MAE {r['MAE']:.2f} pp")
    plt.tight_layout(); ctx.reg.salvar_figura("8_2_concentracao_etanol")
