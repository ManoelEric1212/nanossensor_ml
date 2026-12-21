"""Piloto da aplicação em combustíveis: planejamento das simulações e análise (seção 8.1).

Fluxo:
1. ``planejar``: escolhe 3 geometrias na base atual (maior sensibilidade, sensibilidade mediana, banda estreita),
   sem troca de modo, e gera a lista de simulações FDTD do piloto e da verificação numérica.
2. As simulações rodam no ambiente do Tidy3D; as saídas entram no projeto por ``ingestao.py``.
3. ``analisar``: mede sensibilidade, linearidade, FWHM, FOM e troca de modo na faixa dos combustíveis, compara com a
   faixa do ar, estima a resolução em pontos percentuais de etanol e decide se a aplicação segue.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .combustivel import CalibracaoNita
from .contexto import _txt
from .representacoes import Picos, CURTO

N_PILOTO = [1.36, 1.38, 1.40, 1.42, 1.44, 1.45, 1.46]   # grade na faixa dos combustíveis (etanol 1,362 … querosene 1,464)
N_FORA_GRADE = [1.41]                                    # teste de interpolação
N_PONTE = [1.10]                                         # mesma condição da base atual: confere a nova campanha
SINAIS_PILOTO = ["sigma_ext_um2", "delta_tran_um2", "sigma_abs_um2"]
CRITERIOS = {"R2_min": 0.99, "S_rel_min": 0.8, "resolucao_pp_max": 1.5, "delta_lambda_ref_nm": 0.5}


def _preparar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["n_top"] = df["n_top"].astype(float).round(4)
    if "geometry_id" not in df:
        df["geometry_id"] = (_txt(df["family"]) + "_r" + _txt(df["radius_nm"], 3) + "_h" + _txt(df["height_nm"], 3)
                             + "_" + _txt(df["env_label"]))
    return df


def metricas_por_simulacao(df: pd.DataFrame, sinais=SINAIS_PILOTO) -> pd.DataFrame:
    """Posição (parabólica, em frequência), amplitude e FWHM do pico de cada sinal, por simulação."""
    df = _preparar(df)
    lam = np.sort(df["lambda_nm"].unique()); pk = Picos(lam)
    linhas = []
    for sid, d in df.groupby("sim_id"):
        d = d.sort_values("lambda_nm")
        if len(d) != len(lam):
            continue
        r = {"sim_id": sid, "geometry_id": d["geometry_id"].iloc[0], "radius_nm": d["radius_nm"].iloc[0],
             "height_nm": d["height_nm"].iloc[0], "n_top": d["n_top"].iloc[0]}
        for s in sinais:
            if s not in d:
                continue
            y = d[s].to_numpy(float); i = pk.escolher(y); lp, ap = pk.parabola(y, i)
            r.update({f"{CURTO[s]}_pico_nm": lp, f"{CURTO[s]}_amp": ap, f"{CURTO[s]}_fwhm_nm": pk.fwhm_interp(y, i)[0]})
        linhas.append(r)
    return pd.DataFrame(linhas)


def _troca_de_modo(pos: np.ndarray) -> bool:
    """Salto anômalo na posição do pico entre níveis vizinhos (o modelo passou a seguir outra banda)."""
    if len(pos) < 3:
        return False
    d = np.diff(pos); med = np.median(np.abs(d))
    return bool(np.any(np.abs(d) > max(3 * med, 5.0)) or np.any(d < -max(med, 2.0)))


def metricas_por_geometria(ms: pd.DataFrame, sinal="ext", niveis=None, min_niveis=3) -> pd.DataFrame:
    """Sensibilidade S (nm/RIU), linearidade R², FWHM médio, FOM e troca de modo por geometria."""
    linhas = []
    for g, d in ms.groupby("geometry_id"):
        if niveis is not None:
            d = d[d["n_top"].round(4).isin(np.round(niveis, 4))]
        d = d.sort_values("n_top")
        if len(d) < min_niveis or f"{sinal}_pico_nm" not in d:
            continue
        x, y = d["n_top"].to_numpy(), d[f"{sinal}_pico_nm"].to_numpy()
        S, a = np.polyfit(x, y, 1); yp = S * x + a
        R2 = 1 - np.sum((y - yp) ** 2) / np.sum((y - y.mean()) ** 2) if np.ptp(y) > 0 else np.nan
        fwhm = float(d[f"{sinal}_fwhm_nm"].mean())
        linhas.append({"geometry_id": g, "radius_nm": d["radius_nm"].iloc[0], "height_nm": d["height_nm"].iloc[0],
                       "n_niveis": len(d), f"S_{sinal}_nm_RIU": S, f"a_{sinal}_nm": a, f"R2_{sinal}": R2,
                       f"FWHM_{sinal}_nm": fwhm, f"FOM_{sinal}": abs(S) / fwhm if fwhm > 0 else np.nan,
                       f"troca_modo_{sinal}": _troca_de_modo(y)})
    return pd.DataFrame(linhas)


# ------------------------------------------------------------------ planejamento
def escolher_geometrias(cand: pd.DataFrame, sinal="ext") -> pd.DataFrame:
    """Maior sensibilidade, sensibilidade mediana e banda mais estreita, entre geometrias lineares sem troca de modo."""
    ok = cand[(cand[f"R2_{sinal}"] >= CRITERIOS["R2_min"]) & (~cand[f"troca_modo_{sinal}"])].copy()
    if len(ok) < 3:
        raise ValueError("Menos de 3 geometrias lineares e sem troca de modo para o piloto.")
    S = ok[f"S_{sinal}_nm_RIU"].abs()
    g1 = S.idxmax()
    g2 = (S.drop(g1) - S.median()).abs().idxmin()
    g3 = ok.drop([g1, g2])[f"FWHM_{sinal}_nm"].idxmin()
    esc = ok.loc[[g1, g2, g3]].copy()
    esc.insert(0, "papel", ["maior_sensibilidade", "sensibilidade_mediana", "banda_estreita"])
    return esc


def tarefas_piloto(esc: pd.DataFrame, n_freqs=200, lambda_min=400, lambda_max=1200) -> pd.DataFrame:
    """Lista de simulações do piloto: completas por geometria e índice, mais um background por índice."""
    linhas, k = [], 0
    niveis = [(n, "grade") for n in N_PILOTO] + [(n, "fora_da_grade") for n in N_FORA_GRADE] + [(n, "ponte_base_ar") for n in N_PONTE]
    for _, g in esc.iterrows():
        for n, tipo in niveis:
            k += 1
            linhas.append({"tarefa": f"P{k:03d}", "tipo": "completa", "papel_geometria": g["papel"], "uso_do_indice": tipo,
                           "family": "cylinder", "radius_nm": g["radius_nm"], "height_nm": g["height_nm"], "n_top": n,
                           "n_freqs": n_freqs, "lambda_min_nm": lambda_min, "lambda_max_nm": lambda_max})
    for n, tipo in niveis:
        k += 1
        linhas.append({"tarefa": f"P{k:03d}", "tipo": "background", "papel_geometria": "", "uso_do_indice": tipo,
                       "family": "cylinder", "radius_nm": np.nan, "height_nm": np.nan, "n_top": n,
                       "n_freqs": n_freqs, "lambda_min_nm": lambda_min, "lambda_max_nm": lambda_max})
    return pd.DataFrame(linhas)


def tarefas_verificacao(g: pd.Series, n_freqs=200) -> pd.DataFrame:
    """Convergência: uma geometria, n = 1,00 e 1,45; configuração padrão, malha fina (2,5 nm) e domínio maior (×1,5).

    Varia-se um fator de cada vez: a combinação malha fina + domínio maior custaria ~8× uma simulação padrão.
    """
    linhas, k = [], 0
    for n in (1.00, 1.45):
        for malha, dom in ((5.0, 1.0), (2.5, 1.0), (5.0, 1.5)):
                for tipo in ("completa", "background"):
                    k += 1
                    linhas.append({"tarefa": f"V{k:03d}", "estudo": "convergencia", "tipo": tipo, "family": "cylinder",
                                   "radius_nm": g["radius_nm"] if tipo == "completa" else np.nan,
                                   "height_nm": g["height_nm"] if tipo == "completa" else np.nan, "n_top": n,
                                   "malha_xy_nm": malha, "fator_dominio": dom, "n_freqs": n_freqs, "observacao": ""})
    return pd.DataFrame(linhas)


def protocolo_md(esc: pd.DataFrame, n_freqs: int) -> str:
    cal = CalibracaoNita()
    conv = ", ".join(f"{n:.2f} → {100 * float(np.clip(cal.concentracao(n, 20), 0, 1)):.0f}%" for n in N_PILOTO if n <= 1.452)
    linhas_g = "\n".join(f"| {r.papel} | {r.radius_nm:g} | {r.height_nm:g} | {r.S_ext_nm_RIU:.0f} | {r.R2_ext:.4f} | {r.FWHM_ext_nm:.0f} |"
                         for r in esc.itertuples())
    return f"""# Protocolo do piloto: aplicação em combustíveis

