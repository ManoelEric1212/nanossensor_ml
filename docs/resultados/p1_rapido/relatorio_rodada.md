# Relatório da rodada `p1_rapido`

*Gerado automaticamente em 01/12/2026 10:07 — modo **rapido**, 2 divisões por geometria, tempo total 2.4 min.*

## Sobre este relatório

Este arquivo é gerado automaticamente ao final da rodada (seção 7 — consolidação). Ele resume por escrito o que as tabelas e figuras desta pasta mostram, na mesma lógica do relatório técnico do projeto (`Relatorio_Tec.pdf`): para cada seção executada, **o que foi feito**, **por que importa** para as hipóteses do trabalho e **o que o resultado mostra**, com a figura principal da seção embutida no texto. As tabelas completas (CSV/LaTeX) estão em `tabelas/` e todas as figuras em `figuras/`; aqui só entram números-resumo.

## O experimento em uma página

O projeto simula, por FDTD (Tidy3D), um nanocilindro de ouro sobre sílica em um meio superior homogêneo de índice de refração `n_top`, e treina modelos de aprendizado de máquina em três etapas:

- **Etapa A — modelo direto:** `(r, h, n_top, λ) → 5 sinais ópticos`. Pergunta: o modelo substitui o FDTD em geometrias novas? (H1)
- **Etapa B — modelo inverso:** `resposta óptica → n_top`, sem raio nem altura. Faz o papel do sensor. (H2, H3, H4)
- **Etapa C — curvas sintéticas:** curvas geradas pelo modelo direto, usadas para treinar/testar o inverso, para saber se simulações baratas podem complementar o FDTD.

Controles negativos (só geometria; alvo embaralhado) verificam que o desempenho do inverso vem da física da curva, e não de um atalho da base (H4). A seleção de geometrias por Pareto fica fora do escopo desta rodada.

## Base de dados usada nesta rodada

| Conjunto | Geometrias | Simulações |
|---|---|---|
| modelagem | 22 | 132 |
| teste_externo | 0 | 0 |
| excluida | 0 | 0 |

O conjunto **modelagem** treina e valida todas as etapas; **teste_externo** nunca entra em treino; **excluída** não tem raio ou altura registrados.

![Cobertura geométrica: raio × altura, por conjunto.](figuras/1_3_cobertura.png)
*Cobertura geométrica: raio × altura, por conjunto.*

- Raio: 50–80 nm
- Altura: 100–170 nm
- Índice do meio (n_top): 1.36–1.46 (6 níveis)
- Comprimento de onda: 400–1200 nm (200 pontos)

![Curvas de uma geometria de exemplo nos 11 níveis de n_top.](figuras/1_5_curvas_exemplo.png)
*Curvas de uma geometria de exemplo nos 11 níveis de n_top.*

**Integridade:** nenhum problema encontrado (sem NaN nos sinais, sem duplicatas, resíduo máximo σ_ext − (σ_scat + σ_abs) = 1.4e-17 µm²).

A posição do pico de extinção foi localizada de três formas. A posição **discreta** (o ponto simulado de maior valor) tem R² mediano de **0.984** no ajuste λ_res × n_top (referência: 0.750); a posição **parabólica** (refinada entre os pontos da grade) sobe para **0.999** (referência: 0.999). A ressonância é linear com o índice; a baixa linearidade aparente da posição discreta é um artefato da grade espectral, não um efeito físico. Esses números são determinísticos — não dependem do modo rápido/completo.

![Posição discreta × parabólica, linearidade por geometria e onde o pico salta.](figuras/2_3_pico_em_degraus.png)
*Posição discreta × parabólica, linearidade por geometria e onde o pico salta.*

## Etapa A — modelo direto

### Comparação dos regressores do modelo direto (seção 3.2)

**O que foi feito:** cada regressor foi treinado em `(r, h, n_top, λ) → 5 sinais` e avaliado em geometrias fora do treino, em 2 divisões.

**Por que importa:** decide se o aprendizado de máquina substitui o FDTD em geometrias novas (H1).

**O que o resultado mostra:** O modelo adotado nesta rodada é o **MLP**. R² médio por sinal (geometrias fora do treino): Extinção = 0.9983, Espalhamento = 0.9987, Absorção = 0.9978, Transmissão dif. = 0.9982, Reflexão dif. = 0.9959. 4/4 sinais principais passam de R² = 0,99; o melhor modelo alternativo em média é o **ET**.

