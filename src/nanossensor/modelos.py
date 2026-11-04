"""Fábricas dos modelos diretos (saída: 5 sinais) e inversos (saída: n_top) e grades da validação aninhada."""
from __future__ import annotations

import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.compose import TransformedTargetRegressor
from sklearn.multioutput import MultiOutputRegressor
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, RBF, WhiteKernel

MODELOS_DIRETOS = ["ET", "RF", "GB", "Ridge", "SVR", "MLP"]

GRADES_ANINHADA = {
    "SVR":   {"m__C": [10, 100, 1000, 10000], "m__epsilon": [1e-5, 1e-4, 1e-3]},
    "ET":    {"m__min_samples_leaf": [1, 2, 5], "m__max_features": [1.0, 0.5, "sqrt"]},
    "RF":    {"m__min_samples_leaf": [1, 2, 5], "m__max_features": [1.0, 0.5, "sqrt"]},
    "GB":    {"m__learning_rate": [0.03, 0.1], "m__max_leaf_nodes": [15, 31]},
    "Ridge": {"m__alpha": [1e-4, 1e-3, 1e-2, 1e-1, 1, 10]},
    "MLP":   {"m__alpha": [1e-4, 1e-3, 1e-2], "m__hidden_layer_sizes": [(64,), (64, 32)]},
}


def modelo_direto(nome: str, p: dict, n_jobs: int = -1):
    """Modelo do problema direto (r, h, n_top, λ) -> 5 sinais."""
    s = p["SEMENTE"]
    if nome == "ET":
        return ExtraTreesRegressor(n_estimators=p["ARVORES"], min_samples_leaf=2, n_jobs=n_jobs, random_state=s)
    if nome == "RF":
        return RandomForestRegressor(n_estimators=p["ARVORES"], min_samples_leaf=2, n_jobs=n_jobs, random_state=s)
    if nome == "GB":
        return MultiOutputRegressor(HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=s))
    if nome == "Ridge":
        return TransformedTargetRegressor(Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=1.0))]),
                                          transformer=StandardScaler())
    if nome == "SVR":
        return TransformedTargetRegressor(
            MultiOutputRegressor(Pipeline([("sc", StandardScaler()),
                                           ("m", SVR(kernel="rbf", C=100, epsilon=0.001, gamma="scale"))])),
            transformer=StandardScaler())
    if nome == "MLP":
        return TransformedTargetRegressor(
            Pipeline([("sc", StandardScaler()),
                      ("m", MLPRegressor(hidden_layer_sizes=(128, 64), alpha=1e-4, max_iter=p["MLP_ITER"],
                                         early_stopping=True, n_iter_no_change=20, random_state=s))]),
            transformer=StandardScaler())
    raise ValueError(f"Modelo direto desconhecido: {nome}")


def modelos_inversos(p: dict) -> list[str]:
    return ["ET", "RF", "GB", "Ridge", "SVR", "MLP"] + (["GP"] if p["USAR_GP"] else [])


def modelo_inverso(nome: str, p: dict, n_atributos: int = 1, n_jobs: int = -1):
    """Modelo do problema inverso (representação da curva) -> n_top. Sempre com imputação e padronização."""
    s = p["SEMENTE"]
    if nome == "ET":    m = ExtraTreesRegressor(n_estimators=p["ARVORES"], n_jobs=n_jobs, random_state=s)
    elif nome == "RF":  m = RandomForestRegressor(n_estimators=p["ARVORES"], n_jobs=n_jobs, random_state=s)
    elif nome == "GB":  m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=s)
    elif nome == "Ridge": m = Ridge(alpha=1.0)
    elif nome == "SVR": m = SVR(kernel="rbf", C=10.0, epsilon=0.001, gamma="scale")
    elif nome == "MLP": m = MLPRegressor(hidden_layer_sizes=(64, 32), alpha=1e-3, max_iter=p["MLP_ITER"] * 4,
                                         early_stopping=True, n_iter_no_change=30, random_state=s)
    elif nome == "GP":
        k = ConstantKernel(1.0) * RBF(length_scale=np.sqrt(n_atributos), length_scale_bounds=(1e-2, 1e4)) \
            + WhiteKernel(1e-4, (1e-8, 1e-1))
        m = GaussianProcessRegressor(kernel=k, normalize_y=True, n_restarts_optimizer=1, random_state=s)
    else:
        raise ValueError(f"Modelo inverso desconhecido: {nome}")
    return Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("m", m)])
