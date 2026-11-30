"""Etapa B — modelo inverso: representação da curva -> n_top (sem raio nem altura).

Perguntas: H2 (geometria nova), H3 (índice ausente do treino), H4 (controles negativos).
"""
from __future__ import annotations

import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GridSearchCV, GroupKFold

from .modelos import modelo_inverso, modelos_inversos, GRADES_ANINHADA
from .registro import metricas, Cronometro
from .representacoes import construir_representacoes, SINAIS_MENSURAVEIS

REPS_B = ["esp_5", "esp_3", "esp_ext", "esp_ext_dT", "esp_ext_scat", "carac_v1", "carac_v2", "picos_v1", "picos_v2", "so_geometria"]
REPS_LOO = ["esp_5", "esp_3", "esp_ext_dT", "carac_v1", "carac_v2", "picos_v2"]
CONFIGS_COMB = [("esp_5", "SVR"), ("esp_3", "SVR"), ("carac_v1", "SVR"), ("carac_v2", "SVR"), ("carac_v1", "ET")]


# ---------------------------------------------------------------- utilidades
def _ajustar_prever(ctx, modelo, X, y, tr, te):
    m = modelo_inverso(modelo, ctx.p, X.shape[1], ctx.n_jobs); m.fit(X.iloc[tr], y[tr]); return m.predict(X.iloc[te])


def _internos(ctx, out):
    return out["nivel_retirado"].between(ctx.NIVEIS[1] - 1e-9, ctx.NIVEIS[-2] + 1e-9)


def inv_calibrado(ctx, rep, modelo, secao="4.3", X=None, rotulo=None):
    """Protocolo geometria nova: divisões por geometria, todos os níveis no treino."""
    X = ctx.REPS[rep] if X is None else X; y = ctx.n_true; prev = []
    for s, tr, te, *_ in ctx.DIVISOES:
        t0 = time.time(); p = _ajustar_prever(ctx, modelo, X, y, tr, te)
        ctx.reg.registrar("B", secao, "geometria_nova", rotulo or rep, modelo, s, metricas(y[te], p), segundos=time.time() - t0)
        prev.append(pd.DataFrame({"divisao": s, "sim": te, "y_true": y[te], "y_pred": p}))
    out = pd.concat(prev, ignore_index=True); ctx.PRED_B[(secao, rotulo or rep, modelo)] = out; return out


def inv_loo(ctx, rep, modelo, secao="4.7", X=None, alvo=None, offset=0.0, mascara=None, rotulo=None):
    """Protocolo índice novo (leave-one-n_top-out) nas geometrias de modelagem."""
    X = ctx.REPS[rep] if X is None else X
    alvo = ctx.n_true if alvo is None else alvo
    off = np.broadcast_to(offset, ctx.n_true.shape)
    base = ctx.MOD if mascara is None else (ctx.MOD & mascara)
    prev = []
    for lv in np.unique(ctx.n_true[base]):
        te = np.where(base & (np.abs(ctx.n_true - lv) < 1e-9))[0]; tr = np.where(base & (np.abs(ctx.n_true - lv) > 1e-9))[0]
        p = _ajustar_prever(ctx, modelo, X, alvo, tr, te)
        prev.append(pd.DataFrame({"nivel_retirado": lv, "sim": te, "y_true": alvo[te] + off[te], "y_pred": p + off[te]}))
    out = pd.concat(prev, ignore_index=True); inter = _internos(ctx, out)
    extra = {"MAE_internos": mean_absolute_error(out.loc[inter, "y_true"], out.loc[inter, "y_pred"]) if inter.any() else np.nan,
             "frac_mais_perto_de_outro_nivel": float((np.abs(out["y_pred"] - out["y_true"]) > 0.005).mean()),
             **{f"MAE_{lv:.2f}": mean_absolute_error(d["y_true"], d["y_pred"]) for lv, d in out.groupby("nivel_retirado")}}
    ctx.reg.registrar("B", secao, "loo_nivel", rotulo or rep, modelo, -1, metricas(out["y_true"], out["y_pred"]), **extra)
    ctx.PRED_B[(secao, rotulo or rep, modelo)] = out; return out


