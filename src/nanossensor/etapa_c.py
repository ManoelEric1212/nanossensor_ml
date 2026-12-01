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


# ------------------------------------------------------------------ 5.6 aumento com geometrias sintéticas
REPS_AUMENTO_GEO = ["esp_5", "esp_ext_abs", "esp_ext_dT"]


def geometrias_intermediarias(geos_tr: np.ndarray, passo=5.0, raio_vizinhanca=10.0, vizinhos_min=2) -> np.ndarray:
    """Geometrias (r, h) em meio-passo da grade de treino, cercadas por geometrias de treino (só interpolação).

    Exige ao menos uma coordenada em meio-passo, de modo que nunca coincidam com geometrias da grade original
    (onde estão as geometrias de teste).
    """
    geos_tr = np.asarray(geos_tr, float)
    rs, hs = np.unique(geos_tr[:, 0]), np.unique(geos_tr[:, 1])
    cand_r = np.unique(np.r_[rs, rs + passo]); cand_h = np.unique(np.r_[hs, hs + passo])
    orig_r, orig_h = set(np.round(rs, 6)), set(np.round(hs, 6))
    out = []
    for r in cand_r:
        for h in cand_h:
            if round(r, 6) in orig_r and round(h, 6) in orig_h:
                continue                                  # ponto da grade original: poderia ser uma geometria de teste
            if not (rs.min() <= r <= rs.max() and hs.min() <= h <= hs.max()):
                continue
            viz = np.sum((np.abs(geos_tr[:, 0] - r) <= raio_vizinhanca) & (np.abs(geos_tr[:, 1] - h) <= raio_vizinhanca))
            if viz >= vizinhos_min:
                out.append((r, h))
    return np.array(out, float).reshape(-1, 2)


def _curvas_sinteticas(ctx, modelo_direto, geos: np.ndarray, niveis) -> tuple[np.ndarray, np.ndarray]:
    """Cubo sintético [geometria × nível, sinal, λ] e os índices correspondentes."""
    NL = ctx.NL; blocos, ns = [], []
    for n in niveis:
        grade = np.column_stack([np.repeat(geos[:, 0], NL), np.repeat(geos[:, 1], NL), np.full(len(geos) * NL, n),
                                 np.tile(ctx.LAM, len(geos))])
        blocos.append(ctx.para_cubo(modelo_direto.predict(grade), len(geos))); ns.append(np.full(len(geos), n))
    return np.concatenate(blocos), np.concatenate(ns)


def _metricas_concentracao(y_true, y_pred) -> dict:
    """Erro em pontos percentuais de etanol (Nita et al., 20 °C), só para índices dentro da faixa calibrada."""
    from .combustivel import CalibracaoNita
    cal = CalibracaoNita()
    lo, hi = float(cal.indice(1.0, 20)), float(cal.indice(0.0, 20))
    ok = (np.asarray(y_true) >= lo - 1e-9) & (np.asarray(y_true) <= hi + 1e-9)
    if not ok.any():
        return {}
    e = 100 * (cal.concentracao(np.asarray(y_pred)[ok], 20) - cal.concentracao(np.asarray(y_true)[ok], 20))
    return {"MAE_pp": float(np.mean(np.abs(e))), "RMSE_pp": float(np.sqrt(np.mean(e ** 2))), "p95_pp": float(np.quantile(np.abs(e), 0.95))}