| sinal | ET | GB | MLP | RF | Ridge | SVR |
|---|---|---|---|---|---|---|
| Extinção | 0.9885 | 0.9814 | 0.9983 | 0.9832 | 0.3467 | 0.8907 |
| Espalhamento | 0.9942 | 0.9912 | 0.9987 | 0.9910 | 0.2877 | 0.9267 |
| Absorção | 0.9837 | 0.9797 | 0.9978 | 0.9760 | 0.5776 | 0.8247 |
| Transmissão dif. | 0.9848 | 0.9708 | 0.9982 | 0.9766 | 0.3098 | 0.8460 |
| Reflexão dif. | 0.9434 | 0.8976 | 0.9959 | 0.9210 | 0.3080 | 0.7697 |

![R² médio por sinal e regressor, em geometrias fora do treino.](figuras/3_2_heatmap_regressores.png)
*R² médio por sinal e regressor, em geometrias fora do treino.*

### Curvas reconstruídas pelo modelo adotado (seção 3.4)

**O que foi feito:** o modelo direto adotado (**MLP**) reconstrói as curvas de três geometrias de teste; compara-se visualmente com o FDTD.

**Por que importa:** números de R² escondem desvios localizados (um pico deslocado, por exemplo) que só aparecem olhando a curva inteira.

**O que o resultado mostra:**

![FDTD (contínua) × modelo direto (tracejada) em geometrias de teste, nos 5 sinais.](figuras/3_4_curvas_reconstruidas.png)
*FDTD (contínua) × modelo direto (tracejada) em geometrias de teste, nos 5 sinais.*

### Consistência física e posição do pico (seção 3.5)

**O que foi feito:** verifica se σ_ext previsto ≈ σ_scat + σ_abs previstos (a relação não é imposta ao modelo) e se o pico de extinção previsto cai perto do pico real.

**Por que importa:** um R² ponto a ponto alto não garante que o pico — a grandeza que o sensor lê — esteja no lugar certo.

**O que o resultado mostra:** resíduo relativo médio de 0.0052 entre σ_ext e σ_scat+σ_abs; erro médio na posição do pico de extinção de 3.9 nm (percentil 95: 11.9 nm).

### Quantas geometrias FDTD são necessárias (seção 3.6)

**O que foi feito:** o modelo direto foi treinado com subconjuntos crescentes de geometrias (10, 17) e avaliado sempre no mesmo teste.

**Por que importa:** mostra o ponto a partir do qual novas simulações FDTD deixam de melhorar o modelo direto.

**O que o resultado mostra:** com 10 geometrias, R² médio (entre modelos e sinais) de 0.9646; com 17, 0.9883.

![R² no teste em função do número de geometrias de treino.](figuras/3_6_curva_aprendizado.png)
*R² no teste em função do número de geometrias de treino.*

### O modelo direto prevê um n_top que não viu (seção 3.7)

**O que foi feito:** o modelo direto foi treinado sem um nível de n_top por vez e usado para gerar as curvas desse nível ausente.

**Por que importa:** essa é a capacidade que sustenta as curvas sintéticas da Etapa C.

**O que o resultado mostra:**
- **ET**: R² médio = 0.9956; erro no pico = 1.7 nm
- **MLP**: R² médio = 0.9964; erro no pico = 1.9 nm

## Etapa B — modelo inverso

### Regime calibrado — geometria nova (seção 4.3)

**O que foi feito:** cada representação da curva (espectros, características, só geometria) foi usada para estimar n_top em geometrias fora do treino, com os 11 níveis presentes no treino.

**Por que importa:** testa se a curva, sem raio nem altura, carrega informação suficiente sobre o índice do meio (H2).

**O que o resultado mostra:** a melhor combinação é **esp_5 + SVR**, com MAE = 0.00431 (o passo entre níveis de n_top é 0,01). O controle só geometria chega a MAE = 0.0300 (equivalente a chutar a média).

| representacao | modelo | MAE |
|---|---|---|
| esp_5 | SVR | 0.00431 |
| esp_3 | SVR | 0.00497 |
| esp_ext_scat | Ridge | 0.00536 |
| esp_ext | SVR | 0.00541 |
| esp_ext_dT | SVR | 0.00608 |
| carac_v1 | Ridge | 0.00818 |
| carac_v2 | Ridge | 0.00917 |
| picos_v2 | ET | 0.02811 |
| picos_v1 | SVR | 0.02878 |
| so_geometria | ET | 0.03000 |