def inv_combinado(ctx, rep, modelo, secao="4.9"):
    """Protocolo geometria e índice novos: para cada divisão e nível k."""
    X = ctx.REPS[rep]; prev = []
    for s, tr, te, *_ in ctx.DIVISOES:
        for lv in ctx.NIVEIS:
            tr_k = tr[np.abs(ctx.n_true[tr] - lv) > 1e-9]; te_k = te[np.abs(ctx.n_true[te] - lv) < 1e-9]
            if len(te_k) == 0: continue
            p = _ajustar_prever(ctx, modelo, X, ctx.n_true, tr_k, te_k)
            prev.append(pd.DataFrame({"divisao": s, "nivel_retirado": lv, "sim": te_k, "y_true": ctx.n_true[te_k], "y_pred": p}))
    out = pd.concat(prev, ignore_index=True); inter = _internos(ctx, out)
    ctx.reg.registrar("B", secao, "combinado", rep, modelo, -1, metricas(out["y_true"], out["y_pred"]),
                      MAE_internos=mean_absolute_error(out.loc[inter, "y_true"], out.loc[inter, "y_pred"]))
    ctx.PRED_B[(secao, rep, modelo)] = out; return out


def _medias_43(ctx):
    d = ctx.reg.da_secao("4.3")
    return d.groupby(["representacao", "modelo"])["MAE"].mean().reset_index() if len(d) else pd.DataFrame()


# ---------------------------------------------------------------- seções
def secao_4_3(ctx):
    """4.3 — Regime calibrado: todas as representações × todos os modelos (H2)."""
    with Cronometro(ctx.reg, "4.3 regime calibrado"):
        for rep in REPS_B:
            for mdl in modelos_inversos(ctx.p):
                if mdl == "GP" and ctx.REPS[rep].shape[1] > 300: continue
                inv_calibrado(ctx, rep, mdl)
    df = ctx.reg.salvar_secao("4.3")
    piv = df.groupby(["representacao", "modelo"])["MAE"].mean().unstack()
    ctx.reg.salvar_tabela(piv.reset_index(), "4_3_MAE_por_representacao_e_modelo")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.imshow(np.log10(piv.values), cmap="Greens_r", aspect="auto")
    ax.set_xticks(range(piv.shape[1]), piv.columns); ax.set_yticks(range(piv.shape[0]), piv.index)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]): ax.text(j, i, f"{piv.values[i, j]:.4f}", ha="center", va="center", fontsize=8)
    ax.set_title("Inverso, geometria nova: MAE de $n_{top}$ (cor em log)"); ctx.reg.salvar_figura("4_3_heatmap_mae")
    print(df.groupby(["representacao", "modelo"])["MAE"].mean().sort_values().head(12).round(5).to_string())


