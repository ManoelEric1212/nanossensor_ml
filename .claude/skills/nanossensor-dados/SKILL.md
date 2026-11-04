---
name: nanossensor-dados
description: Regras e procedimentos para carregar, validar e representar a base FDTD do projeto de nanossensores plasmônicos (dataset_long_air.csv). Use sempre que a tarefa envolver ler a base, classificar geometrias (modelagem, teste externo, excluídas), montar o cubo espectral, construir representações (espectros, características v1/v2, picos), localizar o pico de ressonância ou criar divisões de treino e teste, mesmo que o pedido não cite esses nomes.
---

# Dados do projeto de nanossensores

## Carregamento
1. Ler `dataset_long_air.csv`; arredondar `n_top` a 4 casas; `lambda_nm` como float.
2. Construir `geometry_id` com NaN escrito como texto `"nan"` (não usar `astype(str)` direto em colunas com NaN).
3. Tabela `sims` (uma linha por `sim_id`) com `geometry_id`, raio, altura, `n_top`, nº de λ. Conferir que nenhuma simulação se perde em merges (`assert len(sims) == df["sim_id"].nunique()`).

## Classificação das geometrias
- `excluida`: raio **ou** altura ausente.
- `modelagem`: simulada em todos os 11 níveis de `n_top`.
- `teste_externo`: demais (menos de 11 níveis). Nunca usar em treino.
Valores esperados na base atual: 81 / 4 / 3 geometrias; 891 / 12 / 5 simulações.

## Verificações obrigatórias
- 50 λ por simulação; sem NaN nos 5 sinais; sem duplicatas (sim_id, λ).
- `|ext − (scat + abs)| < 1e-6` µm² nos dados FDTD.

## Cubo espectral
`Y[simulação, sinal, λ]` com os 5 sinais na ordem: ext, scat, abs, dT, dR. Base longa para o modelo direto: linha = `sim * 50 + j`.

## Representações do inverso (nunca incluir raio, altura nem `raw_*`)
- `esp_5` (250 colunas), `esp_3` (ext, scat, abs), `esp_ext`, `esp_ext_dT`, `esp_ext_scat`.
- `carac_v1` (discreta, por sinal): máx, λ do máx, mín, λ do mín, média, desvio, área (trapézio), FWHM pelo nível médio entre mín e máx.
- `carac_v2` (contínua): pico escolhido por proeminência (≥ 5% da excursão), posição e amplitude por **parábola em frequência**, FWHM com cruzamentos interpolados, centroide, vale (mesmo método em −y), média, desvio, área.
- `picos_v1`, `picos_v2`: só as posições de pico/vale.
- Controle: `so_geometria` = (raio, altura).

## Pico sub-grade (parábola em frequência)
Com f = 1/λ (grade uniforme), i = índice do máximo e vizinhos i±1: ajustar parábola em (f, y), vértice f0 = −b/(2a), limitado a [f(i−1), f(i+1)]; λ0 = 1/f0. Se a ≥ 0 ou i na borda, usar o ponto discreto.

## Divisões
GroupShuffleSplit por `geometry_id`, 20% das geometrias em teste, semente 42, só no conjunto de modelagem. Gravar em arquivo e reutilizar; se a lista de geometrias mudar, falhar com mensagem clara.
