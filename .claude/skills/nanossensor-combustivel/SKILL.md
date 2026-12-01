---
name: nanossensor-combustivel
description: Aplicação do projeto de nanossensores ao controle de qualidade de combustíveis (misturas gasolina–etanol, diesel–querosene). Use sempre que a tarefa envolver converter índice de refração em concentração de etanol, efeito da temperatura, calibração de Nita et al. (2017), comparação com sensores da literatura, planejamento ou análise da campanha FDTD na faixa 1,36–1,46, ou a hipótese H5.
---

# Aplicação em combustíveis

## Cadeia
(r, h, n, λ) → σ(λ) [Etapa A] · σ(λ) → n̂ [Etapa B] · n̂, T → ĉ_etanol [`combustivel.py`]

## Calibração (dados/calibracao/)
* Nita et al. (2017), Eq. 5: ln n = a + b·φ + c/T + d·φ/T, φ = fração de **gasolina**, T em K, 589,3 nm, 20–40 °C.
  Gasolina+etanol: a = 0,2108; b = 0,0567; c = 28,8530; d = 1,9925. Reproduz 1,4520 (gasolina) e 1,3624 (etanol) a 20 °C.
* Ordens de grandeza: ∂n/∂c ≈ −0,0009 RIU por ponto percentual; ∂n/∂T ≈ −4,6 a −5,2 ×10⁻⁴ K⁻¹; 1 °C ≈ 0,55 pp.
* Mistura linear erra até ~0,002 RIU (≈ 2 pp): usar Eq. 5, Lorentz–Lorenz ou Eykman.
* A gasolina base varia muito (Nita 1,4520; Aristilde 1,3983): num sensor real é preciso uma referência (formulação relativa).

## Regras
1. Nunca aplicar modelos treinados em 1,00–1,10 à faixa dos combustíveis (extrapolação).
2. Erro em concentração: u_c ≈ u_n/|∂n/∂c|, usando RMSE ou percentil 95 do erro em índice, não só o MAE.
3. Sempre reportar o efeito da temperatura junto do erro em concentração.
4. Índice constante em 400–1200 nm é uma **aproximação refratométrica idealizada** (Nita: 589,3 nm); dizer isso nos textos.
5. Comparar com a literatura em pontos percentuais de etanol: Aristilde 2019 ≈ 1,5 pp e 0,5 °C; Rodríguez 2014 0,27 nm/%EtOH.

## Campanhas
* `config/combustivel_piloto.yaml` (`campanha: combustivel_piloto`): 3 geometrias × índices 1,36–1,46 (+1,41 fora da grade, +1,10 como ponte).
* Critério para seguir: sensibilidade comparável à faixa atual, sem troca de modo, resolução estimada < 1,5 pp.

## Sprint 2: piloto (fluxo)
1. `nanossensor planejar-piloto --config config/completo.yaml` → `docs/piloto/` (geometrias, `piloto_tarefas.csv`, `verificacao_tarefas.csv`, `PROTOCOLO_PILOTO.md`).
2. Simular no Tidy3D (mesma configuração da base, 200 frequências, meio não dispersivo).
3. `nanossensor ingerir --verificar --entrada dados/dataset_long_air.csv` (confere a convenção de sinais) e
   `nanossensor ingerir --entrada <saídas> --saida dados/dataset_long_combustivel_piloto.csv`.
4. `nanossensor analisar-piloto --base dados/dataset_long_combustivel_piloto.csv` → `docs/piloto/analise/DECISAO_PILOTO.md`.

## Escopo atual (decisão do autor)
Só partículas com ressonância no visível (≤ 750 nm em toda a faixa dos combustíveis). Não reintroduzir partículas grandes
sem nova decisão; justificativa em `docs/piloto/DECISAO_ESCOPO.md`.

## Sprint 4 (aplicação)
`nanossensor rodar --config config/combustivel_p1_rapido.yaml --rodada p1_rapido` (depois o completo). A seção 8.2 dá o erro
em pontos percentuais de etanol; a tabela `8_2_concentracao_etanol.csv` é o resultado central de H5. A base da faixa do ar
(v1) não deve ser misturada com a dos combustíveis (v2).

## Comandos
* `nanossensor viabilidade --erro 0.0013 --temperatura 20`
* `nanossensor viabilidade --rodada resultados/<rodada>` (grava `tabelas/8_0_viabilidade_combustivel.csv`)

## Hipótese H5
Espectros de nanocilindros simulados em índices de misturas gasolina–etanol permitem estimar a concentração de etanol com erro quantificável e generalizar para índices intermediários não vistos no treino.