def secao_4_4(ctx):
    """4.4 — Validação aninhada: hiperparâmetros escolhidos só nas geometrias de treino."""
    m = _medias_43(ctx)
    if len(m):
        melhores = m[(m["representacao"] != "so_geometria") & m["modelo"].isin(GRADES_ANINHADA)].nsmallest(4, "MAE")
    else:
        melhores = pd.DataFrame({"representacao": ["esp_5", "esp_ext_dT", "esp_ext"], "modelo": ["SVR"] * 3})
    with Cronometro(ctx.reg, "4.4 validação aninhada"):
        for _, c in melhores.iterrows():
            X = ctx.REPS[c["representacao"]]
            for s, tr, te, *_ in ctx.DIVISOES:
                g = ctx.sims["geometry_id"].to_numpy()[tr]
                est = modelo_inverso(c["modelo"], ctx.p, X.shape[1], ctx.n_jobs)
                if c["modelo"] == "SVR":  # C alto e ε pequeno convergem devagar: limita só a busca
                    est.set_params(m__max_iter=ctx.p.get("SVR_MAX_ITER_BUSCA", 200_000))
                busca = GridSearchCV(est, GRADES_ANINHADA[c["modelo"]],
                                     cv=GroupKFold(3), scoring="neg_mean_absolute_error", n_jobs=ctx.n_jobs)
                busca.fit(X.iloc[tr], ctx.n_true[tr], groups=g)
                ctx.reg.registrar("B", "4.4", "geometria_nova_aninhada", c["representacao"], c["modelo"], s,
                                  metricas(ctx.n_true[te], busca.predict(X.iloc[te])), melhores_hiperparametros=str(busca.best_params_))
    df = ctx.reg.salvar_secao("4.4")
    print(df.groupby(["representacao", "modelo"])[["MAE"]].mean().round(5).to_string())
    print("Hiperparâmetros escolhidos:", df["melhores_hiperparametros"].value_counts().to_dict())


def secao_4_5(ctx):
    """4.5 — Controle: n_top embaralhado no treino (deve falhar, R² ≤ 0)."""
    m = _medias_43(ctx)
    if len(m):
        alvos = [m[m["representacao"].str.startswith("esp")].nsmallest(1, "MAE").iloc[0],
                 m[m["representacao"].str.startswith("carac")].nsmallest(1, "MAE").iloc[0]]
        alvos = [(a["representacao"], a["modelo"]) for a in alvos]
    else:
        alvos = [("esp_5", "SVR"), ("carac_v1", "SVR")]
    with Cronometro(ctx.reg, "4.5 permutação"):
        for rep, mdl in alvos:
            X = ctx.REPS[rep]
            for r_ in range(ctx.p["N_PERMUTACOES"]):
                s, tr, te, *_ = ctx.DIVISOES[r_ % len(ctx.DIVISOES)]
                y_emb = ctx.n_true.copy(); y_emb[tr] = np.random.default_rng(r_).permutation(ctx.n_true[tr])
                mod = modelo_inverso(mdl, ctx.p, X.shape[1], ctx.n_jobs).fit(X.iloc[tr], y_emb[tr])
                ctx.reg.registrar("B", "4.5", "alvo_embaralhado", rep, mdl, r_, metricas(ctx.n_true[te], mod.predict(X.iloc[te])))
    df = ctx.reg.salvar_secao("4.5")
    print(df.groupby(["representacao", "modelo"])[["MAE", "R2"]].agg(["mean", "max"]).round(4).to_string())


def secao_4_6(ctx):
    """4.6 — Controle: só fluxos de background (quantifica o atalho da interface)."""
    if "so_background_curvas" not in ctx.REPS:
        print("Fluxos de background ausentes na base: seção 4.6 não executada."); return
    with Cronometro(ctx.reg, "4.6 controle de background"):
        for mdl in ["SVR", "ET", "Ridge"]:
            inv_calibrado(ctx, "so_background_curvas", mdl, secao="4.6")
            inv_loo(ctx, "so_background_curvas", mdl, secao="4.6")
    df = ctx.reg.salvar_secao("4.6")
    print(df.groupby(["protocolo", "modelo"])[["MAE", "R2"]].mean().round(6).to_string())


