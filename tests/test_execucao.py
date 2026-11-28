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


def test_relatorio_markdown(cfg_teste):
    """A consolidação (seção 7) deve gerar um resumo em texto da rodada, com as hipóteses e a comparação."""
    ctx = executar(cfg_teste, secoes=["3.2", "4.3", "4.7", "4.9", "6"], rodada="pytest_exec")
    caminho = ctx.saida / "relatorio_rodada.md"
    assert caminho.exists()
    texto = caminho.read_text(encoding="utf-8")
    assert "Vereditos das hipóteses" in texto
    assert "H1" in texto and "H2" in texto
    assert ctx.modelo_direto_adotado in texto
    assert "Base de dados usada nesta rodada" in texto
    assert "Comparação com a execução de referência" in texto
    # seções não pedidas (Etapa C) não devem aparecer como blocos vazios
    assert "## Etapa C" not in texto
    # figuras das seções executadas devem estar embutidas, com caminho relativo a figuras/
    for nome in ["1_3_cobertura", "3_2_heatmap_regressores", "4_3_heatmap_mae", "4_7_loo", "6_teste_externo_curvas"]:
        assert f"](figuras/{nome}.png)" in texto, f"figura {nome} não referenciada no relatório"
    # 3.4 não foi pedida nesta rodada: sua figura não deve ser referenciada
    assert "3_4_curvas_reconstruidas" not in texto