## Objetivo
Verificar se o nanocilindro de ouro sobre sílica continua sensível na faixa de índices dos combustíveis (1,36–1,46)
antes de investir numa campanha completa. Decisão por critérios objetivos (ver `analisar-piloto`).

## Geometrias escolhidas (da base atual, faixa do ar)
| Papel | Raio (nm) | Altura (nm) | S extinção (nm/RIU) | R² | FWHM (nm) |
|---|---|---|---|---|---|
{linhas_g}

## Índices
* Grade: {", ".join(f"{n:.2f}" for n in N_PILOTO)}.
  Equivalência aproximada em etanol (Nita et al., 20 °C, 589,3 nm): {conv}. Valores acima de 1,452 estão fora da faixa de Nita (diesel, querosene).
* Fora da grade (teste de interpolação): {", ".join(f"{n:.2f}" for n in N_FORA_GRADE)}.
* Ponte com a base atual: {", ".join(f"{n:.2f}" for n in N_PONTE)} (deve reproduzir a simulação existente da mesma geometria).

## Configuração FDTD
* **Idêntica à base atual** (Tidy3D, Lorentz–Drude para o ouro, SiO₂ Palik, domínio, PML, fonte TFSF, monitores),
  exceto: **{n_freqs} frequências** uniformes entre 400 e 1200 nm (a base atual tem 50), para eliminar o pico em degraus.
* Meio superior homogêneo, **não dispersivo**, com o índice da tarefa (aproximação refratométrica idealizada).
* Um background por índice (compartilhado entre geometrias).

## Como rodar
```bash
nanossensor simular preparar --tarefas docs/piloto/piloto_tarefas.csv --campanha piloto
nanossensor simular enviar   --campanha piloto          # mostra o custo e pede confirmação
nanossensor simular status   --campanha piloto
nanossensor simular baixar   --campanha piloto          # gera dados/dataset_long_piloto.csv
nanossensor analisar-piloto  --base dados/dataset_long_piloto.csv
```
Veja `docs/SIMULACAO.md` para a configuração da chave da API.

