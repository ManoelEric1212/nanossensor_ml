"""Parte 7.4 — Relatório da rodada em Markdown.

Gera um resumo em português, por escrito, do que a rodada fez e encontrou: a mesma lógica do
relatório técnico do projeto (``Relatorio_Tec.pdf``), mas com os números desta execução específica.
Só aparecem seções para as quais há dados na tabela-mestra — uma rodada parcial (``--secoes``) produz
um relatório parcial, sem seções vazias.
"""
from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from .representacoes import SINAIS, NOME_PT

# ---------------------------------------------------------------------------------------------
# Valores de referência do relatório técnico (execução de validação: 2 divisões, 60 árvores,
# MLP com 60 iterações, sem processo gaussiano). Tolerância sugerida: 5% relativo ou 2e-4 absoluto.
REFERENCIA_3_2 = {
    ("sigma_ext_um2", "MLP"): 0.9993, ("sigma_scat_um2", "MLP"): 0.9994, ("sigma_abs_um2", "MLP"): 0.9990,
    ("delta_tran_um2", "MLP"): 0.9993, ("delta_refl_um2", "MLP"): 0.9813,
    ("sigma_ext_um2", "ET"): 0.9973, ("delta_refl_um2", "ET"): 0.9400,
}
REFERENCIA_4_3 = {
    ("esp_5", "SVR"): 0.00134, ("esp_ext_dT", "SVR"): 0.00145, ("esp_ext", "SVR"): 0.00164,
    ("carac_v1", "SVR"): 0.00298, ("carac_v2", "SVR"): 0.00323, ("so_geometria", "GB"): 0.0273,
}
REFERENCIA_4_4 = {("esp_5", "SVR"): 0.00066, ("esp_ext_dT", "SVR"): 0.00059}
REFERENCIA_4_7 = {("esp_3", "SVR"): 0.00074, ("esp_5", "SVR"): 0.00090,
                  ("carac_v1", "SVR"): 0.00196, ("carac_v1", "ET"): 0.00893}
REFERENCIA_4_9 = {("esp_5", "SVR"): 0.00159, ("carac_v1", "SVR"): 0.00346, ("carac_v1", "ET"): 0.0122}
REFERENCIA_5_3 = {("esp_ext_dT", "SVR", "synth_to_real"): 0.0048}
REFERENCIA_5_4 = {("esp_5", "so_FDTD_n", 10): 0.0122, ("esp_5", "FDTD_n_mais_sinteticas", 10): 0.0080}
REFERENCIA_PICO = {"discreta": 0.750, "parabolica": 0.999}

EXPLICACAO_HIPOTESE = {
    "H1": "um modelo direto treinado na base FDTD reproduz as curvas ópticas em geometrias fora do treino.",
    "H2": "as curvas ópticas contêm informação suficiente para estimar n_top sem usar a geometria como entrada.",
    "H3": "o modelo inverso estima valores de n_top ausentes do treino, isto é, interpola entre os níveis simulados.",
    "H4": "controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho do modelo principal.",
}


# ---------------------------------------------------------------------------------------------- utilidades
def _fmt(v, casas=4):
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return "—" if np.isnan(v) else f"{v:.{casas}f}"
    return str(v)


def _tabela_md(df: pd.DataFrame, casas=4) -> str:
    if df is None or len(df) == 0:
        return "_(sem dados nesta rodada)_"
    cols = list(df.columns)
    linhas = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        linhas.append("| " + " | ".join(_fmt(r[c], casas) for c in cols) + " |")
    return "\n".join(linhas)


def _figura(ctx, nome: str, legenda: str = "") -> str:
    """Referência Markdown a uma figura em ``figuras/``, só se o arquivo existir."""
    if not (ctx.reg.dir_fig / f"{nome}.png").exists():
        return ""
    texto = f"![{legenda or nome}](figuras/{nome}.png)"
    if legenda:
        texto += f"\n*{legenda}*"
    return "\n\n" + texto


def _secao(M: pd.DataFrame, codigo: str) -> pd.DataFrame:
    return M[M["secao"] == codigo]


def _valor(d: pd.DataFrame, cols: list[str], chave: tuple, metrica: str) -> float:
    filtro = pd.Series(True, index=d.index)
    for c, v in zip(cols, chave):
        filtro &= (d[c] == v)
    sub = d[filtro]
    return float(sub[metrica].mean()) if len(sub) else float("nan")


def _status(atual: float, ref: float) -> str:
    if atual is None or (isinstance(atual, float) and np.isnan(atual)):
        return "sem dado nesta rodada"
    diff = abs(atual - ref); rel = diff / ref if ref else float("inf")
    return "dentro da tolerância" if (diff <= 2e-4 or rel <= 0.05) else "fora da tolerância"


