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
            linhas.append({"radius_nm": r, "height_nm": h, "n_top": n, "sinal": s, "R2": r2, "erro_rel_max": erro_rel,
                           "pico_base_nm": pb, "pico_nova_nm": pn, "dif_pico_nm": pn - pb,
                           "confere": bool(r2 >= r2_min and abs(pn - pb) <= tol_pico_nm)})
    return pd.DataFrame(linhas)
