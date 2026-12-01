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


def test_manifesto_relido_aceita_texto(tmp_path):
    """Regressão: colunas de texto vazias eram lidas como float e o 'baixar' falhava ao gravar o caminho do .hdf5."""
    t = pd.DataFrame([
        {"tarefa": "P001", "tipo": "completa", "family": "cylinder", "radius_nm": 80, "height_nm": 120, "n_top": 1.10, "n_freqs": 30},
        {"tarefa": "P002", "tipo": "background", "family": "cylinder", "radius_nm": np.nan, "height_nm": np.nan, "n_top": 1.10, "n_freqs": 30},
    ])
    t.to_csv(tmp_path / "t.csv", index=False)
    sm.preparar(tmp_path / "t.csv", "c", raiz=tmp_path)
    c = sm.Campanha("c", tmp_path); m = c.ler()
    m.at[0, "arquivo_resultado"] = "hdf5/P001.hdf5"; m.at[0, "task_id"] = "fdve-123"; m.at[0, "custo_estimado"] = 0.02
    c.gravar(m); m2 = c.ler()
    assert m2.at[0, "arquivo_resultado"] == "hdf5/P001.hdf5" and m2.at[1, "arquivo_resultado"] == ""
    assert m2["fator_run_time"].eq(20).all()


def test_fator_run_time():
    a = sm.montar_simulacao(80, 120, 1.4, 30); b = sm.montar_simulacao(80, 120, 1.4, 30, fator_run_time=40)
    assert np.isclose(b.run_time, 2 * a.run_time)


def test_preparar_recusa_tarefa_enviada_com_outra_geometria(tmp_path):
    def tarefas(r):
        return pd.DataFrame([
            {"tarefa": "P001", "tipo": "completa", "family": "cylinder", "radius_nm": r, "height_nm": 120, "n_top": 1.40, "n_freqs": 30},
            {"tarefa": "P002", "tipo": "background", "family": "cylinder", "radius_nm": np.nan, "height_nm": np.nan, "n_top": 1.40, "n_freqs": 30}])
    tarefas(80).to_csv(tmp_path / "a.csv", index=False)
    sm.preparar(tmp_path / "a.csv", "c", raiz=tmp_path)
    c = sm.Campanha("c", tmp_path); m = c.ler(); m.loc[:, "task_id"] = ["fdve-1", "fdve-2"]; m.loc[:, "status"] = "iniciada"; c.gravar(m)
    sm.preparar(tmp_path / "a.csv", "c", raiz=tmp_path)            # mesma condição: aceita e preserva os IDs
    assert sm.Campanha("c", tmp_path).ler()["task_id"].tolist() == ["fdve-1", "fdve-2"]
    tarefas(100).to_csv(tmp_path / "b.csv", index=False)
    with pytest.raises(ValueError, match="outra condição"):
        sm.preparar(tmp_path / "b.csv", "c", raiz=tmp_path)


class _JobFalso:
    """Simula web.Job sem nuvem: registra uploads e inícios num dicionário compartilhado."""
    registro = {"enviados": [], "iniciados": [], "falhar_em": None}

    def __init__(self, simulation=None, task_name="", folder_name="", verbose=False):
        if _JobFalso.registro["falhar_em"] == task_name:
            raise KeyboardInterrupt("interrompido")
        self.task_name = task_name; self.task_id = f"fdve-{task_name}"; _JobFalso.registro["enviados"].append(task_name)

    def estimate_cost(self, verbose=False):
        return 0.025

    def to_file(self, path):
        open(path, "w").write(self.task_name)

    @classmethod
    def from_file(cls, path):
        j = cls.__new__(cls); j.task_name = open(path).read(); return j

    def start(self):
        _JobFalso.registro["iniciados"].append(self.task_name)


def test_enviar_retoma_apos_interrupcao(tmp_path, monkeypatch):
    import types
    t = pd.DataFrame([{"tarefa": f"P{k}", "tipo": "completa", "family": "cylinder", "radius_nm": 80, "height_nm": 120,
                       "n_top": 1.40, "n_freqs": 30} for k in range(1, 4)]
                     + [{"tarefa": "P9", "tipo": "background", "family": "cylinder", "radius_nm": np.nan, "height_nm": np.nan,
                         "n_top": 1.40, "n_freqs": 30}])
    t.to_csv(tmp_path / "t.csv", index=False)
    sm.preparar(tmp_path / "t.csv", "c", raiz=tmp_path)
    monkeypatch.setattr(sm, "_web", lambda raiz: types.SimpleNamespace(Job=_JobFalso))
    _JobFalso.registro.update(enviados=[], iniciados=[], falhar_em="c_P3")
    with pytest.raises(KeyboardInterrupt):
        sm.enviar("c", raiz=tmp_path, confirmar=False)
    m = sm.Campanha("c", tmp_path).ler()
    assert (m["status"] == "enviada").sum() == 2 and (m["status"] == "preparada").sum() == 2   # IDs das 2 primeiras preservados
    _JobFalso.registro["falhar_em"] = None
    sm.enviar("c", raiz=tmp_path, confirmar=False)
    m = sm.Campanha("c", tmp_path).ler()
    assert (m["status"] == "iniciada").all()
    assert sorted(_JobFalso.registro["enviados"]) == ["c_P1", "c_P2", "c_P3", "c_P9"]   # nada reenviado
    assert len(_JobFalso.registro["iniciados"]) == 4


def test_v2_caixas_longe_da_pml_e_grade_do_background():
    s = sm.montar_simulacao_v2(110, 160, 1.45, 30, dl_particula_nm=3)
    s.validate_pre_upload()
    zmin, zmax = s.bounds[0][2], s.bounds[1][2]; xmax = s.bounds[1][0]
    scat = next(m for m in s.monitors if m.name == "scat_box")
    topo = scat.center[2] + scat.size[2] / 2; base = scat.center[2] - scat.size[2] / 2
    assert zmax - topo >= 0.199 and base - zmin >= 0.199 and xmax - scat.size[0] / 2 >= 0.199   # margem de 200 nm
    refl = next(m for m in s.monitors if m.name == "refl_flux")
    assert np.isclose(refl.size[0], scat.size[0])                                              # ΔR com área fixa
    b = sm.montar_simulacao_v2(None, None, 1.45, 30, completa=False, dl_particula_nm=3, geometria_de=(110, 160))
    assert np.allclose(b.grid.boundaries.x, s.grid.boundaries.x) and np.allclose(b.grid.boundaries.z, s.grid.boundaries.z)


def test_preparar_v2_pareia_por_geometria(tmp_path):
    from nanossensor.piloto import planejar_convergencia_v2
    t = planejar_convergencia_v2(tmp_path / "d", n_freqs=20)
    m = sm.preparar(tmp_path / "d" / "convergencia_v2_tarefas.csv", "cv", raiz=tmp_path)
    comp = m[m.tipo == "completa"].set_index("tarefa"); bg = m[m.tipo == "background"].set_index("tarefa")
    for tar, r in comp.iterrows():
        b = bg.loc[r.tarefa_background]
        assert (b.radius_nm, b.height_nm, b.dl_particula_nm, b.margem_pml_nm, b.n_top) == (r.radius_nm, r.height_nm, r.dl_particula_nm, r.margem_pml_nm, r.n_top)