# ---------------------------------------------------------------------------------------------- blocos fixos
def _cabecalho(ctx) -> str:
    dur = sum(ctx.reg.tempos.values())
    return (
        f"# Relatório da rodada `{ctx.saida.name}`\n\n"
        f"*Gerado automaticamente em {datetime.now():%d/%m/%Y %H:%M} — modo **{ctx.cfg['modo']}**, "
        f"{ctx.p['N_SPLITS']} divisões por geometria"
        + (f", tempo total {dur/60:.1f} min" if dur else "") + ".*"
    )


def _sobre() -> str:
    return (
        "## Sobre este relatório\n\n"
        "Este arquivo é gerado automaticamente ao final da rodada (seção 7 — consolidação). Ele resume por "
        "escrito o que as tabelas e figuras desta pasta mostram, na mesma lógica do relatório técnico do "
        "projeto (`Relatorio_Tec.pdf`): para cada seção executada, **o que foi feito**, **por que importa** "
        "para as hipóteses do trabalho e **o que o resultado mostra**, com a figura principal da seção "
        "embutida no texto. As tabelas completas (CSV/LaTeX) estão em `tabelas/` e todas as figuras em "
        "`figuras/`; aqui só entram números-resumo."
    )


def _experimento() -> str:
    return (
        "## O experimento em uma página\n\n"
        "O projeto simula, por FDTD (Tidy3D), um nanocilindro de ouro sobre sílica em um meio superior "
        "homogêneo de índice de refração `n_top`, e treina modelos de aprendizado de máquina em três etapas:\n\n"
        "- **Etapa A — modelo direto:** `(r, h, n_top, λ) → 5 sinais ópticos`. Pergunta: o modelo substitui "
        "o FDTD em geometrias novas? (H1)\n"
        "- **Etapa B — modelo inverso:** `resposta óptica → n_top`, sem raio nem altura. Faz o papel do "
        "sensor. (H2, H3, H4)\n"
        "- **Etapa C — curvas sintéticas:** curvas geradas pelo modelo direto, usadas para treinar/testar o "
        "inverso, para saber se simulações baratas podem complementar o FDTD.\n\n"
        "Controles negativos (só geometria; alvo embaralhado) verificam que o desempenho do inverso vem da "
        "física da curva, e não de um atalho da base (H4). A seleção de geometrias por Pareto fica fora do "
        "escopo desta rodada."
    )


def _base_dados(ctx) -> str:
    geo, sims = ctx.geo, ctx.sims
    resumo = (geo.groupby("conjunto").size().rename("geometrias").to_frame()
              .join(sims.groupby("conjunto").size().rename("simulacoes"))
              .reindex(["modelagem", "teste_externo", "excluida"]).fillna(0).astype(int))
    linhas_tab = "\n".join(f"| {c} | {r.geometrias} | {r.simulacoes} |" for c, r in resumo.iterrows())
    comp = geo[geo["conjunto"] == "modelagem"]
    faixa_r = f"{comp['radius_nm'].min():.0f}–{comp['radius_nm'].max():.0f} nm" if len(comp) else "—"
    faixa_h = f"{comp['height_nm'].min():.0f}–{comp['height_nm'].max():.0f} nm" if len(comp) else "—"
    faixa_n = f"{ctx.NIVEIS.min():.2f}–{ctx.NIVEIS.max():.2f} ({len(ctx.NIVEIS)} níveis)"
    faixa_l = f"{ctx.LAM.min():.0f}–{ctx.LAM.max():.0f} nm ({len(ctx.LAM)} pontos)"
    integridade = ctx.integridade
    problemas = {k: v for k, v in integridade.items() if k != "max_residuo_ext_menos_scat_abs" and v}
    residuo = integridade.get("max_residuo_ext_menos_scat_abs", float("nan"))
    if not problemas:
        txt_integridade = (f"nenhum problema encontrado (sem NaN nos sinais, sem duplicatas, resíduo máximo "
                           f"σ_ext − (σ_scat + σ_abs) = {residuo:.1e} µm²).")
    else:
        txt_integridade = "problemas encontrados: " + "; ".join(f"{k} = {v}" for k, v in problemas.items())
    txt_pico = ""
    arq_lin = ctx.reg.dir_tab / "2_3_linearidade_pico_ext.csv"
    if arq_lin.exists():
        lin = pd.read_csv(arq_lin)
        if len(lin) and "R2_discreta" in lin and "R2_parabolica" in lin:
            med_d, med_p = lin["R2_discreta"].median(), lin["R2_parabolica"].median()
            txt_pico = (
                "\n\nA posição do pico de extinção foi localizada de três formas. A posição **discreta** (o "
                f"ponto simulado de maior valor) tem R² mediano de **{med_d:.3f}** no ajuste λ_res × n_top "
                f"(referência: {REFERENCIA_PICO['discreta']:.3f}); a posição **parabólica** (refinada entre os "
                f"pontos da grade) sobe para **{med_p:.3f}** (referência: {REFERENCIA_PICO['parabolica']:.3f}). "
                "A ressonância é linear com o índice; a baixa linearidade aparente da posição discreta é um "
                "artefato da grade espectral, não um efeito físico. Esses números são determinísticos — não "
                "dependem do modo rápido/completo."
            )
            txt_pico += _figura(ctx, "2_3_pico_em_degraus",
                                "Posição discreta × parabólica, linearidade por geometria e onde o pico salta.")
    fig_cobertura = _figura(ctx, "1_3_cobertura", "Cobertura geométrica: raio × altura, por conjunto.")
    fig_curvas = _figura(ctx, "1_5_curvas_exemplo", "Curvas de uma geometria de exemplo nos 11 níveis de n_top.")
    return (
        "## Base de dados usada nesta rodada\n\n"
        f"| Conjunto | Geometrias | Simulações |\n|---|---|---|\n{linhas_tab}\n\n"
        "O conjunto **modelagem** treina e valida todas as etapas; **teste_externo** nunca entra em treino; "
        "**excluída** não tem raio ou altura registrados."
        f"{fig_cobertura}\n\n"
        f"- Raio: {faixa_r}\n- Altura: {faixa_h}\n- Índice do meio (n_top): {faixa_n}\n"
        f"- Comprimento de onda: {faixa_l}"
        f"{fig_curvas}\n\n"
        f"**Integridade:** {txt_integridade}{txt_pico}"
    )


