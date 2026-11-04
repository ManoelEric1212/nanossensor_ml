"""Etapa A — modelo direto: (r, h, n_top, λ) -> 5 sinais.

Pergunta (H1): o modelo direto substitui o FDTD em geometrias fora do treino?
"""
from __future__ import annotations

import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .modelos import modelo_direto, MODELOS_DIRETOS
from .registro import metricas, Cronometro
from .representacoes import SINAIS, NOME_PT, CURTO


def treinar_direto(ctx, nome, idx_treino, semente=0):
    """Treina um modelo direto nas simulações idx_treino (SVR é subamostrado por custo)."""
    r = ctx.linhas(idx_treino)
    if nome == "SVR" and len(r) > ctx.p["SVR_MAX_LINHAS_DIRETO"]:
        r = np.random.default_rng(semente).choice(r, ctx.p["SVR_MAX_LINHAS_DIRETO"], replace=False)
    return modelo_direto(nome, ctx.p, ctx.n_jobs).fit(ctx.X_LONGO[r], ctx.Y_LONGO[r])


def prever_curvas(ctx, modelo, idx):
    return ctx.para_cubo(modelo.predict(ctx.X_LONGO[ctx.linhas(idx)]), len(idx))


def avaliar_curvas(ctx, Yp, idx, secao, protocolo, modelo, divisao, **extra):
    """Registra MAE/RMSE/R² ponto a ponto, por sinal, para as simulações idx."""
    for k, s in enumerate(SINAIS):
        ctx.reg.registrar("A", secao, protocolo, s, modelo, divisao, metricas(ctx.Y[idx, k].ravel(), Yp[:, k].ravel()), **extra)


def predicoes_adotado(ctx, s, tr, te):
    """Previsões do modelo direto adotado na divisão s (reaproveita 3.2 se já calculado)."""
    chave = (ctx.modelo_direto_adotado, s)
    if chave not in ctx.PRED_A:
        ctx.PRED_A[chave] = prever_curvas(ctx, treinar_direto(ctx, ctx.modelo_direto_adotado, tr, s), te)
    return ctx.PRED_A[chave]


def secao_3_2(ctx):
    """3.2 — Comparação dos seis regressores do modelo direto nas mesmas divisões por geometria."""
    with Cronometro(ctx.reg, "3.2 comparação de regressores (direto)"):
        for s, tr, te, *_ in ctx.DIVISOES:
            for nome in MODELOS_DIRETOS:
                t0 = time.time(); Yp = prever_curvas(ctx, treinar_direto(ctx, nome, tr, s), te)
                ctx.PRED_A[(nome, s)] = Yp
                avaliar_curvas(ctx, Yp, te, "3.2", "geometria_nova", nome, s, segundos=time.time() - t0)
            print(f"  divisão {s} concluída", flush=True)
    df = ctx.reg.salvar_secao("3.2")
    piv = df.groupby(["representacao", "modelo"])["R2"].mean().unstack().loc[SINAIS].rename(index=NOME_PT)
    ctx.reg.salvar_tabela(piv.reset_index(), "3_2_R2_por_sinal_e_modelo")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    im = ax.imshow(piv.values, cmap="Greens", vmin=max(0.4, float(np.nanmin(piv.values))), vmax=1, aspect="auto")
    ax.set_xticks(range(piv.shape[1]), piv.columns); ax.set_yticks(range(piv.shape[0]), piv.index)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            ax.text(j, i, f"{v:.4f}", ha="center", va="center", fontsize=9, color="white" if v > 0.8 else "black")
    plt.colorbar(im, label="$R^2$"); ax.set_title(f"Modelo direto: $R^2$ médio em {ctx.p['N_SPLITS']} divisões por geometria")
    ctx.reg.salvar_figura("3_2_heatmap_regressores")
    print(piv.round(4).to_string())


def secao_3_4(ctx):
    """3.4 — Figura com curvas FDTD × previstas pelo modelo adotado em três geometrias de teste."""
    s, tr, te, *_ = ctx.DIVISOES[0]
    Yp = predicoes_adotado(ctx, s, tr, te)
    ex = np.random.default_rng(1).choice(len(te), min(3, len(te)), replace=False)
    fig, axs = plt.subplots(len(ex), 5, figsize=(19, 2.7 * len(ex)), sharex=True, squeeze=False)
    for a, e in enumerate(ex):
        i = te[e]
        for k, sn in enumerate(SINAIS):
            axs[a, k].plot(ctx.LAM, ctx.Y[i, k], lw=2, label="FDTD")
            axs[a, k].plot(ctx.LAM, Yp[e, k], "--", lw=2, label=ctx.modelo_direto_adotado)
            if a == 0: axs[a, k].set_title(NOME_PT[sn])
        axs[a, 0].set_ylabel(f"r={ctx.sims.radius_nm[i]:.0f}, h={ctx.sims.height_nm[i]:.0f}\nn={ctx.n_true[i]:.2f}")
    axs[0, 0].legend(); [ax.set_xlabel("λ (nm)") for ax in axs[-1]]; plt.tight_layout()
    ctx.reg.salvar_figura("3_4_curvas_reconstruidas")
    ctx.reg.registrar("A", "3.4", "figura", "curvas", ctx.modelo_direto_adotado, 0, {})
    ctx.reg.salvar_secao("3.4")