def secao_4_7(ctx):
    """4.7 — Índice ausente do treino (leave-one-n_top-out) (H3)."""
    modelos = ["ET", "SVR", "Ridge", "MLP"] + (["GP"] if ctx.p["USAR_GP"] else [])
    with Cronometro(ctx.reg, "4.7 leave-one-out"):
        for rep in REPS_LOO:
            for mdl in modelos:
                if mdl == "GP" and ctx.REPS[rep].shape[1] > 300: continue
                inv_loo(ctx, rep, mdl)
    df = ctx.reg.salvar_secao("4.7")
    print(df[["representacao", "modelo", "MAE", "MAE_internos", "frac_mais_perto_de_outro_nivel"]].sort_values("MAE").round(5).to_string(index=False))
    cols = [f"MAE_{lv:.2f}" for lv in ctx.NIVEIS]; top = df.nsmallest(6, "MAE")
    fig, axs = plt.subplots(1, 2, figsize=(16, 4.5))
    for _, r in top.iterrows():
        axs[0].plot(ctx.NIVEIS, r[cols].values.astype(float), "o-", ms=4, label=f"{r.representacao} | {r.modelo}")
    axs[0].axhline(0.01, ls=":", c="k"); axs[0].set(yscale="log", xlabel="nível retirado", ylabel="MAE", title="MAE por nível retirado")
    axs[0].legend(fontsize=7)
    melhor_carac = df[df.representacao.str.startswith("carac")].nsmallest(1, "MAE")
    for (_, r), cor in zip(list(top.head(1).iterrows()) + list(melhor_carac.iterrows()), ["#1b5e3b", "#e07b00"]):
        d = ctx.PRED_B.get(("4.7", r.representacao, r.modelo))
        if d is None: continue
        axs[1].scatter(d["y_true"] + np.random.default_rng(0).normal(0, .0012, len(d)), d["y_pred"], s=5, alpha=.4, c=cor,
                       label=f"{r.representacao} | {r.modelo}")
    axs[1].plot(ctx.NIVEIS, ctx.NIVEIS, "k--")
    axs[1].set(xlabel="nível retirado (verdadeiro)", ylabel="$n_{top}$ previsto", title="Para onde vão as previsões"); axs[1].legend(fontsize=8)
    plt.tight_layout(); ctx.reg.salvar_figura("4_7_loo")


def secao_4_8(ctx):
    """4.8 — Alternativas para o índice novo: calibração linear por geometria e formulação relativa."""
    with Cronometro(ctx.reg, "4.8 alternativas"):
        sims = ctx.sims
        for col in ["ext_pico_discreta", "ext_pico_parabolica", "ext_pico_lorentziana"]:
            prev = []
            for lv in ctx.NIVEIS:
                for g, d in sims[ctx.MOD].groupby("geometry_id"):
                    te = d[np.abs(d["n_top"] - lv) < 1e-9]; tr = d[np.abs(d["n_top"] - lv) > 1e-9]
                    a, b = np.polyfit(tr["n_top"], tr[col], 1)
                    p = (te[col].to_numpy() - b) / a if abs(a) > 1e-9 else np.full(len(te), tr["n_top"].mean())
                    prev.append(pd.DataFrame({"nivel_retirado": lv, "y_true": te["n_top"].to_numpy(), "y_pred": np.clip(p, ctx.NIVEIS.min() - 0.1, ctx.NIVEIS.max() + 0.1)}))
            out = pd.concat(prev); inter = _internos(ctx, out)
            ctx.reg.registrar("B", "4.8", "loo_nivel", f"calibracao_linear_{col.replace('ext_pico_', '')}", "linear_por_geometria", -1,
                              metricas(out["y_true"], out["y_pred"]), MAE_internos=mean_absolute_error(out.y_true[inter], out.y_pred[inter]))
        ref = ctx.NIVEIS[0]
        ref_de = {g: i for i, (g, n) in enumerate(zip(sims["geometry_id"], ctx.n_true)) if abs(n - ref) < 1e-9}
        tem_ref = np.array([(g in ref_de) and abs(n - ref) > 1e-9 for g, n in zip(sims["geometry_id"], ctx.n_true)])
        iref = np.array([ref_de.get(g, 0) for g in sims["geometry_id"]])
        E = ctx.REPS["esp_5"].to_numpy()
        ctx.REPS["rel_esp"] = pd.DataFrame(np.hstack([E[iref], E - E[iref]]))
        F = ctx.REPS["carac_v2"]; pc = [c for c in F if c.endswith(("_pico_lam", "_vale_lam"))]; ac = [c for c in F if c.endswith("_pico_amp")]
        rp = {f"ref_{c}": F[c].to_numpy()[iref] for c in pc}
        rp.update({f"d_{c}": F[c].to_numpy() - F[c].to_numpy()[iref] for c in pc})
        rp.update({f"razao_{c}": F[c].to_numpy() / F[c].to_numpy()[iref] for c in ac})
        ctx.REPS["rel_picos"] = pd.DataFrame(rp)
        for rep in ["rel_esp", "rel_picos"]:
            for mdl in ["SVR", "Ridge", "ET"] + (["GP"] if ctx.p["USAR_GP"] else []):
                inv_loo(ctx, rep, mdl, secao="4.8", alvo=ctx.n_true - ref, offset=ref, mascara=tem_ref)
        for rep in ["esp_5", "carac_v2"]:
            inv_loo(ctx, rep, "SVR", secao="4.8", mascara=tem_ref, rotulo=f"{rep}_sem_nivel_{ref:.2f}")
    df = ctx.reg.salvar_secao("4.8")
    print(df.sort_values("MAE")[["representacao", "modelo", "MAE", "MAE_internos"]].round(5).to_string(index=False))