# ---------------------------------------------------------------------------------------------- Etapa A
def _etapa_a(ctx, M: pd.DataFrame) -> str:
    blocos = []

    d32 = _secao(M, "3.2")
    if len(d32):
        piv = d32.groupby(["representacao", "modelo"])["R2"].mean().unstack().reindex(SINAIS)
        adotado = ctx.modelo_direto_adotado
        if adotado in piv.columns:
            r2 = piv[adotado]
            principais = r2.reindex(SINAIS[:4]).dropna()
            n_acima = int((principais > 0.99).sum())
            outros = piv.drop(columns=[adotado], errors="ignore")
            melhor_outro = outros.mean().idxmax() if outros.shape[1] else None
            texto = (
                f"O modelo adotado nesta rodada é o **{adotado}**. R² médio por sinal (geometrias fora do "
                "treino): " + ", ".join(f"{NOME_PT[s]} = {r2[s]:.4f}" for s in SINAIS if s in r2.index and not np.isnan(r2[s]))
                + f". {n_acima}/4 sinais principais passam de R² = 0,99"
                + (f"; o melhor modelo alternativo em média é o **{melhor_outro}**." if melhor_outro else ".")
            )
        else:
            texto = f"O modelo adotado (`{adotado}`) ainda não tem resultados nesta seção."
        tab = _tabela_md(piv.reset_index().rename(columns={"representacao": "sinal"}).assign(
            sinal=lambda d: d["sinal"].map(NOME_PT)), casas=4)
        fig = _figura(ctx, "3_2_heatmap_regressores", "R² médio por sinal e regressor, em geometrias fora do treino.")
        blocos.append(
            "### Comparação dos regressores do modelo direto (seção 3.2)\n\n"
            f"**O que foi feito:** cada regressor foi treinado em `(r, h, n_top, λ) → 5 sinais` e avaliado em "
            f"geometrias fora do treino, em {ctx.p['N_SPLITS']} divisões.\n\n"
            "**Por que importa:** decide se o aprendizado de máquina substitui o FDTD em geometrias novas (H1).\n\n"
            f"**O que o resultado mostra:** {texto}\n\n{tab}{fig}"
        )

    fig34 = _figura(ctx, "3_4_curvas_reconstruidas",
                    "FDTD (contínua) × modelo direto (tracejada) em geometrias de teste, nos 5 sinais.")
    if fig34:
        blocos.append(
            "### Curvas reconstruídas pelo modelo adotado (seção 3.4)\n\n"
            f"**O que foi feito:** o modelo direto adotado (**{ctx.modelo_direto_adotado}**) reconstrói as "
            "curvas de três geometrias de teste; compara-se visualmente com o FDTD.\n\n"
            "**Por que importa:** números de R² escondem desvios localizados (um pico deslocado, por exemplo) "
            "que só aparecem olhando a curva inteira.\n\n"
            f"**O que o resultado mostra:**{fig34}"
        )

    d35 = _secao(M, "3.5")
    if len(d35):
        resid = d35["residuo_soma_rel_medio"].mean()
        pico = d35["erro_pico_ext_MAE_nm"].mean(); pico95 = d35["erro_pico_ext_p95_nm"].mean()
        blocos.append(
            "### Consistência física e posição do pico (seção 3.5)\n\n"
            "**O que foi feito:** verifica se σ_ext previsto ≈ σ_scat + σ_abs previstos (a relação não é "
            "imposta ao modelo) e se o pico de extinção previsto cai perto do pico real.\n\n"
            "**Por que importa:** um R² ponto a ponto alto não garante que o pico — a grandeza que o sensor "
            "lê — esteja no lugar certo.\n\n"
            f"**O que o resultado mostra:** resíduo relativo médio de {resid:.4f} entre σ_ext e σ_scat+σ_abs; "
            f"erro médio na posição do pico de extinção de {pico:.1f} nm (percentil 95: {pico95:.1f} nm)."
        )

    d36 = _secao(M, "3.6")
    if len(d36):
        t = d36.groupby(["modelo", "n_geometrias_treino"])["R2"].mean().reset_index()
        tamanhos = sorted(t["n_geometrias_treino"].unique())
        menor, maior = tamanhos[0], tamanhos[-1]
        r_menor = t[t.n_geometrias_treino == menor]["R2"].mean()
        r_maior = t[t.n_geometrias_treino == maior]["R2"].mean()
        fig = _figura(ctx, "3_6_curva_aprendizado", "R² no teste em função do número de geometrias de treino.")
        blocos.append(
            "### Quantas geometrias FDTD são necessárias (seção 3.6)\n\n"
            "**O que foi feito:** o modelo direto foi treinado com subconjuntos crescentes de geometrias "
            f"({', '.join(str(int(n)) for n in tamanhos)}) e avaliado sempre no mesmo teste.\n\n"
            "**Por que importa:** mostra o ponto a partir do qual novas simulações FDTD deixam de melhorar o "
            "modelo direto.\n\n"
            f"**O que o resultado mostra:** com {int(menor)} geometrias, R² médio (entre modelos e sinais) de "
            f"{r_menor:.4f}; com {int(maior)}, {r_maior:.4f}.{fig}"
        )

    d37 = _secao(M, "3.7")
    if len(d37):
        g = d37.groupby("modelo")[["R2", "erro_pico_ext_MAE_nm"]].mean()
        linhas = "\n".join(f"- **{m}**: R² médio = {r.R2:.4f}; erro no pico = {r.erro_pico_ext_MAE_nm:.1f} nm"
                           for m, r in g.iterrows())
        blocos.append(
            "### O modelo direto prevê um n_top que não viu (seção 3.7)\n\n"
            "**O que foi feito:** o modelo direto foi treinado sem um nível de n_top por vez e usado para "
            "gerar as curvas desse nível ausente.\n\n"
            "**Por que importa:** essa é a capacidade que sustenta as curvas sintéticas da Etapa C.\n\n"
            f"**O que o resultado mostra:**\n{linhas}"
        )

    if not blocos:
        return ""
    return "## Etapa A — modelo direto\n\n" + "\n\n".join(blocos)


