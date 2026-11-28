"""Aplicação em combustíveis: relação entre índice de refração, concentração de etanol e temperatura.

É a terceira relação da cadeia do projeto:

    (r, h, n, λ) -> σ(λ)          modelo direto (Etapa A)
    σ(λ)         -> n̂             modelo inverso (Etapa B)
    n̂, T         -> ĉ_etanol      calibração físico-química (este módulo)

Calibração principal: Eq. 5 de Nita et al. (2017), ajustada a medidas de gasolina reformada + etanol
a 589,3 nm e 20–40 °C:

    ln n = a + b·φ + c/T + d·φ/T,     φ = fração volumétrica de GASOLINA (c_etanol = 1 − φ), T em K.

Cuidados (ver dados/calibracao/LEIA-ME.md): a calibração vale para aquela gasolina e para 589,3 nm;
gasolinas diferentes têm índice base diferente, e as simulações cobrem 400–1200 nm.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

DIR_CALIBRACAO = Path(__file__).resolve().parents[2] / "dados" / "calibracao"


def kelvin(T_C):
    return np.asarray(T_C, float) + 273.15


@dataclass
class CalibracaoNita:
    """Eq. 5 de Nita et al. (2017). Concentrações como fração volumétrica de etanol (0 a 1)."""
    a: float = 0.2108
    b: float = 0.0567
    c: float = 28.8530
    d: float = 1.9925
    T_min_K: float = 293.15
    T_max_K: float = 313.15
    lambda_nm: float = 589.3
    sistema: str = "gasolina+etanol"

    @classmethod
    def do_csv(cls, sistema: str = "gasolina+etanol", arquivo: Path | None = None) -> "CalibracaoNita":
        tab = pd.read_csv(arquivo or DIR_CALIBRACAO / "nita2017_eq5_parametros.csv")
        r = tab[tab["sistema"] == sistema]
        if r.empty:
            raise ValueError(f"Sistema '{sistema}' não encontrado. Disponíveis: {list(tab['sistema'])}")
        r = r.iloc[0]
        return cls(a=r.a, b=r.b, c=r.c, d=r.d, T_min_K=r.T_min_K, T_max_K=r.T_max_K, lambda_nm=r.lambda_nm, sistema=sistema)

    def _avisar_T(self, T_C):
        T = kelvin(T_C)
        if np.any(T < self.T_min_K - 0.01) or np.any(T > self.T_max_K + 0.01):
            warnings.warn(f"Temperatura fora da faixa ajustada ({self.T_min_K - 273.15:.0f}–{self.T_max_K - 273.15:.0f} °C): extrapolação.")

    def indice(self, c_etanol, T_C=20.0):
        """Índice da mistura para fração volumétrica de etanol c (0–1) e temperatura em °C."""
        self._avisar_T(T_C); phi = 1 - np.asarray(c_etanol, float); T = kelvin(T_C)
        return np.exp(self.a + self.b * phi + self.c / T + self.d * phi / T)

    def concentracao(self, n, T_C=20.0):
        """Inversão analítica da Eq. 5: fração volumétrica de etanol a partir do índice."""
        self._avisar_T(T_C); T = kelvin(T_C)
        phi = (np.log(np.asarray(n, float)) - self.a - self.c / T) / (self.b + self.d / T)
        return 1 - phi

    def dn_dc(self, c_etanol, T_C=20.0):
        """∂n/∂c (por unidade de fração; multiplique por 0,01 para 'por ponto percentual')."""
        T = kelvin(T_C); return -self.indice(c_etanol, T_C) * (self.b + self.d / T)

    def dn_dT(self, c_etanol, T_C=20.0):
        """∂n/∂T em K⁻¹."""
        phi = 1 - np.asarray(c_etanol, float); T = kelvin(T_C)
        return -self.indice(c_etanol, T_C) * (self.c + self.d * phi) / T ** 2


# ------------------------------------------------------------------ regras de mistura (componentes puros)
def mistura(n1, n2, phi1, regra: str = "lorentz_lorenz"):
    """Índice da mistura pela regra escolhida. phi1 = fração volumétrica do componente 1."""
    phi1 = np.asarray(phi1, float); phi2 = 1 - phi1
    if regra in ("linear", "gladstone_dale"):
        return phi1 * n1 + phi2 * n2
    if regra == "newton":
        return np.sqrt(phi1 * n1 ** 2 + phi2 * n2 ** 2)
    if regra == "lorentz_lorenz":
        f = lambda n: (n ** 2 - 1) / (n ** 2 + 2)
        F = phi1 * f(n1) + phi2 * f(n2); return np.sqrt((1 + 2 * F) / (1 - F))
    if regra == "eykman":
        g = lambda n: (n ** 2 - 1) / (n + 0.4)
        G = phi1 * g(n1) + phi2 * g(n2); return (G + np.sqrt(G ** 2 + 4 * (1 + 0.4 * G))) / 2
    raise ValueError(f"Regra desconhecida: {regra}")


def fracao_por_regra(n, n1, n2, regra: str = "lorentz_lorenz") -> float:
    """Inverte a regra de mistura numericamente: fração do componente 1 que produz o índice n."""
    lo, hi = sorted([n1, n2])
    if not (lo - 1e-9 <= n <= hi + 1e-9):
        raise ValueError(f"n = {n} fora do intervalo dos componentes [{lo}, {hi}]")
    return brentq(lambda p: float(mistura(n1, n2, p, regra)) - n, 0.0, 1.0)


# ------------------------------------------------------------------ incerteza e viabilidade
def incerteza_concentracao_pp(u_n, cal: CalibracaoNita, c_etanol=0.27, T_C=20.0):
    """u_c ≈ u_n / |∂n/∂c|, em pontos percentuais de etanol."""
    return np.asarray(u_n, float) / np.abs(cal.dn_dc(c_etanol, T_C)) * 100


def pp_por_grau(cal: CalibracaoNita, c_etanol=0.27, T_C=20.0):
    """Erro em concentração (pontos percentuais) causado por 1 °C de temperatura não compensada."""
    return np.abs(cal.dn_dT(c_etanol, T_C)) / np.abs(cal.dn_dc(c_etanol, T_C)) * 100


def tabela_viabilidade(erros_riu: dict[str, float], cal: CalibracaoNita | None = None,
                       concentracoes=(0.0, 0.25, 0.5, 0.75, 1.0), T_C=20.0) -> pd.DataFrame:
    """Converte erros do modelo inverso (RIU) em erro de concentração (pp) e em graus Celsius equivalentes."""
    cal = cal or CalibracaoNita.do_csv()
    linhas = []
    for nome, u in erros_riu.items():
        for c in concentracoes:
            linhas.append({"metrica": nome, "erro_RIU": u, "etanol_pct": 100 * c,
                           "indice_referencia": float(cal.indice(c, T_C)),
                           "erro_concentracao_pp": float(incerteza_concentracao_pp(u, cal, c, T_C)),
                           "equivale_a_graus_C": float(u / np.abs(cal.dn_dT(c, T_C))),
                           "pp_por_grau_C": float(pp_por_grau(cal, c, T_C))})
    return pd.DataFrame(linhas)


def erros_da_rodada(pasta: Path) -> dict[str, float]:
    """Extrai da tabela-mestra de uma rodada os melhores erros do inverso (MAE e RMSE) por protocolo."""
    M = pd.read_csv(Path(pasta) / "tabelas" / "7_1_tabela_mestra.csv", dtype={"secao": str})
    B = M[(M["etapa"] == "B") & M["protocolo"].isin(["geometria_nova", "loo_nivel", "combinado", "geometria_nova_aninhada"])
          & ~M["representacao"].isin(["so_geometria", "so_background_curvas"])]
    out = {}
    for prot, d in B.groupby("protocolo"):
        g = d.groupby(["secao", "representacao", "modelo"])[["MAE", "RMSE"]].mean()
        melhor = g["MAE"].idxmin()
        rot = f"{prot} | {melhor[1]} | {melhor[2]}"
        out[f"{rot} | MAE"] = float(g.loc[melhor, "MAE"]); out[f"{rot} | RMSE"] = float(g.loc[melhor, "RMSE"])
    return out
