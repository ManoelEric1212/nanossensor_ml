"""Etapa C — curvas sintéticas geradas pelo modelo direto no treino/teste do modelo inverso.

Pergunta: curvas baratas podem substituir (ou complementar) as do FDTD?
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold

from .etapa_a import treinar_direto, prever_curvas, avaliar_curvas, predicoes_adotado
from .modelos import modelo_inverso
from .registro import metricas, Cronometro
from .representacoes import construir_representacoes, normalizar_por_curva, SINAIS, COMBOS, NOME_PT

# Inclui os sinais mensuráveis (seção 4.11): absorção e transmissão, brutos e normalizados.
REPS_C = ["esp_ext", "esp_ext_dT", "esp_ext_scat", "esp_3", "esp_5", "carac_v2",
          "esp_dT", "esp_dT_norm", "esp_abs_dT", "esp_abs_dT_norm", "esp_ext_dT_norm"]
REPS_POUCAS = ["esp_5", "esp_ext_dT", "esp_abs_dT", "esp_abs_dT_norm"]


def sinteticas(ctx, s, tr, te):
    """Cubo sintético da divisão s: teste fora da amostra; treino por validação cruzada interna (3 partes)."""
    if s in ctx.SINT:
        return ctx.SINT[s]
    C = np.full_like(ctx.Y, np.nan)
    C[te] = predicoes_adotado(ctx, s, tr, te)
    g_tr = ctx.sims["geometry_id"].to_numpy()[tr]
    for a, b in GroupKFold(3).split(tr, groups=g_tr):
        C[tr[b]] = prever_curvas(ctx, treinar_direto(ctx, ctx.modelo_direto_adotado, tr[a], s), tr[b])
    ctx.SINT[s] = C
    return C


def secao_5_2(ctx):
    """5.2 — Fidelidade das curvas e das características sintéticas nas geometrias de teste."""
    fid = []
    with Cronometro(ctx.reg, "5.2 fidelidade das sintéticas"):
        for s, tr, te, *_ in ctx.DIVISOES:
            C = sinteticas(ctx, s, tr, te)
            avaliar_curvas(ctx, C[te], te, "5.2", "fidelidade_sinteticas", ctx.modelo_direto_adotado, s)
            Rr = construir_representacoes(ctx.Y[te], ctx.LAM); Rs = construir_representacoes(C[te], ctx.LAM)
            for c in Rr["carac_v2"].columns:
                fid.append({"divisao": s, "caracteristica": c, **metricas(Rr["carac_v2"][c], Rs["carac_v2"][c])})
    df = ctx.reg.salvar_secao("5.2")
    ctx.reg.salvar_tabela(pd.DataFrame(fid), "5_2_fidelidade_caracteristicas")
    print(df.groupby("representacao")[["R2", "MAE"]].mean().rename(index=NOME_PT).round(4).to_string())


def secao_5_3(ctx):
    """5.3 — Protocolos real→real, synth→real, real→synth e synth→synth."""
    modelos = ["SVR"] + ([] if ctx.rapido else ["ET"])
    with Cronometro(ctx.reg, "5.3 protocolos da Etapa C"):
        for s, tr, te, *_ in ctx.DIVISOES:
            C = sinteticas(ctx, s, tr, te)
            idx = np.r_[tr, te]; pos = {g: l for l, g in enumerate(idx)}
            Rs = construir_representacoes(C[idx], ctx.LAM)
            ltr, lte = [pos[i] for i in tr], [pos[i] for i in te]
            for rep in REPS_C:
                rtr, rte = ctx.REPS[rep].iloc[tr].to_numpy(), ctx.REPS[rep].iloc[te].to_numpy()
                str_, ste = Rs[rep].iloc[ltr].to_numpy(), Rs[rep].iloc[lte].to_numpy()
                casos = {"real_to_real": (rtr, rte), "synth_to_real": (str_, rte), "real_to_synth": (rtr, ste), "synth_to_synth": (str_, ste)}
                for prot, (Xa, Xb) in casos.items():
                    for mdl in modelos:
                        m = modelo_inverso(mdl, ctx.p, Xa.shape[1], ctx.n_jobs).fit(Xa, ctx.n_true[tr])
                        ctx.reg.registrar("C", "5.3", prot, rep, mdl, s, metricas(ctx.n_true[te], m.predict(Xb)))
    df = ctx.reg.salvar_secao("5.3")
    t = df.groupby(["representacao", "modelo", "protocolo"])["MAE"].mean().unstack("protocolo")
    print(t.round(5).to_string())


def secao_5_4(ctx):
    """5.4 — Poucas geometrias FDTD: só FDTD × só sintéticas × FDTD + sintéticas."""
    with Cronometro(ctx.reg, "5.4 poucas geometrias"):
        for s, tr, te, gtr, gte in ctx.DIVISOES[:max(1, min(3, len(ctx.DIVISOES)))]:
            for n_geo in [n for n in ctx.p["C_POUCAS_GEOMETRIAS"] if n < len(gtr)]:
                sub = set(np.random.default_rng(s).choice(gtr, n_geo, replace=False))
                in_sub = ctx.sims["geometry_id"].iloc[tr].isin(sub).to_numpy(); tr_sub, tr_resto = tr[in_sub], tr[~in_sub]
                Cs = prever_curvas(ctx, treinar_direto(ctx, ctx.modelo_direto_adotado, tr_sub, s), tr); pos = {g: l for l, g in enumerate(tr)}
                for rep in REPS_POUCAS:
                    base = rep.removesuffix("_norm"); k = [SINAIS.index(x) for x in COMBOS[base]]
                    Cbase = normalizar_por_curva(Cs) if rep.endswith("_norm") else Cs
                    S_tr = Cbase[:, k, :].reshape(len(tr), -1); R_tr = ctx.REPS[rep].iloc[tr].to_numpy(); R_te = ctx.REPS[rep].iloc[te].to_numpy()
                    l_sub = [pos[i] for i in tr_sub]; l_resto = [pos[i] for i in tr_resto]
                    casos = {"so_FDTD_n": (R_tr[l_sub], ctx.n_true[tr_sub]),
                             "so_sinteticas": (S_tr, ctx.n_true[tr]),
                             "FDTD_n_mais_sinteticas": (np.vstack([R_tr[l_sub], S_tr[l_resto]]), np.r_[ctx.n_true[tr_sub], ctx.n_true[tr_resto]])}
                    for caso, (Xa, ya) in casos.items():
                        m = modelo_inverso("SVR", ctx.p, Xa.shape[1], ctx.n_jobs).fit(Xa, ya)
                        ctx.reg.registrar("C", "5.4", caso, rep, "SVR", s, metricas(ctx.n_true[te], m.predict(R_te)), n_geometrias_FDTD=n_geo)
    df = ctx.reg.salvar_secao("5.4")
    if not len(df):
        return
    t = df.groupby(["representacao", "n_geometrias_FDTD", "protocolo"])["MAE"].mean().unstack("protocolo")
    print(t.round(5).to_string())
    fig, axs = plt.subplots(1, len(REPS_POUCAS), figsize=(6 * len(REPS_POUCAS), 4), sharey=True)
    for ax, rep in zip(axs, REPS_POUCAS):
        if rep in t.index.get_level_values(0):
            for caso in t.columns: ax.plot(t.loc[rep].index, t.loc[rep][caso], "o-", label=caso)
        ax.set(title=rep, xlabel="nº de geometrias FDTD", yscale="log")
    axs[0].set_ylabel("MAE de $n_{top}$"); axs[0].legend(fontsize=8); ctx.reg.salvar_figura("5_4_poucas_geometrias")


def secao_5_5(ctx):
    """5.5 — Aumento do treino do inverso com curvas sintéticas em níveis intermediários (no leave-one-out)."""
    meios = np.round((ctx.NIVEIS[:-1] + ctx.NIVEIS[1:]) / 2, 4)
    geos = ctx.sims[ctx.MOD].drop_duplicates("geometry_id")[["radius_nm", "height_nm"]].to_numpy()
    niveis = ctx.niveis_interp(); NL = ctx.NL
    rep = "esp_5"; k = [SINAIS.index(x) for x in COMBOS[rep]]; R = ctx.REPS[rep].to_numpy()
    prev, prev0 = [], []
    with Cronometro(ctx.reg, "5.5 aumento sintético"):
        for lv in niveis:
            tr = np.where(ctx.MOD & (np.abs(ctx.n_true - lv) > 1e-9))[0]; te = np.where(ctx.MOD & (np.abs(ctx.n_true - lv) < 1e-9))[0]
            dir_ = treinar_direto(ctx, ctx.modelo_direto_interp, tr)
            Xs, ys = [], []
            for nm in meios:
                grade = np.column_stack([np.repeat(geos[:, 0], NL), np.repeat(geos[:, 1], NL), np.full(len(geos) * NL, nm), np.tile(ctx.LAM, len(geos))])
                Cs = ctx.para_cubo(dir_.predict(grade), len(geos)); Xs.append(Cs[:, k, :].reshape(len(geos), -1)); ys.append(np.full(len(geos), nm))
            m1 = modelo_inverso("SVR", ctx.p, R.shape[1], ctx.n_jobs).fit(np.vstack([R[tr]] + Xs), np.r_[ctx.n_true[tr], np.concatenate(ys)])
            m0 = modelo_inverso("SVR", ctx.p, R.shape[1], ctx.n_jobs).fit(R[tr], ctx.n_true[tr])
            prev.append(pd.DataFrame({"nivel": lv, "y_true": ctx.n_true[te], "y_pred": m1.predict(R[te])}))
            prev0.append(pd.DataFrame({"nivel": lv, "y_true": ctx.n_true[te], "y_pred": m0.predict(R[te])}))
    for nome, p in [("sem_aumento", prev0), (f"com_aumento_{ctx.modelo_direto_interp}", prev)]:
        d = pd.concat(p); ctx.reg.registrar("C", "5.5", nome, rep, "SVR", -1, metricas(d["y_true"], d["y_pred"]), niveis_avaliados=str(niveis))
    df = ctx.reg.salvar_secao("5.5")
    print(df[["protocolo", "MAE", "RMSE", "R2"]].round(5).to_string(index=False))