# ---------------------------------------------------------------------------------------------- Etapa B
def _etapa_b(ctx, M: pd.DataFrame) -> str:
    blocos = []

    d43 = _secao(M, "4.3")
    if len(d43):
        m = d43.groupby(["representacao", "modelo"])["MAE"].mean().reset_index()
        melhores = m.loc[m.groupby("representacao")["MAE"].idxmin()].sort_values("MAE")
        top = melhores.iloc[0]
        geom_ctrl = m[m.representacao == "so_geometria"]
        ctrl_txt = f" O controle só geometria chega a MAE = {geom_ctrl.MAE.min():.4f} (equivalente a chutar a média)." \
            if len(geom_ctrl) else ""
        tab = _tabela_md(melhores.head(10), casas=5)
        fig = _figura(ctx, "4_3_heatmap_mae", "MAE de n_top por representação e modelo (escala log).")
        blocos.append(
            "### Regime calibrado — geometria nova (seção 4.3)\n\n"
            "**O que foi feito:** cada representação da curva (espectros, características, só geometria) foi "
            "usada para estimar n_top em geometrias fora do treino, com os 11 níveis presentes no treino.\n\n"
            "**Por que importa:** testa se a curva, sem raio nem altura, carrega informação suficiente sobre "
            "o índice do meio (H2).\n\n"
            f"**O que o resultado mostra:** a melhor combinação é **{top.representacao} + {top.modelo}**, com "
            f"MAE = {top.MAE:.5f} (o passo entre níveis de n_top é 0,01).{ctrl_txt}\n\n{tab}{fig}"
        )

    d44 = _secao(M, "4.4")
    if len(d44):
        antes = d43.groupby(["representacao", "modelo"])["MAE"].mean() if len(d43) else pd.Series(dtype=float)
        depois = d44.groupby(["representacao", "modelo"])["MAE"].mean()
        linhas = []
        for (rep, mdl), v in depois.items():
            a = antes.get((rep, mdl))
            linhas.append(f"- **{rep} + {mdl}**: MAE = {v:.5f}" +
                          (f" (era {a:.5f} com hiperparâmetros fixos)" if a is not None and not np.isnan(a) else ""))
        blocos.append(
            "### Validação aninhada de hiperparâmetros (seção 4.4)\n\n"
            "**O que foi feito:** para as melhores configurações da seção 4.3, os hiperparâmetros foram "
            "escolhidos só nas geometrias de treino (GroupKFold de 3 partes) e avaliados uma única vez no "
            "teste.\n\n"
            "**Por que importa:** evita que o erro reportado fique otimista por ter espiado o teste na escolha "
            "do modelo.\n\n"
            "**O que o resultado mostra:**\n" + "\n".join(linhas)
        )

    d45 = _secao(M, "4.5")
    if len(d45):
        pior_r2 = d45["R2"].max()
        falhou = pior_r2 < 0.1
        blocos.append(
            "### Controle: alvo embaralhado (seção 4.5)\n\n"
            "**O que foi feito:** n_top foi embaralhado só no treino, desfazendo a relação física entre curva "
            "e índice; o modelo foi reavaliado no mesmo teste.\n\n"
            "**Por que importa:** se o modelo continuasse acertando, o desempenho de H2 viria de um atalho "
            "espúrio, não da física (H4).\n\n"
            f"**O que o resultado mostra:** R² máximo observado = {pior_r2:.3f} (critério: < 0,1). "
            + ("O controle falhou como deveria: o desempenho de H2 depende da associação física entre curva e "
               "índice." if falhou else "Atenção: o controle não falhou como esperado — vale investigar "
               "vazamento de informação.")
        )

    d46 = _secao(M, "4.6")
    if len(d46):
        g = d46.groupby(["protocolo", "modelo"])[["MAE", "R2"]].mean().reset_index()
        tab = _tabela_md(g, casas=5)
        blocos.append(
            "### Controle: só fluxos de background (seção 4.6)\n\n"
            "**O que foi feito:** repete os protocolos de geometria nova e índice ausente usando só os fluxos "
            "de background (sem a partícula) como entrada.\n\n"
            "**Por que importa:** quantifica se a interface/substrato sozinhos já entregam algum sinal sobre "
            "n_top.\n\n"
            f"**O que o resultado mostra:**\n\n{tab}"
        )

    d47 = _secao(M, "4.7")
    if len(d47):
        melhor = d47.sort_values("MAE").iloc[0]
        arv = d47[d47.modelo.isin(["ET", "RF", "GB"])]
        txt_arv = ""
        if len(arv):
            pa = arv.sort_values("MAE").iloc[0]
            frac = pa.get("frac_mais_perto_de_outro_nivel", float("nan"))
            txt_arv = (f" Com modelos de árvore, o melhor caso é **{pa.representacao} + {pa.modelo}** "
                      f"(MAE = {pa.MAE:.5f}" + (f", {frac*100:.0f}% das previsões mais perto de um nível "
                      "vizinho do que do verdadeiro" if not np.isnan(frac) else "") +
                      ") — evidência de que árvores não interpolam em n_top.")
        fig = _figura(ctx, "4_7_loo", "MAE por nível retirado e para onde vão as previsões.")
        blocos.append(
            "### Índice ausente do treino — leave-one-n_top-out (seção 4.7)\n\n"
            "**O que foi feito:** cada nível de n_top foi retirado do treino (nas geometrias de modelagem) e "
            "previsto; repete-se para todos os níveis.\n\n"
            "**Por que importa:** testa se o modelo interpola entre níveis, não apenas memoriza valores vistos "
            "(H3). O leave-one-out não é mais difícil que a geometria nova — aqui a geometria aparece em "
            "outros níveis; o caso combinado (seção 4.9) é o mais difícil.\n\n"
            f"**O que o resultado mostra:** melhor combinação **{melhor.representacao} + {melhor.modelo}**, "
            f"MAE = {melhor.MAE:.5f} (internos, descontando os extremos 1,00/1,10 que exigem extrapolação: "
            f"{melhor.get('MAE_internos', float('nan')):.5f}).{txt_arv}{fig}"
        )

    d48 = _secao(M, "4.8")
    if len(d48):
        tab = _tabela_md(d48.sort_values("MAE")[["representacao", "modelo", "MAE", "MAE_internos"]].head(10), casas=5)
        blocos.append(
            "### Alternativas para o índice novo (seção 4.8)\n\n"
            "**O que foi feito:** compara o espectro completo com referências físicas: calibração linear por "
            "geometria (pico discreto, parabólico, lorentziano) e uma formulação relativa ao espectro de "
            "n_top = 1,00.\n\n"
            "**Por que importa:** mostra quanto da posição discreta do pico é um artefato de grade, e não "
            "física.\n\n"
            f"**O que o resultado mostra:**\n\n{tab}"
        )

    d49 = _secao(M, "4.9")
    if len(d49):
        tab = _tabela_md(d49.sort_values("MAE")[["representacao", "modelo", "MAE", "MAE_internos", "R2"]], casas=5)
        blocos.append(
            "### Geometria e índice novos — o caso mais difícil (seção 4.9)\n\n"
            "**O que foi feito:** para cada divisão e cada nível k, treina sem o nível k e sem as geometrias "
            "de teste; testa nas geometrias de teste, no nível k.\n\n"
            "**Por que importa:** combina os dois regimes de generalização ao mesmo tempo (H3).\n\n"
            f"**O que o resultado mostra:**\n\n{tab}"
        )

    d410 = _secao(M, "4.10")
    if len(d410):
        piv = d410.groupby(["perturbacao", "intensidade", "representacao"])["MAE"].mean().reset_index()
        maxint = piv.groupby("perturbacao")["intensidade"].transform("max")
        tab = _tabela_md(piv[piv.intensidade == maxint].pivot(
            index=["perturbacao", "intensidade"], columns="representacao", values="MAE").reset_index(), casas=4)
        fig = _figura(ctx, "4_10_robustez", "MAE de n_top por intensidade, para cada tipo de perturbação.")
        blocos.append(
            "### Robustez a perturbações (seção 4.10)\n\n"
            "**O que foi feito:** o inverso (SVR) foi treinado com curvas limpas; as curvas de teste foram "
            "perturbadas (ruído, escala de amplitude, linha de base, deslocamento do eixo) antes de "
            "recalcular as representações.\n\n"
            "**Por que importa:** simula limitações de um experimento real sem precisar medir nada ainda.\n\n"
            f"**O que o resultado mostra (na maior intensidade testada de cada perturbação):**\n\n{tab}{fig}"
        )

    if not blocos:
        return ""
    return "## Etapa B — modelo inverso\n\n" + "\n\n".join(blocos)