![MAE de n_top por representação e modelo (escala log).](figuras/4_3_heatmap_mae.png)
*MAE de n_top por representação e modelo (escala log).*

### Validação aninhada de hiperparâmetros (seção 4.4)

**O que foi feito:** para as melhores configurações da seção 4.3, os hiperparâmetros foram escolhidos só nas geometrias de treino (GroupKFold de 3 partes) e avaliados uma única vez no teste.

**Por que importa:** evita que o erro reportado fique otimista por ter espiado o teste na escolha do modelo.

**O que o resultado mostra:**
- **esp_3 + SVR**: MAE = 0.00538 (era 0.00497 com hiperparâmetros fixos)
- **esp_5 + Ridge**: MAE = 0.00158 (era 0.00453 com hiperparâmetros fixos)
- **esp_5 + SVR**: MAE = 0.00384 (era 0.00431 com hiperparâmetros fixos)
- **esp_ext_scat + Ridge**: MAE = 0.00482 (era 0.00536 com hiperparâmetros fixos)

### Controle: alvo embaralhado (seção 4.5)

**O que foi feito:** n_top foi embaralhado só no treino, desfazendo a relação física entre curva e índice; o modelo foi reavaliado no mesmo teste.

**Por que importa:** se o modelo continuasse acertando, o desempenho de H2 viria de um atalho espúrio, não da física (H4).

**O que o resultado mostra:** R² máximo observado = 0.290 (critério: < 0,1). Atenção: o controle não falhou como esperado — vale investigar vazamento de informação.

### Índice ausente do treino — leave-one-n_top-out (seção 4.7)

**O que foi feito:** cada nível de n_top foi retirado do treino (nas geometrias de modelagem) e previsto; repete-se para todos os níveis.

**Por que importa:** testa se o modelo interpola entre níveis, não apenas memoriza valores vistos (H3). O leave-one-out não é mais difícil que a geometria nova — aqui a geometria aparece em outros níveis; o caso combinado (seção 4.9) é o mais difícil.

**O que o resultado mostra:** melhor combinação **esp_5 + Ridge**, MAE = 0.00463 (internos, descontando os extremos 1,00/1,10 que exigem extrapolação: 0.00282). Com modelos de árvore, o melhor caso é **esp_ext_dT + ET** (MAE = 0.01437, 67% das previsões mais perto de um nível vizinho do que do verdadeiro) — evidência de que árvores não interpolam em n_top.

![MAE por nível retirado e para onde vão as previsões.](figuras/4_7_loo.png)
*MAE por nível retirado e para onde vão as previsões.*

### Alternativas para o índice novo (seção 4.8)

**O que foi feito:** compara o espectro completo com referências físicas: calibração linear por geometria (pico discreto, parabólico, lorentziano) e uma formulação relativa ao espectro de n_top = 1,00.

**Por que importa:** mostra quanto da posição discreta do pico é um artefato de grade, e não física.

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos |
|---|---|---|---|
| rel_picos | Ridge | 0.00342 | 0.00256 |
| calibracao_linear_parabolica | linear_por_geometria | 0.00534 | 0.00481 |
| calibracao_linear_lorentziana | linear_por_geometria | 0.00590 | 0.00396 |
| esp_5_sem_nivel_1.36 | SVR | 0.00655 | 0.00118 |
| rel_esp | Ridge | 0.00718 | 0.00122 |
| calibracao_linear_discreta | linear_por_geometria | 0.00920 | 0.00865 |
| carac_v2_sem_nivel_1.36 | SVR | 0.00965 | 0.00368 |
| rel_picos | SVR | 0.01288 | 0.00671 |
| rel_esp | SVR | 0.01406 | 0.00894 |
| rel_picos | ET | 0.01667 | 0.01305 |

### Geometria e índice novos — o caso mais difícil (seção 4.9)

**O que foi feito:** para cada divisão e cada nível k, treina sem o nível k e sem as geometrias de teste; testa nas geometrias de teste, no nível k.

**Por que importa:** combina os dois regimes de generalização ao mesmo tempo (H3).

**O que o resultado mostra:**

| representacao | modelo | MAE | MAE_internos | R2 |
|---|---|---|---|---|
| esp_5 | SVR | 0.00910 | 0.00396 | 0.80878 |
| esp_3 | SVR | 0.01101 | 0.00522 | 0.72356 |
| carac_v2 | SVR | 0.01261 | 0.00807 | 0.69920 |
| carac_v1 | SVR | 0.01665 | 0.01201 | 0.55100 |
| carac_v1 | ET | 0.02474 | 0.01582 | 0.22923 |