## Saídas esperadas (para `nanossensor ingerir`)
Um CSV por simulação completa (ou um único CSV), com uma linha por comprimento de onda e as colunas:
`family, radius_nm, height_nm, n_top, lambda_nm, raw_scat_full, raw_scat_bg, raw_abs_full, raw_abs_bg,
raw_refl_full, raw_refl_bg, raw_tran_full, raw_tran_bg` — ou já os cinco sinais
(`sigma_ext_um2, sigma_scat_um2, sigma_abs_um2, delta_tran_um2, delta_refl_um2`), no mesmo formato de `dataset_long_air.csv`.

## Arquivos
* `piloto_tarefas.csv`: simulações do piloto.
* `verificacao_tarefas.csv`: convergência em n = 1,00 e 1,45 — configuração padrão, malha fina (2,5 nm) e domínio maior (×1,5), um fator de cada vez.
* `candidatos.csv`: métricas de todas as geometrias completas (para escolher outras, se preferir).
"""


def escolher_manual(cand: pd.DataFrame, geometrias: list[tuple[float, float]], sinal="ext") -> pd.DataFrame:
    """Usa as geometrias (raio, altura) indicadas pelo autor, na ordem dada, com as métricas da base."""
    linhas = []
    for r, h in geometrias:
        m = cand[np.isclose(cand["radius_nm"], r) & np.isclose(cand["height_nm"], h)]
        if m.empty:
            raise ValueError(f"Geometria r={r:g}, h={h:g} nm não está entre as geometrias completas da base.")
        linhas.append(m.iloc[0])
    esc = pd.DataFrame(linhas)
    if not esc[f"troca_modo_{sinal}"].eq(False).all() or (esc[f"R2_{sinal}"] < CRITERIOS["R2_min"]).any():
        print("Aviso: alguma geometria escolhida tem troca de modo ou R² abaixo do critério na faixa do ar.")
    esc.insert(0, "papel", [f"manual_r{r:g}_h{h:g}" for r, h in geometrias])
    return esc


def ler_geometrias(textos: list[str]) -> list[tuple[float, float]]:
    """Converte ['140x130', '60x170'] em [(140, 130), (60, 170)] (raio x altura, em nm)."""
    out = []
    for t in textos:
        r, h = t.lower().replace("×", "x").split("x")
        out.append((float(r), float(h)))
    return out


def planejar(df_base: pd.DataFrame, saida: Path, n_freqs=200, geometrias: list[tuple[float, float]] | None = None) -> dict:
    """Gera candidatos, escolha das geometrias (automática ou manual), tarefas do piloto e da verificação e o protocolo."""
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    df = _preparar(df_base)
    niv = df.groupby("geometry_id")["n_top"].nunique(); n_max = niv.max()
    completas = niv[niv == n_max].index
    df = df[df["geometry_id"].isin(completas) & df["radius_nm"].notna() & df["height_nm"].notna()]
    ms = metricas_por_simulacao(df, sinais=["sigma_ext_um2"])
    cand = metricas_por_geometria(ms, "ext").sort_values("S_ext_nm_RIU", ascending=False)
    esc = escolher_manual(cand, geometrias) if geometrias else escolher_geometrias(cand)
    # verificação numérica na geometria intermediária da lista (ou na única, se houver só uma)
    tp = tarefas_piloto(esc, n_freqs); tv = tarefas_verificacao(esc.iloc[min(1, len(esc) - 1)], n_freqs)
    cand.to_csv(saida / "candidatos.csv", index=False); esc.to_csv(saida / "geometrias_escolhidas.csv", index=False)
    tp.to_csv(saida / "piloto_tarefas.csv", index=False); tv.to_csv(saida / "verificacao_tarefas.csv", index=False)
    (saida / "PROTOCOLO_PILOTO.md").write_text(protocolo_md(esc, n_freqs), encoding="utf-8")
    return {"candidatos": cand, "escolhidas": esc, "piloto": tp, "verificacao": tv}


def _tabela_md(df: pd.DataFrame) -> str:
    """Tabela Markdown sem depender do pacote tabulate."""
    cab = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    return "\n".join([cab, sep] + ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)])


# ------------------------------------------------------------------ análise
def analisar(df_piloto: pd.DataFrame, saida: Path, ref_ar: pd.DataFrame | None = None,
             resolucoes_nm=(0.1, 0.5, 1.0), T_C=20.0) -> dict:
    """Seção 8.1: viabilidade física do sensor na faixa dos combustíveis e decisão de seguir ou não."""
    saida = Path(saida); (saida / "figuras").mkdir(parents=True, exist_ok=True)
    df = _preparar(df_piloto); ms = metricas_por_simulacao(df)
    cal = CalibracaoNita()
    grade = [n for n in N_PILOTO if np.any(np.isclose(ms["n_top"], n))]
    linhas = []
    for sinal in ["ext", "dT", "abs"]:
        if f"{sinal}_pico_nm" not in ms:
            continue
        mg = metricas_por_geometria(ms, sinal, niveis=grade)
        for _, r in mg.iterrows():
            S = r[f"S_{sinal}_nm_RIU"]; a = r[f"a_{sinal}_nm"]
            d = ms[(ms["geometry_id"] == r["geometry_id"])]
            fora = d[d["n_top"].round(4).isin(np.round(N_FORA_GRADE, 4))]
            erro_fora = float(np.mean(np.abs((fora[f"{sinal}_pico_nm"] - a) / S - fora["n_top"]))) if len(fora) and S else np.nan
            c_meio = float(np.clip(cal.concentracao(np.mean([min(n, 1.452) for n in grade]), T_C), 0, 1))
            dndc = abs(float(cal.dn_dc(c_meio, T_C)))
            linha = {"sinal": sinal, **{k: r[k] for k in ["geometry_id", "radius_nm", "height_nm", "n_niveis"]},
                     "S_nm_RIU": S, "R2": r[f"R2_{sinal}"], "FWHM_nm": r[f"FWHM_{sinal}_nm"], "FOM": r[f"FOM_{sinal}"],
                     "troca_modo": r[f"troca_modo_{sinal}"], "erro_indice_fora_da_grade": erro_fora}
            for dl in resolucoes_nm:
                linha[f"resolucao_pp_dl_{dl:g}nm"] = dl / abs(S) / dndc * 100 if S else np.nan
            if ref_ar is not None and sinal == "ext":
                m = ref_ar[(np.isclose(ref_ar["radius_nm"], r["radius_nm"])) & (np.isclose(ref_ar["height_nm"], r["height_nm"]))]
                linha["S_ar_nm_RIU"] = float(m["S_parabolica"].iloc[0]) if len(m) and "S_parabolica" in m else np.nan
                linha["S_relativa_ao_ar"] = S / linha["S_ar_nm_RIU"] if linha["S_ar_nm_RIU"] else np.nan
            linhas.append(linha)
    tab = pd.DataFrame(linhas)
    crit = CRITERIOS; col_res = f"resolucao_pp_dl_{crit['delta_lambda_ref_nm']:g}nm"
    ext = tab[tab["sinal"] == "ext"].copy()
    ext["ok_linear"] = ext["R2"] >= crit["R2_min"]
    ext["ok_sem_troca"] = ~ext["troca_modo"]
    ext["ok_sensibilidade"] = ext["S_relativa_ao_ar"] >= crit["S_rel_min"] if "S_relativa_ao_ar" in ext else True
    ext["ok_resolucao"] = ext[col_res] <= crit["resolucao_pp_max"]
    ext["aprovada"] = ext[["ok_linear", "ok_sem_troca", "ok_sensibilidade", "ok_resolucao"]].all(axis=1)
    tab.to_csv(saida / "8_1_metricas_piloto.csv", index=False); ext.to_csv(saida / "8_1_decisao_por_geometria.csv", index=False)
    ms.to_csv(saida / "8_1_picos_por_simulacao.csv", index=False)
    # figuras
    gs = ms["geometry_id"].unique()
    fig, axs = plt.subplots(1, len(gs), figsize=(5.5 * len(gs), 4), squeeze=False)
    for ax, g in zip(axs[0], gs):
        d = ms[ms["geometry_id"] == g].sort_values("n_top")
        for sinal, mk in [("ext", "o"), ("dT", "s"), ("abs", "^")]:
            if f"{sinal}_pico_nm" in d:
                ax.plot(d["n_top"], d[f"{sinal}_pico_nm"], mk + "-", ms=4, label=sinal)
        ax.set(title=g, xlabel="$n_{top}$", ylabel="posição do pico (nm)"); ax.legend(fontsize=8)
    plt.tight_layout(); plt.savefig(saida / "figuras" / "8_1_pico_vs_indice.png", dpi=200); plt.close("all")
    aprov = int(ext["aprovada"].sum())
    decisao = "SEGUIR para a campanha" if aprov >= 1 else "NÃO SEGUIR sem revisar geometria/material"
    md = [f"# Decisão do piloto: {decisao}", "",
          f"Geometrias aprovadas: {aprov} de {len(ext)} (critérios: R² ≥ {crit['R2_min']}, sem troca de modo, "
          f"S ≥ {crit['S_rel_min']:.0%} da faixa do ar, resolução ≤ {crit['resolucao_pp_max']} pp com Δλ = {crit['delta_lambda_ref_nm']} nm).", "",
          "Resolução em pontos percentuais de etanol: δc = Δλ / |S| / |∂n/∂c| (Nita et al., 20 °C), para uma resolução espectral Δλ.",
          "Índices acima de 1,452 estão fora da faixa de Nita (concentração convertida com o valor limite).", "",
          _tabela_md(ext.round(4))]
    (saida / "DECISAO_PILOTO.md").write_text("\n".join(md), encoding="utf-8")
    return {"metricas": tab, "decisao": ext, "aprovadas": aprov}


def comparar_ponte(df_nova: pd.DataFrame, df_base: pd.DataFrame, tol_pico_nm=2.0, r2_min=0.999) -> pd.DataFrame:
    """Compara simulações novas com as da base nas mesmas condições (r, h, n_top), nos λ da base.

    As curvas novas (ex.: 200 frequências) são interpoladas nos 50 λ da base. Para cada sinal: R², erro relativo máximo
    (em relação ao máximo absoluto da curva da base) e diferença na posição do pico (parabólica). Serve para confirmar
    que o fluxo novo (simulação + download + ingestão) reproduz a base antes de rodar campanhas maiores.
    """
    from .representacoes import SINAIS
    nova, base = _preparar(df_nova), _preparar(df_base)
    lam_b = np.sort(base["lambda_nm"].unique()); pk = Picos(lam_b)
    linhas = []
    for (r, h, n), dn in nova.groupby(["radius_nm", "height_nm", "n_top"]):
        db = base[np.isclose(base["radius_nm"], r) & np.isclose(base["height_nm"], h) & np.isclose(base["n_top"], n)]
        if db.empty:
            continue
        db = db.sort_values("lambda_nm"); dn = dn.sort_values("lambda_nm")
        for s in SINAIS:
            yb = db[s].to_numpy(float); yn = np.interp(db["lambda_nm"], dn["lambda_nm"], dn[s].to_numpy(float))
            r2 = 1 - np.sum((yb - yn) ** 2) / np.sum((yb - yb.mean()) ** 2)
            erro_rel = float(np.max(np.abs(yb - yn)) / max(np.max(np.abs(yb)), 1e-30))
            pb = pk.parabola(yb, pk.escolher(yb))[0]
            pk_n = Picos(dn["lambda_nm"].to_numpy(float)); yfn = dn[s].to_numpy(float)
            pn = pk_n.parabola(yfn, pk_n.escolher(yfn))[0]
            passo = float(np.interp(pb, lam_b[1:], np.diff(lam_b)))   # passo local da grade da base perto do pico
            tol = max(tol_pico_nm, 0.1 * passo)
            linhas.append({"radius_nm": r, "height_nm": h, "n_top": n, "sinal": s, "R2": r2, "erro_rel_max": erro_rel,
                           "pico_base_nm": pb, "pico_nova_nm": pn, "dif_pico_nm": pn - pb, "tolerancia_pico_nm": tol,
                           "confere": bool(r2 >= r2_min and abs(pn - pb) <= tol)})
    return pd.DataFrame(linhas)


# ------------------------------------------------------------------ campanha (Sprint 3)
N_CAMPANHA = [round(1.36 + 0.01 * k, 2) for k in range(11)]          # 1,36 … 1,46, mesma estrutura da base do ar
N_TESTE_CAMPANHA = [1.365, 1.385, 1.405, 1.425, 1.445]              # "concentrações nunca vistas" (teste externo de H5)
CUSTO_REF_FC = 0.025                                                 # custo por simulação observado no piloto (200 frequências)


def candidatos_da_base(df_base: pd.DataFrame) -> pd.DataFrame:
    """Métricas (S, a, R², FWHM, troca de modo) das geometrias completas da base do ar."""
    df = _preparar(df_base)
    niv = df.groupby("geometry_id")["n_top"].nunique(); completas = niv[niv == niv.max()].index
    df = df[df["geometry_id"].isin(completas) & df["radius_nm"].notna() & df["height_nm"].notna()]
    return metricas_por_geometria(metricas_por_simulacao(df, sinais=["sigma_ext_um2"]), "ext")


def planejar_campanha(cand: pd.DataFrame, saida: Path, limite_nm=750.0, limite_parte1_nm=700.0, n_freqs=200,
                      indices_teste=N_TESTE_CAMPANHA, n_max=1.46, versao="v2", dl_particula_nm=2.0, margem_pml_nm=200.0) -> dict:
    """Campanha na faixa dos combustíveis só com geometrias de ressonância no visível.

    Critério: geometria linear e sem troca de modo na base do ar, com posição prevista do pico de extinção em n = n_max
    (a + S·n_max, conservadora segundo o piloto) ≤ ``limite_nm``. Parte 1: geometrias ≤ ``limite_parte1_nm`` na grade
    1,36–1,46; parte 2: índices de teste para todas e a grade das demais. Cada parte tem seus backgrounds, para poder
    rodar em contas diferentes do Tidy3D.
    """
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    c = cand.copy(); c["lambda_prevista_nmax_nm"] = c["a_ext_nm"] + c["S_ext_nm_RIU"] * n_max
    sel = c[(c["R2_ext"] >= CRITERIOS["R2_min"]) & (~c["troca_modo_ext"]) & (c["lambda_prevista_nmax_nm"] <= limite_nm)]
    sel = sel.sort_values(["radius_nm", "height_nm"]).reset_index(drop=True)
    sel["grupo"] = np.where(sel["lambda_prevista_nmax_nm"] <= limite_parte1_nm, "principal", "extra")
    linhas, k = [], 0
    # envelope por parte (v2): domínio, caixas e malha da maior partícula da parte, para compartilhar o background
    principal = sel[sel["grupo"] == "principal"]
    env_p = (float(principal["radius_nm"].max()), float(principal["height_nm"].max())) if len(principal) else (np.nan, np.nan)
    env = {1: env_p, 2: env_p, 3: (float(sel["radius_nm"].max()), float(sel["height_nm"].max()))}
    def add(parte, tipo, uso, r, h, n):
        nonlocal k; k += 1
        linhas.append({"tarefa": f"C{k:04d}", "parte": parte, "tipo": tipo, "uso_do_indice": uso, "family": "cylinder",
                       "radius_nm": r, "height_nm": h, "n_top": n, "n_freqs": n_freqs, "lambda_min_nm": 400, "lambda_max_nm": 1200,
                       "versao_config": versao, "dl_particula_nm": dl_particula_nm, "margem_pml_nm": margem_pml_nm,
                       "envelope_radius_nm": env[parte][0] if versao == "v2" else np.nan,
                       "envelope_height_nm": env[parte][1] if versao == "v2" else np.nan})
    # parte 1: geometrias principais, índices pares (passo 0,02); parte 2: as mesmas, índices ímpares (primeiro como teste
    # de interpolação, depois para completar a grade de 0,01); parte 3: índices de teste de todas e geometrias extras.
    pares = N_CAMPANHA[0::2]
    for g in sel.itertuples():
        for n in N_CAMPANHA:
            parte = (1 if n in pares else 2) if g.grupo == "principal" else 3
            add(parte, "completa", "grade", g.radius_nm, g.height_nm, n)
        for n in indices_teste:
            add(3, "completa", "teste", g.radius_nm, g.height_nm, n)
    t = pd.DataFrame(linhas)
    for parte in sorted(t["parte"].unique()):
        for n in sorted(t.loc[t["parte"] == parte, "n_top"].unique()):
            usos = t.loc[(t["parte"] == parte) & (t["n_top"] == n), "uso_do_indice"].iloc[0]
            add(int(parte), "background", usos, np.nan, np.nan, n)
    t = pd.DataFrame(linhas)
    resumo = t.groupby(["parte", "tipo"]).size().unstack(fill_value=0)
    resumo["envelope_raio_x_altura_nm"] = [f"{env[p][0]:g} x {env[p][1]:g}" for p in resumo.index]
    custo_sim = {p: custo_por_simulacao_v2(*env[p], dl_particula_nm) if versao == "v2" else CUSTO_REF_FC for p in resumo.index}
    resumo["custo_por_simulacao_FC"] = [custo_sim[p] for p in resumo.index]
    resumo["custo_estimado_FC"] = (resumo["completa"] + resumo["background"]) * resumo["custo_por_simulacao_FC"]
    sel.to_csv(saida / "geometrias_campanha.csv", index=False); t.to_csv(saida / "campanha_tarefas.csv", index=False)
    resumo.to_csv(saida / "resumo_partes.csv")
    (saida / "PROTOCOLO_CAMPANHA.md").write_text(_protocolo_campanha(sel, resumo, limite_nm, limite_parte1_nm, indices_teste),
                                                 encoding="utf-8")
    return {"geometrias": sel, "tarefas": t, "resumo": resumo}


# custos observados no teste de convergência (v2, 200 frequências): 60x170 com 2 nm = 0,027 FC; 110x160 com 2 nm = 0,052 FC
CUSTO_V2_OBSERVADO = {(60, 170, 2.0): 0.027, (110, 160, 2.0): 0.052}


def custo_por_simulacao_v2(raio, altura, dl_particula_nm=2.0) -> float:
    """Custo estimado (FC) por simulação v2: interpola, pelo volume do domínio, os custos observados no teste de convergência."""
    from .simulacao import geometria_v2
    vol = lambda r, h: (2 * geometria_v2(r, h)["dominio"][0]) ** 2 * (geometria_v2(r, h)["dominio"][2] - geometria_v2(r, h)["dominio"][1])
    (r1, h1, _), c1 = list(CUSTO_V2_OBSERVADO.items())[0]; (r2, h2, _), c2 = list(CUSTO_V2_OBSERVADO.items())[1]
    v, v1, v2 = vol(raio, altura), vol(r1, h1), vol(r2, h2)
    custo = c1 + (c2 - c1) * (v - v1) / (v2 - v1)
    return float(max(CUSTO_REF_FC, custo) * (2.0 / dl_particula_nm) ** 3 if dl_particula_nm != 2.0 else max(CUSTO_REF_FC, custo))


def _protocolo_campanha(sel, resumo, limite_nm, limite_p1, teste) -> str:
    cal = CalibracaoNita()
    conv = ", ".join(f"{n:.3f} ≈ {100 * float(np.clip(cal.concentracao(n, 20), 0, 1)):.0f}%" for n in teste)
    linhas = "\n".join(f"| {int(p)} | {int(r.get('completa', 0))} | {int(r.get('background', 0))} | {r['envelope_raio_x_altura_nm']} | "
                       f"{r['custo_estimado_FC']:.1f} |" for p, r in resumo.iterrows())
    return f"""# Campanha na faixa dos combustíveis (ressonância no visível)