# ---------------------------------------------------------------------------------------------- Etapa C
def _etapa_c(ctx, M: pd.DataFrame) -> str:
    blocos = []

    d52 = _secao(M, "5.2")
    if len(d52):
        g = d52.groupby("representacao")[["R2", "MAE"]].mean()
        linhas = "\n".join(f"- {NOME_PT.get(s, s)}: R² = {r.R2:.4f}, MAE = {r.MAE:.5f}" for s, r in g.iterrows())
        blocos.append(
            "### Fidelidade das curvas sintéticas (seção 5.2)\n\n"
            "**O que foi feito:** o modelo direto adotado gera curvas para as geometrias de teste de cada "
            "divisão; compara-se com o FDTD.\n\n"
            "**Por que importa:** as curvas sintéticas só são úteis se reproduzirem a física das curvas "
            "FDTD.\n\n"
            f"**O que o resultado mostra:**\n{linhas}"
        )

    d53 = _secao(M, "5.3")
    if len(d53):
        piv = d53.groupby(["representacao", "modelo", "protocolo"])["MAE"].mean().unstack("protocolo")
        ordem = [c for c in ["real_to_real", "synth_to_real", "real_to_synth", "synth_to_synth"] if c in piv.columns]
        tab = _tabela_md(piv[ordem].reset_index(), casas=5)
        blocos.append(
            "### Protocolos real→real, synth→real, real→synth e synth→synth (seção 5.3)\n\n"
            "**O que foi feito:** o inverso foi treinado e testado em combinações de curvas FDTD (\"real\") e "
            "sintéticas, sempre com geometrias de treino e teste separadas.\n\n"
            "**Por que importa:** o protocolo synth→real decide se curvas baratas podem treinar o sensor.\n\n"
            f"**O que o resultado mostra:**\n\n{tab}"
        )

    d54 = _secao(M, "5.4")
    if len(d54):
        t = d54.groupby(["representacao", "n_geometrias_FDTD", "protocolo"])["MAE"].mean().unstack("protocolo")
        tab = _tabela_md(t.reset_index(), casas=5)
        fig = _figura(ctx, "5_4_poucas_geometrias", "MAE de n_top em função do número de geometrias FDTD disponíveis.")
        blocos.append(
            "### Treino do inverso com poucas geometrias FDTD (seção 5.4)\n\n"
            "**O que foi feito:** compara inversos treinados só com um subconjunto pequeno de geometrias "
            "FDTD, só com curvas sintéticas, e com os dois juntos.\n\n"
            "**Por que importa:** mostra se completar uma base pequena com curvas sintéticas compensa a "
            "falta de simulações.\n\n"
            f"**O que o resultado mostra:**\n\n{tab}{fig}"
        )

    d55 = _secao(M, "5.5")
    if len(d55):
        tab = _tabela_md(d55[["protocolo", "MAE", "RMSE", "R2"]], casas=5)
        blocos.append(
            "### Aumento com níveis intermediários sintéticos (seção 5.5)\n\n"
            "**O que foi feito:** compara o índice ausente do treino com e sem curvas sintéticas extras em "
            "níveis intermediários (geradas por outra MLP, treinada sem o nível de teste).\n\n"
            "**Por que importa:** testa se o SVR já interpola sozinho ou se precisa de mais pontos entre os "
            "níveis simulados.\n\n"
            f"**O que o resultado mostra:**\n\n{tab}"
        )

    if not blocos:
        return ""
    return "## Etapa C — curvas sintéticas\n\n" + "\n\n".join(blocos)


