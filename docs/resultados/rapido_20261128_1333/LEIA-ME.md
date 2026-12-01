# Rodada rápida de 28/11/2026 — seção 4.11 (sinais mensuráveis)

Base real (891 simulações de modelagem, 12 de teste externo), modo rápido (2 divisões), só a seção 4.11.

Principais resultados (MAE em n_top, SVR):

| Entrada | Geometria nova | Índice novo | Geometria + índice novos |
|---|---|---|---|
| absorção + ΔT, normalizado | 0,00136 | 0,00078 | **0,00142** |
| extinção + ΔT | 0,00145 | 0,00101 | 0,00155 |
| extinção + ΔT, normalizado | 0,00158 | 0,00072 | 0,00168 |
| só ΔT | 0,00190 | 0,00162 | 0,00210 |
| só ΔT, normalizado | 0,00260 | 0,00107 | 0,00277 |

* Todas as combinações ficam bem abaixo do passo de 0,01 entre níveis, inclusive só com ΔT.
* A normalização elimina o efeito da escala de amplitude (MAE constante de 0 a 10%), mas aumenta a sensibilidade a ruído e a linha de base.
* `tabelas/8_0_viabilidade_combustivel.csv`: conversão dos erros em pontos percentuais de etanol (calibração de Nita et al., 20 °C). Atenção: estes erros são da faixa n_top 1,00–1,10.
