# Campanha na faixa dos combustíveis (ressonância no visível)

## Critério de escopo
Geometrias lineares e sem troca de modo na base do ar, com pico de extinção previsto em n = 1,46 abaixo de 750 nm
(previsão a + S·n, conservadora no piloto). Partículas grandes ficam fora: ver `docs/piloto/DECISAO_ESCOPO.md`.
Selecionadas: **35 geometrias** (raios 50–110 nm,
alturas 100–170 nm, S no ar 51–329 nm/RIU).

## Índices
* Grade: 1,36 a 1,46, passo 0,01 (11 níveis, mesma estrutura da base do ar).
* Teste (nunca usados no treino; concentrações de etanol aproximadas, Nita et al., 20 °C): 1.365 ≈ 97%, 1.385 ≈ 74%, 1.405 ≈ 51%, 1.425 ≈ 29%, 1.445 ≈ 7%.

## Partes (cada uma com seus backgrounds; podem rodar em contas diferentes)
| Parte | Completas | Backgrounds | Custo estimado (FC) |
|---|---|---|---|
| 1 | 242 | 11 | 6.3 |
| 2 | 318 | 16 | 8.3 |

Parte 1: geometrias com pico previsto ≤ 700 nm, na grade. Parte 2: índices de teste de todas as geometrias e grade
das geometrias entre 700 e 750 nm. A parte 1 sozinha já é uma base completa.

## Como rodar
```bash
nanossensor simular preparar --tarefas docs/campanha/campanha_tarefas.csv --parte 1 --campanha campanha_p1
nanossensor simular enviar   --campanha campanha_p1 --max-creditos 7
nanossensor simular status   --campanha campanha_p1
nanossensor simular baixar   --campanha campanha_p1
```
Parte 2: o mesmo com `--parte 2 --campanha campanha_p2` (trocando a chave no `.env`, se for outra conta; cada campanha
precisa ser enviada e baixada com a mesma conta).
