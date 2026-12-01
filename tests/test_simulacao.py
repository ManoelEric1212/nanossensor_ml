"""Montagem e validação local das simulações (sem nuvem), manifesto, chave e extração de fluxos."""
import os
import numpy as np
import pandas as pd
import pytest

td = pytest.importorskip("tidy3d")
from nanossensor import simulacao as sm


def test_montar_e_validar():
    s = sm.montar_simulacao(100, 140, 1.42, 60); s.validate_pre_upload()
    assert len(s.structures) == 2 and {m.name for m in s.monitors} == set(sm.MONITORES_FLUXO.values())
    b = sm.montar_simulacao(None, None, 1.42, 60, completa=False)
    assert len(b.structures) == 1 and np.isclose(b.medium.permittivity, 1.42 ** 2)


def test_preparar_pareia_backgrounds(tmp_path):
    t = pd.DataFrame([
        {"tarefa": "P001", "tipo": "completa", "family": "cylinder", "radius_nm": 80, "height_nm": 120, "n_top": 1.40, "n_freqs": 40},
        {"tarefa": "P002", "tipo": "completa", "family": "cylinder", "radius_nm": 100, "height_nm": 120, "n_top": 1.40, "n_freqs": 40},
        {"tarefa": "P003", "tipo": "background", "family": "cylinder", "radius_nm": np.nan, "height_nm": np.nan, "n_top": 1.40, "n_freqs": 40},
    ])
    t.to_csv(tmp_path / "t.csv", index=False)
    m = sm.preparar(tmp_path / "t.csv", "teste", raiz=tmp_path)
    assert set(m.loc[m.tipo == "completa", "tarefa_background"]) == {"P003"}
    assert (tmp_path / "simulacoes" / "teste" / "manifesto.csv").exists()
    assert (tmp_path / "simulacoes" / "teste" / "sims" / "P001.json").exists()


def test_chave_do_env(tmp_path, monkeypatch):
    monkeypatch.delenv("SIMCLOUD_APIKEY", raising=False)
    (tmp_path / ".env").write_text("SIMCLOUD_APIKEY=abc123\n", encoding="utf-8")
    assert sm.carregar_chave(tmp_path) and os.environ["SIMCLOUD_APIKEY"] == "abc123"


class _Fluxo:
    def __init__(self, f, v):
        import xarray as xr
        self.flux = xr.DataArray(v, coords={"f": f}, dims=["f"])


def test_extrair_fluxos():
    f = np.linspace(299792458e6 / 1.2, 299792458e6 / 0.4, 5)  # 1200 → 400 nm
    dados = {mon: _Fluxo(f, np.arange(5.0) + k) for k, mon in enumerate(sm.MONITORES_FLUXO.values())}
    df = sm.extrair_fluxos(dados)
    assert np.isclose(df["lambda_nm"].min(), 400) and np.isclose(df["lambda_nm"].max(), 1200)
    assert df["lambda_nm"].is_monotonic_increasing and list(df.columns[1:]) == list(sm.MONITORES_FLUXO)
