"""Gerador de base sintética com a mesma estrutura de dataset_long_air.csv (para testes; não tem valor físico)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd


def gerar_base(caminho: Path, raios=range(50, 151, 10), alturas=range(100, 170, 10), semente=0, niveis=None) -> Path:
    rng = np.random.default_rng(semente); c = 299792458
    lam = np.sort(c / np.linspace(c / 1200e-9, c / 400e-9, 50) * 1e9)
    niveis = np.round(np.arange(1.0, 1.101, 0.01), 2) if niveis is None else np.round(np.asarray(niveis, float), 4)
    geoms = [(r, h) for h in alturas for r in raios] + [(r, 170) for r in (50, 60, 70, 80)]
    n0 = float(niveis[0])
    incompletas = [((90, 170), list(niveis[:max(1, len(niveis) - 2)])), ((120, 83), [n0]), ((121, 84), [n0]), ((120, 40), [n0])]
    lor = lambda x, x0, w: 1 / (1 + ((x - x0) / (w / 2)) ** 2)
    linhas = []

    def add(r, h, n, sem_raio=False, sem_altura=False):
        l0 = 480 + 1.9 * r + 0.6 * (170 - h); S = 0.55 * l0 - 140; lr = l0 + S * (n - 1); w = 90 + 0.9 * r
        A = (r / 100) ** 2 * (h / 100) * 0.08 * (1 + 0.8 * (n - 1))
        ext = A * lor(lam, lr, w) + 0.3 * A * lor(lam, lr * 0.82, 60) + 0.02 * A
        scat = 0.6 * A * lor(lam, lr * 1.03, w * 1.1); ab = ext - scat
        dT = 0.45 * ext; dR = -0.1 * A * lor(lam, lr * 0.95, w) + 0.01 * A * (n - 1)
        R = ((1.45 - n) / (1.45 + n)) ** 2
        sid = hashlib.md5(f"{r}{h}{n}{sem_raio}{sem_altura}".encode()).hexdigest()[:12]
        d = pd.DataFrame({"lambda_nm": lam, "sigma_scat_um2": scat, "sigma_abs_um2": ab, "sigma_ext_um2": scat + ab,
                          "delta_refl_um2": dR, "delta_tran_um2": dT})
        for k in ["scat", "abs", "refl", "tran"]:
            d[f"raw_{k}_full"] = R + rng.random(50) * 0.01; d[f"raw_{k}_bg"] = R
        d["sim_id"] = sid; d["family"] = "cylinder"; d["env_label"] = "air"; d["n_top"] = n
        d["radius_nm"] = np.nan if sem_raio else float(r); d["height_nm"] = np.nan if sem_altura else float(h)
        linhas.append(d)

    for r, h in geoms:
        for n in niveis: add(r, h, n)
    for (r, h), lv in incompletas:
        for n in lv: add(r, h, n)
    for n in (n0, float(niveis[len(niveis) // 2])): add(100, 130, n, sem_raio=True)
    add(60, 120, n0, sem_altura=True)
    caminho = Path(caminho); caminho.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(linhas, ignore_index=True).to_csv(caminho, index=False)
    return caminho
