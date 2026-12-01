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
Configuração **v2** (convergida no teste `docs/verificacao_v2/`): malha de 2 nm na partícula, 200 nm até a PML. Em cada
parte, domínio, caixas e malha são os da maior partícula (envelope), para que um background por índice sirva a todas.

| Parte | Completas | Backgrounds | Envelope (raio x altura, nm) | Custo estimado (FC) |
|---|---|---|---|---|
| 1 | 132 | 6 | 80 x 170 | 5.1 |
| 2 | 110 | 5 | 80 x 170 | 4.3 |
| 3 | 318 | 16 | 110 x 170 | 17.8 |

* **Parte 1:** geometrias com pico previsto ≤ 700 nm, índices pares (1,36; 1,38; …; 1,46). Já é uma base utilizável.
* **Parte 2:** as mesmas geometrias, índices ímpares (1,37; …; 1,45): primeiro teste de interpolação (índices nunca vistos),
  depois completam a grade de 0,01.
* **Parte 3:** índices de teste (1,365 … 1,445) de todas as geometrias e a grade das geometrias entre 700 e 750 nm.

## Como rodar
```bash
nanossensor simular preparar --tarefas docs/campanha/campanha_tarefas.csv --parte 1 --campanha campanha_p1
nanossensor simular enviar   --campanha campanha_p1 --max-creditos 6
nanossensor simular status   --campanha campanha_p1
nanossensor simular baixar   --campanha campanha_p1
```
Partes 2 e 3: o mesmo com `--parte 2 --campanha campanha_p2` e `--parte 3 --campanha campanha_p3` (trocando a chave no
`.env`, se for outra conta; cada campanha precisa ser enviada e baixada com a mesma conta).
