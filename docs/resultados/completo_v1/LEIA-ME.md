# Rodada completa v1 (novembro de 2026)

Modo completo: 10 divisões por geometria, 500 árvores, MLP com 500 iterações, processo gaussiano (GP).
Base real: 891 simulações de modelagem (81 geometrias), 12 de teste externo, 5 excluídas. Todas as 19 seções concluídas.

Destaques:
* **Etapa A:** MLP é o melhor modelo direto em todos os sinais (R² 0,9992–0,9996 nos quatro principais; ΔR 0,992). Com 20 geometrias, a MLP já passa de 0,99.
* **Etapa B:** o **GP** é o melhor inverso. Geometria nova: 0,00012 (5 sinais). Geometria + índice novos, só com sinais mensuráveis: extinção+ΔT 0,00017; absorção+ΔT normalizado 0,00020; absorção+ΔT 0,00028 (SVR: 0,0016–0,0017).
* **Sinais mensuráveis:** absorção e/ou transmissão bastam para estimar o índice. A normalização elimina a sensibilidade à potência da fonte, mas aumenta a sensibilidade a ruído e linha de base (robustez testada com SVR).
* **Etapa C:** synth→real ≈ 0,005 com absorção+ΔT, extinção+ΔT e 5 sinais (SVR); as versões normalizadas transferem mal (0,013–0,023).
* **Teste externo:** modelo direto (MLP) com R² 0,98–0,99 nas geometrias incompletas; inverso degrada nas alturas fora da faixa.
* Hipóteses H1–H4 sustentadas (`tabelas/7_3_hipoteses.csv`).

Pendências: a 4.9 desta rodada não inclui o GP (o `--refazer` da 4.9 não foi executado); a robustez do GP a ruído ainda não foi testada.
`tabelas/8_0_viabilidade_combustivel.csv`: erros convertidos em pontos percentuais de etanol (Nita et al., 20 °C) — indicação de ordem de grandeza, pois a faixa é n_top 1,00–1,10.