# ---------------------------------------------------------------------------------------------- teste externo
def _teste_externo(ctx, M: pd.DataFrame) -> str:
    d6 = _secao(M, "6")
    if not len(d6):
        return ""
    dA, dB = d6[d6.etapa == "A"], d6[d6.etapa == "B"]
    partes = []
    if len(dA):
        g = dA.groupby("representacao")["R2"].mean()
        partes.append("Modelo direto nas geometrias incompletas: " +
                      ", ".join(f"{NOME_PT.get(s, s)} R²={v:.3f}" for s, v in g.items()))
    if len(dB):
        tab = _tabela_md(dB.sort_values("MAE")[["representacao", "modelo", "MAE", "R2"]], casas=4)
        partes.append(f"Modelo inverso (MAE de n_top) por configuração:\n\n{tab}")
    arq = ctx.reg.dir_tab / "6_teste_externo_por_simulacao.csv"
    if arq.exists():
        det = pd.read_csv(arq)
        if len(det) and "h" in det and "erro" in det:
            fora = det[det["h"] < 100]
            if len(fora):
                partes.append(
                    f"As geometrias com altura < 100 nm (fora da faixa simulada na modelagem) têm erro de "
                    f"{fora['erro'].abs().min():.3f} a {fora['erro'].abs().max():.3f} em n_top — o modelo não "
                    "extrapola bem para essa região."
                )
    if not partes:
        return ""
    fig = _figura(ctx, "6_teste_externo_curvas", "Curvas FDTD (contínuas) e previstas (tracejadas) nas geometrias incompletas.")
    return (
        "## Teste externo — geometrias que nunca entraram em treino (seção 6)\n\n"
        "**O que foi feito:** os modelos treinados nas geometrias completas (\"modelagem\") foram aplicados "
        "às geometrias incompletas, nunca vistas em treino.\n\n"
        "**Por que importa:** é o teste mais rigoroso de generalização geométrica.\n\n"
        "**O que o resultado mostra:**\n\n" + "\n\n".join(partes) + fig
    )


