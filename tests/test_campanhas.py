"""Sinais mensuráveis e campanha com outra faixa de índices (ex.: combustíveis)."""
import numpy as np
from nanossensor.sintetica import gerar_base
from nanossensor.config import carregar_config
from nanossensor.pipeline import executar


def test_sinais_mensuraveis_normalizados(ctx):
    for nome in ["esp_dT", "esp_abs", "esp_abs_dT", "esp_dT_norm", "esp_ext_dT_norm"]:
        assert nome in ctx.REPS
    X = ctx.REPS["esp_ext_dT_norm"].to_numpy(); nl = len(ctx.LAM)
    for bloco in (X[:, :nl], X[:, nl:]):
        assert np.allclose(np.abs(bloco).max(axis=1), 1.0)


def test_campanha_combustivel(tmp_path):
    niveis = np.round(np.arange(1.36, 1.461, 0.02), 2)
    base = gerar_base(tmp_path / "dados" / "dataset_long_combustivel.csv", raios=range(50, 151, 20),
                      alturas=range(100, 170, 20), niveis=niveis)
    (tmp_path / "config").mkdir()
    yml = tmp_path / "config" / "c.yaml"
    yml.write_text(f"""modo: rapido
campanha: combustivel_teste
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(tmp_path / 'resultados').as_posix()}"
parametros: {{ARVORES: 10, MLP_ITER: 20, N_PERMUTACOES: 1}}
""", encoding="utf-8")
    cfg = carregar_config(yml, raiz=tmp_path)
    ctx = executar(cfg, secoes=["3.7", "4.8", "4.11"], rodada="t")
    assert np.allclose(ctx.NIVEIS, niveis)
    assert set(ctx.niveis_interp()) <= set(niveis.tolist())
    M = ctx.reg.mestra()
    assert {"3.7", "4.8", "4.11"} <= set(M["secao"])
    assert M[M["secao"] == "4.11"]["MAE"].notna().all()


def test_robustez_gp(tmp_path):
    base = gerar_base(tmp_path / "dados" / "base.csv", raios=range(50, 151, 25), alturas=range(100, 170, 30))
    (tmp_path / "config").mkdir(); yml = tmp_path / "config" / "g.yaml"
    yml.write_text(f"""modo: rapido
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(tmp_path / 'resultados').as_posix()}"
parametros: {{USAR_GP: true, ROB_SPLITS: 1, ROB_REPETICOES: 1, REPS_ROB_GP: [esp_ext_dT, esp_abs_dT_norm]}}
""", encoding="utf-8")
    ctx = executar(carregar_config(yml, raiz=tmp_path), secoes=["4.12"], rodada="g")
    d = ctx.reg.da_secao("4.12")
    assert set(d["modelo"]) == {"SVR", "GP"}
    assert d[d["modelo"] == "GP"]["cobertura_2sigma"].between(0, 1).all()


def test_aplicacao_concentracao(tmp_path):
    niveis = [1.36, 1.38, 1.40, 1.42, 1.44, 1.46]
    base = gerar_base(tmp_path / "dados" / "c.csv", raios=range(50, 121, 10), alturas=range(110, 171, 20), niveis=niveis)
    (tmp_path / "config").mkdir(); yml = tmp_path / "config" / "c.yaml"
    yml.write_text(f"""modo: rapido
campanha: combustivel_teste
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(tmp_path / 'resultados').as_posix()}"
parametros: {{ARVORES: 10, MLP_ITER: 20, REPS_APLICACAO: [esp_ext_abs, esp_ext_abs_norm]}}
""", encoding="utf-8")
    ctx = executar(carregar_config(yml, raiz=tmp_path), secoes=["8.2"], rodada="a")
    app = ctx.reg.da_secao("8.2"); app = app[app["etapa"] == "APP"]
    assert set(app["protocolo"]) == {"concentracao_geometria_nova", "concentracao_loo_nivel", "concentracao_combinado"}
    assert (app["indices_fora_da_faixa"] > 0).all()            # 1,46 fica fora da calibração de Nita
    assert (app["MAE_pp_com_5C"] >= 0).all() and app["MAE"].notna().all()
    assert (ctx.saida / "tabelas" / "8_2_concentracao_etanol.csv").exists()


def test_aplicacao_nao_roda_na_faixa_do_ar(ctx):
    from nanossensor.aplicacao import secao_8_2
    secao_8_2(ctx)
    assert len(ctx.reg.da_secao("8.2")) == 0


def test_geometrias_intermediarias_sem_grade_original():
    from nanossensor.etapa_c import geometrias_intermediarias
    tr = np.array([(r, h) for r in (50, 60, 70) for h in (120, 130, 140)], float)
    s = geometrias_intermediarias(tr)
    assert len(s) > 0
    assert not any((r % 10 == 0) and (h % 10 == 0) for r, h in s)          # nunca na grade original (onde ficam os testes)
    assert s[:, 0].min() >= 50 and s[:, 0].max() <= 70 and s[:, 1].max() <= 140   # só interpolação


def test_secao_5_6(tmp_path):
    base = gerar_base(tmp_path / "dados" / "c.csv", raios=range(50, 101, 10), alturas=range(110, 171, 20), niveis=[1.36, 1.40, 1.44])
    (tmp_path / "config").mkdir(); yml = tmp_path / "config" / "c.yaml"
    yml.write_text(f"""modo: rapido
campanha: t
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(tmp_path / 'resultados').as_posix()}"
parametros: {{ARVORES: 10, MLP_ITER: 20, REPS_AUMENTO_GEO: [esp_ext_abs], AUMENTO_GEO_COMBINADO: true}}
""", encoding="utf-8")
    ctx = executar(carregar_config(yml, raiz=tmp_path), secoes=["5.6"], rodada="a")
    d = ctx.reg.da_secao("5.6")
    assert {"geometria_nova_sem_aumento", "geometria_nova_com_aumento", "combinado_sem_aumento", "combinado_com_aumento"} <= set(d["protocolo"])
    assert (d.loc[d.protocolo.str.endswith("com_aumento"), "n_geometrias_sinteticas"] > 0).all()
    assert d.loc[d.protocolo.str.startswith("geometria_nova"), "MAE_pp"].notna().all()
    # 1,36 está abaixo do etanol puro de Nita (1,3624): sem conversão em concentração quando é o nível retirado
    assert d.loc[np.isclose(d["nivel_retirado"], 1.36), "MAE_pp"].isna().all()


def test_secao_5_7_mapa(tmp_path):
    base = gerar_base(tmp_path / "dados" / "c.csv", raios=range(50, 81, 10), alturas=range(120, 161, 20), niveis=[1.38, 1.40, 1.42])
    (tmp_path / "config").mkdir(); yml = tmp_path / "config" / "c.yaml"
    yml.write_text(f"""modo: rapido
campanha: t
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(tmp_path / 'resultados').as_posix()}"
parametros: {{ARVORES: 10, MLP_ITER: 20, REPS_MAPA: [esp_ext_abs]}}
""", encoding="utf-8")
    ctx = executar(carregar_config(yml, raiz=tmp_path), secoes=["5.7"], rodada="m")
    d = ctx.reg.da_secao("5.7")
    n_geo = ctx.sims[ctx.MOD]["geometry_id"].nunique()
    assert len(d) == 2 * n_geo and d["MAE_pp"].notna().all() and (d["vizinhos_treino"] >= 0).all()
    assert (ctx.saida / "figuras" / "5_7_mapa_por_geometria.png").exists()
