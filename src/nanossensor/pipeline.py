"""Orquestra a execução das seções, com retomada: seções já concluídas na mesma rodada são carregadas, não recalculadas."""
from __future__ import annotations

from . import etapa_a, etapa_b, etapa_c, teste_externo, aplicacao
from .config import SECOES, DESCRICAO_SECOES
from .consolidacao import consolidar
from .contexto import Contexto

FUNCOES = {
    "3.2": etapa_a.secao_3_2, "3.4": etapa_a.secao_3_4, "3.5": etapa_a.secao_3_5, "3.6": etapa_a.secao_3_6, "3.7": etapa_a.secao_3_7,
    "4.3": etapa_b.secao_4_3, "4.4": etapa_b.secao_4_4, "4.5": etapa_b.secao_4_5, "4.6": etapa_b.secao_4_6, "4.7": etapa_b.secao_4_7,
    "4.8": etapa_b.secao_4_8, "4.9": etapa_b.secao_4_9, "4.10": etapa_b.secao_4_10, "4.11": etapa_b.secao_4_11, "4.12": etapa_b.secao_4_12,
    "5.2": etapa_c.secao_5_2, "5.3": etapa_c.secao_5_3, "5.4": etapa_c.secao_5_4, "5.5": etapa_c.secao_5_5, "5.6": etapa_c.secao_5_6, "5.7": etapa_c.secao_5_7,
    "6": teste_externo.secao_6, "8.2": aplicacao.secao_8_2,
}
assert set(FUNCOES) == set(SECOES)


def executar(cfg: dict, secoes: list[str] | None = None, rodada: str | None = None, refazer: bool = False) -> Contexto:
    """Prepara o contexto e executa as seções pedidas, na ordem oficial."""
    ctx = Contexto(cfg, nome_rodada=rodada)
    pedidas = [s for s in SECOES if s in (secoes or cfg["executar"])]
    # carrega resultados já existentes da rodada (para a consolidação e para seções que dependem deles)
    for s in SECOES:
        if ctx.reg.secao_concluida(s) and (refazer is False or s not in pedidas):
            ctx.reg.carregar_secao(s)
    for s in pedidas:
        if ctx.reg.secao_concluida(s) and not refazer:
            print(f"↷ {s} já concluída nesta rodada (use --refazer para recalcular)")
            continue
        print(f"\n=== {s}: {DESCRICAO_SECOES[s]} ===", flush=True)
        FUNCOES[s](ctx)
    print("\n=== 7: consolidação ===")
    consolidar(ctx)
    return ctx