### Robustez a perturbações (seção 4.10)

**O que foi feito:** o inverso (SVR) foi treinado com curvas limpas; as curvas de teste foram perturbadas (ruído, escala de amplitude, linha de base, deslocamento do eixo) antes de recalcular as representações.

**Por que importa:** simula limitações de um experimento real sem precisar medir nada ainda.

**O que o resultado mostra (na maior intensidade testada de cada perturbação):**

| perturbacao | intensidade | carac_v1 | carac_v2 | esp_5 |
|---|---|---|---|---|
| amplitude | 0.1000 | 0.0335 | 0.0301 | 0.0240 |
| eixo | 5.0000 | 0.0208 | 0.0237 | 0.0211 |
| linha_base | 0.0500 | 0.0403 | 0.0179 | 0.0118 |
| ruido | 0.0500 | 0.0319 | 0.0307 | 0.0067 |

![MAE de n_top por intensidade, para cada tipo de perturbação.](figuras/4_10_robustez.png)
*MAE de n_top por intensidade, para cada tipo de perturbação.*

### Sinais mensuráveis (seção 4.11)

**O que foi feito:** o inverso foi treinado só com transmissão e/ou absorção/extinção, em versão bruta e normalizada (cada curva dividida pelo seu máximo), nos protocolos geometria nova, índice novo e combinado.

**Por que importa:** são os sinais mais fáceis de medir; a versão normalizada imita uma medida sem amplitude absoluta conhecida.

| representacao | modelo | combinado | geometria_nova | loo_nivel |
|---|---|---|---|---|
| esp_abs | SVR | 0.01154 | 0.00497 | 0.00859 |
| esp_abs_dT | SVR | 0.01084 | 0.00466 | 0.00762 |
| esp_abs_dT_norm | SVR | 0.01704 | 0.01044 | 0.00864 |
| esp_abs_norm | SVR | 0.01859 | 0.01022 | 0.01010 |
| esp_dT | SVR | 0.01262 | 0.00730 | 0.00704 |
| esp_dT_norm | SVR | 0.02221 | 0.01413 | 0.00990 |
| esp_ext | SVR | 0.01208 | 0.00541 | 0.00741 |
| esp_ext_abs | SVR | 0.01097 | 0.00468 | 0.00781 |
| esp_ext_abs_norm | SVR | 0.01652 | 0.00918 | 0.00896 |
| esp_ext_dT | SVR | 0.01262 | 0.00608 | 0.00735 |
| esp_ext_dT_norm | SVR | 0.01832 | 0.01092 | 0.00907 |
| esp_ext_norm | SVR | 0.02009 | 0.01120 | 0.01041 |



![MAE por representação e protocolo](figuras/4_11_sinais_mensuraveis.png)
*MAE por representação e protocolo*

## Etapa C — curvas sintéticas

### Fidelidade das curvas sintéticas (seção 5.2)

**O que foi feito:** o modelo direto adotado gera curvas para as geometrias de teste de cada divisão; compara-se com o FDTD.

**Por que importa:** as curvas sintéticas só são úteis se reproduzirem a física das curvas FDTD.

**O que o resultado mostra:**
- Reflexão dif.: R² = 0.9959, MAE = 0.00012
- Transmissão dif.: R² = 0.9982, MAE = 0.00031
- Absorção: R² = 0.9978, MAE = 0.00053
- Extinção: R² = 0.9983, MAE = 0.00092
- Espalhamento: R² = 0.9987, MAE = 0.00065

### Protocolos real→real, synth→real, real→synth e synth→synth (seção 5.3)

**O que foi feito:** o inverso foi treinado e testado em combinações de curvas FDTD ("real") e sintéticas, sempre com geometrias de treino e teste separadas.

**Por que importa:** o protocolo synth→real decide se curvas baratas podem treinar o sensor.

**O que o resultado mostra:**

