"""Testes da calibração de combustíveis contra os valores publicados por Nita et al. (2017)."""
import numpy as np
import pytest
from nanossensor.combustivel import (CalibracaoNita, mistura, fracao_por_regra, incerteza_concentracao_pp,
                                     pp_por_grau, tabela_viabilidade)


@pytest.fixture
def cal():
    return CalibracaoNita.do_csv("gasolina+etanol")


def test_reproduz_tabela1(cal):
    assert abs(cal.indice(0.0, 20) - 1.4520) < 5e-4      # gasolina pura
    assert abs(cal.indice(1.0, 20) - 1.3624) < 2e-4      # etanol puro


def test_inversao(cal):
    c = np.linspace(0, 1, 11)
    assert np.allclose(cal.concentracao(cal.indice(c, 30), 30), c, atol=1e-10)


def test_derivadas(cal):
    assert -0.0011 < cal.dn_dc(0.27, 20) * 0.01 < -0.0007          # ≈ −0,0009 RIU por ponto percentual
    assert -6e-4 < cal.dn_dT(0.0, 20) < -4e-4 and -6e-4 < cal.dn_dT(1.0, 20) < -4e-4
    assert 0.4 < pp_por_grau(cal, 0.27, 20) < 0.7                  # 1 °C ≈ 0,5 pp


def test_regras_de_mistura():
    for regra in ["linear", "newton", "lorentz_lorenz", "eykman"]:
        assert abs(mistura(1.4520, 1.3624, 1.0, regra) - 1.4520) < 1e-9
        assert abs(mistura(1.4520, 1.3624, 0.0, regra) - 1.3624) < 1e-9
        n = mistura(1.4520, 1.3624, 0.7, regra)
        assert abs(fracao_por_regra(n, 1.4520, 1.3624, regra) - 0.7) < 1e-8


def test_viabilidade(cal):
    assert 1.3 < incerteza_concentracao_pp(0.0013, cal, 0.27, 20) < 1.6
    tab = tabela_viabilidade({"x": 0.0013}, cal)
    assert {"erro_concentracao_pp", "equivale_a_graus_C"} <= set(tab.columns)
