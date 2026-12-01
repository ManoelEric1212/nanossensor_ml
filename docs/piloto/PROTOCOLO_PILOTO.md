# Protocolo do piloto: aplicação em combustíveis

## Objetivo
Verificar se o nanocilindro de ouro sobre sílica continua sensível na faixa de índices dos combustíveis (1,36–1,46)
antes de investir numa campanha completa. Decisão por critérios objetivos (ver `analisar-piloto`).

## Geometrias escolhidas (da base atual, faixa do ar)
| Papel | Raio (nm) | Altura (nm) | S extinção (nm/RIU) | R² | FWHM (nm) |
|---|---|---|---|---|---|
| maior_sensibilidade | 140 | 130 | 410 | 0.9943 | 484 |
| sensibilidade_mediana | 60 | 170 | 285 | 0.9998 | 290 |
| banda_estreita | 50 | 170 | 252 | 0.9999 | 255 |

## Índices
* Grade: 1.36, 1.38, 1.40, 1.42, 1.44, 1.45, 1.46.
  Equivalência aproximada em etanol (Nita et al., 20 °C, 589,3 nm): 1.36 → 100%, 1.38 → 80%, 1.40 → 57%, 1.42 → 35%, 1.44 → 13%, 1.45 → 2%. Valores acima de 1,452 estão fora da faixa de Nita (diesel, querosene).
* Fora da grade (teste de interpolação): 1.41.
* Ponte com a base atual: 1.10 (deve reproduzir a simulação existente da mesma geometria).

## Configuração FDTD
* **Idêntica à base atual** (Tidy3D, Lorentz–Drude para o ouro, SiO₂ Palik, domínio, PML, fonte TFSF, monitores),
  exceto: **200 frequências** uniformes entre 400 e 1200 nm (a base atual tem 50), para eliminar o pico em degraus.
* Meio superior homogêneo, **não dispersivo**, com o índice da tarefa (aproximação refratométrica idealizada).
* Um background por índice (compartilhado entre geometrias).

## Como rodar
```bash
nanossensor simular preparar --tarefas docs/piloto/piloto_tarefas.csv --campanha piloto
nanossensor simular enviar   --campanha piloto          # mostra o custo e pede confirmação
nanossensor simular status   --campanha piloto
nanossensor simular baixar   --campanha piloto          # gera dados/dataset_long_piloto.csv
nanossensor analisar-piloto  --base dados/dataset_long_piloto.csv
```
Veja `docs/SIMULACAO.md` para a configuração da chave da API.

## Saídas esperadas (para `nanossensor ingerir`)
Um CSV por simulação completa (ou um único CSV), com uma linha por comprimento de onda e as colunas:
`family, radius_nm, height_nm, n_top, lambda_nm, raw_scat_full, raw_scat_bg, raw_abs_full, raw_abs_bg,
raw_refl_full, raw_refl_bg, raw_tran_full, raw_tran_bg` — ou já os cinco sinais
(`sigma_ext_um2, sigma_scat_um2, sigma_abs_um2, delta_tran_um2, delta_refl_um2`), no mesmo formato de `dataset_long_air.csv`.

## Arquivos
* `piloto_tarefas.csv`: simulações do piloto.
* `verificacao_tarefas.csv`: convergência em n = 1,00 e 1,45 — configuração padrão, malha fina (2,5 nm) e domínio maior (×1,5), um fator de cada vez.
* `candidatos.csv`: métricas de todas as geometrias completas (para escolher outras, se preferir).