| representacao | modelo | real_to_real | synth_to_real | real_to_synth | synth_to_synth |
|---|---|---|---|---|---|
| carac_v2 | SVR | 0.00925 | 0.01355 | 0.01468 | 0.01540 |
| esp_3 | SVR | 0.00497 | 0.01546 | 0.00769 | 0.01451 |
| esp_5 | SVR | 0.00431 | 0.01772 | 0.00945 | 0.01634 |
| esp_abs_dT | SVR | 0.00466 | 0.01713 | 0.00716 | 0.01535 |
| esp_abs_dT_norm | SVR | 0.01044 | 0.03361 | 0.02680 | 0.02235 |
| esp_dT | SVR | 0.00730 | 0.03363 | 0.01053 | 0.02939 |
| esp_dT_norm | SVR | 0.01413 | 0.04450 | 0.03565 | 0.03029 |
| esp_ext | SVR | 0.00541 | 0.02178 | 0.00873 | 0.02014 |
| esp_ext_dT | SVR | 0.00608 | 0.02081 | 0.00912 | 0.02095 |
| esp_ext_dT_norm | SVR | 0.01092 | 0.02835 | 0.02114 | 0.02066 |
| esp_ext_scat | SVR | 0.00561 | 0.01787 | 0.01022 | 0.01799 |

### Treino do inverso com poucas geometrias FDTD (seção 5.4)

**O que foi feito:** compara inversos treinados só com um subconjunto pequeno de geometrias FDTD, só com curvas sintéticas, e com os dois juntos.

**Por que importa:** mostra se completar uma base pequena com curvas sintéticas compensa a falta de simulações.

**O que o resultado mostra:**

| representacao | n_geometrias_FDTD | FDTD_n_mais_sinteticas | so_FDTD_n | so_sinteticas |
|---|---|---|---|---|
| esp_5 | 10.00000 | 0.00747 | 0.00790 | 0.00754 |
| esp_abs_dT | 10.00000 | 0.00791 | 0.00848 | 0.00743 |
| esp_abs_dT_norm | 10.00000 | 0.01966 | 0.02317 | 0.02806 |
| esp_ext_dT | 10.00000 | 0.00912 | 0.01029 | 0.00619 |

![MAE de n_top em função do número de geometrias FDTD disponíveis.](figuras/5_4_poucas_geometrias.png)
*MAE de n_top em função do número de geometrias FDTD disponíveis.*

## Vereditos das hipóteses

### H1 — um modelo direto treinado na base FDTD reproduz as curvas ópticas em geometrias fora do treino.

**Veredito desta rodada: sustentada**

- Critério: R² > 0,99 nos 4 sinais principais (modelo adotado)
- Evidência: dT=0.9982; abs=0.9978; ext=0.9983; scat=0.9987

### H2 — as curvas ópticas contêm informação suficiente para estimar n_top sem usar a geometria como entrada.

**Veredito desta rodada: sustentada**

- Critério: melhor espectro MAE < 0,005 e só geometria R² < 0,1
- Evidência: melhor espectro MAE=0.00431; só geometria R²=-3.207

### H3 — o modelo inverso estima valores de n_top ausentes do treino, isto é, interpola entre os níveis simulados.

**Veredito desta rodada: não sustentada**

- Critério: geometria e índice novos: espectros + SVR com MAE < 0,005
- Evidência: esp_5 SVR 0.00910; carac_v1 SVR 0.01665; carac_v1 ET 0.02474

### H4 — controles negativos (só geometria; alvo embaralhado) não reproduzem o desempenho do modelo principal.

**Veredito desta rodada: não sustentada**

- Critério: alvo embaralhado e só geometria com R² < 0,1
- Evidência: embaralhado R² máx=0.290; só geometria R²=-3.207

> Lembrete de leitura: o passo entre níveis de n_top é 0,01. MAE abaixo desse valor indica que o modelo distingue níveis vizinhos; MAE ≈ 0,01 equivale a sempre errar para o nível vizinho; MAE ≈ 0,03 equivale a prever a média. O leave-one-out (índice novo) não é mais difícil que a geometria nova — a geometria aparece em outros níveis; o caso combinado (geometria **e** índice novos) é o mais difícil.

## Comparação com a execução de referência

Campanha **combustivel_p1**: os valores de referência do relatório técnico são da campanha de ar (n_top 1,00–1,10) e não se aplicam aqui.

## Arquivos desta rodada

- Pasta da rodada: `C:\Users\Manoel\Desktop\mestrado 2026\Projeto\Code\nanossensor_ml\resultados\combustivel_p1\p1_rapido`
- Tabelas: `tabelas/` (32 arquivos CSV, mais LaTeX quando aplicável)
- Figuras: `figuras/` (13 arquivos PNG)
- Configuração: `configuracao.json`
- Registro da execução: `registro_execucao.json`