def secao_4_9(ctx):
    """4.9 — Geometria e índice novos (o caso mais difícil)."""
    configs = list(CONFIGS_COMB)
    if ctx.p["USAR_GP"]:  # o GP foi o melhor no leave-one-out do modo completo: confirmar no caso mais difícil
        configs += [("esp_5", "GP"), ("esp_3", "GP"), ("esp_ext_dT", "GP"), ("carac_v2", "GP")]
    with Cronometro(ctx.reg, "4.9 combinado"):
        for rep, mdl in configs:
            inv_combinado(ctx, rep, mdl)
    df = ctx.reg.salvar_secao("4.9")
    print(df[["representacao", "modelo", "MAE", "MAE_internos", "R2"]].sort_values("MAE").round(5).to_string(index=False))


NIVEIS_PERT = {"ruido": [0.005, 0.01, 0.02, 0.05], "amplitude": [0.01, 0.02, 0.05, 0.10],
               "linha_base": [0.005, 0.01, 0.02, 0.05], "eixo": [0.5, 1, 2, 5]}


def perturbar(C, lam, tipo, nivel, semente):
    """Aplica uma perturbação típica de medição ao cubo C [sim, sinal, λ]."""
    rng = np.random.default_rng(semente); C = C.copy()
    if tipo == "ruido": C = C * (1 + nivel * rng.standard_normal(C.shape))
    elif tipo == "amplitude": C = C * (1 + nivel * rng.choice([-1, 1], size=(C.shape[0], 1, 1)))
    elif tipo == "linha_base":
        amp = np.ptp(C, axis=2, keepdims=True); C = C + nivel * amp * rng.choice([-1, 1], size=(C.shape[0], 1, 1))
    elif tipo == "eixo":
        for i in range(C.shape[0]):
            d = nivel * rng.choice([-1, 1])
            for k in range(C.shape[1]): C[i, k] = np.interp(lam + d, lam, C[i, k])
    return C