def secao_5_6(ctx):
    """5.6 — Aumento do treino do inverso com geometrias sintéticas intermediárias (geração pelo modelo direto).

    Pergunta: curvas de geometrias que não foram simuladas, geradas pelo modelo direto, melhoram a estimativa do índice
    em geometrias novas? Compara o mesmo SVR com e sem o aumento, em geometria nova e no protocolo combinado.
    """
    reps = [r for r in ctx.p.get("REPS_AUMENTO_GEO", REPS_AUMENTO_GEO) if r in COMBOS or r.endswith("_norm")]
    combinado = ctx.p.get("AUMENTO_GEO_COMBINADO", True)
    with Cronometro(ctx.reg, "5.6 aumento com geometrias sintéticas"):
        for s, tr, te, *_ in ctx.DIVISOES:
            geos_tr = ctx.sims.iloc[tr][["radius_nm", "height_nm"]].drop_duplicates().to_numpy(float)
            sint = geometrias_intermediarias(geos_tr)
            casos = [("geometria_nova", None)] + ([("combinado", lv) for lv in ctx.NIVEIS] if combinado else [])
            for prot, lv in casos:
                tr_k = tr if lv is None else tr[np.abs(ctx.n_true[tr] - lv) > 1e-9]
                te_k = te if lv is None else te[np.abs(ctx.n_true[te] - lv) < 1e-9]
                if len(te_k) == 0:
                    continue
                direto = treinar_direto(ctx, ctx.modelo_direto_adotado, tr_k, s)
                niveis = np.unique(ctx.n_true[tr_k])
                Cs, ns = _curvas_sinteticas(ctx, direto, sint, niveis) if len(sint) else (None, np.array([]))
                Rs = construir_representacoes(Cs, ctx.LAM) if Cs is not None else None
                for rep in reps:
                    Xr = ctx.REPS[rep].to_numpy(); Xtr, ytr = Xr[tr_k], ctx.n_true[tr_k]
                    for com in (False, True):
                        if com and Rs is None:
                            continue
                        X = np.vstack([Xtr, Rs[rep].to_numpy()]) if com else Xtr
                        y = np.r_[ytr, ns] if com else ytr
                        m = modelo_inverso("SVR", ctx.p, X.shape[1], ctx.n_jobs).fit(X, y)
                        p = m.predict(Xr[te_k])
                        ctx.reg.registrar("C", "5.6", f"{prot}_{'com' if com else 'sem'}_aumento", rep, "SVR", s,
                                          metricas(ctx.n_true[te_k], p), nivel_retirado=lv if lv is not None else np.nan,
                                          n_geometrias_sinteticas=len(sint) if com else 0, n_geometrias_fdtd=len(geos_tr),
                                          **_metricas_concentracao(ctx.n_true[te_k], p))
            print(f"  divisão {s}: {len(geos_tr)} geometrias FDTD + {len(sint)} sintéticas", flush=True)
    df = ctx.reg.salvar_secao("5.6")
    if not len(df):
        return
    df["protocolo_base"] = df["protocolo"].str.replace("_com_aumento", "").str.replace("_sem_aumento", "")
    df["aumento"] = np.where(df["protocolo"].str.endswith("com_aumento"), "com", "sem")
    cols = ["MAE"] + [c for c in ["MAE_pp", "RMSE_pp", "p95_pp"] if c in df]
    tab = df.groupby(["protocolo_base", "representacao", "aumento"])[cols].mean().unstack("aumento")
    ctx.reg.salvar_tabela(tab.reset_index(), "5_6_aumento_geometrias")
    print(tab.round(4).to_string())
    met = "MAE_pp" if "MAE_pp" in df else "MAE"
    g = df.groupby(["protocolo_base", "representacao", "aumento"])[met].mean().unstack("aumento")
    fig, axs = plt.subplots(1, g.index.get_level_values(0).nunique(), figsize=(11, 4), squeeze=False)
    for ax, (prot, d) in zip(axs[0], g.groupby(level=0)):
        d = d.droplevel(0); x = np.arange(len(d))
        ax.bar(x - 0.2, d.get("sem", np.nan), 0.4, label="só FDTD"); ax.bar(x + 0.2, d.get("com", np.nan), 0.4, label="FDTD + geometrias sintéticas")
        ax.set_xticks(x, d.index, rotation=20); ax.set(title=prot, ylabel="MAE (pp de etanol)" if met == "MAE_pp" else "MAE de n_top")
    axs[0, 0].legend(fontsize=8); plt.tight_layout(); ctx.reg.salvar_figura("5_6_aumento_geometrias")


