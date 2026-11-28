"""Preparação comum a todas as etapas (Partes 1 e 2 do notebook oficial).

Cria um objeto ``Contexto`` com a base carregada, o inventário das geometrias, o cubo espectral,
as representações, o diagnóstico da posição do pico e as divisões fixas por geometria.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupShuffleSplit

from .drive import localizar_base
from .registro import Registro
from .representacoes import SINAIS, NOME_PT, Picos, construir_representacoes

BRUTOS_BG = ["raw_scat_bg", "raw_abs_bg", "raw_refl_bg", "raw_tran_bg"]


def _txt(serie: pd.Series, casas: int | None = None) -> pd.Series:
    """Texto seguro para IDs: NaN vira 'nan' em qualquer versão do pandas."""
    v = serie.astype(float).round(casas) if casas is not None else serie
    return v.astype(object).where(v.notna(), "nan").map(str)


class Contexto:
    """Estado compartilhado por todas as seções de uma rodada."""

    def __init__(self, cfg: dict, nome_rodada: str | None = None, base: Path | None = None):
        self.cfg = cfg
        self.p = cfg["parametros"]
        self.n_jobs = cfg.get("n_jobs", -1)
        self.modelo_direto_adotado = cfg["modelo_direto_adotado"]
        self.modelo_direto_interp = cfg["modelo_direto_interp"]
        self.rapido = cfg["modo"] == "rapido"
        nome_rodada = nome_rodada or f"{cfg['modo']}_{datetime.now():%Y%m%d_%H%M}"
        self.saida = Path(cfg["saida"]) / nome_rodada
        self.dir_splits = Path(cfg["saida"]) / "splits"
        self.dir_splits.mkdir(parents=True, exist_ok=True)
        self.reg = Registro(self.saida)
        self.base = base or localizar_base(cfg)
        self.PRED_A, self.PRED_B, self.SINT = {}, {}, {}
        (self.saida / "configuracao.json").write_text(
            json.dumps({k: v for k, v in cfg.items()}, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        self._carregar(); self._inventariar(); self._verificar(); self._cubo()
        self._representacoes(); self._diagnostico_pico(); self._divisoes(); self._base_longa()

    # ------------------------------------------------------------------ Parte 1
    def _carregar(self):
        df = pd.read_csv(self.base)
        df["n_top"] = df["n_top"].astype(float).round(4)
        df["lambda_nm"] = df["lambda_nm"].astype(float)
        df["geometry_id"] = (_txt(df["family"]) + "_r" + _txt(df["radius_nm"], 3) + "_h"
                             + _txt(df["height_nm"], 3) + "_" + _txt(df["env_label"]))
        faltando = [c for c in SINAIS if c not in df.columns]
        if faltando:
            raise ValueError(f"Sinais ausentes na base: {faltando}")
        self.df_long = df
        print(f"Base: {len(df):,} linhas | {df['sim_id'].nunique()} simulações | {df['geometry_id'].nunique()} geometrias")

    def _inventariar(self):
        df = self.df_long
        sims = (df.groupby("sim_id", dropna=False)
                .agg(geometry_id=("geometry_id", "first"), family=("family", "first"),
                     radius_nm=("radius_nm", "first"), height_nm=("height_nm", "first"),
                     n_top=("n_top", "first"), n_lambda=("lambda_nm", "nunique"))
                .reset_index().sort_values(["geometry_id", "n_top"]).reset_index(drop=True))
        self.NIVEIS = np.sort(sims["n_top"].unique())
        geo = (sims.groupby("geometry_id", dropna=False)
               .agg(radius_nm=("radius_nm", "first"), height_nm=("height_nm", "first"),
                    n_niveis=("n_top", "nunique"),
                    niveis=("n_top", lambda s: ", ".join(f"{v:.2f}" for v in sorted(s.unique()))))
               .reset_index())
        geo["conjunto"] = np.where(geo["radius_nm"].isna() | geo["height_nm"].isna(), "excluida",
                                   np.where(geo["n_niveis"] == len(self.NIVEIS), "modelagem", "teste_externo"))
        sims = sims.merge(geo[["geometry_id", "conjunto"]], on="geometry_id", how="left")
        assert len(sims) == df["sim_id"].nunique(), "Alguma simulação se perdeu na classificação."
        self.sims, self.geo = sims, geo
        self.LAM = np.sort(df["lambda_nm"].unique())
        self.reg.salvar_tabela(geo, "1_3_inventario_geometrias")
        resumo = geo.groupby("conjunto").size().rename("geometrias").to_frame().join(
            sims.groupby("conjunto").size().rename("simulacoes"))
        print(resumo.to_string())
        comp = geo[geo["conjunto"] == "modelagem"]
        faixas = []
        for col, nome in [("radius_nm", "Raio (nm)"), ("height_nm", "Altura (nm)")]:
            v = np.sort(comp[col].unique())
            faixas.append({"variavel": nome, "min": v.min(), "max": v.max(), "n_valores": len(v),
                           "passos": str(sorted(set(np.round(np.diff(v), 3))))})
        faixas.append({"variavel": "n_top", "min": self.NIVEIS.min(), "max": self.NIVEIS.max(),
                       "n_valores": len(self.NIVEIS), "passos": str(sorted(set(np.round(np.diff(self.NIVEIS), 4))))})
        faixas.append({"variavel": "lambda (nm)", "min": self.LAM.min(), "max": self.LAM.max(), "n_valores": len(self.LAM),
                       "passos": f"{np.diff(self.LAM).min():.1f} a {np.diff(self.LAM).max():.1f}"})
        self.reg.salvar_tabela(pd.DataFrame(faixas), "1_3_faixas")
        fig, ax = plt.subplots(figsize=(7, 4.5))
        cores = {"modelagem": "#1b5e3b", "teste_externo": "crimson"}
        for c, d in geo[geo["conjunto"] != "excluida"].groupby("conjunto"):
            ax.scatter(d["radius_nm"], d["height_nm"], c=cores[c], s=30 if c == "modelagem" else 80,
                       marker="o" if c == "modelagem" else "x", label=f"{c} ({len(d)})")
        ax.set(xlabel="Raio (nm)", ylabel="Altura (nm)", title="Cobertura geométrica"); ax.legend()
        self.reg.salvar_figura("1_3_cobertura")

    def _verificar(self):
        df, sims = self.df_long, self.sims
        problemas = {
            "simulacoes_com_numero_de_lambda_diferente": int((sims["n_lambda"] != len(self.LAM)).sum()),
            "NaN_nos_sinais": int(df[SINAIS].isna().sum().sum()),
            "linhas_duplicadas": int(df.duplicated(["sim_id", "lambda_nm"]).sum()),
            "max_residuo_ext_menos_scat_abs": float((df["sigma_ext_um2"] - df["sigma_scat_um2"] - df["sigma_abs_um2"]).abs().max()),
        }
        self.integridade = problemas
        print("Integridade:", problemas)

    def _cubo(self):
        sim_index = {s: i for i, s in enumerate(self.sims["sim_id"])}
        lam_index = {l: j for j, l in enumerate(self.LAM)}
        ii = self.df_long["sim_id"].map(sim_index).to_numpy(); jj = self.df_long["lambda_nm"].map(lam_index).to_numpy()

        def cubo(cols):
            C = np.full((len(self.sims), len(cols), len(self.LAM)), np.nan)
            for k, c in enumerate(cols):
                C[ii, k, jj] = self.df_long[c].to_numpy(float)
            return C

        self.Y = cubo(SINAIS)
        bg = [c for c in BRUTOS_BG if c in self.df_long.columns]
        self.Y_BG = cubo(bg) if bg else None
        self.n_true = self.sims["n_top"].to_numpy()
        self.MOD = (self.sims["conjunto"] == "modelagem").to_numpy()
        self.EXT = (self.sims["conjunto"] == "teste_externo").to_numpy()
        # figura de curvas de uma geometria
        comp = self.geo[self.geo["conjunto"] == "modelagem"].sort_values(["radius_nm", "height_nm"])
        if len(comp):
            g0 = comp.iloc[len(comp) // 3]["geometry_id"]; idx = self.sims.index[self.sims["geometry_id"] == g0]
            fig, axs = plt.subplots(1, 5, figsize=(18, 3.2))
            for k, s in enumerate(SINAIS):
                for i in idx:
                    axs[k].plot(self.LAM, self.Y[i, k], lw=1, color=plt.cm.viridis((self.n_true[i] - self.NIVEIS.min()) / max(np.ptp(self.NIVEIS), 1e-9)))
                axs[k].set(title=NOME_PT[s], xlabel="λ (nm)")
            axs[0].set_ylabel("µm²"); fig.suptitle(f"{g0}: níveis de $n_{{top}}$ (cor)"); plt.tight_layout()
            self.reg.salvar_figura("1_5_curvas_exemplo")

    # ------------------------------------------------------------------ Parte 2
    def _representacoes(self):
        self.pk = Picos(self.LAM)
        self.REPS = construir_representacoes(self.Y, self.LAM)
        self.REPS["so_geometria"] = self.sims[["radius_nm", "height_nm"]].reset_index(drop=True)
        if self.Y_BG is not None:
            self.REPS["so_background_curvas"] = pd.DataFrame(self.Y_BG.reshape(len(self.sims), -1))

    def _diagnostico_pico(self):
        """Seção 2.3: posição do pico de extinção discreta, parabólica e lorentziana e sua linearidade com n_top."""
        k = SINAIS.index("sigma_ext_um2"); pos = {"discreta": [], "parabolica": [], "lorentziana": []}
        for i in range(len(self.sims)):
            y = self.Y[i, k]; j = self.pk.escolher(y)
            pos["discreta"].append(self.LAM[j]); pos["parabolica"].append(self.pk.parabola(y, j)[0])
            pos["lorentziana"].append(self.pk.lorentziana(y, j)[0])
        for m in pos:
            self.sims[f"ext_pico_{m}"] = pos[m]

        def r2_lin(x, y):
            if np.ptp(y) == 0: return np.nan
            pp = np.polyfit(x, y, 1); return 1 - np.sum((y - np.polyval(pp, x)) ** 2) / np.sum((y - y.mean()) ** 2)

        mc = self.sims[self.MOD]; lin = []
        for g, d in mc.groupby("geometry_id"):
            lin.append({"geometry_id": g,
                        **{f"R2_{m}": r2_lin(d["n_top"].to_numpy(), d[f"ext_pico_{m}"].to_numpy()) for m in pos},
                        **{f"S_{m}": np.polyfit(d["n_top"], d[f"ext_pico_{m}"], 1)[0] for m in pos},
                        "posicoes_discretas_distintas": d["ext_pico_discreta"].nunique()})
        lin = pd.DataFrame(lin); self.reg.salvar_tabela(lin, "2_3_linearidade_pico_ext")
        if len(lin):
            print("Linearidade do pico (R² mediano):",
                  {m: round(float(lin[f'R2_{m}'].median()), 4) for m in pos})
            saltos = np.array([np.abs(np.diff(d["ext_pico_discreta"].to_numpy())) > 0 for _, d in mc.groupby("geometry_id")])
            trans = [f"{a:.2f}→{b:.2f}" for a, b in zip(self.NIVEIS[:-1], self.NIVEIS[1:])]
            fig, axs = plt.subplots(1, 3, figsize=(16, 4))
            for g in mc["geometry_id"].drop_duplicates().sample(min(4, mc["geometry_id"].nunique()), random_state=1):
                d = mc[mc["geometry_id"] == g]
                axs[0].step(d["n_top"], d["ext_pico_discreta"], where="mid", alpha=.6); axs[0].plot(d["n_top"], d["ext_pico_parabolica"], "o-", ms=3)
            axs[0].set(xlabel="$n_{top}$", ylabel="λ do pico (nm)", title="Discreta (degraus) × parabólica")
            for m in pos: axs[1].hist(lin[f"R2_{m}"].dropna(), bins=20, alpha=.55, label=m)
            axs[1].set(xlabel="$R^2$ de λ_res × n", title="Linearidade por geometria"); axs[1].legend()
            if saltos.ndim == 2:
                axs[2].bar(range(len(trans)), saltos.mean(0) * 100); axs[2].set_xticks(range(len(trans)), trans, rotation=60, fontsize=8)
            axs[2].set(ylabel="% das geometrias", title="Onde o pico discreto salta"); plt.tight_layout()
            self.reg.salvar_figura("2_3_pico_em_degraus")

    def _divisoes(self):
        """Seção 2.4: divisões fixas por geometria, gravadas e reutilizadas por todas as rodadas."""
        p = self.p; geos_mod = np.sort(self.sims.loc[self.MOD, "geometry_id"].unique())
        arq = self.dir_splits / (f"divisoes_{Path(self.base).stem}_{p['N_SPLITS']}x_"
                                 f"{int(p['FRACAO_TESTE']*100)}pct_seed{p['SEMENTE']}.csv")
        if arq.exists():
            tab = pd.read_csv(arq)
            if set(tab["geometry_id"]) != set(geos_mod):
                raise RuntimeError(f"A base mudou em relação às divisões gravadas. Apague {arq} para regerar.")
        else:
            gss = GroupShuffleSplit(n_splits=p["N_SPLITS"], test_size=p["FRACAO_TESTE"], random_state=p["SEMENTE"])
            linhas = []
            for s, (tr, te) in enumerate(gss.split(geos_mod, groups=geos_mod)):
                linhas += [{"divisao": s, "geometry_id": g, "papel": "treino"} for g in geos_mod[tr]]
                linhas += [{"divisao": s, "geometry_id": g, "papel": "teste"} for g in geos_mod[te]]
            tab = pd.DataFrame(linhas); tab.to_csv(arq, index=False)
        self.DIVISOES = []
        gid = self.sims["geometry_id"]
        for s, d in tab.groupby("divisao"):
            gtr = set(d.loc[d["papel"] == "treino", "geometry_id"]); gte = set(d.loc[d["papel"] == "teste", "geometry_id"])
            assert not gtr & gte, "Geometria em treino e teste ao mesmo tempo."
            tr = np.where(self.MOD & gid.isin(gtr).to_numpy())[0]; te = np.where(self.MOD & gid.isin(gte).to_numpy())[0]
            self.DIVISOES.append((int(s), tr, te, sorted(gtr), sorted(gte)))
        print(f"Divisões: {len(self.DIVISOES)} (arquivo {arq.name})")

    def _base_longa(self):
        """Base longa para o modelo direto: linha = simulação * NL + j."""
        NL = len(self.LAM); self.NL = NL
        self.X_LONGO = np.column_stack([np.repeat(self.sims["radius_nm"].to_numpy(), NL),
                                        np.repeat(self.sims["height_nm"].to_numpy(), NL),
                                        np.repeat(self.n_true, NL), np.tile(self.LAM, len(self.sims))])
        self.Y_LONGO = self.Y.transpose(0, 2, 1).reshape(-1, len(SINAIS))

    # ------------------------------------------------------------------ utilidades
    def niveis_interp(self):
        """Níveis de n_top usados em 3.7 e 5.5: os configurados que existem na base; senão, 3 níveis internos."""
        cfgn = self.p.get("NIVEIS_INTERP")
        if not cfgn:
            return list(self.NIVEIS)
        presentes = [float(v) for v in cfgn if np.any(np.abs(self.NIVEIS - v) < 1e-9)]
        if presentes:
            return presentes
        internos = self.NIVEIS[1:-1] if len(self.NIVEIS) > 2 else self.NIVEIS
        idx = np.unique(np.linspace(0, len(internos) - 1, min(3, len(internos))).round().astype(int))
        return [float(internos[i]) for i in idx]

    def linhas(self, idx):
        return (np.asarray(idx)[:, None] * self.NL + np.arange(self.NL)).ravel()

    def para_cubo(self, pred_longo, n_sims):
        return pred_longo.reshape(n_sims, self.NL, len(SINAIS)).transpose(0, 2, 1)