def secao_3_5(ctx):
    """3.5 — Consistência física: resíduo de ext − (scat + abs) e erro na posição do pico de extinção."""
    for s, tr, te, *_ in ctx.DIVISOES:
        Yp = predicoes_adotado(ctx, s, tr, te)
        resid = Yp[:, 0] - (Yp[:, 1] + Yp[:, 2]); escala = np.abs(Yp[:, 0]).max(axis=1, keepdims=True)
        erro_pico = [ctx.pk.parabola(Yp[e, 0], ctx.pk.escolher(Yp[e, 0]))[0] - ctx.sims.loc[i, "ext_pico_parabolica"]
                     for e, i in enumerate(te)]
        ctx.reg.registrar("A", "3.5", "consistencia", "ext", ctx.modelo_direto_adotado, s, {},
                          residuo_soma_rel_medio=float(np.mean(np.abs(resid) / escala)),
                          residuo_soma_rel_p95=float(np.quantile(np.abs(resid) / escala, 0.95)),
                          erro_pico_ext_MAE_nm=float(np.mean(np.abs(erro_pico))),
                          erro_pico_ext_p95_nm=float(np.quantile(np.abs(erro_pico), 0.95)))
    df = ctx.reg.salvar_secao("3.5")
    print(df[["divisao", "residuo_soma_rel_medio", "erro_pico_ext_MAE_nm", "erro_pico_ext_p95_nm"]].round(4).to_string(index=False))


def secao_3_6(ctx):
    """3.6 — Curva de aprendizado: R² no teste em função do número de geometrias de treino."""
    with Cronometro(ctx.reg, "3.6 curva de aprendizado"):
        for s, tr, te, gtr, gte in ctx.DIVISOES[:max(1, min(3, len(ctx.DIVISOES)))]:
            tamanhos = [n for n in ctx.p["CURVA_APRENDIZADO"] if n <= len(gtr)] + [len(gtr)]
            for n_geo in tamanhos:
                sub = np.random.default_rng(s).choice(gtr, n_geo, replace=False)
                idx = np.where(ctx.sims["geometry_id"].isin(sub).to_numpy() & ctx.MOD)[0]
                for nome in sorted({ctx.modelo_direto_adotado, "ET", "MLP"}):
                    Yp = prever_curvas(ctx, treinar_direto(ctx, nome, idx, s), te)
                    avaliar_curvas(ctx, Yp, te, "3.6", "curva_aprendizado", nome, s, n_geometrias_treino=n_geo)
    df = ctx.reg.salvar_secao("3.6")
    t = df.groupby(["modelo", "n_geometrias_treino", "representacao"])["R2"].mean().reset_index()
    modelos = sorted(t["modelo"].unique())
    fig, axs = plt.subplots(1, len(modelos), figsize=(6 * len(modelos), 4), sharey=True, squeeze=False)
    for ax, nome in zip(axs[0], modelos):
        for sn in SINAIS:
            d = t[(t["modelo"] == nome) & (t["representacao"] == sn)]; ax.plot(d["n_geometrias_treino"], d["R2"], "o-", label=NOME_PT[sn])
        ax.set(title=nome, xlabel="nº de geometrias no treino (×11 níveis)")
    axs[0, 0].set_ylabel("$R^2$ no teste"); axs[0, 0].legend(fontsize=8)
    ctx.reg.salvar_figura("3_6_curva_aprendizado")


def secao_3_7(ctx):
    """3.7 — O modelo direto interpola em n_top? Treina sem um nível e prevê as curvas desse nível."""
    niveis = ctx.p["NIVEIS_INTERP"] or list(ctx.NIVEIS)
    with Cronometro(ctx.reg, "3.7 interpolação em n"):
        for lv in niveis:
            tr = np.where(ctx.MOD & (np.abs(ctx.n_true - lv) > 1e-9))[0]; te = np.where(ctx.MOD & (np.abs(ctx.n_true - lv) < 1e-9))[0]
            for nome in ["ET", "MLP"]:
                Yp = prever_curvas(ctx, treinar_direto(ctx, nome, tr), te)
                ep = [ctx.pk.parabola(Yp[e, 0], ctx.pk.escolher(Yp[e, 0]))[0] - ctx.sims.loc[i, "ext_pico_parabolica"] for e, i in enumerate(te)]
                avaliar_curvas(ctx, Yp, te, "3.7", "nivel_n_ausente", nome, lv, erro_pico_ext_MAE_nm=float(np.mean(np.abs(ep))))
    df = ctx.reg.salvar_secao("3.7")
    print(df.groupby(["modelo", "representacao"])[["R2", "erro_pico_ext_MAE_nm"]].mean().unstack(0).round(4).to_string())
