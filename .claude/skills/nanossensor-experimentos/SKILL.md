---
name: nanossensor-experimentos
description: Como implementar, rodar e validar experimentos das Etapas A (modelo direto), B (modelo inverso) e C (curvas sintéticas) do projeto de nanossensores plasmônicos. Use sempre que a tarefa envolver treinar ou comparar modelos, criar um novo protocolo ou teste (por exemplo, sinais mensuráveis, espectros normalizados, nova faixa de índice), validação aninhada, controles negativos, robustez ou leave-one-n_top-out.
---

# Experimentos

## Protocolos do inverso
| Protocolo | Treino | Teste |
|---|---|---|
| geometria_nova | geometrias de treino, todos os níveis | geometrias de teste, todos os níveis |
| loo_nivel | todos os níveis exceto k (81 geometrias) | nível k |
| combinado | geometrias de treino com n ≠ k | geometrias de teste com n = k |
| controles | só (r, h); n_top embaralhado no treino | geometrias de teste |

Métricas: MAE, RMSE, R², viés; no LOO também `MAE_internos` (níveis 1,01–1,09) e a fração `|n̂ − n| > 0,005`.

## Modelos (hiperparâmetros fixos de referência)
- Direto: ET/RF (folha ≥ 2), HistGradientBoosting por sinal (300 iter., taxa 0,05), Ridge (α=1, X e y padronizados), SVR RBF (C=100, ε=1e-3, treino subamostrado), MLP (128, 64), α=1e-4, early stopping, y padronizado.
- Inverso: pipeline imputação (mediana) + padronização + modelo; SVR RBF C=10, ε=1e-3, gamma="scale"; MLP (64, 32), α=1e-3; GP = Constante×RBF(ℓ=√d)+Ruído branco, normalize_y.
- Validação aninhada: GroupKFold(3) por geometria, só no treino. Grade SVR: C ∈ {10, 100, 1000, 10000}, ε ∈ {1e-5, 1e-4, 1e-3}.

## Etapa C
Sintéticas de teste: modelo direto treinado no treino. Sintéticas de treino: validação cruzada interna GroupKFold(3). Protocolos: real→real, synth→real, real→synth, synth→synth. Poucas geometrias: direto treinado com N_g geometrias, sintéticas para todo o treino, comparar só FDTD × só sintéticas × ambos.

## Robustez (perturbar só o teste; recalcular representações)
Ruído y(1+ηξ); amplitude y(1±η); linha de base y ± η·ptp(y); eixo y(λ±δ) por interpolação.

## Como adicionar um experimento novo
1. Criar função em `etapa_*.py` com docstring: pergunta científica, protocolo, saída.
2. Reutilizar as divisões fixas e as funções de representação; nunca reimplementar.
3. Registrar cada resultado com (etapa, seção, protocolo, representação, modelo, divisão, métricas, extras).
4. Expor a seção na configuração (`executar: {secao: true}`) e na linha de comando.
5. Escrever teste com a base sintética.
6. Rodar no modo rápido e comparar com os resultados de referência do CLAUDE.md quando aplicável.

## Sinais mensuráveis (seção 4.11, implementada)
Representações `esp_dT`, `esp_abs`, `esp_abs_dT`, `esp_ext`, `esp_ext_dT` e versões `_norm` (cada curva dividida pelo seu máximo absoluto, por sinal). Roda geometria_nova, loo_nivel, combinado (SVR; GP no modo completo) e robustez para `esp_dT`, `esp_ext_dT` e suas versões normalizadas.

## Campanhas com outra faixa de índices
Nada no código pode assumir n_top em 1,00–1,10: use `ctx.NIVEIS`, `ctx.niveis_interp()` e limites derivados da base.