def secao_4_10(ctx):
    """4.10 — Robustez: perturba só as curvas de teste e recalcula as representações."""
    reps = ["esp_5", "carac_v1", "carac_v2"]
    with Cronometro(ctx.reg, "4.10 robustez"):
        for s, tr, te, *_ in ctx.DIVISOES[:ctx.p["ROB_SPLITS"]]:
            modelos = {rep: modelo_inverso("SVR", ctx.p, ctx.REPS[rep].shape[1], ctx.n_jobs).fit(ctx.REPS[rep].iloc[tr], ctx.n_true[tr]) for rep in reps}
            for tipo, niveis in NIVEIS_PERT.items():
                for nv in [0] + niveis:
                    for r_ in range(ctx.p["ROB_REPETICOES"]):
                        Cp = perturbar(ctx.Y[te], ctx.LAM, tipo, nv, 1000 * s + r_) if nv else ctx.Y[te]
                        Rp = construir_representacoes(Cp, ctx.LAM)
                        for rep, mdl in modelos.items():
                            ctx.reg.registrar("B", "4.10", f"robustez_{tipo}", rep, "SVR", s, metricas(ctx.n_true[te], mdl.predict(Rp[rep])),
                                              perturbacao=tipo, intensidade=nv, repeticao=r_)
    df = ctx.reg.salvar_secao("4.10")
    fig, axs = plt.subplots(1, 4, figsize=(18, 3.8))
    for ax, tipo in zip(axs, NIVEIS_PERT):
        d = df[df["perturbacao"] == tipo].groupby(["representacao", "intensidade"])["MAE"].agg(["mean", "std"]).reset_index()
        for rep, dd in d.groupby("representacao"): ax.errorbar(dd["intensidade"], dd["mean"], dd["std"], fmt="o-", capsize=3, label=rep)
        ax.axhline(0.01, ls=":", c="k"); ax.set(title=tipo, xlabel="intensidade")
    axs[0].set_ylabel("MAE de $n_{top}$"); axs[0].legend(fontsize=8); plt.tight_layout(); ctx.reg.salvar_figura("4_10_robustez")


