"""Parte 6 — Teste externo: modelos treinados com todas as geometrias completas, aplicados às incompletas."""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .etapa_a import treinar_direto, prever_curvas, avaliar_curvas
from .modelos import modelo_inverso
from .registro import metricas, Cronometro
from .representacoes import SINAIS, NOME_PT

CONFIGS_EXTERNO = [("esp_5", "SVR"), ("esp_3", "SVR"), ("carac_v2", "SVR"), ("carac_v1", "ET")]


def secao_6(ctx):
    """6 — Teste externo (geometrias que nunca entraram em treino)."""
    if not ctx.EXT.any():
        print("Não há geometrias incompletas na base."); return
    idx_mod, idx_ext = np.where(ctx.MOD)[0], np.where(ctx.EXT)[0]
    linhas = []
    with Cronometro(ctx.reg, "6 teste externo"):
        Yext = prever_curvas(ctx, treinar_direto(ctx, ctx.modelo_direto_adotado, idx_mod), idx_ext)
        avaliar_curvas(ctx, Yext, idx_ext, "6", "teste_externo", ctx.modelo_direto_adotado, -1)
        for rep, mdl in CONFIGS_EXTERNO:
            m = modelo_inverso(mdl, ctx.p, ctx.REPS[rep].shape[1], ctx.n_jobs).fit(ctx.REPS[rep].iloc[idx_mod], ctx.n_true[idx_mod])
            p = m.predict(ctx.REPS[rep].iloc[idx_ext])
            ctx.reg.registrar("B", "6", "teste_externo", rep, mdl, -1, metricas(ctx.n_true[idx_ext], p))
            linhas += [{"rep_modelo": f"{rep}|{mdl}", "geometry_id": ctx.sims.geometry_id[i], "r": ctx.sims.radius_nm[i],
                        "h": ctx.sims.height_nm[i], "n_true": ctx.n_true[i], "n_pred": pp, "erro": pp - ctx.n_true[i]}
                       for i, pp in zip(idx_ext, p)]
    ctx.reg.salvar_secao("6")
    det = ctx.reg.salvar_tabela(pd.DataFrame(linhas), "6_teste_externo_por_simulacao")
    print(det.round(4).to_string(index=False))
    fig, axs = plt.subplots(len(idx_ext), 5, figsize=(18, 2.6 * len(idx_ext)), squeeze=False)
    for a, i in enumerate(idx_ext):
        for k, s in enumerate(SINAIS):
            axs[a, k].plot(ctx.LAM, ctx.Y[i, k], lw=2); axs[a, k].plot(ctx.LAM, Yext[a, k], "--", lw=2)
            if a == 0: axs[a, k].set_title(NOME_PT[s])
        axs[a, 0].set_ylabel(f"r={ctx.sims.radius_nm[i]:.0f} h={ctx.sims.height_nm[i]:.0f}\nn={ctx.n_true[i]:.2f}", fontsize=8)
    plt.tight_layout(); ctx.reg.salvar_figura("6_teste_externo_curvas")
