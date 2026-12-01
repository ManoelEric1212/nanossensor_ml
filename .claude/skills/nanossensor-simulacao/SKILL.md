---
name: nanossensor-simulacao
description: Como montar, enviar, acompanhar e baixar simulações FDTD no Tidy3D pelo projeto nanossensor (comando `nanossensor simular`, módulo simulacao.py). Use sempre que a tarefa envolver criar novas simulações, campanhas (piloto, verificação, combustíveis), custo em FlexCredits, chave da API, manifesto de campanha, download de resultados .hdf5 ou conversão de fluxos em base longa.
---

# Simulações Tidy3D

## Regras
1. **A chave da API nunca entra no código, em notebooks, no git ou no chat.** Ela vem de `SIMCLOUD_APIKEY` (variável de ambiente ou `.env` na raiz, ignorado pelo git) ou de `tidy3d configure`.
2. A configuração física é a de `ESPEC_BASE` (igual à do notebook `Mestrado_Varredura`, que gerou a base). Mudanças nela tornam as novas simulações incomparáveis com a base: só altere com decisão explícita do autor e registre no `docs/SIMULACAO.md`.
3. Toda campanha começa por `preparar` (valida localmente, sem custo). `enviar` sempre mostra o custo estimado e pede confirmação; use `--max-creditos`.
4. O background depende só de (n_top, n_freqs, malha, domínio): uma tarefa de background por combinação, compartilhada pelas geometrias.
5. Sinais = diferença de fluxos completa − background (σ_abs e ΔT com sinal invertido), como em `ingestao.py`.

## Fluxo
`nanossensor simular verificar-acesso | preparar --tarefas <csv> --campanha <nome> | enviar | iniciar | status | baixar | reenviar`

* Manifesto: `simulacoes/<campanha>/manifesto.csv` (versionado). Estados: preparada → enviada → iniciada → (queued/running/success/error) → baixada → processada.
* `baixar` gera `simulacoes/<campanha>/csv/*.csv` (fluxos por simulação) e `dados/dataset_long_<campanha>.csv`.
* Custo: simulação padrão ≈ 5 milhões de células; malha 2,5 nm ou domínio ×1,5 aumentam muito (combinadas, ~8×).