# ---------------------------------------------------------------------------------------------- hipóteses
def _hipoteses(H: pd.DataFrame) -> str:
    if H is None or not len(H):
        return (
            "## Vereditos das hipóteses\n\n"
            "Nenhuma hipótese pôde ser avaliada nesta rodada: as seções necessárias (3.2, 4.3, 4.5 e/ou 4.9) "
            "não foram executadas."
        )
    linhas = []
    for _, r in H.iterrows():
        linhas.append(
            f"### {r.hipotese} — {EXPLICACAO_HIPOTESE.get(r.hipotese, '')}\n\n"
            f"**Veredito desta rodada: {r.veredito}**\n\n"
            f"- Critério: {r.criterio}\n- Evidência: {r.evidencia}"
        )
    nota = (
        "\n\n> Lembrete de leitura: o passo entre níveis de n_top é 0,01. MAE abaixo desse valor indica que o "
        "modelo distingue níveis vizinhos; MAE ≈ 0,01 equivale a sempre errar para o nível vizinho; MAE ≈ 0,03 "
        "equivale a prever a média. O leave-one-out (índice novo) não é mais difícil que a geometria nova — a "
        "geometria aparece em outros níveis; o caso combinado (geometria **e** índice novos) é o mais difícil."
    )
    return "## Vereditos das hipóteses\n\n" + "\n\n".join(linhas) + nota


# ---------------------------------------------------------------------------------------------- comparação com referência
def _sinais_mensuraveis(ctx, M: pd.DataFrame) -> str:
    d = _secao(M, "4.11")
    if not len(d):
        return ""
    prot = d[~d["protocolo"].astype(str).str.startswith("robustez")]
    tab = prot.groupby(["representacao", "modelo", "protocolo"])["MAE"].mean().unstack("protocolo").reset_index()
    return ("### Sinais mensuráveis (seção 4.11)\n\n"
            "**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e "
            "normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.\n\n"
            "**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem "
            "amplitude absoluta conhecida.\n\n" + _tabela_md(tab, 5) + "\n\n"
            + _figura(ctx, "4_11_sinais_mensuraveis", "MAE por representação e protocolo"))