## Critério de escopo
Geometrias lineares e sem troca de modo na base do ar, com pico de extinção previsto em n = 1,46 abaixo de {limite_nm:g} nm
(previsão a + S·n, conservadora no piloto). Partículas grandes ficam fora: ver `docs/piloto/DECISAO_ESCOPO.md`.
Selecionadas: **{len(sel)} geometrias** (raios {sel.radius_nm.min():g}–{sel.radius_nm.max():g} nm,
alturas {sel.height_nm.min():g}–{sel.height_nm.max():g} nm, S no ar {sel.S_ext_nm_RIU.min():.0f}–{sel.S_ext_nm_RIU.max():.0f} nm/RIU).

## Índices
* Grade: 1,36 a 1,46, passo 0,01 (11 níveis, mesma estrutura da base do ar).
* Teste (nunca usados no treino; concentrações de etanol aproximadas, Nita et al., 20 °C): {conv}.

## Partes (cada uma com seus backgrounds; podem rodar em contas diferentes)
Configuração **v2** (convergida no teste `docs/verificacao_v2/`): malha de 2 nm na partícula, 200 nm até a PML. Em cada
parte, domínio, caixas e malha são os da maior partícula (envelope), para que um background por índice sirva a todas.

| Parte | Completas | Backgrounds | Envelope (raio x altura, nm) | Custo estimado (FC) |
|---|---|---|---|---|
{linhas}

