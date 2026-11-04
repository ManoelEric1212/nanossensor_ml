"""Métricas, registro de resultados, salvamento de tabelas e figuras, e retomada de execução."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})


def metricas(y_true, y_pred) -> dict:
    """MAE, RMSE, R² e viés entre valores verdadeiros e previstos."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return {"MAE": mean_absolute_error(y_true, y_pred),
            "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "R2": r2_score(y_true, y_pred) if np.ptp(y_true) > 0 else np.nan,
            "vies": float(np.mean(y_pred - y_true)), "n": len(y_true)}


class Registro:
    """Guarda uma linha por experimento × divisão e grava/recupera os resultados de cada seção."""

    def __init__(self, pasta_saida: Path):
        self.saida = Path(pasta_saida)
        self.dir_tab = self.saida / "tabelas"; self.dir_fig = self.saida / "figuras"
        self.dir_tab.mkdir(parents=True, exist_ok=True); self.dir_fig.mkdir(parents=True, exist_ok=True)
        self.linhas: list[dict] = []
        self.tempos: dict[str, float] = {}

    # ---------- registro ----------
    def registrar(self, etapa, secao, protocolo, representacao, modelo, divisao, m, **extra) -> dict:
        linha = {"etapa": etapa, "secao": str(secao), "protocolo": protocolo, "representacao": representacao,
                 "modelo": modelo, "divisao": divisao, **m, **extra}
        self.linhas.append(linha)
        return linha

    def da_secao(self, secao) -> pd.DataFrame:
        return pd.DataFrame([r for r in self.linhas if r["secao"] == str(secao)])

    # ---------- arquivos ----------
    def arquivo_secao(self, secao) -> Path:
        return self.dir_tab / f"resultados_{secao}.csv"

    def salvar_secao(self, secao) -> pd.DataFrame:
        df = self.da_secao(secao)
        if len(df):
            df.to_csv(self.arquivo_secao(secao), index=False)
        return df

    def secao_concluida(self, secao) -> bool:
        return self.arquivo_secao(secao).exists()

    def carregar_secao(self, secao) -> pd.DataFrame:
        df = pd.read_csv(self.arquivo_secao(secao), dtype={"secao": str})
        self.linhas = [r for r in self.linhas if r["secao"] != str(secao)] + df.to_dict("records")
        return df

    def salvar_tabela(self, df: pd.DataFrame, nome: str) -> pd.DataFrame:
        df.to_csv(self.dir_tab / f"{nome}.csv", index=False)
        return df

    def salvar_figura(self, nome: str):
        plt.savefig(self.dir_fig / f"{nome}.png", dpi=200, bbox_inches="tight")
        plt.close("all")

    def mestra(self) -> pd.DataFrame:
        return pd.DataFrame(self.linhas)


class Cronometro:
    """Mede e registra o tempo de uma seção."""

    def __init__(self, registro: Registro, nome: str):
        self.reg, self.nome = registro, nome

    def __enter__(self):
        self.t = time.time(); print(f"▶ {self.nome}", flush=True); return self

    def __exit__(self, *a):
        dt = time.time() - self.t; self.reg.tempos[self.nome] = dt
        print(f"✔ {self.nome}: {dt:.1f} s", flush=True)
