"""Executa algumas seções na base sintética para garantir que o fluxo roda de ponta a ponta."""
from nanossensor.pipeline import executar


def test_secoes_principais(cfg_teste):
    ctx = executar(cfg_teste, secoes=["3.2", "4.3", "4.7", "4.9", "6"], rodada="pytest_exec")
    M = ctx.reg.mestra()
    assert set(["3.2", "4.3", "4.7", "4.9", "6"]) <= set(M["secao"])
    assert M[M["secao"] == "4.3"]["MAE"].notna().all()
    assert (ctx.saida / "tabelas" / "7_3_hipoteses.csv").exists()


def test_retomada(cfg_teste):
    ctx = executar(cfg_teste, secoes=["3.2"], rodada="pytest_exec")  # já concluída: deve só carregar
    assert len(ctx.reg.da_secao("3.2")) > 0