def secao_4_11(ctx):
    """4.11 — Sinais mensuráveis: o índice pode ser estimado só com transmissão e/ou absorção/extinção?

    Sugestão do coorientador: num experimento, transmissão (ΔT) e extinção são os sinais mais fáceis de medir.
    Compara cada combinação em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos
    geometria nova, índice novo e geometria + índice novos, e testa a robustez das melhores combinações.
    """
    reps = list(SINAIS_MENSURAVEIS) + [f"{r}_norm" for r in SINAIS_MENSURAVEIS]
    # O GP é caro (cerca de 130 ajustes por combinação): por padrão roda só nas combinações de interesse da aplicação.
    reps_gp = ctx.p.get("GP_REPS_4_11", ["esp_abs_dT", "esp_abs_dT_norm", "esp_ext_dT", "esp_ext_dT_norm"])
    tarefas = [(rep, "SVR") for rep in reps] + ([(rep, "GP") for rep in reps if rep in reps_gp] if ctx.p["USAR_GP"] else [])
    with Cronometro(ctx.reg, "4.11 sinais mensuráveis"):
        for k, (rep, mdl) in enumerate(tarefas, 1):
            t0 = time.time()
            print(f"  [{k}/{len(tarefas)}] {rep} | {mdl} ...", end=" ", flush=True)
            inv_calibrado(ctx, rep, mdl, secao="4.11")
            inv_loo(ctx, rep, mdl, secao="4.11")
            inv_combinado(ctx, rep, mdl, secao="4.11")
            print(f"{time.time() - t0:.0f} s", flush=True)
        print("  robustez (bruto × normalizado)...", flush=True)
        rob = ["esp_dT", "esp_dT_norm", "esp_ext_dT", "esp_ext_dT_norm"]
        for s, tr, te, *_ in ctx.DIVISOES[:ctx.p["ROB_SPLITS"]]:
            modelos_ = {rep: modelo_inverso("SVR", ctx.p, ctx.REPS[rep].shape[1], ctx.n_jobs).fit(ctx.REPS[rep].iloc[tr], ctx.n_true[tr])
                        for rep in rob}
            for tipo, niveis in NIVEIS_PERT.items():
                for nv in [0] + niveis:
                    for r_ in range(ctx.p["ROB_REPETICOES"]):
                        Cp = perturbar(ctx.Y[te], ctx.LAM, tipo, nv, 1000 * s + r_) if nv else ctx.Y[te]
                        Rp = construir_representacoes(Cp, ctx.LAM)
                        for rep, mdl in modelos_.items():
                            ctx.reg.registrar("B", "4.11", f"robustez_{tipo}", rep, "SVR", s,
                                              metricas(ctx.n_true[te], mdl.predict(Rp[rep])),
                                              perturbacao=tipo, intensidade=nv, repeticao=r_)
    df = ctx.reg.salvar_secao("4.11")
    prot = df[~df["protocolo"].str.startswith("robustez")]
    tab = prot.groupby(["representacao", "modelo", "protocolo"])["MAE"].mean().unstack("protocolo")
    ctx.reg.salvar_tabela(tab.reset_index(), "4_11_sinais_mensuraveis")
    print(tab.round(5).to_string())
    # figura 1: MAE por representação e protocolo (SVR)
    t = prot[prot["modelo"] == "SVR"].groupby(["representacao", "protocolo"])["MAE"].mean().unstack()
    t = t.reindex([r for r in reps if r in t.index])
    fig, ax = plt.subplots(figsize=(11, 4.2)); x = np.arange(len(t)); w = 0.27
    for j, pr in enumerate([c for c in ["geometria_nova", "loo_nivel", "combinado"] if c in t.columns]):
        ax.bar(x + (j - 1) * w, t[pr], w, label=pr)
    ax.axhline(0.01, ls=":", c="k"); ax.set_yscale("log"); ax.set_xticks(x, t.index, rotation=30, ha="right")
    ax.set(ylabel="MAE de $n_{top}$", title="Sinais mensuráveis (SVR): bruto × normalizado"); ax.legend(fontsize=8)
    plt.tight_layout(); ctx.reg.salvar_figura("4_11_sinais_mensuraveis")
    # figura 2: robustez, bruto × normalizado
    r = df[df["protocolo"].str.startswith("robustez")]
    if len(r):
        fig, axs = plt.subplots(1, 4, figsize=(18, 3.8))
        for ax, tipo in zip(axs, NIVEIS_PERT):
            d = r[r["perturbacao"] == tipo].groupby(["representacao", "intensidade"])["MAE"].mean().reset_index()
            for rep, dd in d.groupby("representacao"):
                ax.plot(dd["intensidade"], dd["MAE"], "o-" if rep.endswith("_norm") else "s--", label=rep)
            ax.axhline(0.01, ls=":", c="k"); ax.set(title=tipo, xlabel="intensidade")
        axs[0].set_ylabel("MAE de $n_{top}$"); axs[0].legend(fontsize=7); plt.tight_layout()
        ctx.reg.salvar_figura("4_11_robustez_bruto_normalizado")


REPS_ROB_GP = ["esp_5", "esp_ext_dT", "esp_ext_dT_norm", "esp_abs_dT", "esp_abs_dT_norm"]