* **Parte 1:** geometrias com pico previsto ≤ {limite_p1:g} nm, índices pares (1,36; 1,38; …; 1,46). Já é uma base utilizável.
* **Parte 2:** as mesmas geometrias, índices ímpares (1,37; …; 1,45): primeiro teste de interpolação (índices nunca vistos),
  depois completam a grade de 0,01.
* **Parte 3:** índices de teste (1,365 … 1,445) de todas as geometrias e a grade das geometrias entre {limite_p1:g} e {limite_nm:g} nm.

## Como rodar
```bash
nanossensor simular preparar --tarefas docs/campanha/campanha_tarefas.csv --parte 1 --campanha campanha_p1
nanossensor simular enviar   --campanha campanha_p1 --max-creditos 6
nanossensor simular status   --campanha campanha_p1
nanossensor simular baixar   --campanha campanha_p1
```
Partes 2 e 3: o mesmo com `--parte 2 --campanha campanha_p2` e `--parte 3 --campanha campanha_p3` (trocando a chave no
`.env`, se for outra conta; cada campanha precisa ser enviada e baixada com a mesma conta).
"""


# ------------------------------------------------------------------ verificação numérica
def analisar_verificacao(df: pd.DataFrame, saida: Path | None = None, malha_ref=5.0, dominio_ref=1.0) -> pd.DataFrame:
    """Compara malha fina e domínio maior com a configuração padrão (mesma geometria e índice).

    Para cada sinal: R², erro relativo máximo e deslocamento do pico (parabólico). A configuração padrão está convergida
    se as variações forem pequenas frente às diferenças que o modelo precisa distinguir (≈2,3 nm por 0,01 de índice).
    """
    from .representacoes import SINAIS
    df = _preparar(df); linhas = []
    for (r, h, n), d in df.groupby(["radius_nm", "height_nm", "n_top"]):
        ref = d[np.isclose(d["malha_xy_nm"], malha_ref) & np.isclose(d["fator_dominio"], dominio_ref)].sort_values("lambda_nm")
        if ref.empty:
            continue
        pk = Picos(ref["lambda_nm"].to_numpy(float))
        for (mal, dom), dv in d.groupby(["malha_xy_nm", "fator_dominio"]):
            if np.isclose(mal, malha_ref) and np.isclose(dom, dominio_ref):
                continue
            dv = dv.sort_values("lambda_nm")
            for s in SINAIS:
                y0 = ref[s].to_numpy(float); y1 = np.interp(ref["lambda_nm"], dv["lambda_nm"], dv[s].to_numpy(float))
                r2 = 1 - np.sum((y0 - y1) ** 2) / np.sum((y0 - y0.mean()) ** 2)
                p0 = pk.parabola(y0, pk.escolher(y0))[0]; p1 = pk.parabola(y1, pk.escolher(y1))[0]
                linhas.append({"radius_nm": r, "height_nm": h, "n_top": n, "variacao": "malha fina" if not np.isclose(mal, malha_ref) else "domínio maior",
                               "malha_xy_nm": mal, "fator_dominio": dom, "sinal": s, "R2": r2,
                               "erro_rel_max": float(np.max(np.abs(y0 - y1)) / max(np.max(np.abs(y0)), 1e-30)),
                               "desloc_pico_nm": p1 - p0})
    tab = pd.DataFrame(linhas)
    if saida is not None and len(tab):
        saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); tab.to_csv(saida / "verificacao_convergencia.csv", index=False)
    return tab



# ------------------------------------------------------------------ convergência da configuração v2
def planejar_convergencia_v2(saida: Path, n_freqs=200) -> pd.DataFrame:
    """Teste de convergência da configuração v2 (malha local e margem até a PML) antes da campanha.

    60 × 170 nm em n = 1,45: malha na partícula de 3, 2 e 1 nm (1 nm = referência) e margem de 400 nm;
    110 × 160 nm (uma das maiores do escopo) com 3 e 2 nm; e uma ponte com a base do ar (60 × 170, n = 1,10, 2 nm).
    Na v2 cada background é da mesma geometria e configuração da simulação completa.
    """
    casos = [(60, 170, 1.45, 3, 200, "malha"), (60, 170, 1.45, 2, 200, "malha"), (60, 170, 1.45, 1, 200, "malha_referencia"),
             (60, 170, 1.45, 2, 400, "margem"), (110, 160, 1.45, 3, 200, "malha_particula_maior"),
             (110, 160, 1.45, 2, 200, "malha_particula_maior"), (60, 170, 1.10, 2, 200, "ponte_base_ar")]
    linhas = []
    for k, (r, h, n, dl, mp, estudo) in enumerate(casos):
        for tipo in ("completa", "background"):
            linhas.append({"tarefa": f"K{2 * k + (tipo == 'background') + 1:03d}", "tipo": tipo, "estudo": estudo, "family": "cylinder",
                           "radius_nm": r, "height_nm": h, "n_top": n, "n_freqs": n_freqs, "versao_config": "v2",
                           "dl_particula_nm": dl, "margem_pml_nm": mp})
    t = pd.DataFrame(linhas)
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); t.to_csv(saida / "convergencia_v2_tarefas.csv", index=False)
    return t


def analisar_convergencia_v2(df: pd.DataFrame, saida: Path | None = None) -> pd.DataFrame:
    """Compara cada configuração v2 com a mais refinada da mesma geometria e índice (menor malha, margem 200 nm)."""
    from .representacoes import SINAIS
    df = _preparar(df)
    df = df[df.get("versao_config", "v1").astype(str) == "v2"] if "versao_config" in df else df.iloc[0:0]
    linhas = []
    for (r, h, n), d in df.groupby(["radius_nm", "height_nm", "n_top"]):
        configs = d[["dl_particula_nm", "margem_pml_nm"]].drop_duplicates()
        base_m = configs[np.isclose(configs["margem_pml_nm"], 200)]
        if len(configs) < 2 or base_m.empty:
            continue
        dl_ref = base_m["dl_particula_nm"].min()
        ref = d[np.isclose(d["dl_particula_nm"], dl_ref) & np.isclose(d["margem_pml_nm"], 200)].sort_values("lambda_nm")
        pk = Picos(ref["lambda_nm"].to_numpy(float))
        for cfg in configs.itertuples():
            if np.isclose(cfg.dl_particula_nm, dl_ref) and np.isclose(cfg.margem_pml_nm, 200):
                continue
            dv = d[np.isclose(d["dl_particula_nm"], cfg.dl_particula_nm) & np.isclose(d["margem_pml_nm"], cfg.margem_pml_nm)].sort_values("lambda_nm")
            for s in SINAIS:
                y0 = ref[s].to_numpy(float); y1 = np.interp(ref["lambda_nm"], dv["lambda_nm"], dv[s].to_numpy(float))
                p0 = pk.parabola(y0, pk.escolher(y0))[0]; p1 = pk.parabola(y1, pk.escolher(y1))[0]
                linhas.append({"radius_nm": r, "height_nm": h, "n_top": n, "referencia": f"dl={dl_ref:g} nm, margem=200 nm",
                               "comparada": f"dl={cfg.dl_particula_nm:g} nm, margem={cfg.margem_pml_nm:g} nm", "sinal": s,
                               "R2": 1 - np.sum((y0 - y1) ** 2) / np.sum((y0 - y0.mean()) ** 2),
                               "erro_rel_max": float(np.max(np.abs(y0 - y1)) / max(np.max(np.abs(y0)), 1e-30)),
                               "desloc_pico_nm": p1 - p0})
    tab = pd.DataFrame(linhas)
    if saida is not None and len(tab):
        Path(saida).mkdir(parents=True, exist_ok=True); tab.to_csv(Path(saida) / "convergencia_v2.csv", index=False)
    return tab


# ------------------------------------------------------------------ adensamento de uma campanha
def planejar_adensamento(geometrias: list[tuple[float, float]], saida: Path, envelope=(80.0, 170.0), niveis=None,
                         n_freqs=200, dl_particula_nm=2.0, margem_pml_nm=200.0, prefixo="D") -> pd.DataFrame:
    """Simulações de geometrias adicionais com a MESMA configuração de uma campanha (v2, envelope, índices), para que
    possam ser juntadas à base dela. Inclui um background por índice."""
    niveis = list(niveis or N_CAMPANHA[0::2]); linhas, k = [], 0
    def add(tipo, r, h, n):
        nonlocal k; k += 1
        linhas.append({"tarefa": f"{prefixo}{k:03d}", "parte": 1, "tipo": tipo, "uso_do_indice": "grade", "family": "cylinder",
                       "radius_nm": r, "height_nm": h, "n_top": n, "n_freqs": n_freqs, "lambda_min_nm": 400, "lambda_max_nm": 1200,
                       "versao_config": "v2", "dl_particula_nm": dl_particula_nm, "margem_pml_nm": margem_pml_nm,
                       "envelope_radius_nm": envelope[0], "envelope_height_nm": envelope[1]})
    for r, h in geometrias:
        if r > envelope[0] or h > envelope[1]:
            raise ValueError(f"Geometria {r:g}x{h:g} maior que o envelope {envelope[0]:g}x{envelope[1]:g}.")
        for n in niveis:
            add("completa", r, h, n)
    for n in niveis:
        add("background", np.nan, np.nan, n)
    t = pd.DataFrame(linhas)
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); t.to_csv(saida / "adensamento_tarefas.csv", index=False)
    return t


def juntar_bases(bases: list[pd.DataFrame]) -> pd.DataFrame:
    """Junta bases longas de campanhas compatíveis (mesma versão, malha, envelope, nº de λ); recusa se divergirem.

    Uma geometria simulada em mais de uma campanha (ex.: índices pares na parte 1 e ímpares na parte 2) precisa
    ser uma só geometria para as divisões por grupo; como o ``geometry_id`` inclui o ``env_label``, cada (raio,
    altura) recebe o rótulo da primeira base em que aparece. A origem de cada simulação continua na coluna ``estudo``.
    """
    cols = [c for c in ["versao_config", "dl_particula_nm", "margem_pml_nm", "envelope_radius_nm", "envelope_height_nm"] if all(c in b for b in bases)]
    assinaturas = []
    for b in bases:
        a = {c: tuple(sorted(b[c].dropna().astype(str).unique())) for c in cols}
        a["n_lambda"] = int(b.groupby("sim_id")["lambda_nm"].nunique().max())
        assinaturas.append(a)
    if any(a != assinaturas[0] for a in assinaturas[1:]):
        raise ValueError(f"Bases com configurações diferentes; não devem ser juntadas: {assinaturas}")
    df = pd.concat(bases, ignore_index=True)
    if "env_label" in df:
        rotulo = df.drop_duplicates(["radius_nm", "height_nm"]).set_index(["radius_nm", "height_nm"])["env_label"]
        df["env_label"] = rotulo.reindex(pd.MultiIndex.from_frame(df[["radius_nm", "height_nm"]])).to_numpy()
    rep = df.groupby(["radius_nm", "height_nm", "n_top"])["sim_id"].nunique()
    if (rep > 1).any():
        raise ValueError(f"Condições repetidas entre as bases: {list(rep[rep > 1].index[:5])}")
    return df
