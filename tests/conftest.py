import pytest
from pathlib import Path
from nanossensor.sintetica import gerar_base
from nanossensor.config import carregar_config


@pytest.fixture(scope="session")
def cfg_teste(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("proj")
    base = gerar_base(raiz / "dados" / "dataset_long_air.csv")
    (raiz / "config").mkdir()
    yml = raiz / "config" / "t.yaml"
    yml.write_text(f"""modo: rapido
dados: {{fonte: local, arquivo: "{base.as_posix()}"}}
saida: "{(raiz / 'resultados').as_posix()}"
parametros: {{ARVORES: 10, MLP_ITER: 20, SVR_MAX_LINHAS_DIRETO: 800, N_PERMUTACOES: 1, CURVA_APRENDIZADO: [10], NIVEIS_INTERP: [1.05], C_POUCAS_GEOMETRIAS: [10]}}
""", encoding="utf-8")
    return carregar_config(yml, raiz=raiz)


@pytest.fixture(scope="session")
def ctx(cfg_teste):
    from nanossensor.contexto import Contexto
    return Contexto(cfg_teste, nome_rodada="pytest")
