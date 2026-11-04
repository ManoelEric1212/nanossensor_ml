"""Testes das regras que nunca devem ser quebradas (ver CLAUDE.md)."""
import numpy as np


def test_conjuntos(ctx):
    conj = ctx.geo["conjunto"].value_counts().to_dict()
    assert conj["modelagem"] == 81 and conj["teste_externo"] == 4 and conj["excluida"] == 2


def test_excluidas_sem_raio_ou_altura(ctx):
    exc = ctx.geo[ctx.geo["conjunto"] == "excluida"]
    assert (exc["radius_nm"].isna() | exc["height_nm"].isna()).all()


def test_divisoes_sem_vazamento(ctx):
    for s, tr, te, gtr, gte in ctx.DIVISOES:
        assert not set(gtr) & set(gte)
        assert not set(ctx.sims.geometry_id[tr]) & set(ctx.sims.geometry_id[te])
        assert ctx.MOD[tr].all() and ctx.MOD[te].all()


def test_teste_externo_fora_do_treino(ctx):
    ext = set(np.where(ctx.EXT)[0])
    for s, tr, te, *_ in ctx.DIVISOES:
        assert not ext & set(tr) and not ext & set(te)


def test_representacoes_sem_geometria_nem_brutos(ctx):
    for nome, df in ctx.REPS.items():
        if nome in ("so_geometria", "so_background_curvas"):
            continue
        cols = " ".join(map(str, df.columns))
        assert "radius" not in cols and "height" not in cols and "raw_" not in cols, nome


def test_pico_parabolico_mais_linear(ctx):
    import pandas as pd
    lin = pd.read_csv(ctx.reg.dir_tab / "2_3_linearidade_pico_ext.csv")
    assert lin["R2_parabolica"].median() >= lin["R2_discreta"].median()
