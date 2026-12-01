"""Representações do modelo inverso e localização do pico de ressonância.

Representações (nunca incluem raio, altura nem fluxos brutos):
* espectros: ``esp_5``, ``esp_3``, ``esp_ext``, ``esp_ext_dT``, ``esp_ext_scat``;
* características discretas ``carac_v1`` e contínuas ``carac_v2``;
* só posições de pico/vale ``picos_v1`` e ``picos_v2``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import find_peaks
from scipy.optimize import curve_fit

SINAIS = ["sigma_ext_um2", "sigma_scat_um2", "sigma_abs_um2", "delta_tran_um2", "delta_refl_um2"]
CURTO = {"sigma_ext_um2": "ext", "sigma_scat_um2": "scat", "sigma_abs_um2": "abs",
         "delta_tran_um2": "dT", "delta_refl_um2": "dR"}
NOME_PT = {"sigma_ext_um2": "Extinção", "sigma_scat_um2": "Espalhamento", "sigma_abs_um2": "Absorção",
           "delta_tran_um2": "Transmissão dif.", "delta_refl_um2": "Reflexão dif."}
COMBOS = {"esp_5": SINAIS, "esp_3": SINAIS[:3], "esp_ext": SINAIS[:1],
          "esp_ext_dT": ["sigma_ext_um2", "delta_tran_um2"], "esp_ext_scat": ["sigma_ext_um2", "sigma_scat_um2"],
          # sinais mais fáceis de medir (sugestão do coorientador): transmissão e absorção/extinção
          "esp_dT": ["delta_tran_um2"], "esp_abs": ["sigma_abs_um2"], "esp_abs_dT": ["sigma_abs_um2", "delta_tran_um2"],
          # extinção + absorção: os dois sinais mais convergidos na configuração v2
          "esp_ext_abs": ["sigma_ext_um2", "sigma_abs_um2"]}

# Representações "mensuráveis" e suas versões normalizadas (cada curva dividida pelo seu máximo absoluto).
# A versão normalizada guarda só forma e posição das bandas: imita uma medida em que a amplitude absoluta
# (densidade de partículas, potência da fonte) não é conhecida.
SINAIS_MENSURAVEIS = ["esp_dT", "esp_abs", "esp_abs_dT", "esp_ext", "esp_ext_dT", "esp_ext_abs"]


def normalizar_por_curva(C: np.ndarray) -> np.ndarray:
    """Divide cada curva (simulação × sinal) pelo seu máximo absoluto."""
    escala = np.nanmax(np.abs(C), axis=2, keepdims=True)
    return C / np.where(escala > 0, escala, 1.0)
_trap = np.trapezoid if hasattr(np, "trapezoid") else np.trapz


class Picos:
    """Funções de localização do pico sobre uma grade espectral fixa ``lam`` (crescente)."""

    def __init__(self, lam: np.ndarray):
        self.lam = np.asarray(lam, float)
        self.freq = 1.0 / self.lam      # grade uniforme em frequência

    def escolher(self, y, sinal=+1) -> int:
        """Índice do máximo local mais proeminente de sinal*y (proeminência ≥ 5% da excursão)."""
        z = sinal * y; amp = np.nanmax(z) - np.nanmin(z)
        pk, pr = find_peaks(z, prominence=0.05 * amp if amp > 0 else None)
        return int(np.nanargmax(z)) if len(pk) == 0 else int(pk[np.argmax(pr["prominences"])])

    def parabola(self, y, i, sinal=+1):
        """Vértice da parábola pelos 3 pontos em torno de i, no eixo de frequência."""
        lam = self.lam
        if i <= 0 or i >= len(y) - 1:
            return lam[i], y[i]
        f, z = self.freq[i-1:i+2], sinal * y[i-1:i+2]
        a, b, c = np.polyfit(f, z, 2)
        if a >= 0:
            return lam[i], y[i]
        f0 = np.clip(-b / (2 * a), f.min(), f.max())
        return 1.0 / f0, sinal * np.polyval([a, b, c], f0)

    def lorentziana(self, y, i, sinal=+1, meia=4):
        """Ajuste de lorentziana + constante numa janela de 2*meia+1 pontos (em frequência)."""
        lor = lambda f, A, f0, g, B: A / (1 + ((f - f0) / g) ** 2) + B
        lo, hi = max(0, i - meia), min(len(y), i + meia + 1)
        f, z = self.freq[lo:hi], sinal * y[lo:hi]
        try:
            p, _ = curve_fit(lor, f, z, p0=[np.ptp(z), self.freq[i], np.ptp(f) / 3, z.min()], maxfev=4000)
            return (1.0 / p[1], sinal * (p[0] + p[3])) if f.min() <= p[1] <= f.max() else self.parabola(y, i, sinal)
        except Exception:
            return self.parabola(y, i, sinal)

    def fwhm_interp(self, y, i):
        """FWHM com cruzamentos interpolados linearmente, a partir do pico i."""
        lam = self.lam
        nivel = np.nanmin(y) + 0.5 * (y[i] - np.nanmin(y)); L = R = i
        while L > 0 and y[L - 1] >= nivel: L -= 1
        while R < len(y) - 1 and y[R + 1] >= nivel: R += 1
        xl = lam[L] if L == 0 else np.interp(nivel, [y[L - 1], y[L]], [lam[L - 1], lam[L]])
        xr = lam[R] if R == len(y) - 1 else np.interp(nivel, [y[R + 1], y[R]], [lam[R + 1], lam[R]])
        return xr - xl, nivel, L, R

    def centroide(self, y, i):
        _, nivel, L, R = self.fwhm_interp(y, i); w = np.clip(y[L:R + 1] - nivel, 0, None)
        return float(np.sum(self.lam[L:R + 1] * w) / w.sum()) if w.sum() > 0 else self.lam[i]

    def fwhm_v1(self, y):
        half = np.nanmin(y) + 0.5 * (np.nanmax(y) - np.nanmin(y)); idx = np.where(y >= half)[0]
        return self.lam[idx[-1]] - self.lam[idx[0]] if len(idx) else np.nan


def carac_v1(pk: Picos, y, p: str) -> dict:
    """Características discretas (nos pontos da grade)."""
    lam = pk.lam; i, j = int(np.nanargmax(y)), int(np.nanargmin(y))
    return {f"{p}_max": y[i], f"{p}_lam_max": lam[i], f"{p}_min": y[j], f"{p}_lam_min": lam[j],
            f"{p}_media": np.nanmean(y), f"{p}_desvio": np.nanstd(y), f"{p}_area": _trap(y, lam),
            f"{p}_fwhm": pk.fwhm_v1(y)}


def carac_v2(pk: Picos, y, p: str) -> dict:
    """Características contínuas (pico e vale sub-grade, FWHM interpolado, centroide)."""
    i = pk.escolher(y, +1); lp, ap = pk.parabola(y, i, +1)
    j = pk.escolher(y, -1); lv, av = pk.parabola(y, j, -1)
    return {f"{p}_pico_lam": lp, f"{p}_pico_amp": ap, f"{p}_fwhm": pk.fwhm_interp(y, i)[0],
            f"{p}_centroide": pk.centroide(y, i), f"{p}_vale_lam": lv, f"{p}_vale_amp": av,
            f"{p}_media": np.nanmean(y), f"{p}_desvio": np.nanstd(y), f"{p}_area": _trap(y, pk.lam)}


def construir_representacoes(C: np.ndarray, lam: np.ndarray) -> dict[str, pd.DataFrame]:
    """C: cubo [simulação, 5 sinais, λ]. Devolve um dicionário nome -> DataFrame (mesma ordem de linhas)."""
    pk = Picos(lam); n = C.shape[0]; reps = {}
    for nome, sl in COMBOS.items():
        k = [SINAIS.index(s) for s in sl]
        reps[nome] = pd.DataFrame(C[:, k, :].reshape(n, -1),
                                  columns=[f"{CURTO[s]}_{l:.1f}" for s in sl for l in lam])
    Cn = normalizar_por_curva(C)
    for nome in SINAIS_MENSURAVEIS:
        k = [SINAIS.index(s) for s in COMBOS[nome]]
        reps[f"{nome}_norm"] = pd.DataFrame(Cn[:, k, :].reshape(n, -1),
                                            columns=[f"{CURTO[s]}_norm_{l:.1f}" for s in COMBOS[nome] for l in lam])
    v1, v2 = [], []
    for i in range(n):
        a, b = {}, {}
        for k, s in enumerate(SINAIS):
            a.update(carac_v1(pk, C[i, k], CURTO[s])); b.update(carac_v2(pk, C[i, k], CURTO[s]))
        v1.append(a); v2.append(b)
    reps["carac_v1"], reps["carac_v2"] = pd.DataFrame(v1), pd.DataFrame(v2)
    reps["picos_v1"] = reps["carac_v1"][[c for c in reps["carac_v1"] if "_lam_" in c]]
    reps["picos_v2"] = reps["carac_v2"][[c for c in reps["carac_v2"] if c.endswith(("_pico_lam", "_vale_lam"))]]
    return reps
