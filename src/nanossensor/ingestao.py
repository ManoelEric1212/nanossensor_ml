"""Ingestão de novas simulações no formato da base longa (dataset_long_*.csv).

Aceita CSVs com os fluxos brutos (completa e background) ou já com os cinco sinais. Os sinais são calculados como
na base atual (relatório técnico, Eq. 3):
    σ_scat = Φscat_full − Φscat_bg      σ_abs = −(Φabs_full − Φabs_bg)      σ_ext = σ_scat + σ_abs
    ΔR = Φrefl_full − Φrefl_bg          ΔT = −(Φtran_full − Φtran_bg)
Use ``verificar`` na base atual para confirmar que a convenção reproduz os sinais armazenados.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from .representacoes import SINAIS

FLUXOS = {"scat": ("sigma_scat_um2", +1), "abs": ("sigma_abs_um2", -1), "refl": ("delta_refl_um2", +1), "tran": ("delta_tran_um2", -1)}
OBRIGATORIAS = ["radius_nm", "height_nm", "n_top", "lambda_nm"]


def sinais_de_fluxos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for k, (col, sinal) in FLUXOS.items():
        df[col] = sinal * (df[f"raw_{k}_full"] - df[f"raw_{k}_bg"])
    df["sigma_ext_um2"] = df["sigma_scat_um2"] + df["sigma_abs_um2"]
    return df


def verificar(df: pd.DataFrame) -> pd.DataFrame:
    """Compara os sinais armazenados com os recalculados a partir dos fluxos brutos."""
    falt = [f"raw_{k}_{t}" for k in FLUXOS for t in ("full", "bg") if f"raw_{k}_{t}" not in df]
    if falt:
        raise ValueError(f"Fluxos brutos ausentes: {falt}")
    rec = sinais_de_fluxos(df)
    linhas = []
    for s in SINAIS:
        dif = (rec[s] - df[s]).abs()
        linhas.append({"sinal": s, "max_dif_abs": float(dif.max()), "max_sinal_abs": float(df[s].abs().max()),
                       "dif_relativa": float(dif.max() / max(df[s].abs().max(), 1e-30))})
    return pd.DataFrame(linhas)


def ingerir(entradas: list[Path], family="cylinder", env_label="combustivel") -> pd.DataFrame:
    """Lê um ou mais CSVs (ou pastas com CSVs) e devolve a base longa com os cinco sinais."""
    arquivos = []
    for e in map(Path, entradas):
        arquivos += sorted(e.glob("*.csv")) if e.is_dir() else [e]
    if not arquivos:
        raise FileNotFoundError("Nenhum CSV encontrado nas entradas.")
    partes = []
    for arq in arquivos:
        d = pd.read_csv(arq)
        falt = [c for c in OBRIGATORIAS if c not in d]
        if falt:
            raise ValueError(f"{arq.name}: colunas obrigatórias ausentes {falt}")
        if not all(s in d for s in SINAIS):
            d = sinais_de_fluxos(d)
        d["family"] = d.get("family", family); d["env_label"] = d.get("env_label", env_label)
        if "sim_id" not in d:
            chave = d[["radius_nm", "height_nm", "n_top"]].astype(str).agg("|".join, axis=1) + "|" + arq.name
            d["sim_id"] = chave.map(lambda s: hashlib.md5(s.encode()).hexdigest()[:12])
        partes.append(d)
    df = pd.concat(partes, ignore_index=True)
    df["n_top"] = df["n_top"].astype(float).round(4)
    dup = df.duplicated(["sim_id", "lambda_nm"]).sum()
    if dup:
        raise ValueError(f"{dup} linhas duplicadas (sim_id, λ).")
    nl = df.groupby("sim_id")["lambda_nm"].nunique()
    if nl.nunique() > 1:
        raise ValueError(f"Simulações com números diferentes de λ: {nl.value_counts().to_dict()}")
    return df