def secao_4_12(ctx):
    """4.12 — Robustez do processo gaussiano (GP) comparada à do SVR.

    No modo completo o GP foi o melhor inverso (erro ~10x menor que o SVR), mas as curvas FDTD não têm ruído.
    Esta seção treina GP e SVR com curvas limpas e testa em curvas perturbadas (ruído, amplitude, linha de base,
    eixo), como na 4.10. Para o GP, mede também a cobertura do intervalo de ±2 desvios-padrão previsto: se o
    modelo "sabe quando não sabe", a cobertura deve ficar perto de 95% mesmo com dados perturbados.
    """
    if not ctx.p["USAR_GP"]:
        print("USAR_GP = False: seção 4.12 compara GP e SVR e só roda com o GP ativado (modo completo)."); return
    reps = [r for r in ctx.p.get("REPS_ROB_GP", REPS_ROB_GP) if r in ctx.REPS]
    with Cronometro(ctx.reg, "4.12 robustez do GP"):
        for s, tr, te, *_ in ctx.DIVISOES[:ctx.p["ROB_SPLITS"]]:
            t0 = time.time()
            modelos_ = {(rep, mdl): modelo_inverso(mdl, ctx.p, ctx.REPS[rep].shape[1], ctx.n_jobs).fit(ctx.REPS[rep].iloc[tr], ctx.n_true[tr])
                        for rep in reps for mdl in ("SVR", "GP")}
            for tipo, niveis in NIVEIS_PERT.items():
                for nv in [0] + niveis:
                    for r_ in range(ctx.p["ROB_REPETICOES"]):
                        Cp = perturbar(ctx.Y[te], ctx.LAM, tipo, nv, 1000 * s + r_) if nv else ctx.Y[te]
                        Rp = construir_representacoes(Cp, ctx.LAM)
                        for (rep, mdl), m in modelos_.items():
                            extra = {"perturbacao": tipo, "intensidade": nv, "repeticao": r_}
                            if mdl == "GP":
                                p, sd = m.predict(Rp[rep], return_std=True)
                                z = np.abs(p - ctx.n_true[te]) / np.maximum(sd, 1e-12)
                                extra.update(cobertura_2sigma=float(np.mean(z <= 2)), desvio_previsto_medio=float(np.mean(sd)))
                            else:
                                p = m.predict(Rp[rep])
                            ctx.reg.registrar("B", "4.12", f"robustez_{tipo}", rep, mdl, s, metricas(ctx.n_true[te], p), **extra)
            print(f"  divisão {s}: {time.time() - t0:.0f} s", flush=True)
    df = ctx.reg.salvar_secao("4.12")
    tab = df.groupby(["perturbacao", "intensidade", "representacao", "modelo"])["MAE"].mean().unstack(["representacao", "modelo"])
    ctx.reg.salvar_tabela(tab.reset_index(), "4_12_robustez_GP_SVR")
    print(tab.round(4).to_string())
    cob = df[df["modelo"] == "GP"].groupby(["perturbacao", "intensidade", "representacao"])["cobertura_2sigma"].mean().unstack()
    ctx.reg.salvar_tabela(cob.reset_index(), "4_12_cobertura_GP")
    print("\nCobertura do intervalo ±2σ do GP (ideal ≈ 0,95):"); print(cob.round(3).to_string())
    fig, axs = plt.subplots(2, 4, figsize=(19, 7.5), sharex="col")
    for j, tipo in enumerate(NIVEIS_PERT):
        d = df[df["perturbacao"] == tipo]
        g = d.groupby(["representacao", "modelo", "intensidade"])["MAE"].mean().reset_index()
        for (rep, mdl), dd in g.groupby(["representacao", "modelo"]):
            axs[0, j].plot(dd["intensidade"], dd["MAE"], "o-" if mdl == "GP" else "s--", label=f"{rep} | {mdl}")
        axs[0, j].axhline(0.01, ls=":", c="k"); axs[0, j].set(title=tipo, yscale="log")
        c = d[d["modelo"] == "GP"].groupby(["representacao", "intensidade"])["cobertura_2sigma"].mean().reset_index()
        for rep, dd in c.groupby("representacao"):
            axs[1, j].plot(dd["intensidade"], dd["cobertura_2sigma"], "o-", label=rep)
        axs[1, j].axhline(0.95, ls=":", c="k"); axs[1, j].set(xlabel="intensidade", ylim=(0, 1.02))
    axs[0, 0].set_ylabel("MAE de $n_{top}$"); axs[1, 0].set_ylabel("cobertura ±2σ (GP)")
    axs[0, 0].legend(fontsize=6, ncol=2); axs[1, 0].legend(fontsize=7)
    plt.tight_layout(); ctx.reg.salvar_figura("4_12_robustez_GP_SVR")
