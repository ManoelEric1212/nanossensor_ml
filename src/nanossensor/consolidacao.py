"""Parte 7 — Consolidação: tabela-mestra, tabelas LaTeX, vereditos das hipóteses e registro da execução."""
from __future__ import annotations

import json
import platform
from datetime import datetime

import numpy as np
import pandas as pd
import sklearn

from . import relatorio
from .representacoes import SINAIS, NOME_PT, CURTO


def _latex(ctx, df, nome, legenda):
    try:
        (ctx.reg.dir_tab / f"{nome}.tex").write_text(
            df.to_latex(index=True, float_format="%.4f", caption=legenda, label=f"tab:{nome}"), encoding="utf-8")
    except Exception as e:  # jinja2 ausente, por exemplo
        print(f"LaTeX não gerado para {nome}: {e}")
    df.reset_index().to_csv(ctx.reg.dir_tab / f"{nome}.csv", index=False)


def hipoteses(ctx, M: pd.DataFrame) -> pd.DataFrame:
    """Vereditos automáticos de H1–H4 a partir dos resultados da rodada (critérios explícitos)."""
    sec = lambda s: M[M["secao"] == s]
    linhas = []
    d = sec("3.2"); d = d[d["modelo"] == ctx.modelo_direto_adotado] if len(d) else d
    if len(d):
        r2 = d[d["representacao"].isin(SINAIS[:4])].groupby("representacao")["R2"].mean()
        v = "sustentada" if (r2 > 0.99).sum() >= 4 else ("parcial" if (r2 > 0.95).sum() >= 4 else "não sustentada")
        linhas.append({"hipotese": "H1", "veredito": v, "criterio": "R² > 0,99 nos 4 sinais principais (modelo adotado)",
                       "evidencia": "; ".join(f"{CURTO[k]}={x:.4f}" for k, x in r2.items())})
    d = sec("4.3")
    if len(d):
        m = d.groupby(["representacao", "modelo"])["MAE"].mean()
        best = m[[i for i in m.index if i[0].startswith("esp")]].min()
        g = d[d["representacao"] == "so_geometria"]["R2"].mean()
        v = "sustentada" if best < 0.005 and g < 0.1 else "parcial"
        linhas.append({"hipotese": "H2", "veredito": v, "criterio": "melhor espectro MAE < 0,005 e só geometria R² < 0,1",
                       "evidencia": f"melhor espectro MAE={best:.5f}; só geometria R²={g:.3f}"})
    d = sec("4.9")
    if len(d):
        mae = lambda rep, mdl: d[(d["representacao"] == rep) & (d["modelo"] == mdl)]["MAE"].min()
        c_et, c_svr, e_svr = mae("carac_v1", "ET"), mae("carac_v1", "SVR"), mae("esp_5", "SVR")
        v = "sustentada (modelos contínuos)" if e_svr < 0.005 else "não sustentada"
        linhas.append({"hipotese": "H3", "veredito": v, "criterio": "geometria e índice novos: espectros + SVR com MAE < 0,005",
                       "evidencia": f"esp_5 SVR {e_svr:.5f}; carac_v1 SVR {c_svr:.5f}; carac_v1 ET {c_et:.5f}"})
    d = sec("4.5")
    if len(d):
        g = sec("4.3"); g = g[g["representacao"] == "so_geometria"]["R2"].mean() if len(g) else np.nan
        v = "sustentada" if d["R2"].max() < 0.1 and (np.isnan(g) or g < 0.1) else "não sustentada"
        linhas.append({"hipotese": "H4", "veredito": v, "criterio": "alvo embaralhado e só geometria com R² < 0,1",
                       "evidencia": f"embaralhado R² máx={d['R2'].max():.3f}; só geometria R²={g:.3f}"})
    return pd.DataFrame(linhas)


def consolidar(ctx):
    """Gera a tabela-mestra, tabelas resumo (CSV + LaTeX), vereditos e o registro da execução."""
    M = ctx.reg.mestra()
    if not len(M):
        print("Nada para consolidar."); return
    M["secao"] = M["secao"].astype(str)
    M.to_csv(ctx.reg.dir_tab / "7_1_tabela_mestra.csv", index=False)
    sec = lambda s: M[M["secao"] == s]
    if len(sec("3.2")):
        _latex(ctx, sec("3.2").groupby(["representacao", "modelo"])["R2"].mean().unstack().loc[SINAIS].rename(index=NOME_PT),
               "A_regressores_R2", "Modelo direto: $R^2$ médio por sinal e regressor")
    if len(sec("4.3")):
        d = sec("4.3").groupby(["representacao", "modelo"])[["MAE", "R2"]].mean()
        _latex(ctx, d.loc[d.groupby(level=0)["MAE"].idxmin()].sort_values("MAE"), "B_calibrado_melhores",
               "Inverso, geometria nova: melhor modelo por representação")
    if len(sec("4.7")):
        d = sec("4.7").set_index(["representacao", "modelo"])[["MAE", "MAE_internos", "R2"]]
        _latex(ctx, d.loc[d.groupby(level=0)["MAE"].idxmin()].sort_values("MAE"), "B_loo_melhores", "Índice ausente: melhor modelo por representação")
    if len(sec("4.9")):
        _latex(ctx, sec("4.9").set_index(["representacao", "modelo"])[["MAE", "MAE_internos", "R2"]], "B_combinado", "Geometria e índice novos")
    if len(sec("5.3")):
        _latex(ctx, sec("5.3").groupby(["representacao", "protocolo"])["MAE"].mean().unstack(), "C_protocolos", "Etapa C: MAE por protocolo")
    H = hipoteses(ctx, M); H.to_csv(ctx.reg.dir_tab / "7_3_hipoteses.csv", index=False)
    print(H.to_string(index=False))
    reg = {"data": datetime.now().isoformat(timespec="seconds"), "modo": ctx.cfg["modo"], "python": platform.python_version(),
           "numpy": np.__version__, "pandas": pd.__version__, "scikit-learn": sklearn.__version__,
           "base": str(ctx.base), "simulacoes_modelagem": int(ctx.MOD.sum()), "simulacoes_teste_externo": int(ctx.EXT.sum()),
           "integridade": ctx.integridade, "tempo_total_s": round(sum(ctx.reg.tempos.values()), 1),
           "tempos_s": {k: round(v, 1) for k, v in ctx.reg.tempos.items()}}
    (ctx.saida / "registro_execucao.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    caminho_md = relatorio.gerar(ctx, M, H)
    print(f"Relatório da rodada: {caminho_md}")
    print(f"Resultados em: {ctx.saida}")