# ------------------------------------------------------------------ 5.7 mapa de erro por geometria (deixa uma de fora)
def secao_5_7(ctx):
    """5.7 — Mapa de erro por geometria: cada geometria sai do treino uma vez (todas as concentrações dela no teste).

    Para cada geometria: SVR treinado com as demais, com e sem o aumento por geometrias sintéticas intermediárias
    (modelo direto treinado só com as demais). Erro em RIU e em pontos percentuais de etanol, mais o número de vizinhos
    de treino a até 10 nm (em raio e altura), para relacionar o erro com a cobertura do espaço de geometrias.
    """
    reps = [r for r in ctx.p.get("REPS_MAPA", ["esp_ext_abs", "esp_ext_dT", "esp_5"]) if r in ctx.REPS]
    geos = ctx.sims[ctx.MOD][["geometry_id", "radius_nm", "height_nm"]].drop_duplicates().reset_index(drop=True)
    with Cronometro(ctx.reg, "5.7 mapa por geometria"):
        for k, g in geos.iterrows():
            te = np.where(ctx.MOD & (ctx.sims["geometry_id"] == g.geometry_id).to_numpy())[0]
            tr = np.where(ctx.MOD & (ctx.sims["geometry_id"] != g.geometry_id).to_numpy())[0]
            geos_tr = ctx.sims.iloc[tr][["radius_nm", "height_nm"]].drop_duplicates().to_numpy(float)
            viz = int(np.sum((np.abs(geos_tr[:, 0] - g.radius_nm) <= 10) & (np.abs(geos_tr[:, 1] - g.height_nm) <= 10)))
            sint = geometrias_intermediarias(geos_tr)
            direto = treinar_direto(ctx, ctx.modelo_direto_adotado, tr, k)
            Cs, ns = _curvas_sinteticas(ctx, direto, sint, np.unique(ctx.n_true[tr])) if len(sint) else (None, np.array([]))
            Rs = construir_representacoes(Cs, ctx.LAM) if Cs is not None else None
            for rep in reps:
                Xr = ctx.REPS[rep].to_numpy()
                for com in (False, True):
                    if com and Rs is None:
                        continue
                    X = np.vstack([Xr[tr], Rs[rep].to_numpy()]) if com else Xr[tr]
                    y = np.r_[ctx.n_true[tr], ns] if com else ctx.n_true[tr]
                    p = modelo_inverso("SVR", ctx.p, X.shape[1], ctx.n_jobs).fit(X, y).predict(Xr[te])
                    ctx.reg.registrar("C", "5.7", f"deixa_uma_geometria_{'com' if com else 'sem'}_aumento", rep, "SVR", k,
                                      metricas(ctx.n_true[te], p), radius_nm=g.radius_nm, height_nm=g.height_nm,
                                      vizinhos_treino=viz, n_geometrias_sinteticas=len(sint) if com else 0,
                                      **_metricas_concentracao(ctx.n_true[te], p))
            print(f"  [{k + 1}/{len(geos)}] r={g.radius_nm:g} h={g.height_nm:g}: {viz} vizinhos de treino", flush=True)
    df = ctx.reg.salvar_secao("5.7")
    df["aumento"] = np.where(df["protocolo"].str.endswith("com_aumento"), "com", "sem")
    met = "MAE_pp" if "MAE_pp" in df else "MAE"
    resumo = df.groupby(["representacao", "aumento"])[met].agg(["mean", "median", lambda x: np.quantile(x, 0.9)]).rename(
        columns={"<lambda_0>": "p90"})
    ctx.reg.salvar_tabela(resumo.reset_index(), "5_7_resumo")
    ctx.reg.salvar_tabela(df.pivot_table(index=["radius_nm", "height_nm", "vizinhos_treino"], columns=["representacao", "aumento"],
                                         values=met).reset_index(), "5_7_mapa_por_geometria")
    print(resumo.round(3).to_string())
    melhor = resumo.xs("com", level="aumento")["median"].idxmin() if "com" in resumo.index.get_level_values(1) else reps[0]
    fig, axs = plt.subplots(1, 2, figsize=(13, 5))
    for ax, aum in zip(axs, ["sem", "com"]):
        d = df[(df["representacao"] == melhor) & (df["aumento"] == aum)]
        rs, hs = sorted(df["radius_nm"].unique()), sorted(df["height_nm"].unique())
        M = np.full((len(hs), len(rs)), np.nan)
        for _, r in d.iterrows():
            M[hs.index(r.height_nm), rs.index(r.radius_nm)] = r[met]
        im = ax.imshow(M, origin="lower", cmap="RdYlGn_r", vmin=0, vmax=np.nanquantile(df[met], 0.95), aspect="auto")
        for i in range(len(hs)):
            for j in range(len(rs)):
                if not np.isnan(M[i, j]): ax.text(j, i, f"{M[i, j]:.1f}", ha="center", va="center", fontsize=8)
        ax.set_xticks(range(len(rs)), [f"{r:g}" for r in rs]); ax.set_yticks(range(len(hs)), [f"{h:g}" for h in hs])
        ax.set(xlabel="raio (nm)", ylabel="altura (nm)", title=f"{melhor} | {'com' if aum == 'com' else 'sem'} geometrias sintéticas")
    fig.colorbar(im, ax=axs, label="MAE (pp de etanol)" if met == "MAE_pp" else "MAE de n_top")
    ctx.reg.salvar_figura("5_7_mapa_por_geometria")