def _robustez_gp(ctx, M: pd.DataFrame) -> str:
    d = _secao(M, "4.12")
    if not len(d):
        return ""
    sel = d[d["intensidade"].isin([0, 0.05, 0.10, 5])]
    tab = sel.groupby(["perturbacao", "intensidade", "representacao", "modelo"])["MAE"].mean().unstack("modelo").reset_index()
    cob = d[d["modelo"] == "GP"].groupby(["perturbacao", "intensidade"])["cobertura_2sigma"].mean().reset_index()
    return ("### Robustez do processo gaussiano (seção 4.12)\n\n"
            "**O que foi feito:** GP e SVR treinados com curvas limpas e testados com ruído, escala de amplitude, "
            "linha de base e deslocamento do eixo. Para o GP, mede-se a cobertura do intervalo de ±2σ previsto.\n\n"
            "**Por que importa:** o GP foi o melhor inverso com dados limpos; é preciso saber se a vantagem resiste "
            "a perturbações de medição e se a incerteza que ele informa é confiável.\n\n"
            + _tabela_md(tab, 5) + "\n\nCobertura média do intervalo ±2σ do GP (ideal ≈ 0,95):\n\n" + _tabela_md(cob, 3)
            + "\n\n" + _figura(ctx, "4_12_robustez_GP_SVR", "MAE e cobertura do GP sob perturbações"))


def _comparacao_referencia(ctx, M: pd.DataFrame) -> str:
    if ctx.cfg.get("campanha", "ar") != "ar":
        return ("## Comparação com a execução de referência\n\n"
                f"Campanha **{ctx.cfg.get('campanha')}**: os valores de referência do relatório técnico são da campanha "
                "de ar (n_top 1,00–1,10) e não se aplicam aqui.")
    if ctx.cfg["modo"] != "rapido":
        return (
            "## Comparação com a execução de referência\n\n"
            "Os valores de referência do relatório técnico vêm de uma execução **rápida** (2 divisões, 60 "
            "árvores, MLP com 60 iterações, sem processo gaussiano). Esta rodada é do modo **completo**: "
            "números diferentes são esperados (mais divisões, mais árvores, MLP mais treinada, GP ativo) — a "
            "comparação direta não é o objetivo aqui; compare esta rodada com outras rodadas completas."
        )
    casos = [
        ("3.2", ["representacao", "modelo"], REFERENCIA_3_2, "R2"),
        ("4.3", ["representacao", "modelo"], REFERENCIA_4_3, "MAE"),
        ("4.4", ["representacao", "modelo"], REFERENCIA_4_4, "MAE"),
        ("4.7", ["representacao", "modelo"], REFERENCIA_4_7, "MAE"),
        ("4.9", ["representacao", "modelo"], REFERENCIA_4_9, "MAE"),
        ("5.3", ["representacao", "modelo", "protocolo"], REFERENCIA_5_3, "MAE"),
        ("5.4", ["representacao", "protocolo", "n_geometrias_FDTD"], REFERENCIA_5_4, "MAE"),
    ]
    linhas = ["| Seção | Configuração | Referência | Esta rodada | Situação |", "|---|---|---|---|---|"]
    algum = False
    for secao, cols, ref_dict, metrica in casos:
        d = _secao(M, secao)
        if not len(d):
            continue
        for chave, ref in ref_dict.items():
            chave_t = chave if isinstance(chave, tuple) else (chave,)
            atual = _valor(d, cols, chave_t, metrica)
            algum = True
            linhas.append(f"| {secao} | {' / '.join(map(str, chave_t))} | {ref:.5f} | "
                          f"{_fmt(atual, 5)} | {_status(atual, ref)} |")
    if not algum:
        return ""
    return (
        "## Comparação com a execução de referência do relatório técnico\n\n"
        "Compara os números desta rodada com os da execução de validação do relatório técnico (2 divisões, "
        "60 árvores, MLP com 60 iterações, sem GP). Tolerância: 5% relativo ou 2e-4 absoluto.\n\n"
        + "\n".join(linhas)
    )


def _arquivos(ctx) -> str:
    n_tab = len(list(ctx.reg.dir_tab.glob("*.csv")))
    n_fig = len(list(ctx.reg.dir_fig.glob("*.png")))
    return (
        "## Arquivos desta rodada\n\n"
        f"- Pasta da rodada: `{ctx.saida}`\n"
        f"- Tabelas: `tabelas/` ({n_tab} arquivos CSV, mais LaTeX quando aplicável)\n"
        f"- Figuras: `figuras/` ({n_fig} arquivos PNG)\n"
        "- Configuração: `configuracao.json`\n"
        "- Registro da execução: `registro_execucao.json`"
    )


# ---------------------------------------------------------------------------------------------- função pública
def gerar(ctx, M: pd.DataFrame, H: pd.DataFrame):
    """Monta o relatório da rodada e grava ``relatorio_rodada.md`` na pasta da rodada."""
    partes = [
        _cabecalho(ctx), _sobre(), _experimento(), _base_dados(ctx),
        _etapa_a(ctx, M), _etapa_b(ctx, M), _sinais_mensuraveis(ctx, M), _robustez_gp(ctx, M), _etapa_c(ctx, M), _teste_externo(ctx, M),
        _hipoteses(H), _comparacao_referencia(ctx, M), _arquivos(ctx),
    ]
    texto = "\n\n".join(p for p in partes if p)
    caminho = ctx.saida / "relatorio_rodada.md"
    caminho.write_text(texto, encoding="utf-8")
    return caminho
